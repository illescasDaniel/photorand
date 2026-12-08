"""Versioned deterministic research expansion; no secret-source claim."""

import hashlib
import os
import threading

import cryptography
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

from .._validation import nonnegative_int
from ..contracts import MAX_BYTES, MAX_STREAM_BYTES, StreamError


DETERMINISTIC_DOMAIN = b"PhotoRand/v2/deterministic-chacha20\0"
_REMOVED = object()


def generate_chacha20_encryptor(raw_seed: bytes):
	"""Derive key/nonce from all 64 digest bytes; start IETF counter at zero."""
	if tuple(int(part) for part in cryptography.__version__.split(".")[:3]) < (50, 0, 2):
		raise StreamError("supported IETF backend requires cryptography >=50.0.2")
	if not isinstance(raw_seed, bytes) or len(raw_seed) != 64:
		raise ValueError("deterministic camera digest must be exactly 64 bytes")
	material = hashlib.shake_256(DETERMINISTIC_DOMAIN + len(raw_seed).to_bytes(8, "big") + raw_seed).digest(44)
	return Cipher(algorithms.ChaCha20(material[:32], bytes(4) + material[32:]), mode=None).encryptor()


class DeterministicStream:
	"""Locked, fork-refusing stream with an enforced IETF counter budget."""

	def __init__(self, digest: bytes):
		self._encryptor = generate_chacha20_encryptor(digest)
		self._pid = os.getpid()
		self._lock = threading.Lock()
		self._used = 0
		self._invalid = False

	def read(self, length: int) -> bytes:
		# Check before touching a potentially inherited, permanently held lock.
		if os.getpid() != self._pid:
			self._invalid = True
			raise StreamError("deterministic stream cannot be used after fork; create a new engine explicitly")
		nonnegative_int(length, "length")
		if length > MAX_BYTES:
			raise ValueError(f"byte request cannot exceed {MAX_BYTES}")
		with self._lock:
			if self._invalid:
				raise StreamError("deterministic stream is exhausted or unusable")
			if length > MAX_STREAM_BYTES - self._used:
				self._invalid = True
				raise StreamError("deterministic stream budget exhausted")
			if length == 0:
				return b""
			try:
				result = self._encryptor.update(bytes(length))
				if not isinstance(result, bytes) or len(result) != length:
					raise ValueError("invalid cipher result")
			except Exception as error:
				self._invalid = True
				raise StreamError("deterministic backend failed; stream disabled") from error
			self._used += length
			if self._used == MAX_STREAM_BYTES:
				self._invalid = True
			return result


def expand_entropy_chacha20(trng_seed: bytes, num_bytes_needed: int, *, salt: object = _REMOVED) -> bytes:
	"""Version-2 deterministic research expansion; reinitialization repeats output."""
	if salt is not _REMOVED:
		raise TypeError(
			"salt was removed; use PhotoRandEngine for OS-backed output or DeterministicPhotoRandEngine for replay"
		)
	nonnegative_int(num_bytes_needed, "num_bytes_needed")
	if num_bytes_needed > MAX_BYTES:
		raise ValueError(f"byte request cannot exceed {MAX_BYTES}")
	return DeterministicStream(trng_seed).read(num_bytes_needed)
