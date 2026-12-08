import hashlib

from ..logger import logger


def hash_entropy_pool(entropy_pool: bytes) -> bytes:
	"""
	Hash sampled bytes into a deterministic 64-byte SHA3-512 digest.

	This does not establish uniformity or create entropy absent from the source.

	Args:
		entropy_pool (bytes): The raw entropy byte stream produced by the sampler.

	Returns:
		bytes: A 64-byte (512-bit) SHA3-512 digest of the input entropy.
	"""
	logger.info("[hash] Compressing entropy pool with SHA3-512...")

	# Run the blender directly on the NumPy byte dump
	secure_bytes = hashlib.sha3_512(entropy_pool).digest()

	logger.info(f"[hash] Generated a {len(secure_bytes)}-byte digest.")
	return secure_bytes
