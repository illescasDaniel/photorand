"""Baseline characterization tests, including undesirable behavior, not fixes.

Run with PYTHONPATH=src .venv/bin/python -m pytest <this file>.
Only explicitly synthetic data is used; none of these tests estimates physical entropy.
"""

import argparse
import hashlib
import math
import os
import struct
from collections import Counter
from unittest.mock import patch

import cryptography
import numpy as np
import pytest

from photorand.cli.generate import handle_generate
from photorand.cli.main import main
from photorand.high_level.engine import PhotoRandEngine
from photorand.high_level.seed import PhotoRandSeed
from photorand.low_level.csprng import expand_entropy_chacha20, generate_chacha20_encryptor
from photorand.low_level.generate import generate_true_random_number
from photorand.low_level.hash import hash_entropy_pool
from photorand.low_level.ingest import ingest_raw_image
from photorand.low_level.sample import sample_entropy_grid


def synthetic_seed(value=bytes(range(64))):
    seed = object.__new__(PhotoRandSeed)
    seed._raw_seed = value
    return seed


def synthetic_engine(value=bytes(range(64))):
    return PhotoRandEngine(synthetic_seed(value), salt=False)


def test_grid_keeps_one_bayer_position_and_unpacked_nibbles():
    mosaic = np.tile(np.array([[1, 2], [3, 4]], dtype=np.uint16), (65, 65))
    pool = sample_entropy_grid(mosaic)
    assert pool == b"\x01" * 9
    assert len(pool) == 9  # nine 4-bit symbols occupy nine bytes, not five packed bytes


def test_high_bits_cannot_affect_seed_when_low_bits_unchanged():
    a = np.arange(128 * 128, dtype=np.uint16).reshape(128, 128)
    b = a ^ np.uint16(0xFFF0)
    assert not np.array_equal(a, b)
    assert hash_entropy_pool(sample_entropy_grid(a)) == hash_entropy_pool(sample_entropy_grid(b))


def test_unsampled_pixels_cannot_affect_seed():
    a = np.zeros((128, 128), dtype=np.uint16)
    b = np.full_like(a, 12345)
    b[::64, ::64] = 0
    assert hash_entropy_pool(sample_entropy_grid(a)) == hash_entropy_pool(sample_entropy_grid(b))


@pytest.mark.parametrize("value", [0, 7, 65535])
def test_constant_source_is_accepted_without_health_check(value):
    a = np.full((128, 128), value, dtype=np.uint16)
    result = generate_true_random_number("synthetic", ingest_fn=lambda _: a)
    assert result == hashlib.sha3_512(bytes([value & 15]) * 4).digest()


def test_empty_source_is_accepted_and_hashes_to_known_constant():
    a = np.zeros((0, 0), dtype=np.uint16)
    assert generate_true_random_number("synthetic", ingest_fn=lambda _: a) == hashlib.sha3_512(b"").digest()


def test_repeated_seed_conversion_does_not_collect_fresh_entropy():
    seed = synthetic_seed()
    assert len(set(seed.to_int_range(1, 100) for _ in range(100))) == 1


def test_unsalted_seed_tail_16_bytes_is_ignored():
    a = bytes(range(64))
    b = a[:48] + bytes(x ^ 255 for x in a[48:])
    assert a != b
    assert expand_entropy_chacha20(a, 256) == expand_entropy_chacha20(b, 256)


def test_salted_mode_accepts_even_an_empty_seed():
    with patch("photorand.low_level.csprng.time.time_ns", return_value=1700000000000000000), patch(
        "photorand.low_level.csprng.os.getpid", return_value=1234
    ):
        actual = expand_entropy_chacha20(b"", 64, salt=True)
    known = hashlib.sha3_512(b"1700000000000000000" + b"1234").digest()
    assert actual == expand_entropy_chacha20(known, 64, salt=False)


def test_known_seed_timestamp_pid_reconstruct_salted_stream_and_same_salt_repeats():
    seed = synthetic_seed()
    timestamp, pid = 1700000000000000000, 1234
    with patch("photorand.low_level.csprng.time.time_ns", return_value=timestamp), patch(
        "photorand.low_level.csprng.os.getpid", return_value=pid
    ):
        first = PhotoRandEngine(seed, salt=True).next_bytes(128)
        second = PhotoRandEngine(seed, salt=True).next_bytes(128)
    known = hashlib.sha3_512(seed.to_bytes() + str(timestamp).encode() + str(pid).encode()).digest()
    assert first == second == expand_entropy_chacha20(known, 128)


def test_retained_seed_reconstructs_unsalted_past_and_future():
    engine = synthetic_engine()
    past = engine.next_bytes(117)
    future = engine.next_bytes(93)
    leaked = engine.seed.to_bytes()
    reconstructed = expand_entropy_chacha20(leaked, 210)
    assert reconstructed[:117] == past
    assert reconstructed[117:] == future


def test_rfc8439_block_vector_via_expander():
    # RFC8439 2.3.2 input maps to the identical initial 16-word state in both
    # legacy64/64 and IETF32/96; differences appear at the 32-bit carry boundary.
    key = bytes(range(32))
    nonce = bytes.fromhex("000000090000004a00000000")
    seed = key + struct.pack("<I", 1) + nonce + bytes(16)
    expected = bytes.fromhex(
        "10f1e7e4d13b5915500fdd1fa32071c4c7d1f4c733c068030422aa9ac3d46c4e"
        "d2826446079faa0914c2d705d98b02a2b5129cd1de164eb9cbd083e8a2503c4e"
    )
    assert expand_entropy_chacha20(seed, 64) == expected


def test_counter_exhaustion_depends_on_supported_dependency_version():
    key = bytes(range(32))
    full_iv = struct.pack("<I", 0xFFFFFFFF) + bytes.fromhex("112233445566778899aabbcc")
    encryptor = generate_chacha20_encryptor(key + full_iv + bytes(16), salt=False)
    last_block = encryptor.update(bytes(64))
    assert len(last_block) == 64
    if int(cryptography.__version__.split(".")[0]) >= 49:
        with pytest.raises(ValueError):
            encryptor.update(bytes(1))
    else:
        carried = struct.pack("<Q", int.from_bytes(full_iv[:8], "little") + 1) + full_iv[8:]
        assert encryptor.update(bytes(64)) == expand_entropy_chacha20(key + carried + bytes(16), 64)


def test_chunking_is_continuous_not_a_restart():
    engine = synthetic_engine()
    assert engine.next_bytes(3) + engine.next_bytes(61) + engine.next_bytes(65) == expand_entropy_chacha20(bytes(range(64)), 129)


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires POSIX fork")
@pytest.mark.parametrize("salt", [False, True])
def test_forked_engine_duplicates_next_stream(salt):
    engine = PhotoRandEngine(synthetic_seed(), salt=salt)
    engine.next_bytes(19)
    read_fd, write_fd = os.pipe()
    child = os.fork()
    if child == 0:
        try:
            os.close(read_fd)
            os.write(write_fd, engine.next_bytes(64))
        finally:
            os.close(write_fd)
            os._exit(0)
    os.close(write_fd)
    try:
        child_output = os.read(read_fd, 64)
    finally:
        os.close(read_fd)
        _, status = os.waitpid(child, 0)
    assert status == 0 and child_output == engine.next_bytes(64)


@pytest.mark.skipif(int(cryptography.__version__.split(".")[0]) >= 49, reason="legacy64-bit variant only")
def test_legacy_64bit_counter_wraps_without_photorand_guard():
    key, nonce = bytes(range(32)), b"12345678"
    seed = key + bytes([255]) * 8 + nonce + bytes(16)
    output = expand_entropy_chacha20(seed, 128)
    at_zero = key + bytes(8) + nonce + bytes(16)
    assert output[64:] == expand_entropy_chacha20(at_zero, 64)


def test_negative_lengths_silently_return_empty_or_zero():
    engine = synthetic_engine()
    assert engine.next_bytes(-1) == b""
    assert engine.next_int(-1) == 0
    assert engine.generate_batch(engine.next_bool, -5) == []
    assert expand_entropy_chacha20(bytes(range(64)), -100) == b""


def test_integer_rejection_sampling_enumerates_uniform_accepted_candidates(monkeypatch):
    engine = synthetic_engine()
    # Exhaust all byte values; each accepted 3-bit candidate 0..5 has32 preimages.
    accepted = Counter()
    for candidate in range(256):
        inputs = iter([bytes([candidate]), b"\x00"])
        monkeypatch.setattr(engine, "_get_bytes", lambda _: next(inputs))
        result = engine.next_int_range(-2, 3)
        if (candidate & 7) < 6:
            accepted[result] += 1
        else:
            assert result == -2  # rejected candidate consumes second draw
    assert accepted == Counter({i: 32 for i in range(-2, 4)})


def test_seed_rejection_is_possible_and_not_always_astronomically_unlikely():
    maximum = synthetic_seed(bytes([255]) * 64)
    with pytest.raises(RuntimeError):
        maximum.to_int_range(0, 2)  # 2^512 -1 is the one rejected value modulo3
    with pytest.raises(RuntimeError):
        maximum.to_int_range(0, 1 << 511)  # rejection probability approaches1/2 for uniform512
    with pytest.raises(RuntimeError):
        synthetic_seed(bytes(64)).to_int_range(0, 1 << 512)  # >2^512 outcomes always rejects


def test_duplicate_charset_weights_characters(monkeypatch):
    engine = synthetic_engine()
    output = []
    for n in range(3):
        monkeypatch.setattr(engine, "next_int_range", lambda a, b, n=n: n)
        output.append(engine.next_string(1, "AAB"))
    assert output == ["A", "A", "B"]


def test_cli_alpha_and_ascii_are_literal_custom_charsets(capsys, monkeypatch):
    for charset in ("alpha", "ascii"):
        engine = synthetic_engine()
        candidate_bytes = iter(bytes([i]) for i in range(5))
        monkeypatch.setattr(engine, "_get_bytes", lambda _: next(candidate_bytes))
        args = argparse.Namespace(image_path="synthetic", deterministic=True, type="string", count=5,
                                  length=1, charset=charset, numeric_only=False, out=None)
        with patch("photorand.cli.generate.PhotoRandEngine", return_value=engine):
            handle_generate(args, argparse.ArgumentParser())
        values = capsys.readouterr().out.splitlines()
        assert values == list(charset)  # all five equiprobable accepted indices, including duplicate letters


def test_unscaled_float_53bit_endpoint_is_excluded(monkeypatch):
    engine = synthetic_engine()
    monkeypatch.setattr(engine, "_get_bytes", lambda n: bytes([255]) * n)
    assert engine.next_float() == 1 - 2**-53


def test_scaled_float_can_round_to_excluded_upper_endpoint(monkeypatch):
    engine = synthetic_engine()
    monkeypatch.setattr(engine, "next_float", lambda: 1 - 2**-53)
    assert engine.next_float_range(1.0, 2.0) == 2.0
    assert synthetic_seed(bytes([255]) * 64).to_float_range(1.0, 2.0) == 2.0


def test_scaled_float_overflow_and_nan_are_accepted(monkeypatch):
    engine = synthetic_engine()
    monkeypatch.setattr(engine, "next_float", lambda: 0.5)
    assert math.isinf(engine.next_float_range(-1e308, 1e308))
    assert math.isnan(engine.next_float_range(float("nan"), 1.0))


def test_invalid_grid_parameters_have_inconsistent_validation():
    a = np.zeros((4, 4), dtype=np.uint16)
    assert len(sample_entropy_grid(a, grid_spacing=-1)) == 16
    with pytest.raises(ValueError):
        sample_entropy_grid(a, grid_spacing=0)


def test_truncated_raw_and_nonraw_fail_at_decoder(tmp_path):
    # Files are explicitly synthetic and written only under the test temp folder.
    for payload in (b"II*\x00", b"not a raw", b""):
        path = tmp_path / "malformed.ARW"
        path.write_bytes(payload)
        with pytest.raises(ValueError):
            ingest_raw_image(str(path))


def test_cli_generation_errors_after_initialization_escape_handler(monkeypatch):
    monkeypatch.setattr("sys.argv", ["photorand", "generate", "int-range", "--from", "synthetic", "--min", "10", "--max", "1"])
    with patch("photorand.cli.generate.PhotoRandEngine", return_value=synthetic_engine()):
        with pytest.raises(ValueError):
            main()


def test_cli_can_overwrite_input_path_with_output(monkeypatch, tmp_path):
    path = tmp_path / "synthetic_input.ARW"
    original = b"synthetic stand-in, never a user image"
    path.write_bytes(original)
    monkeypatch.setattr("sys.argv", ["photorand", "extract", "hex", "--from", str(path), "--out", str(path)])
    with patch("photorand.cli.extract.PhotoRandSeed", return_value=synthetic_seed()):
        main()
    assert path.read_text() == bytes(range(64)).hex() + "\n"


def test_readme_batch_count_keyword_does_not_match_api():
    engine = synthetic_engine()
    with pytest.raises(TypeError):
        engine.generate_batch(engine.next_string, count=5, length=16)
