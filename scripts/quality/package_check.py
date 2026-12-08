"""Reject private datasets, research artifacts and accidental files in distributions."""

import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


def inspect(directory: Path) -> None:
	wheels = list(directory.glob("*.whl"))
	sdists = list(directory.glob("*.tar.gz"))
	if len(wheels) != 1 or len(sdists) != 1:
		raise ValueError("Expected one wheel and one source archive")
	with zipfile.ZipFile(wheels[0]) as wheel:
		wheel_paths = [PurePosixPath(name) for name in wheel.namelist()]
		for path in wheel_paths:
			if path.parts[0] != "photorand" and not path.parts[0].endswith(".dist-info"):
				raise ValueError(f"Unexpected wheel content: {path}")
			if path.parts[0] == "photorand" and path.suffix not in {".py", ".typed"}:
				raise ValueError(f"Unexpected package content: {path}")
		if PurePosixPath("photorand/py.typed") not in wheel_paths:
			raise ValueError("Missing py.typed marker")
	with tarfile.open(sdists[0]) as archive:
		paths = [PurePosixPath(member.name) for member in archive.getmembers()]
		for path in paths:
			relative = PurePosixPath(*path.parts[1:])
			if not relative.parts:
				continue
			if relative.parts[0] not in {
				"src",
				"docs",
				"pyproject.toml",
				"README.md",
				"LICENSE",
				"SECURITY.md",
				"PKG-INFO",
				".gitignore",
			}:
				raise ValueError(f"Unexpected source archive content: {relative}")
			if relative.suffix.lower() in {".arw", ".cr2", ".nef", ".dng"} or "__pycache__" in relative.parts:
				raise ValueError(f"Dataset or cache in source archive: {relative}")
	installed = directory / "installed-wheel"
	subprocess.run(
		[
			sys.executable,
			"-m",
			"pip",
			"install",
			"--disable-pip-version-check",
			"--no-index",
			"--no-deps",
			"--no-compile",
			"--target",
			str(installed),
			str(wheels[0]),
		],
		check=True,
	)
	subprocess.run(
		[
			sys.executable,
			"-I",
			"-c",
			"import sys; sys.path.insert(0, sys.argv[1]); "
			"import photorand; import photorand.cli.main; "
			"from photorand.high_level.engine import PhotoRandEngine; "
			"from photorand.high_level.seed import PhotoRandSeed; "
			"assert photorand.__file__.startswith(sys.argv[1]), photorand.__file__",
			str(installed.resolve()),
		],
		check=True,
	)
	print(f"Package contents and wheel imports passed: {wheels[0].name}, {sdists[0].name}")


if __name__ == "__main__":
	inspect(Path(sys.argv[1]))
