"""Print JSON evidence for installed cipher version; uses only synthetic seeds."""

import hashlib
import json
import platform
import struct

import cryptography
from cryptography.hazmat.backends.openssl.backend import backend

from photorand.low_level.csprng import expand_entropy_chacha20, generate_chacha20_encryptor


def main():
    key = bytes(range(32))
    iv = struct.pack("<I", 0xFFFFFFFF) + bytes.fromhex("112233445566778899aabbcc")
    seed = key + iv + bytes(16)
    ctx = generate_chacha20_encryptor(seed, False)
    last_block = ctx.update(bytes(64))
    try:
        after = ctx.update(bytes(64))
        crossing = {"outcome": "accepted", "next_block_hex": after.hex()}
    except ValueError as exc:
        crossing = {"outcome": "ValueError", "message": str(exc)}
    try:
        one_call = {"outcome": "accepted", "length": len(expand_entropy_chacha20(seed, 65))}
    except ValueError as exc:
        one_call = {"outcome": "ValueError", "message": str(exc)}
    tail_a = bytes(range(64))
    tail_b = tail_a[:48] + bytes(16)
    result = {
        "python": platform.python_version(),
        "cryptography": cryptography.__version__,
        "openssl": backend.openssl_version_text(),
        "input_type": "synthetic_known_public_seed",
        "counter_boundary_seed_hex": seed.hex(),
        "last_32bit_counter_block_hex": last_block.hex(),
        "after_last_32bit_block": crossing,
        "request_65bytes_at_last_32bit_counter": one_call,
        "ordinary_seed_stream_128_hex": expand_entropy_chacha20(bytes(range(64)), 128).hex(),
        "ignored_tail_demonstration": expand_entropy_chacha20(tail_a, 128) == expand_entropy_chacha20(tail_b, 128),
        "source_hash": hashlib.sha256(open("src/photorand/low_level/csprng.py", "rb").read()).hexdigest(),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
