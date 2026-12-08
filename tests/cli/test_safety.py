"""Exercise CLI validation/output safety without replacing the real converters."""

import os
import stat
import string
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from photorand.cli.main import main
from photorand.high_level.engine import PhotoRandEngine
from photorand.high_level.seed import PhotoRandSeed


class FixedSeed(PhotoRandSeed):
	def __init__(self) -> None:
		self._raw_seed = bytes(range(64))


def invoke(monkeypatch: pytest.MonkeyPatch, args: list[str]):
	monkeypatch.setattr(sys, "argv", ["photorand", *args])
	main()


@pytest.mark.parametrize("command", [["extract", "hex"], ["generate", "bytes"]])
@pytest.mark.parametrize("alias", ["same", "hardlink", "symlink"])
def test_output_cannot_replace_input_even_through_alias(
	command: list[str], alias: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
	source = tmp_path / "input.ARW"
	source.write_bytes(b"preserve this synthetic stand-in")
	out = source if alias == "same" else tmp_path / "alias.ARW"
	if alias == "hardlink":
		os.link(source, out)
	elif alias == "symlink":
		out.symlink_to(source)

	def unexpected_decode(*args: object, **kwargs: object):
		pytest.fail("Output collisions must be rejected before RAW decoding")

	monkeypatch.setattr("photorand.cli.extract.PhotoRandSeed", unexpected_decode)
	monkeypatch.setattr("photorand.cli.generate.PhotoRandEngine", unexpected_decode)
	with pytest.raises(SystemExit) as exc:
		invoke(monkeypatch, [*command, "--from", str(source), "--out", str(out)])
	assert exc.value.code != 0
	assert source.read_bytes() == b"preserve this synthetic stand-in"


def test_output_race_cannot_truncate_new_destination(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
	out = tmp_path / "output.txt"

	def init(*args: object, **kwargs: object):
		out.write_text("created after validation")
		return SimpleNamespace(to_hex_string=lambda: "result")

	monkeypatch.setattr("photorand.cli.extract.PhotoRandSeed", init)
	with pytest.raises(SystemExit):
		invoke(monkeypatch, ["extract", "hex", "--from", "mock.ARW", "--out", str(out)])
	assert out.read_text() == "created after validation"


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode permissions")
def test_new_output_is_private_even_with_permissive_umask(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
	out = tmp_path / "secret.txt"
	monkeypatch.setattr(
		"photorand.cli.extract.PhotoRandSeed", lambda *a: SimpleNamespace(to_hex_string=lambda: "value")
	)
	old = os.umask(0)
	try:
		invoke(monkeypatch, ["extract", "hex", "--from", "mock.ARW", "--out", str(out)])
	finally:
		os.umask(old)
	assert out.read_text() == "value\n"
	assert stat.S_IMODE(out.stat().st_mode) == 0o600


@pytest.mark.parametrize("extra", [["--count", "-1"], ["--length", "-1"], ["--length", "nope"]])
def test_invalid_generation_arguments_fail_before_decoding(extra: list[str], monkeypatch: pytest.MonkeyPatch):
	def unexpected(*args: object, **kwargs: object):
		pytest.fail("Invalid arguments must be rejected before decoding")

	monkeypatch.setattr("photorand.cli.generate.PhotoRandEngine", unexpected)
	with pytest.raises(SystemExit):
		invoke(monkeypatch, ["generate", "bytes", "--from", "mock.ARW", *extra])


@pytest.mark.parametrize(
	"charset, expected",
	[("alpha", string.ascii_letters), ("ascii", string.ascii_letters + string.digits + string.punctuation)],
)
def test_cli_named_alphabet_uses_real_engine(
	charset: str, expected: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
	value = PhotoRandEngine(FixedSeed())
	candidates = iter(range(len(expected)))
	monkeypatch.setattr(value, "_get_bytes", lambda n: next(candidates).to_bytes(n, "big"))
	monkeypatch.setattr("photorand.cli.generate.PhotoRandEngine", lambda *a, **k: value)
	invoke(
		monkeypatch,
		["generate", "string", "--from", "mock.ARW", "--charset", charset, "-l", "1", "-n", str(len(expected))],
	)
	assert capsys.readouterr().out.splitlines() == list(expected)


def test_invalid_range_reports_error_without_traceback(
	monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
	monkeypatch.setattr(
		"photorand.cli.generate.PhotoRandEngine",
		lambda *a, **k: PhotoRandEngine(FixedSeed()),
	)
	with pytest.raises(SystemExit):
		invoke(monkeypatch, ["generate", "int-range", "--from", "mock.ARW", "--min", "2", "--max", "1"])
	assert "Traceback" not in capsys.readouterr().err
