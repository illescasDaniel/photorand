"""Independent RFC 8439 reference, plus the complete versioned PhotoRand derivation."""

import hashlib
import struct

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

from photorand.low_level.csprng import expand_entropy_chacha20


def reference_block(key: bytes, nonce: bytes, counter: int) -> bytes:
	state = list(
		struct.unpack("<4I", b"expand 32-byte k") + struct.unpack("<8I", key) + (counter,) + struct.unpack("<3I", nonce)
	)
	x = state.copy()

	def quarter(a: int, b: int, c: int, d: int) -> None:
		for first, second, rotate in [(a, d, 16), (c, b, 12), (a, d, 8), (c, b, 7)]:
			x[first] = (x[first] + x[b if first == a else d]) & 0xFFFFFFFF
			x[second] ^= x[first]
			x[second] = ((x[second] << rotate) | (x[second] >> (32 - rotate))) & 0xFFFFFFFF

	for _ in range(10):
		for indices in [
			(0, 4, 8, 12),
			(1, 5, 9, 13),
			(2, 6, 10, 14),
			(3, 7, 11, 15),
			(0, 5, 10, 15),
			(1, 6, 11, 12),
			(2, 7, 8, 13),
			(3, 4, 9, 14),
		]:
			quarter(*indices)
	return struct.pack("<16I", *((a + b) & 0xFFFFFFFF for a, b in zip(x, state, strict=True)))


def test_reference_and_backend_match_published_rfc8439_block():
	key = bytes(range(32))
	nonce = bytes.fromhex("000000090000004a00000000")
	expected = bytes.fromhex(
		"10f1e7e4d13b5915500fdd1fa32071c4c7d1f4c733c068030422aa9ac3d46c4ed2826446079faa0914c2d705d98b02a2b5129cd1de164eb9cbd083e8a2503c4e"
	)
	assert reference_block(key, nonce, 1) == expected
	cipher = Cipher(algorithms.ChaCha20(key, (1).to_bytes(4, "little") + nonce), mode=None).encryptor()
	assert cipher.update(bytes(64)) == expected


def test_full_domain_derivation_matches_independent_chacha_reference():
	seed = bytes(range(64))
	material = hashlib.shake_256(b"PhotoRand/v2/deterministic-chacha20\0" + (64).to_bytes(8, "big") + seed).digest(44)
	expected = reference_block(material[:32], material[32:], 0) + reference_block(material[:32], material[32:], 1)
	assert expand_entropy_chacha20(seed, 128) == expected


def test_backend_enforces_ietf_32bit_counter_boundary():
	import pytest

	cipher = Cipher(algorithms.ChaCha20(bytes(32), b"\xff" * 4 + bytes(12)), mode=None).encryptor()
	assert len(cipher.update(bytes(64))) == 64
	with pytest.raises(ValueError):
		cipher.update(bytes(1))


def test_frozen_v2_camera_digest_stream_vector():
	assert (
		expand_entropy_chacha20(bytes(range(64)), 32).hex()
		== "24d366fe204acb256360300846a7c20118a3ff223ba1efcc7e3c2d3de1007c9e"
	)
