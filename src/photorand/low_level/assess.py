"""Assessed ingestion for the explicitly supported full-array research profile."""

import hashlib
import math
import os
import stat
from dataclasses import replace
from importlib.metadata import version

import numpy as np
import rawpy

from ..contracts import (
	ENTROPY_SAFETY_DISCOUNT,
	MAX_ESTIMATED_BITS_PER_PIXEL,
	MAX_PIXELS,
	MAX_SOURCE_BYTES,
	MIN_DIFFERING_FRACTION,
	PROFILE,
	REQUIRED_SOURCE_BITS,
	HealthCheck,
	RawMetadata,
	SourceAssessment,
	SourceError,
)
from .hash import hash_entropy_pool
from .sample import whole_frame_pool


NO_HEALTH_WARNING = "No two-shot health check was run; this frame carries no measured entropy credit."


def assess_decoded(data: np.ndarray, metadata: RawMetadata, file_sha256: str) -> tuple[bytes, SourceAssessment]:
	"""Check the representation and gross failures, then hash the whole frame."""
	if data.ndim != 2 or data.dtype.kind != "u" or data.dtype.itemsize != 2 or data.size == 0:
		raise SourceError("supported source requires a nonempty 2D unsigned 16-bit Bayer array")
	if data.size > MAX_PIXELS or tuple(data.shape) != metadata.shape:
		raise SourceError("decoded dimensions exceed the profile or metadata contract")
	if len(metadata.cfa) != 2 or any(len(row) != 2 for row in metadata.cfa):
		raise SourceError("only a 2x2 Bayer CFA is supported")
	try:
		colors = "".join(metadata.color_description[index] for row in metadata.cfa for index in row if index >= 0)
	except IndexError as error:
		raise SourceError("invalid CFA metadata") from error
	if colors not in {"RGGB", "BGGR", "GRBG", "GBRG"}:
		raise SourceError("only an RGBG Bayer representation is supported")
	top, left, height, width = metadata.visible_rectangle
	if min(top, left) < 0 or min(height, width) <= 0 or top + height > data.shape[0] or left + width > data.shape[1]:
		raise SourceError("invalid visible rectangle")
	if int(data.min()) == int(data.max()):
		raise SourceError("constant source frame")
	# A bit plane is constant when no value sets it or every value sets it.
	varying = int(np.bitwise_or.reduce(data, axis=None)) & ~int(np.bitwise_and.reduce(data, axis=None))
	constant = tuple(bit for bit in range(4) if not (varying >> bit) & 1)
	clipping = float(np.mean(data >= metadata.white_level)) if metadata.white_level else None
	warnings = [NO_HEALTH_WARNING]
	if constant:
		warnings.append(f"Constant low-bit planes: {constant}")
	if clipping:
		warnings.append("Values reach the reported white level; clipped pixels carry no noise.")
	assessment = SourceAssessment(PROFILE, file_sha256, int(data.size), constant, clipping, metadata, tuple(warnings))
	return hash_entropy_pool(whole_frame_pool(data)), assessment


def compare_frames(data: np.ndarray, reference: np.ndarray, reference_sha256: str) -> HealthCheck:
	"""Measure how much a frame differs from a second shot at the same settings.

	With independent pixels and frames, the share of pixels that repeat exactly
	is the mean collision probability c. The frame's collision entropy is then
	at least pixels * -log2(c), and min-entropy is at least half of that. The
	credit divides the estimate by ENTROPY_SAFETY_DISCOUNT to absorb dependence
	between pixels and modelling error; the per-pixel estimate is capped at
	MAX_ESTIMATED_BITS_PER_PIXEL. A changed scene also differs, so this
	detects a dead, replayed or synthetic source; it cannot certify the camera.
	"""
	if data.shape != reference.shape or data.dtype != reference.dtype:
		raise SourceError("health reference must have the same dimensions and type as the source frame")
	pixels = int(data.size)
	differing = float(np.count_nonzero(data != reference) / pixels)
	collision = 1.0 - differing
	per_pixel = MAX_ESTIMATED_BITS_PER_PIXEL
	if collision > 0:
		per_pixel = min(-math.log2(collision) / 2.0, MAX_ESTIMATED_BITS_PER_PIXEL)
	estimated = pixels * per_pixel
	return HealthCheck(reference_sha256, pixels, differing, estimated, estimated / ENTROPY_SAFETY_DISCOUNT)


def require_healthy(health: HealthCheck) -> None:
	"""Refuse a frame that changed too little to carry the required uncertainty."""
	if health.differing_fraction < MIN_DIFFERING_FRACTION:
		raise SourceError(
			f"health check failed: only {health.differing_fraction:.1%} of pixels differ from the reference "
			f"(minimum {MIN_DIFFERING_FRACTION:.0%})"
		)
	if health.credited_bits < REQUIRED_SOURCE_BITS:
		raise SourceError(
			f"health check failed: {health.credited_bits:.0f} credited bits, {REQUIRED_SOURCE_BITS} required"
		)


def _identity(status: os.stat_result) -> tuple[int, int, int, int, int]:
	return status.st_dev, status.st_ino, status.st_size, status.st_mtime_ns, status.st_ctime_ns


def read_assessed_source(path: str, health_reference: str | None = None) -> tuple[bytes, SourceAssessment]:
	"""Digest one RAW frame; with health_reference, first require a healthy two-shot comparison.

	The reference is a second shot at the same settings. It gates the source and
	is recorded in the assessment, but only the primary frame is hashed.
	"""
	data, metadata, fingerprint = _decode(path)
	if health_reference is None:
		return assess_decoded(data, metadata, fingerprint)
	reference, reference_metadata, reference_fingerprint = _decode(health_reference)
	if reference_fingerprint == fingerprint:
		raise SourceError("health reference must be a different capture, not the same file")
	if (reference_metadata.shape, reference_metadata.cfa) != (metadata.shape, metadata.cfa):
		raise SourceError("health reference must come from the same sensor layout")
	health = compare_frames(data, reference, reference_fingerprint)
	del reference
	require_healthy(health)
	digest, assessment = assess_decoded(data, metadata, fingerprint)
	warnings = tuple(warning for warning in assessment.warnings if warning != NO_HEALTH_WARNING)
	return digest, replace(assessment, health=health, warnings=warnings)


def _decode(path: str) -> tuple[np.ndarray, RawMetadata, str]:
	"""Hash and decode one open regular file, retaining supported RAW metadata."""
	if not isinstance(path, str):
		raise TypeError("RAW path must be a string")
	# Nonblocking open prevents a raced FIFO from hanging before fstat.
	fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
	with os.fdopen(fd, "rb") as stream:
		initial = os.fstat(stream.fileno())
		if not stat.S_ISREG(initial.st_mode):
			raise SourceError("source must be a regular RAW file")
		if not 0 < initial.st_size <= MAX_SOURCE_BYTES:
			raise SourceError("source file size is outside the supported limit")
		fingerprint = hashlib.sha256()
		count = 0
		while chunk := stream.read(1024 * 1024):
			count += len(chunk)
			if count > MAX_SOURCE_BYTES:
				raise SourceError("source size changed or exceeds limit")
			fingerprint.update(chunk)
		stream.seek(0)
		try:
			with rawpy.imread(stream) as raw:
				view = raw.raw_image
				if (
					view.ndim != 2
					or not 0 < view.size <= MAX_PIXELS
					or view.dtype.kind != "u"
					or view.dtype.itemsize != 2
					or raw.raw_type != rawpy.RawType.Flat
					or raw.raw_pattern is None
				):
					raise SourceError("unsupported RAW representation; only flat 2D Bayer data is supported")
				sizes = raw.sizes
				metadata = RawMetadata(
					(int(view.shape[0]), int(view.shape[1])),
					str(view.dtype),
					tuple(tuple(int(index) for index in row) for row in raw.raw_pattern),
					raw.color_desc.decode("ascii").rstrip("\0"),
					(int(sizes.top_margin), int(sizes.left_margin), int(sizes.height), int(sizes.width)),
					tuple(int(level) for level in raw.black_level_per_channel),
					int(raw.white_level) or None,
					f"rawpy {version('rawpy')}; LibRaw {'.'.join(map(str, rawpy.libraw_version))}",
				)
				data = view.copy()
		except SourceError:
			raise
		except Exception as error:
			raise SourceError("RAW decoding failed or format is unsupported") from error
		if count != initial.st_size or _identity(initial) != _identity(os.fstat(stream.fileno())):
			raise SourceError("source changed while hashing or decoding")
	return data, metadata, fingerprint.hexdigest()
