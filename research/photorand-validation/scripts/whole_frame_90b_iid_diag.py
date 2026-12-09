#!/usr/bin/env python3
"""Diagnose the IID failure on the ISO 100, 1/60 s dark condition.

Usage:
  whole_frame_90b_iid_diag.py positions      step 1 and 2: per-colour-position
                                             statistics and single-position streams
  whole_frame_90b_iid_diag.py row-median     step 3: per-row median removed from
                                             the single-position streams
  whole_frame_90b_iid_diag.py robustness     step 4: non-IID on an independent
                                             frame set and other row bands

The residual is the same as the reported run: frame minus the integer mean of
the other frames in its set. Frames 1-8 are the reported set; frames 9-16 are
an independent set of the same condition.

Outputs go to data/whole-frame-90b-iid-diag-20261209 (gitignored, derived from
private RAW). Results JSON is written there as well.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import rawpy

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "cache/SP800-90B_EntropyAssessment/cpp"
RAW_DIR = ROOT / "data/dark-20261208/raw"
OUT = ROOT / "data/whole-frame-90b-iid-diag-20261209"
CONDITION = "essential_dark_ISO100_T1-60"
PER_SET = 8
REPORTED_ROWS = slice(2000, 2250)
POSITION_ROWS = slice(2000, 3000)  # 1000 rows -> 500 per 2x2 parity class
COLS = slice(1000, 5000)           # 4000 cols -> 2000 per parity class


def condition_paths() -> list[Path]:
    return sorted(RAW_DIR.glob(f"{CONDITION}_B*_F*.ARW"))


def residual_for_set(paths: list[Path]) -> np.ndarray:
    """Full-sensor residual: frame 1 minus the integer mean of the others."""
    frames = []
    for p in paths:
        with rawpy.imread(str(p)) as raw:
            frames.append(raw.raw_image.astype(np.int64))
    total = sum(frames)
    others = total - frames[0]
    res = frames[0] - others // (len(paths) - 1)
    del frames, total, others
    return res


def to_symbols(values: np.ndarray) -> tuple[np.ndarray, int, str, bool]:
    lo, hi = int(values.min()), int(values.max())
    span = hi - lo + 1
    if span <= 256:
        bits = max(1, math.ceil(math.log2(span)))
        return (values - lo).astype(np.uint8), bits, "offset_by_min", True
    return (values & 0xFF).astype(np.uint8), 8, "low_byte", False


def run_tool(exe: str, bin_path: Path, bits: int, log: Path) -> dict:
    command = [str(TOOL / exe), "-i", "-a", os.path.relpath(bin_path, ROOT), str(bits)]
    t = time.perf_counter()
    with log.open("w") as f:
        rc = subprocess.run(command, stdout=f, stderr=subprocess.STDOUT, timeout=3600, cwd=ROOT).returncode
    value = None
    for line in log.read_text().splitlines():
        if line.startswith("min(H_original"):
            value = float(line.split(":")[1])
    return {
        "returncode": rc,
        "seconds": round(time.perf_counter() - t, 1),
        "min_entropy_per_symbol": value,
        "log": os.path.relpath(log, ROOT),
    }


def positions(out: Path) -> dict:
    res = residual_for_set(condition_paths()[:PER_SET])
    block = res[POSITION_ROWS, COLS]
    stats = []
    streams = {}
    for pr in (0, 1):
        for pc in (0, 1):
            sub = block[pr::2, pc::2]
            stats.append({
                "position": [pr, pc],
                "n": int(sub.size),
                "mean": round(float(sub.mean()), 4),
                "std": round(float(sub.std()), 4),
            })
            streams[(pr, pc)] = sub
    means = [s["mean"] for s in stats]
    stds = [s["std"] for s in stats]
    summary = {
        "mean_spread": round(max(means) - min(means), 4),
        "std_spread_relative": round((max(stds) - min(stds)) / float(np.mean(stds)), 4),
    }
    out_stream = out / "data"
    out_stream.mkdir(parents=True, exist_ok=True)
    results_dir = out / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for (pr, pc), sub in streams.items():
        symbols, bits, rule, lossless = to_symbols(sub.ravel())
        name = f"pos_{pr}{pc}"
        path = out_stream / f"{name}.bin"
        path.write_bytes(symbols.tobytes())
        entry = {
            "name": name,
            "position": [pr, pc],
            "samples": int(symbols.size),
            "mapping": rule,
            "lossless": lossless,
            "bits_per_symbol": bits,
            "file": os.path.relpath(path, ROOT),
            "sha256": hashlib.sha256(symbols.tobytes()).hexdigest(),
            "assessment": {},
        }
        for exe in ("ea_non_iid", "ea_iid"):
            entry["assessment"][exe] = run_tool(exe, path, bits, results_dir / f"{name}_{exe}.txt")
            print(name, exe, entry["assessment"][exe]["returncode"], entry["assessment"][exe]["min_entropy_per_symbol"], flush=True)
        entries.append(entry)
    return {"stats": stats, "summary": summary, "streams": entries}


def row_median(out: Path) -> dict:
    res = residual_for_set(condition_paths()[:PER_SET])
    block = res[POSITION_ROWS, COLS]
    results_dir = out / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for pr in (0, 1):
        for pc in (0, 1):
            sub = block[pr::2, pc::2].astype(np.int64)
            sub = sub - np.median(sub, axis=1, keepdims=True).astype(np.int64)
            symbols, bits, rule, lossless = to_symbols(sub.ravel())
            name = f"pos_{pr}{pc}_rowmedian"
            path = out / "data" / f"{name}.bin"
            path.write_bytes(symbols.tobytes())
            entry = {
                "name": name,
                "mapping": rule,
                "lossless": lossless,
                "bits_per_symbol": bits,
                "file": os.path.relpath(path, ROOT),
                "assessment": {"ea_iid": run_tool("ea_iid", path, bits, results_dir / f"{name}_ea_iid.txt")},
            }
            print(name, entry["assessment"]["ea_iid"]["returncode"], entry["assessment"]["ea_iid"]["min_entropy_per_symbol"], flush=True)
            entries.append(entry)
    return {"streams": entries}


def robustness(out: Path) -> dict:
    paths = condition_paths()
    first, second = paths[:PER_SET], paths[PER_SET:2 * PER_SET]
    results_dir = out / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    cases = []
    res_first = residual_for_set(first)
    cases.append(("frames1-8_rows2000-2250", res_first[REPORTED_ROWS, COLS]))
    cases.append(("frames1-8_rows500-750", res_first[500:750, COLS]))
    cases.append(("frames1-8_rows3500-3750", res_first[3500:3750, COLS]))
    del res_first
    res_second = residual_for_set(second)
    cases.append(("frames9-16_rows2000-2250", res_second[REPORTED_ROWS, COLS]))
    del res_second
    entries = []
    for name, block in cases:
        symbols, bits, rule, lossless = to_symbols(block.ravel())
        path = out / "data" / f"robust_{name}.bin"
        path.write_bytes(symbols.tobytes())
        entry = {
            "name": name,
            "samples": int(symbols.size),
            "mapping": rule,
            "lossless": lossless,
            "bits_per_symbol": bits,
            "file": os.path.relpath(path, ROOT),
            "assessment": {"ea_non_iid": run_tool("ea_non_iid", path, bits, results_dir / f"robust_{name}_ea_non_iid.txt")},
        }
        print(name, entry["assessment"]["ea_non_iid"]["min_entropy_per_symbol"], flush=True)
        entries.append(entry)
    return {"streams": entries}


def exact_residual(out: Path) -> dict:
    """Step 3b: the reported residual without the integer floor.

    Uses 7 * (frame 1 - mean of the other 7) = 8 * frame 1 - total, which is
    exact in integers. Same region as the reported run, IID and non-IID.
    """
    paths = condition_paths()[:PER_SET]
    frames = []
    for p in paths:
        with rawpy.imread(str(p)) as raw:
            frames.append(raw.raw_image.astype(np.int64))
    total = sum(frames)
    res = (8 * frames[0] - total)[REPORTED_ROWS, COLS].ravel()
    del frames, total
    symbols, bits, rule, lossless = to_symbols(res)
    results_dir = out / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    path = out / "data" / "exact_residual.bin"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(symbols.tobytes())
    entry = {
        "name": "exact_residual",
        "mapping": rule,
        "lossless": lossless,
        "bits_per_symbol": bits,
        "file": os.path.relpath(path, ROOT),
        "assessment": {
            "ea_non_iid": run_tool("ea_non_iid", path, bits, results_dir / "exact_residual_ea_non_iid.txt"),
            "ea_iid": run_tool("ea_iid", path, bits, results_dir / "exact_residual_ea_iid.txt"),
        },
    }
    for exe, a in entry["assessment"].items():
        print(exe, a["returncode"], a["min_entropy_per_symbol"], flush=True)
    return {"streams": [entry]}


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    OUT.mkdir(parents=True, exist_ok=True)
    if mode == "exact-residual":
        data = exact_residual(OUT)
        name = "exact_residual"
    elif mode == "positions":
        data = positions(OUT)
        name = "positions"
    elif mode == "row-median":
        data = row_median(OUT)
        name = "row_median"
    elif mode == "robustness":
        data = robustness(OUT)
        name = "robustness"
    else:
        raise SystemExit(__doc__)
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")
    print("wrote", OUT / f"{name}.json", flush=True)


if __name__ == "__main__":
    main()
