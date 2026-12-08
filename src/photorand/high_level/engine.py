"""Fresh OS-backed generation and explicitly named reproducible research mode."""

import hashlib
import itertools
import os
import threading
import time

from .._validation import nonnegative_int
from ..contracts import MAX_BYTES, ByteStream, RandomnessError
from ..low_level.csprng import DeterministicStream
from ._values import RandomValueMethods
from .seed import PhotoRandSeed


_REMOVED = object()
SECURE_DOMAIN = b"PhotoRand/v2/secure-combiner\0"
OS_SEED_BYTES = 32
_read_counter = itertools.count()
_read_counter_lock = threading.Lock()


def _reset_lock_in_child() -> None:
	# A lock held by another thread at fork time would deadlock the child; the pid keeps nonces distinct.
	global _read_counter_lock
	_read_counter_lock = threading.Lock()


if hasattr(os, "register_at_fork"):
	os.register_at_fork(after_in_child=_reset_lock_in_child)


def read_nonce() -> bytes:
	"""Unique per read within a process; separates reads even if the OS repeats bytes."""
	with _read_counter_lock:
		count = next(_read_counter)
	return count.to_bytes(8, "big") + os.getpid().to_bytes(8, "big") + time.time_ns().to_bytes(12, "big")


def _frame(value: bytes) -> bytes:
	return len(value).to_bytes(8, "big") + value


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
	"""Hash combiner of the camera digest and fresh OS randomness.

	Every read hashes the 64-byte camera digest, 32 fresh OS bytes and a unique
	per-read nonce with SHAKE256. Output stays unpredictable while either the OS
	bytes or the RAW photograph remain secret (SHAKE256 modelled as a random
	oracle). OS errors fail closed; there is no camera-only fallback.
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
			digest = self._camera_digest
			fresh = os.urandom(OS_SEED_BYTES)
			if not isinstance(fresh, bytes) or len(fresh) != OS_SEED_BYTES:
				raise ValueError("invalid OS random result length/type")
			material = SECURE_DOMAIN + _frame(digest) + _frame(fresh) + _frame(read_nonce())
			output = hashlib.shake_256(material).digest(n)
			if not isinstance(output, bytes) or len(output) != n:
				raise ValueError("invalid combiner output length/type")
			return output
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
