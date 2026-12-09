#!/usr/bin/env python3
"""Measure the structure behind the IID failure on the ISO 100, 1/60 s dark set.

Usage: whole_frame_90b_structure.py

Uses the reported residual (frame 1 minus the integer mean of the other 7
frames) on rows 2000:3000 and cols 1000:5000, and the reported 6-bit streams.
Reports:
  * 2D autocorrelation of the residual at small offsets (same-colour sites
    sit two pixels apart), with and without row-mean removal, and with
    |x| > 4 sd zeroed to test for hot-pixel influence;
  * the same for the per-pixel temporal variance map across the 8 frames;
  * row-mean and column-mean spread against what independent noise gives;
  * column and row drift;
  * lag correlations on the stored streams, to match the IID test's view.

Outputs: results/whole-frame-90b-structure-20261209/structure.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rawpy

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data/dark-20261208/raw"
STREAM_DIR = ROOT / "data/whole-frame-90b-all-20261209/data"
OUT = ROOT / "results/whole-frame-90b-structure-20261209"
CONDITION = "essential_dark_ISO100_T1-60"
ROWS = slice(2000, 3000)
COLS = slice(1000, 5000)
OFFSETS = [(dy, dx) for dy in range(5) for dx in list(range(-4, 5)) + [16, 32, 64]]


def load_frames() -> np.ndarray:
    paths = sorted(RAW_DIR.glob(f"{CONDITION}_B*_F*.ARW"))[:8]
    frames = []
    for p in paths:
        with rawpy.imread(str(p)) as raw:
            frames.append(raw.raw_image[ROWS, COLS].astype(np.int64))
    return np.array(frames)


def acf2d(x: np.ndarray, clip: float | None = None) -> dict:
    x = x - x.mean()
    if clip is not None:
        x = np.where(np.abs(x) > clip * x.std(), 0.0, x)
    v = (x * x).mean()
    h, w = x.shape
    out = {}
    for dy, dx in OFFSETS:
        a = x[: h - dy, max(0, -dx): w - max(0, dx)]
        b = x[dy:, max(0, dx): w - max(0, -dx)]
        out[f"dy={dy},dx={dx}"] = round(float((a * b).mean() / v), 4)
    return {"sd": round(float(np.sqrt(v)), 4), "r": out}


def stream_stats(name: str, width: int) -> dict:
    x = np.fromfile(STREAM_DIR / name, dtype=np.uint8).astype(float)
    y = x - x.mean()
    v = y.var()
    lags = {}
    for L in [1, 2, 3, 4, 8, width - 1, width, width + 1, 2 * width]:
        lags[str(L)] = round(float(np.mean(y[:-L] * y[L:]) / v), 4)
    m = x.reshape(-1, width)
    return {
        "unique_values": int(len(np.unique(x))),
        "lag_r": lags,
        "row_mean_sd": round(float(m.mean(1).std()), 4),
        "row_mean_sd_iid": round(float(np.sqrt(v / width)), 4),
        "col_mean_sd": round(float(m.mean(0).std()), 4),
        "col_mean_sd_iid": round(float(np.sqrt(v / m.shape[0])), 4),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fr = load_frames()
    total = fr.sum(0)
    residual = fr[0] - (total - fr[0]) // 7
    residual = residual.astype(float)
    row_removed = residual - residual.mean(1, keepdims=True)
    temporal_var = fr.astype(float).var(0, ddof=1)
    col_means = residual.mean(0).reshape(8, -1).mean(1)
    row_means = residual.mean(1).reshape(5, -1).mean(1)
    report = {
        "region": {"rows": [2000, 3000], "cols": [1000, 5000]},
        "residual_acf": acf2d(residual),
        "residual_row_removed_acf": acf2d(row_removed),
        "residual_row_removed_clipped_acf": acf2d(row_removed, clip=4),
        "temporal_variance_acf": acf2d(temporal_var),
        "frac_abs_gt_4sd": round(float((np.abs(residual - residual.mean()) > 4 * residual.std()).mean()), 5),
        "drift": {"col_means_by_eighths": [round(float(v), 3) for v in col_means],
                  "row_means_by_fifths": [round(float(v), 3) for v in row_means]},
        "streams": {
            "mixed_6bit": stream_stats("essential_dark_ISO100_T1-60.bin", 4000),
        },
    }
    (OUT / "structure.json").write_text(json.dumps(report, indent=2) + "\n")
    print("wrote", OUT / "structure.json", flush=True)
    for key in ["residual_acf", "residual_row_removed_acf", "temporal_variance_acf"]:
        r = report[key]["r"]
        print(key, "sd", report[key]["sd"], "dy0dx1", r["dy=0,dx=1"], "dy0dx2", r["dy=0,dx=2"],
              "dy0dx-2", r["dy=0,dx=-2"], "dy2dx0", r["dy=2,dx=0"], "dy1dx1", r["dy=1,dx=1"], flush=True)


if __name__ == "__main__":
    main()
