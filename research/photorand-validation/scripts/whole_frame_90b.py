#!/usr/bin/env python3
"""SP 800-90B IID and non-IID assessment on whole-frame dark captures.

Usage: whole_frame_90b.py RAW_DIR OUT_DIR [--assess]

For each chosen condition it builds one 1,000,000-symbol stream from one
frame, then (with --assess) runs the NIST ea_iid and ea_non_iid tools.

Sample construction (kept exact, no rounding):
  * Fixed pattern removal: with n frames of a condition, S = their sum,
    the residual of frame k is v_k - floor((S - v_k) / (n - 1)), i.e. the
    frame minus the integer mean of the other frames. This is a fixed-pattern
    estimate from the same condition: per-pixel offsets common to the frames
    cancel, up to the floor. The other frames include later shots, so it is
    an estimate, not an exact removal.
  * Region: rows 2000:2250, columns 1000:5000 of the raw sensor array
    (1,000,000 pixels), flattened in C order.
  * Offset mapping: symbol = residual - min(residual), which is lossless
    when the range fits in 2**bits_per_symbol, with bits_per_symbol the
    smallest width that holds the range. Conditions whose range exceeds
    8 bits are reported and not assessed.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import rawpy

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "cache/SP800-90B_EntropyAssessment/cpp"

# Lowest per-pixel bounds in docs/whole-frame-entropy.md section 6.1 for
# the conditions that have the required frames.
CONDITIONS = [
    "compressed_dark_ISO800_T1-60",
    "nr_on_10s_ISO800_T10",
    "exposure_dark_ISO100_T1",
    "essential_dark_ISO100_T1-60",
]
ROWS = slice(2000, 2250)
COLS = slice(1000, 5000)
SAMPLES = 1_000_000
FRAMES_PER_CONDITION = 8


def load(path: Path) -> np.ndarray:
    with rawpy.imread(str(path)) as raw:
        return raw.raw_image.astype(np.int64)


def build(raw_dir: Path, out_dir: Path) -> list[dict]:
    groups: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(raw_dir.glob("*.ARW")):
        m = re.match(r"(.+)_B\d+_F\d+\.ARW$", p.name)
        if m:
            groups[m.group(1)].append(p)

    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name in CONDITIONS:
        paths = groups[name][:FRAMES_PER_CONDITION]
        if len(paths) != FRAMES_PER_CONDITION:
            raise SystemExit(f"{name}: expected {FRAMES_PER_CONDITION} frames, found {len(paths)}")
        frames = [load(p) for p in paths]
        total = sum(frames)
        others = total - frames[0]
        residual = (frames[0] - others // (FRAMES_PER_CONDITION - 1))[ROWS, COLS].ravel()
        assert residual.size == SAMPLES, residual.size
        lo, hi = int(residual.min()), int(residual.max())
        span = hi - lo + 1
        bits = max(1, math.ceil(math.log2(span)))
        entry = {
            "condition": name,
            "frame": paths[0].name,
            "frames_used": FRAMES_PER_CONDITION,
            "region": {"rows": [2000, 2250], "cols": [1000, 5000]},
            "samples": SAMPLES,
            "residual_min": lo,
            "residual_max": hi,
            "distinct_symbols": int(np.unique(residual).size),
            "bits_per_symbol": bits,
            "lossless": span <= 256,
        }
        if span > 256:
            entry["note"] = "range exceeds 8 bits; not assessed"
            manifest.append(entry)
            continue
        symbols = (residual - lo).astype(np.uint8)
        path = data_dir / f"{name}.bin"
        path.write_bytes(symbols.tobytes())
        entry["file"] = str(path.resolve())
        entry["sha256"] = hashlib.sha256(symbols.tobytes()).hexdigest()
        manifest.append(entry)
        print(name, "bits", bits, "distinct", entry["distinct_symbols"], flush=True)
    return manifest


def assess(manifest: list[dict], out_dir: Path) -> None:
    results_dir = out_dir / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    for entry in manifest:
        if "file" not in entry:
            continue
        for exe in ("ea_iid", "ea_non_iid"):
            command = [str(TOOL / exe), "-i", "-a", entry["file"], str(entry["bits_per_symbol"])]
            log = results_dir / f"{entry['condition']}_{exe}.txt"
            t = time.perf_counter()
            with log.open("w") as f:
                rc = subprocess.run(command, stdout=f, stderr=subprocess.STDOUT, timeout=3600).returncode
            entry.setdefault("assessment", {})[exe] = {
                "returncode": rc,
                "seconds": round(time.perf_counter() - t, 1),
                "log": str(log),
            }
            print(entry["condition"], exe, "rc", rc, flush=True)


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    do_assess = "--assess" in sys.argv
    raw_dir, out_dir = Path(args[0]), Path(args[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = build(raw_dir, out_dir)
    if do_assess:
        assess(manifest, out_dir)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("wrote", out_dir / "manifest.json")


if __name__ == "__main__":
    main()
