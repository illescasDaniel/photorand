"""POSIX integration: real fork with an inherited held lock and fresh OS adapter."""

import hashlib
import os
import select
import signal

import pytest

from photorand import PhotoRandEngine, PhotoRandSeed
from photorand.contracts import StreamError
from photorand.low_level.csprng import DeterministicStream


pytestmark = pytest.mark.skipif(not hasattr(os, "fork"), reason="POSIX fork integration")


class FixedSeed(PhotoRandSeed):
	def __init__(self) -> None:
		self._raw_seed = bytes(range(64))


def receive_child(pid: int, read_fd: int) -> bytes:
	try:
		ready, _, _ = select.select([read_fd], [], [], 5)
		if not ready:
			os.kill(pid, signal.SIGKILL)
			os.waitpid(pid, 0)
			raise AssertionError("fork child hung, possibly on inherited lock")
		data = os.read(read_fd, 1024)
		_, status = os.waitpid(pid, 0)
		assert os.waitstatus_to_exitcode(status) == 0
		return data
	finally:
		os.close(read_fd)


def test_real_fork_refuses_inherited_held_deterministic_lock():
	stream = DeterministicStream(bytes(range(64)))
	lock = stream._lock  # pyright: ignore[reportPrivateUsage]  # Deliberately inherit a held adapter lock.
	lock.acquire()
	read_fd, write_fd = os.pipe()
	pid = os.fork()
	if pid == 0:
		os.close(read_fd)
		try:
			stream.read(1)
			exit_code = 1
		except StreamError:
			os.write(write_fd, b"refused")
			exit_code = 0
		os._exit(exit_code)
	lock.release()
	os.close(write_fd)
	assert receive_child(pid, read_fd) == b"refused"


def test_secure_fork_calls_os_adapter_in_child(monkeypatch: pytest.MonkeyPatch):
	seed = FixedSeed()
	engine = PhotoRandEngine(seed)
	monkeypatch.setattr("photorand.high_level.engine.os.urandom", lambda n: os.getpid().to_bytes(n, "big"))
	monkeypatch.setattr("photorand.high_level.engine.read_nonce", lambda: bytes(28))
	read_fd, write_fd = os.pipe()
	pid = os.fork()
	if pid == 0:
		os.close(read_fd)
		os.write(write_fd, engine.next_bytes(8))
		os._exit(0)
	os.close(write_fd)
	framed = lambda value: len(value).to_bytes(8, "big") + value  # noqa: E731
	material = (
		b"PhotoRand/v2/secure-combiner\0"
		+ framed(seed.to_bytes())
		+ framed(pid.to_bytes(32, "big"))
		+ framed(bytes(28))
	)
	expected = hashlib.shake_256(material).digest(8)
	assert receive_child(pid, read_fd) == expected


def test_secure_fork_with_held_nonce_lock_does_not_deadlock():
	import photorand.high_level.engine as engine_module

	engine = PhotoRandEngine(FixedSeed())
	held = engine_module.__dict__["_read_counter_lock"]
	held.acquire()
	try:
		read_fd, write_fd = os.pipe()
		pid = os.fork()
		if pid == 0:
			os.close(read_fd)
			os.write(write_fd, engine.next_bytes(8))
			os._exit(0)
		os.close(write_fd)
		assert len(receive_child(pid, read_fd)) == 8
	finally:
		held.release()
