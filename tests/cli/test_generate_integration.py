import sys
from pathlib import Path

import pytest

from photorand.cli.main import main


# We patch stdout and sys.argv to test the CLI end-to-end with real images
def run_cli_integration(
	args_list: list[str], capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> str:
	monkeypatch.setattr(sys, "argv", ["main.py"] + args_list)
	try:
		main()
	except SystemExit:
		pass
	return capsys.readouterr().out.strip()


@pytest.mark.parametrize(
	"image_filename, expected_int, expected_int_range",
	[
		(
			"DSC02111.ARW",
			5542346022088823940768834539892401137111477050420610279758893903411163497417586004882979132514055625024727915646940931390651698783238324989364359712062195,
			16,
		),  # noqa: E501
		(
			"IMG_6775.CR2",
			1679852670435650713475888895046886931869985733243907173894201125753635237811936983607196588706556820305311496224229946730397436832959552868022681561976863,
			12,
		),  # noqa: E501
		(
			"DSC03088.ARW",
			7823737161906157585671819183137042935650806434651417299120487475700822155483939027166341283666291257391603578951802624369486492362137206825721397277752935,
			18,
		),  # noqa: E501
		(
			"DSC03089.ARW",
			7792284896084436579870274333320956028938416983396421429020470305731336611685832399072266144353388540806486723350765597339062718031328789804547181595691839,
			17,
		),  # noqa: E501
	],
)
def test_extract_integration(
	image_filename: str,
	expected_int: int,
	expected_int_range: int,
	capsys: pytest.CaptureFixture[str],
	monkeypatch: pytest.MonkeyPatch,
):
	base_dir = Path(__file__).resolve().parent.parent
	image_file = base_dir / "data" / image_filename

	# Check if the file exists; if not, gracefully skip this specific iteration
	if not image_file.exists():
		pytest.skip(f"Test data file {image_filename} not found. Skipping test.")

	image_path = str(image_file)

	# Test hex format (default)
	out_hex = run_cli_integration(["extract", "hex", "--from", image_path], capsys, monkeypatch)
	assert len(out_hex) == 128  # 64 bytes * 2 chars/byte

	# Test int format
	out_int = run_cli_integration(["extract", "int", "--from", image_path], capsys, monkeypatch)
	assert int(out_int) == expected_int

	# Test int-range format
	out_int_range = run_cli_integration(
		["extract", "int-range", "--from", image_path, "--min", "10", "--max", "20"], capsys, monkeypatch
	)
	assert int(out_int_range) == expected_int_range

	# Test float-range format
	out_float_range = run_cli_integration(
		["extract", "float-range", "--from", image_path, "--min", "10.0", "--max", "20.0"], capsys, monkeypatch
	)
	assert 10.0 <= float(out_float_range) <= 20.0

	# Test negative float-range
	out_neg_float = run_cli_integration(
		["extract", "float-range", "--from", image_path, "--min", "-2.0", "--max", "-1.0"], capsys, monkeypatch
	)
	assert -2.0 <= float(out_neg_float) <= -1.0

	# Test bool format
	out_bool = run_cli_integration(["extract", "bool", "--from", image_path], capsys, monkeypatch)
	assert out_bool in ["True", "False"]

	# Test float format
	out_float = run_cli_integration(["extract", "float", "--from", image_path], capsys, monkeypatch)
	f_val = float(out_float)
	assert 0.0 <= f_val <= 1.0


def test_generate_integration(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch):
	"""Test the generate subcommand end-to-end with a real image."""
	base_dir = Path(__file__).resolve().parent.parent
	image_path = str(base_dir / "data" / "DSC02111.ARW")

	# Generate 5 integers
	out = run_cli_integration(["generate", "int", "--from", image_path, "-n", "5"], capsys, monkeypatch)
	lines = out.splitlines()
	assert len(lines) == 5
	for line in lines:
		int(line)  # Valid integer

	# Generate integers with specific digits
	out_digits = run_cli_integration(
		["generate", "int", "--from", image_path, "--digits", "100", "-n", "2"], capsys, monkeypatch
	)
	lines_digits = out_digits.splitlines()
	assert len(lines_digits) == 2
	for line in lines_digits:
		assert len(line) == 100
		int(line)

	# Generate a specific string
	out_str = run_cli_integration(
		["generate", "string", "--from", image_path, "-n", "1", "-l", "32", "--charset", "hex"], capsys, monkeypatch
	)
	assert len(out_str) == 32
	assert all(c in "0123456789abcdef" for c in out_str)

	# Generate string with numeric-only
	out_num_str = run_cli_integration(
		["generate", "string", "--from", image_path, "-n", "1", "-l", "32", "--numeric-only"], capsys, monkeypatch
	)
	assert len(out_num_str) == 32
	assert out_num_str.isdigit()

	# Generate 3 bools
	out_bools = run_cli_integration(["generate", "bool", "--from", image_path, "-n", "3"], capsys, monkeypatch)
	lines_bool = out_bools.splitlines()
	assert len(lines_bool) == 3
	for line in lines_bool:
		assert line in ["True", "False"]

	# Generate 3 floats
	out_floats = run_cli_integration(["generate", "float", "--from", image_path, "-n", "3"], capsys, monkeypatch)
	lines_float = out_floats.splitlines()
	assert len(lines_float) == 3
	for line in lines_float:
		assert 0.0 <= float(line) <= 1.0

	# Generate 3 floats in range
	out_float_ranges = run_cli_integration(
		["generate", "float-range", "--from", image_path, "--min", "50.5", "--max", "100.5", "-n", "3"],
		capsys,
		monkeypatch,
	)
	lines_float_range = out_float_ranges.splitlines()
	assert len(lines_float_range) == 3
	for line in lines_float_range:
		assert 50.5 <= float(line) <= 100.5

	# Generate 3 integers in range (renamed)
	out_int_ranges = run_cli_integration(
		["generate", "int-range", "--from", image_path, "--min", "1", "--max", "6", "-n", "3"], capsys, monkeypatch
	)
	lines_int_range = out_int_ranges.splitlines()
	assert len(lines_int_range) == 3
	for line in lines_int_range:
		assert 1 <= int(line) <= 6

	# Generate negative integers in range
	out_neg_int = run_cli_integration(
		["generate", "int-range", "--from", image_path, "--min", "-10", "--max", "-5", "-n", "1"], capsys, monkeypatch
	)
	assert -10 <= int(out_neg_int.strip()) <= -5


def test_generate_deterministic(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch):
	"""Test that --deterministic produces identical sequences across runs."""
	base_dir = Path(__file__).resolve().parent.parent
	image_path = str(base_dir / "data" / "DSC02111.ARW")

	# Run 1
	out1 = run_cli_integration(
		["generate", "int", "--from", image_path, "-n", "10", "--deterministic"], capsys, monkeypatch
	)

	# Run 2
	out2 = run_cli_integration(
		["generate", "int", "--from", image_path, "-n", "10", "--deterministic"], capsys, monkeypatch
	)

	assert out1 == out2
	assert len(out1.splitlines()) == 10


def test_generate_nondeterministic(capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch):
	"""Test that default (salted) generation produces different sequences."""
	base_dir = Path(__file__).resolve().parent.parent
	image_path = str(base_dir / "data" / "DSC02111.ARW")

	# Run 1
	out1 = run_cli_integration(["generate", "int", "--from", image_path, "-n", "10"], capsys, monkeypatch)

	# Run 2
	out2 = run_cli_integration(["generate", "int", "--from", image_path, "-n", "10"], capsys, monkeypatch)

	# It is statistically impossible (1 in ~2^512) for these to match
	assert out1 != out2
