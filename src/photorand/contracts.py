"""Versioned value contracts and resource limits for PhotoRand 2."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


MAX_BYTES = 16 * 1024 * 1024
MAX_ITEMS = 100_000
MAX_DIGITS = 4096
MAX_STRING = 4096
MAX_ALPHABET = 4096
MAX_OUTPUT = 64 * 1024 * 1024
MAX_SOURCE_BYTES = 512 * 1024 * 1024
MAX_PIXELS = 100_000_000
MAX_STREAM_BYTES = (1 << 32) * 64
PROFILE = "photorand/raw-full-frame-v2"
LEGACY_PROFILE = "photorand/raw-full-grid64-lsb4-v1"
# Two-shot health check. Thresholds come from the measured Sony a7C dark frames
# (docs/entropy-extraction.md): the worst supported mode still changes 65% of pixels.
MIN_DIFFERING_FRACTION = 0.30
ENTROPY_SAFETY_DISCOUNT = 10_000
REQUIRED_SOURCE_BITS = 512
# Highest per-pixel estimate observed (ISO 51200) was 3.8 bits; a changed scene must not earn more.
MAX_ESTIMATED_BITS_PER_PIXEL = 4.0


class SourceError(ValueError):
	"""The RAW source does not satisfy the supported research profile."""


class RandomnessError(RuntimeError):
	"""Fresh OS-backed output could not be produced; no fallback is allowed."""


class StreamError(RuntimeError):
	"""A deterministic stream is exhausted, forked or in uncertain state."""


class ByteStream(Protocol):
	def read(self, length: int) -> bytes: ...


@dataclass(frozen=True)
class RawMetadata:
	shape: tuple[int, int]
	dtype: str
	cfa: tuple[tuple[int, ...], ...]
	color_description: str
	visible_rectangle: tuple[int, int, int, int]
	black_levels: tuple[int, ...]
	white_level: int | None
	decoder: str
	iso: float | None = None
	exposure_seconds: float | None = None
	aperture: float | None = None
	camera: str | None = None
	compression: str | None = None
	temperature: float | None = None


@dataclass(frozen=True)
class HealthCheck:
	"""Result of comparing a frame with a second shot taken at the same settings.

	estimated_bits is a collision-entropy lower bound that assumes independent
	pixels and frames; credited_bits divides it by ENTROPY_SAFETY_DISCOUNT.
	Neither is a certification, and both assume the frame itself stays private.
	"""

	reference_sha256: str
	pixels: int
	differing_fraction: float
	estimated_bits: float
	credited_bits: float


@dataclass(frozen=True)
class SourceAssessment:
	profile: str
	file_sha256: str
	sample_count: int
	constant_low_bits: tuple[int, ...]
	sampled_clipping_fraction: float | None
	metadata: RawMetadata
	warnings: tuple[str, ...]
	health: HealthCheck | None = None

	def repeated_in(self, previous: Iterable["SourceAssessment"]) -> bool:
		return any(item.file_sha256 == self.file_sha256 for item in previous)
