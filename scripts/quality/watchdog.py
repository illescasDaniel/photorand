"""Stream test output and terminate stalled or overlong test process groups."""

import os
import selectors
import signal
import subprocess
import sys
import time


def main() -> int:
	wall = int(os.environ.get("LIB_PYTEST_WALL_SECONDS", "900"))
	stall = int(os.environ.get("LIB_PYTEST_STALL_SECONDS", "180"))
	process = subprocess.Popen(sys.argv[1:], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
	if process.stdout is None:
		raise RuntimeError("Missing test output pipe")
	start = last_output = time.monotonic()
	selector = selectors.DefaultSelector()
	selector.register(process.stdout, selectors.EVENT_READ)
	try:
		while process.poll() is None:
			for key, _ in selector.select(timeout=1):
				data = os.read(key.fileobj.fileno(), 65536)
				if data:
					sys.stdout.buffer.write(data)
					sys.stdout.buffer.flush()
					last_output = time.monotonic()
				else:
					selector.unregister(key.fileobj)
			if time.monotonic() - start > wall or time.monotonic() - last_output > stall:
				print("Test watchdog exceeded wall/stall limit", file=sys.stderr)
				return 124
		os.set_blocking(process.stdout.fileno(), False)
		data = process.stdout.read()
		if data:
			sys.stdout.buffer.write(data)
		return process.returncode
	finally:
		if process.poll() is None:
			os.killpg(process.pid, signal.SIGTERM)
			try:
				process.wait(timeout=5)
			except subprocess.TimeoutExpired:
				os.killpg(process.pid, signal.SIGKILL)
				process.wait()
		selector.close()
		process.stdout.close()


if __name__ == "__main__":
	raise SystemExit(main())
