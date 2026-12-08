"""Two-shot health check: a frame must differ enough from a second shot at the same settings."""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

from photorand import DeterministicPhotoRandEngine, PhotoRandSeed
from photorand.cli.main import main
from photorand.contracts import ENTROPY_SAFETY_DISCOUNT, RawMetadata, SourceError
from photorand.low_level import assess
from photorand.low_level.assess import compare_frames, require_healthy


DATA = Path(__file__).resolve().parent.parent / "data"
FIRST, SECOND, OTHER_CAMERA = (str(DATA / name) for name in ("DSC03088.ARW", "DSC03089.ARW", "IMG_6775.CR2"))
SHAPE = (4000, 6000)


def frames(differing: float, shape: tuple[int, int] = SHAPE) -> tuple[np.ndarray, np.ndarray]:
	"""Two frames in which exactly the requested share of pixels differs."""
	first = np.random.default_rng(1).integers(500, 524, shape, dtype=np.uint16)
	second = first.copy()
	count = round(differing * first.size)
	second.reshape(-1)[:count] += 1
	return first, second


def patch_decoder(monkeypatch: pytest.MonkeyPatch, decoded: dict[str, np.ndarray]) -> None:
	def decode(path: str) -> tuple[np.ndarray, RawMetadata, str]:
		data = decoded[path]
		rows, columns = data.shape
		meta = RawMetadata(
			(rows, columns), "uint16", ((0, 1), (3, 2)), "RGBG", (0, 0, rows, columns), (512,) * 4, 16383, "x"
		)
		return data, meta, path.ljust(64, "0")

	monkeypatch.setattr(assess, "_decode", decode)


def test_comparison_reports_collision_bound_with_safety_discount():
	first, second = frames(0.75)
	health = compare_frames(first, second, "ref")
	assert health.reference_sha256 == "ref" and health.pixels == 24_000_000
	assert health.differing_fraction == 0.75
	# A quarter of the pixels repeat: 2 bits of collision entropy, so at least 1 bit of min-entropy each.
	assert math.isclose(health.estimated_bits, 24_000_000)
	assert math.isclose(health.credited_bits, 24_000_000 / ENTROPY_SAFETY_DISCOUNT)
	require_healthy(health)


@pytest.mark.parametrize("differing", [0.999, 1.0])
def test_changed_scene_cannot_earn_more_than_the_per_pixel_cap(differing: float):
	first, second = frames(differing)
	health = compare_frames(first, second, "ref")
	assert health.differing_fraction == differing and health.estimated_bits == 4.0 * first.size


@pytest.mark.parametrize("differing", [0.0, 0.001, 0.29])
def test_frame_that_barely_changes_is_refused(differing: float, monkeypatch: pytest.MonkeyPatch):
	first, second = frames(differing)
	patch_decoder(monkeypatch, {"a": first, "b": second})
	with pytest.raises(SourceError, match="health check failed: only"):
		PhotoRandSeed("a", "b")


def test_small_sensor_can_pass_the_fraction_yet_lack_credited_bits(monkeypatch: pytest.MonkeyPatch):
	first, second = frames(0.5, (1000, 1000))
	patch_decoder(monkeypatch, {"a": first, "b": second})
	with pytest.raises(SourceError, match="credited bits"):
		PhotoRandSeed("a", "b")


def test_healthy_pair_keeps_digest_and_records_health(monkeypatch: pytest.MonkeyPatch):
	first, second = frames(0.75)
	patch_decoder(monkeypatch, {"a": first, "b": second})
	checked, unchecked = PhotoRandSeed("a", "b"), PhotoRandSeed("a")
	assert checked.to_bytes() == unchecked.to_bytes()  # the reference gates the source; it is not hashed
	assert checked.assessment.health is not None and checked.assessment.health.differing_fraction == 0.75
	assert checked.assessment.health.reference_sha256 == "b".ljust(64, "0")
	assert unchecked.assessment.health is None
	assert any("health check" in warning for warning in unchecked.assessment.warnings)
	assert not any("health check" in warning for warning in checked.assessment.warnings)


def test_same_file_or_other_layout_is_not_a_reference(monkeypatch: pytest.MonkeyPatch):
	first, second = frames(0.75)
	patch_decoder(monkeypatch, {"a": first, "small": second[:100].copy()})
	with pytest.raises(SourceError, match="different capture"):
		PhotoRandSeed("a", "a")
	with pytest.raises(SourceError, match="same sensor layout"):
		PhotoRandSeed("a", "small")
	with pytest.raises(SourceError, match="same dimensions"):
		compare_frames(first, second[:100], "ref")


def test_real_consecutive_captures_pass_and_engine_accepts_checked_seed():
	seed = PhotoRandSeed(FIRST, SECOND)
	health = seed.assessment.health
	assert health is not None and health.pixels == 4024 * 6048
	assert health.differing_fraction > 0.9 and health.credited_bits > 512
	assert seed.to_bytes() == PhotoRandSeed(FIRST).to_bytes()
	assert len(DeterministicPhotoRandEngine(seed).next_bytes(16)) == 16


def test_real_file_is_refused_as_its_own_reference_and_across_cameras():
	with pytest.raises(SourceError, match="different capture"):
		PhotoRandSeed(FIRST, FIRST)
	with pytest.raises(SourceError, match="same sensor layout"):
		PhotoRandSeed(FIRST, OTHER_CAMERA)


def run(monkeypatch: pytest.MonkeyPatch, args: list[str]) -> int:
	monkeypatch.setattr(sys, "argv", ["photorand", *args])
	try:
		main()
	except SystemExit as stop:
		return int(stop.code or 0)
	return 0


def test_cli_health_reference_passes_and_fails_closed(
	monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
	assert run(monkeypatch, ["extract", "hex", "--from", FIRST, "--health-reference", SECOND]) == 0
	assert capsys.readouterr().out.strip() == PhotoRandSeed(FIRST).to_hex_string()
	assert run(monkeypatch, ["generate", "bytes", "--from", FIRST, "--reference", SECOND, "-l", "8"]) == 0
	assert len(capsys.readouterr().out.strip()) == 16
	for command in (["extract", "hex"], ["generate", "bytes"], ["generate", "bytes", "--deterministic"]):
		assert run(monkeypatch, [*command, "--from", FIRST, "--health-reference", FIRST]) == 1
		assert capsys.readouterr().out == ""


def test_cli_output_cannot_replace_the_reference(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
	alias = tmp_path / "alias.ARW"
	alias.symlink_to(SECOND)
	monkeypatch.setattr("photorand.cli.extract.PhotoRandSeed", lambda *_: pytest.fail("decoded before the path check"))
	assert run(monkeypatch, ["extract", "hex", "--from", FIRST, "--health-reference", SECOND, "--out", str(alias)]) == 2
	assert alias.is_symlink() and Path(SECOND).stat().st_size > 1_000_000
