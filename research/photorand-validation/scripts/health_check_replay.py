#!/usr/bin/env python3
"""Run the production two-shot health check on saved dark frames.

Usage: health_check_replay.py RAW_DIR OUT_JSON

For each capture condition it takes the first two frames, builds
PhotoRandSeed(first, health_reference=second) with the real package code and
records the outcome, the measured values and the wall-clock time.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

from photorand import PhotoRandSeed
from photorand.contracts import SourceError


def main() -> None:
	raw_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
	groups: dict[str, list[Path]] = defaultdict(list)
	for path in sorted(raw_dir.glob("*.ARW")):
		match = re.match(r"(.+)_B\d+_F\d+\.ARW$", path.name)
		if match:
			groups[match.group(1)].append(path)
	results: dict[str, dict[str, object]] = {}
	for name, paths in sorted(groups.items()):
		if len(paths) < 2:
			continue
		start = time.perf_counter()
		try:
			seed = PhotoRandSeed(str(paths[0]), str(paths[1]))
		except SourceError as error:
			results[name] = {"accepted": False, "error": str(error)}
			print(f"{name:34s} REFUSED {error}", flush=True)
			continue
		elapsed = time.perf_counter() - start
		health = seed.assessment.health
		assert health is not None
		assert seed.to_bytes() == PhotoRandSeed(str(paths[0])).to_bytes()
		results[name] = {
			"accepted": True,
			"differing_fraction": health.differing_fraction,
			"estimated_bits": health.estimated_bits,
			"credited_bits": health.credited_bits,
			"constant_low_bits": list(seed.assessment.constant_low_bits),
			"seconds": elapsed,
		}
		print(
			f"{name:34s} ok differ={health.differing_fraction:.4f} credited={health.credited_bits:7.0f} "
			f"stuck={seed.assessment.constant_low_bits} {elapsed:.2f}s",
			flush=True,
		)
	out.write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
	main()
