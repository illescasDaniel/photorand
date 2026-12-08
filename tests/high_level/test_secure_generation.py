"""Deterministic test doubles verify the secure boundary, not physical entropy."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest

from photorand import PhotoRandEngine, PhotoRandSeed
from photorand.contracts import MAX_BYTES, MAX_STREAM_BYTES, RandomnessError, StreamError


class FixedSeed(PhotoRandSeed):
	def __init__(self, value: bytes = bytes(range(64))) -> None:
		self._raw_seed = value


DOMAIN = b"PhotoRand/v2/secure-combiner\0"
KNOWN_ANSWER = "cb67fefba8ba0d07087b665292fb67a03ec7ee0dc06a8cf1e15bdbfe5f03e197"


def framed(value: bytes) -> bytes:
	return len(value).to_bytes(8, "big") + value


def combine(digest: bytes, fresh: bytes, nonce: bytes, n: int) -> bytes:
	return hashlib.shake_256(DOMAIN + framed(digest) + framed(fresh) + framed(nonce)).digest(n)


def test_secure_known_answer_vector(monkeypatch: pytest.MonkeyPatch):
	# Given a fixed digest, fixed OS bytes and a fixed nonce, the combiner output is frozen.
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", lambda n: b"\x01" * n)
	monkeypatch.setattr("photorand.high_level.engine.read_nonce", lambda: bytes(28))
	output = PhotoRandEngine(FixedSeed()).next_bytes(32)
	assert output == combine(bytes(range(64)), b"\x01" * 32, bytes(28), 32)
	assert output.hex() == KNOWN_ANSWER


def test_secure_uses_fresh_os_each_call_and_keeps_no_state(monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	os_bytes = Mock(side_effect=[b"a" * 32, b"b" * 32])
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", os_bytes)
	first, second = engine.next_bytes(32), engine.next_bytes(32)
	assert first != second
	assert os_bytes.call_count == 2
	assert [call.args for call in os_bytes.call_args_list] == [(32,), (32,)]
	assert not hasattr(engine, "_encryptor") and not hasattr(engine, "_stream")
	assert b"a" * 32 not in vars(engine).values()


def test_broken_os_reads_still_differ_and_do_not_cancel(monkeypatch: pytest.MonkeyPatch):
	# Given an OS source that returns the same predictable bytes every time.
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", lambda n: bytes(n))
	engine = PhotoRandEngine(FixedSeed())
	first, second = engine.next_bytes(64), engine.next_bytes(64)
	# Then reads differ, and their XOR is not the (zero) XOR of the OS bytes, as a fixed mask would give.
	assert first != second
	assert bytes(a ^ b for a, b in zip(first, second, strict=True)) != bytes(64)


def test_broken_os_output_depends_on_the_photo(monkeypatch: pytest.MonkeyPatch):
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", lambda n: bytes(n))
	monkeypatch.setattr("photorand.high_level.engine.read_nonce", lambda: bytes(28))
	one = PhotoRandEngine(FixedSeed(bytes(64))).next_bytes(32)
	other = PhotoRandEngine(FixedSeed(bytes(63) + b"\x01")).next_bytes(32)
	assert one != other


def testread_nonce_is_unique_within_a_process():
	from photorand.high_level.engine import read_nonce

	nonces = {read_nonce() for _ in range(1000)}
	assert len(nonces) == 1000
	assert all(len(nonce) == 28 for nonce in nonces)


@pytest.mark.parametrize("bad", [b"", b"short", bytearray(32), None, b"x" * 31])
def test_bad_os_result_fails_closed_and_can_retry(bad: object, monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	service = Mock(side_effect=[bad, b"x" * 32])
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", service)
	with pytest.raises(RandomnessError):
		engine.next_bytes(32)
	assert len(engine.next_bytes(32)) == 32


def test_os_exception_has_no_fallback(monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", Mock(side_effect=OSError("unavailable")))
	with pytest.raises(RandomnessError):
		engine.next_bytes(32)


def test_context_is_snapshotted_and_hash_failure_fails_closed(monkeypatch: pytest.MonkeyPatch):
	seed = FixedSeed()
	engine = PhotoRandEngine(seed)
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", lambda n: b"x" * n)
	monkeypatch.setattr("photorand.high_level.engine.read_nonce", lambda: bytes(28))
	expected = combine(bytes(range(64)), b"x" * 32, bytes(28), 1)
	monkeypatch.setattr(seed, "to_bytes", lambda: b"z" * 64)
	assert engine.next_bytes(1) == expected
	monkeypatch.setattr("photorand.high_level.engine.hashlib.shake_256", Mock(side_effect=ValueError("hash")))
	with pytest.raises(RandomnessError):
		engine.next_bytes(1)


def test_zero_and_invalid_reads_never_call_os(monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	service = Mock(side_effect=AssertionError("OS must not be used"))
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", service)
	assert engine.next_bytes(0) == b""
	for value in [-1, True, 1.5, MAX_BYTES + 1]:
		with pytest.raises((ValueError, TypeError)):
			engine.next_bytes(value)  # pyright: ignore[reportArgumentType]
	assert service.call_count == 0


def test_removed_salt_has_explicit_migration_error():
	with pytest.raises(TypeError, match="DeterministicPhotoRandEngine"):
		PhotoRandEngine(FixedSeed(), salt=False)  # pyright: ignore[reportCallIssue]


def test_deterministic_replay_split_reads_and_tail_influence():
	from photorand import DeterministicPhotoRandEngine

	a = DeterministicPhotoRandEngine(FixedSeed())
	b = DeterministicPhotoRandEngine(FixedSeed())
	assert a.next_bytes(13) + a.next_bytes(115) == b.next_bytes(128)
	c = DeterministicPhotoRandEngine(FixedSeed(bytes(range(63)) + b"x"))
	assert c.next_bytes(128) != DeterministicPhotoRandEngine(FixedSeed()).next_bytes(128)


def test_deterministic_threads_match_serial_partitions():
	from photorand import DeterministicPhotoRandEngine

	engine = DeterministicPhotoRandEngine(FixedSeed())
	serial = DeterministicPhotoRandEngine(FixedSeed()).next_bytes(32 * 32)
	with ThreadPoolExecutor(max_workers=8) as executor:
		chunks = list(executor.map(engine.next_bytes, [32] * 32))
	assert sorted(chunks) == sorted(serial[i : i + 32] for i in range(0, len(serial), 32))


def test_budget_exhaustion_disables_stream_without_wrap(monkeypatch: pytest.MonkeyPatch):
	from photorand.low_level.csprng import DeterministicStream

	stream = DeterministicStream(bytes(range(64)))
	monkeypatch.setattr(stream, "_used", MAX_STREAM_BYTES - 1)
	assert len(stream.read(1)) == 1
	with pytest.raises(StreamError):
		stream.read(1)
	with pytest.raises(StreamError):
		stream.read(0)


def test_fork_is_rejected_before_inherited_lock(monkeypatch: pytest.MonkeyPatch):
	from photorand.low_level.csprng import DeterministicStream

	stream = DeterministicStream(bytes(range(64)))
	forbidden_lock = Mock()
	forbidden_lock.__enter__ = Mock(side_effect=AssertionError("inherited lock"))
	monkeypatch.setattr(stream, "_lock", forbidden_lock)
	monkeypatch.setattr("photorand.low_level.csprng.os.getpid", lambda: -1)
	with pytest.raises(StreamError, match="fork"):
		stream.read(1)
	forbidden_lock.__enter__.assert_not_called()


def test_backend_failure_permanently_disables_stream(monkeypatch: pytest.MonkeyPatch):
	from photorand.low_level.csprng import DeterministicStream

	stream = DeterministicStream(bytes(range(64)))
	cipher = Mock()
	cipher.update.side_effect = ValueError("backend failed")
	monkeypatch.setattr(stream, "_encryptor", cipher)
	with pytest.raises(StreamError):
		stream.read(1)
	with pytest.raises(StreamError):
		stream.read(1)
	assert cipher.update.call_count == 1


def test_pre_49_backend_is_refused(monkeypatch: pytest.MonkeyPatch):
	from photorand.low_level.csprng import DeterministicStream

	monkeypatch.setattr("photorand.low_level.csprng.cryptography.__version__", "46.0.0")
	with pytest.raises(StreamError, match="50.0.2"):
		DeterministicStream(bytes(64))


def test_integer_rejected_candidate_consumes_bytes_then_accepts_endpoint(monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	read = Mock(side_effect=[b"\xff", b"\x02"])
	monkeypatch.setattr(engine, "_get_bytes", read)
	assert engine.next_int_range(10, 12) == 12
	assert read.call_count == 2
	assert read.call_args.args == (1,)


def test_integer_lower_endpoint_and_singleton_no_draw(monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	read = Mock(return_value=b"\0")
	monkeypatch.setattr(engine, "_get_bytes", read)
	assert engine.next_int_range(-5, 5) == -5
	read.reset_mock()
	assert engine.next_int_range(7, 7) == 7
	read.assert_not_called()


def test_power_of_two_range_uses_exact_width(monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	read = Mock(return_value=b"\xff")
	monkeypatch.setattr(engine, "_get_bytes", read)
	assert engine.next_int_range(0, 255) == 255
	read.assert_called_once_with(1)


def test_rejection_cap_emits_no_candidate(monkeypatch: pytest.MonkeyPatch):
	engine = PhotoRandEngine(FixedSeed())
	read = Mock(return_value=b"\xff")
	monkeypatch.setattr(engine, "_get_bytes", read)
	with pytest.raises(RuntimeError, match="128"):
		engine.next_int_range(0, 2)
	assert read.call_count == 128


def test_deterministic_rejected_candidates_advance_stream():
	from photorand import DeterministicPhotoRandEngine

	# The independent reference test fixes the stream prefix to 24 d3 66 fe 20 ... .
	# Consume 24; d3 masks to 3 (reject), 66 masks to 2 (accept); next is fe.
	engine = DeterministicPhotoRandEngine(FixedSeed())
	assert engine.next_bytes(1) == b"\x24"
	assert engine.next_int_range(0, 2) == 2
	assert engine.next_bytes(1) == b"\xfe"


def test_over_budget_request_disables_stream_before_cipher(monkeypatch: pytest.MonkeyPatch):
	from photorand.low_level.csprng import DeterministicStream

	stream = DeterministicStream(bytes(range(64)))
	cipher = Mock()
	monkeypatch.setattr(stream, "_used", MAX_STREAM_BYTES - 1)
	monkeypatch.setattr(stream, "_encryptor", cipher)
	with pytest.raises(StreamError, match="budget"):
		stream.read(2)
	with pytest.raises(StreamError):
		stream.read(1)
	cipher.update.assert_not_called()


def test_invalid_stream_request_does_not_consume_state():
	from photorand.low_level.csprng import DeterministicStream

	stream = DeterministicStream(bytes(range(64)))
	for length in [-1, True, 1.5, MAX_BYTES + 1]:
		with pytest.raises((ValueError, TypeError)):
			stream.read(length)  # pyright: ignore[reportArgumentType]
	assert stream.read(32) == DeterministicStream(bytes(range(64))).read(32)
