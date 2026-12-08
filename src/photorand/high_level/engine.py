"""Fresh OS-backed generation and explicitly named reproducible research mode."""

import hashlib
import os

from .._validation import nonnegative_int
from ..contracts import MAX_BYTES, ByteStream, RandomnessError
from ..low_level.csprng import DeterministicStream
from ._values import RandomValueMethods
from .seed import PhotoRandSeed


_REMOVED = object()
SECURE_DOMAIN = b"PhotoRand/v2/secure-mask\0"


def _source(source: PhotoRandSeed | str) -> tuple[PhotoRandSeed, bytes]:
	if isinstance(source, str):
		seed = PhotoRandSeed(source)
	elif isinstance(source, PhotoRandSeed):
		seed = source
	else:
		raise TypeError("source must be a RAW path or PhotoRandSeed")
	digest = seed.to_bytes()
	if not isinstance(digest, bytes) or len(digest) != 64:
		raise ValueError("camera digest must be exactly 64 bytes")
	return seed, digest


class PhotoRandEngine(RandomValueMethods):
	"""OS-backed output with an independently fixed, public camera mask.

	Security inherits the OS randomness assumption; no camera entropy is credited.
	For ordinary application secrets without a camera, use Python secrets directly.
	"""

	def __init__(self, source: PhotoRandSeed | str, *, salt: object = _REMOVED):
		if salt is not _REMOVED:
			raise TypeError("salt was removed in v2; use DeterministicPhotoRandEngine for replay")
		self.seed, self._camera_digest = _source(source)

	def _get_bytes(self, n: int) -> bytes:
		nonnegative_int(n, "length")
		if n > MAX_BYTES:
			raise ValueError(f"byte request cannot exceed {MAX_BYTES}")
		if n == 0:
			return b""
		try:
			mask = hashlib.shake_256(
				SECURE_DOMAIN + len(self._camera_digest).to_bytes(8, "big") + self._camera_digest
			).digest(n)
			if not isinstance(mask, bytes) or len(mask) != n:
				raise ValueError("invalid camera mask length/type")
			fresh = os.urandom(n)
			if not isinstance(fresh, bytes) or len(fresh) != n:
				raise ValueError("invalid OS random result length/type")
			return bytes(a ^ b for a, b in zip(fresh, mask, strict=True))
		except Exception as error:
			raise RandomnessError("OS-backed generation failed; no camera-only fallback") from error


class DeterministicPhotoRandEngine(RandomValueMethods):
	"""Reproducible research stream. Known camera input reproduces every byte.

	This class is not for keys, passwords or adversarial randomness. An instance
	refuses use after fork or exhaustion and serializes its byte-stream reads.
	"""

	def __init__(self, source: PhotoRandSeed | str):
		self.seed, digest = _source(source)
		self._stream: ByteStream = DeterministicStream(digest)

	def _get_bytes(self, n: int) -> bytes:
		return self._stream.read(n)
