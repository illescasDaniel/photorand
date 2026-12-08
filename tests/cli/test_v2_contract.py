import os
import sys
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from photorand import PhotoRandEngine, PhotoRandSeed
from photorand.cli.main import main


class FixedSeed(PhotoRandSeed):
	def __init__(self) -> None:
		self._raw_seed = bytes(range(64))


@pytest.mark.parametrize(
	"arguments",
	[
		["bytes", "--count", "100001"],
		["bytes", "--length", "16777217"],
		["bytes", "--length", "16777216", "--count", "3"],
		["string", "--length", "4097"],
		["int", "--digits", "4097"],
		["int", "--length", "2000"],
	],
)
def test_resource_preflight_rejects_before_decode(
	arguments: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
	out = tmp_path / "result"
	monkeypatch.setattr(sys, "argv", ["photorand", "generate", *arguments, "--from", "missing.raw", "--out", str(out)])
	with pytest.raises(SystemExit) as exc:
		main()
	assert exc.value.code == 2
	assert not out.exists()


def test_decimal_formatter_preserves_lowered_interpreter_guard():
	from photorand.cli._limits import decimal_text

	original = sys.get_int_max_str_digits()
	try:
		sys.set_int_max_str_digits(640)
		assert decimal_text(10**1000) == "1" + "0" * 1000
		assert decimal_text(-(10**1000)) == "-1" + "0" * 1000
		assert sys.get_int_max_str_digits() == 640
	finally:
		sys.set_int_max_str_digits(original)


def test_default_cli_fails_closed_on_os_error(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
	out = tmp_path / "result"
	monkeypatch.setattr("photorand.cli.generate.PhotoRandEngine", lambda *a, **k: PhotoRandEngine(FixedSeed()))
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", Mock(side_effect=OSError("unavailable")))
	monkeypatch.setattr(sys, "argv", ["photorand", "generate", "bytes", "--from", "mock.raw", "--out", str(out)])
	with pytest.raises(SystemExit):
		main()
	assert not out.exists()
	assert capsys.readouterr().out == ""


def test_deterministic_cli_selects_explicit_class_and_warns(
	monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
	chosen = Mock(return_value=SimpleNamespace(next_bytes=lambda n: b"x" * n))
	monkeypatch.setattr("photorand.cli.generate.DeterministicPhotoRandEngine", chosen)
	monkeypatch.setattr("photorand.cli.generate.PhotoRandEngine", Mock(side_effect=AssertionError("wrong mode")))
	monkeypatch.setattr(
		sys, "argv", ["photorand", "generate", "bytes", "--from", "mock.raw", "--length", "1", "--deterministic"]
	)
	main()
	chosen.assert_called_once_with("mock.raw")
	assert "DETERMINISTIC RESEARCH MODE" in caplog.text


def test_write_failure_keeps_only_partial_new_file(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
	out = tmp_path / "partial"
	real_fdopen = os.fdopen

	@contextmanager
	def failing_fdopen(fd: int, mode: str) -> Generator[SimpleNamespace, None, None]:
		with real_fdopen(fd, mode) as stream:

			def write(data: bytes) -> None:
				stream.write(data[:2])
				raise OSError("synthetic write failure")

			yield SimpleNamespace(write=write)

	monkeypatch.setattr("photorand.cli.extract.PhotoRandSeed", lambda *a: FixedSeed())
	monkeypatch.setattr("photorand.cli._output.os.fdopen", failing_fdopen)
	monkeypatch.setattr(sys, "argv", ["photorand", "extract", "hex", "--from", "mock.raw", "--out", str(out)])
	with pytest.raises(SystemExit):
		main()
	assert out.read_bytes() == b"00"
	assert capsys.readouterr().out == ""
