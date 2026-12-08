"""Non-destructive output handling for generated material."""

import os


def validate_output_path(image_path: str, output_path: str | None, health_reference: str | None = None) -> None:
	if output_path is None:
		return
	target = os.path.realpath(output_path)
	if any(os.path.realpath(path) == target for path in (image_path, health_reference) if path is not None):
		raise ValueError("output must not replace the input RAW file")
	if os.path.lexists(output_path):
		raise FileExistsError(f"output already exists: {output_path}")


def write_new_output(path: str, data: str | bytes) -> None:
	"""Create a private output, refusing existing files even after a race.

	O_EXCL rejects symlinks and hardlink aliases without opening/truncating
	their target. A failed write may leave a partial new file; no existing
	file is replaced. Permissions are restricted to the owner on POSIX.
	"""
	fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
	with os.fdopen(fd, "wb") as stream:
		stream.write(data if isinstance(data, bytes) else data.encode("utf-8"))
