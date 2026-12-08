"""Synthetic representation tests and independent real-profile replay."""

from pathlib import Path

import numpy as np
import pytest

from photorand import PhotoRandSeed
from photorand.contracts import PROFILE, RawMetadata, SourceError
from photorand.low_level.generate import generate_true_random_number


def metadata() -> RawMetadata:
	return RawMetadata(
		(128, 128), "uint16", ((0, 1), (3, 2)), "RGBG", (0, 0, 128, 128), (0, 0, 0, 0), 16383, "synthetic"
	)


@pytest.mark.parametrize("data", [np.zeros((128, 128), dtype=np.uint16), np.full((128, 128), 65535, dtype=np.uint16)])
def test_constant_sampled_source_is_rejected(data: np.ndarray):
	from photorand.low_level.assess import assess_decoded

	with pytest.raises(SourceError, match="constant"):
		assess_decoded(data, metadata(), "0" * 64)


@pytest.mark.parametrize(
	"data",
	[np.zeros((2, 2, 4), dtype=np.uint16), np.zeros((128, 128), dtype=np.int16), np.zeros((0, 2), dtype=np.uint16)],
)
def test_unsupported_array_is_rejected(data: np.ndarray):
	from photorand.low_level.assess import assess_decoded

	with pytest.raises(SourceError):
		assess_decoded(data, metadata(), "0" * 64)


def test_predictable_synthetic_noise_is_not_an_entropy_certificate():
	from photorand.low_level.assess import assess_decoded

	data = np.random.default_rng(2026).integers(0, 16384, (128, 128), dtype=np.uint16)
	digest, assessment = assess_decoded(data, metadata(), "0" * 64)
	assert len(digest) == 64 and assessment.profile == PROFILE
	assert assessment.metadata.iso is None
	assert any("entropy" in warning for warning in assessment.warnings)


def test_real_source_hashes_whole_frame_and_explicit_reuse(example_image_path: str):
	a = PhotoRandSeed(example_image_path)
	b = PhotoRandSeed(example_image_path)
	assert a.to_bytes() == generate_true_random_number(example_image_path)
	assert a.assessment.repeated_in([b.assessment])
	assert not a.assessment.repeated_in([])
	assert a.assessment.sample_count == 4024 * 6048
	assert a.assessment.profile == PROFILE == "photorand/raw-full-frame-v2"
	assert a.assessment.health is None
	assert a.assessment.metadata.shape == (4024, 6048)
	assert a.assessment.metadata.visible_rectangle == (0, 0, 4024, 6024)


def test_file_size_limit_precedes_decoder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
	from photorand.low_level import assess

	path = tmp_path / "large.raw"
	path.write_bytes(b"not a raw")
	monkeypatch.setattr(assess, "MAX_SOURCE_BYTES", 1)
	with pytest.raises(SourceError, match="size"):
		PhotoRandSeed(str(path))


def test_source_diagnostics_retain_constant_planes_and_clipping():
	from photorand.low_level.assess import assess_decoded

	data = np.zeros((128, 128), dtype=np.uint16)
	data[0, 64], data[64, 0], data[64, 64] = 2, 4, 16398
	_, assessment = assess_decoded(data, metadata(), "0" * 64)
	assert assessment.constant_low_bits == (0,)
	assert assessment.sampled_clipping_fraction == 1 / data.size
	data[1, 1] = 3  # off the old sampling grid: the whole frame is inspected now
	assert assess_decoded(data, metadata(), "0" * 64)[1].constant_low_bits == ()


def test_digest_depends_on_pixels_and_bits_the_old_sampler_ignored():
	from photorand.low_level.assess import assess_decoded

	data = np.random.default_rng(7).integers(0, 16384, (128, 128), dtype=np.uint16)
	changed = data.copy()
	changed[5, 9] ^= 0x1000
	assert assess_decoded(data, metadata(), "0" * 64)[0] != assess_decoded(changed, metadata(), "0" * 64)[0]


@pytest.mark.parametrize(
	"bad_cfa",
	[((0, 0), (0, 0)), ((0, 1, 2), (1, 2, 3)), ((-1, 1), (3, 2)), ((8, 1), (3, 2)), ((0, 2), (1, 3)), ((1, 3), (0, 2))],
)
def test_unsupported_cfa_has_explicit_error(bad_cfa: tuple[tuple[int, ...], ...]):
	from dataclasses import replace

	from photorand.low_level.assess import assess_decoded

	data = np.random.default_rng(42).integers(0, 16384, (128, 128), dtype=np.uint16)
	with pytest.raises(SourceError):
		assess_decoded(data, replace(metadata(), cfa=bad_cfa), "0" * 64)


def test_high_level_malformed_file_rejected(tmp_path: Path):
	path = tmp_path / "broken.raw"
	path.write_bytes(b"not a RAW file")
	with pytest.raises(SourceError, match="decoding"):
		PhotoRandSeed(str(path))


def test_changing_file_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
	import os
	from contextlib import nullcontext
	from types import SimpleNamespace

	from photorand.low_level import assess

	path = tmp_path / "changing.raw"
	path.write_bytes(b"synthetic decoder fixture")
	data = np.random.default_rng(42).integers(0, 16384, (128, 128), dtype=np.uint16)
	raw = SimpleNamespace(
		raw_image=data,
		raw_type=assess.rawpy.RawType.Flat,
		raw_pattern=np.array([[0, 1], [3, 2]]),
		color_desc=b"RGBG",
		white_level=16383,
		black_level_per_channel=[0] * 4,
		sizes=SimpleNamespace(top_margin=0, left_margin=0, height=128, width=128),
	)

	def decode(stream: object):
		status = path.stat()
		os.utime(path, ns=(status.st_atime_ns, status.st_mtime_ns + 1000000))
		return nullcontext(raw)

	monkeypatch.setattr(assess.rawpy, "imread", decode)
	with pytest.raises(SourceError, match="changed"):
		PhotoRandSeed(str(path))
