"""Experimental camera-only example; use secrets for application secrets."""

import os

from photorand.low_level import whole_frame_pool
from photorand.low_level.csprng import expand_entropy_chacha20
from photorand.low_level.hash import hash_entropy_pool
from photorand.low_level.ingest import ingest_raw_image


def main():
	# 1. Path to a sample RAW image (using project test data)
	project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
	image_path = os.path.join(project_root, "tests", "data", "DSC02111.ARW")

	if not os.path.exists(image_path):
		print(f"Error: Could not find sample image at {image_path}")
		return

	print("--- Low Level Example ---")
	print(f"Using image: {image_path}\n")

	# 2. Ingest: Read the decoded RAW array
	print("[1/4] Ingesting RAW image sensor data...")
	raw_data = ingest_raw_image(image_path)
	print(f"      - Shape: {raw_data.shape}")
	print(f"      - Type: {raw_data.dtype}")

	# 3. Sample: Serialize every pixel at full bit depth
	print("\n[2/4] Serializing the whole frame...")
	entropy_pool = whole_frame_pool(raw_data)
	print(f"      - Pool: {len(entropy_pool)} bytes from {raw_data.size} pixels")

	# 4. Hash: Hash into a deterministic camera digest
	print("\n[3/4] Blending entropy with SHA3-512...")
	camera_digest = hash_entropy_pool(entropy_pool)
	print(f"      - Generated Seed (hex): {camera_digest.hex()}")
	print(f"      - Seed length: {len(camera_digest)} bytes")

	# 5. CSPRNG: Expand the digest into an experimental stream
	print("\n[4/4] Expanding seed using ChaCha20 CSPRNG...")
	random_bytes = expand_entropy_chacha20(camera_digest, 32)
	print(f"      - 32 Random Bytes (hex): {random_bytes.hex()}")


if __name__ == "__main__":
	main()
