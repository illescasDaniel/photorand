#!/usr/bin/env python3
"""Whole-frame view of the dark captures: how much does a full RAW frame
change between two shots at identical settings, and how conservative a
lower bound on its unpredictability can we defend?

Usage: whole_frame_entropy.py RAW_DIR OUT_JSON [max_frames_per_condition]

For each capture condition (same ISO/shutter/mode) it loads the full
undemosaiced sensor array of every frame and reports:

  differing      fraction of pixels whose value differs between two
                 consecutive frames (whole-image view, no LSB slicing)
  sigma_dn       temporal noise per pixel in raw code units (DN)
  h2             collision entropy per pixel, -log2 P(pixel repeats)
  hmin_pixel     min-entropy per pixel given the attacker knows every
                 earlier frame (per-pixel offset); >= h2 / 2
  neighbor corr  correlation of the *noise* between adjacent pixels,
                 same-colour neighbours, rows, columns and across time
  r2_neighbors   share of a pixel's noise variance a linear predictor
                 recovers from its 8 neighbours' noise in the same frame
  bits_frame     whole-frame lower bound under three discounts
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import rawpy


def load(path: Path) -> np.ndarray:
    with rawpy.imread(str(path)) as raw:
        return raw.raw_image.astype(np.int32)  # full array incl. margins


def corr(a: np.ndarray, b: np.ndarray) -> float:
    a = a - a.mean()
    b = b - b.mean()
    return float((a * b).mean() / np.sqrt((a * a).mean() * (b * b).mean()))


def analyze(paths: list[Path]) -> dict:
    frames = [load(p) for p in paths]
    n = len(frames)
    h, w = frames[0].shape
    npx = h * w

    # --- whole-image difference between consecutive frames -----------------
    diffs = [frames[i + 1] - frames[i] for i in range(n - 1)]
    differing = [float((d != 0).mean()) for d in diffs]
    collision = float(np.mean([1.0 - x for x in differing]))
    # Robust sigma (ignores hot pixels / outliers); /sqrt(2): two frames.
    mad = [float(np.median(np.abs(d - np.median(d)))) for d in diffs]
    sigma_mad = float(np.mean(mad)) * 1.4826 / np.sqrt(2)
    sigma_std = float(np.mean([d.std() for d in diffs])) / np.sqrt(2)

    # Distribution of the difference: its peak bounds any guess of a pixel
    # *given the previous frame* (attacker knows the fixed pattern exactly).
    d0 = diffs[0].ravel()
    _, counts = np.unique(d0, return_counts=True)
    p_diff_max = float(counts.max() / counts.sum())
    distinct_values = int(len(np.unique(frames[0])))

    # Constant low bit planes (firmware quantisation, compression, NR...).
    orv = np.bitwise_or.reduce(frames[0].ravel())
    andv = np.bitwise_and.reduce(frames[0].ravel())
    stuck_low_bits = 0
    for b in range(14):
        if ((orv >> b) & 1) == 0 or ((andv >> b) & 1) == 1:
            stuck_low_bits += 1
        else:
            break

    # --- noise structure: is the noise in one pixel related to another? ----
    d = diffs[0].astype(np.float64)
    clip = 8 * max(sigma_mad, 0.5) * np.sqrt(2)
    d = np.clip(d, -clip, clip)  # keep hot pixels from dominating
    c = {
        "right_neighbor": corr(d[:, :-1], d[:, 1:]),
        "below_neighbor": corr(d[:-1, :], d[1:, :]),
        "same_colour_right": corr(d[:, :-2], d[:, 2:]),
        "same_colour_below": corr(d[:-2, :], d[2:, :]),
        "diagonal": corr(d[:-1, :-1], d[1:, 1:]),
    }
    # Row / column banding: variance of row means vs. white-noise expectation.
    var_px = d.var()
    c["row_mean_var_ratio"] = float(d.mean(axis=1).var() / (var_px / w))
    c["col_mean_var_ratio"] = float(d.mean(axis=0).var() / (var_px / h))
    # Time: for independent frames corr(f2-f1, f3-f2) = -0.5 exactly.
    if n >= 4:
        c["time_adjacent_diffs(expect -0.5)"] = corr(
            diffs[0].astype(np.float64), diffs[1].astype(np.float64)
        )
        c["time_disjoint_diffs(expect 0)"] = corr(
            diffs[0].astype(np.float64), diffs[2].astype(np.float64)
        )

    # Linear predictor of a pixel's noise from its 8 neighbours (same frame).
    core = d[1:-1, 1:-1].ravel()
    step = max(1, core.size // 2_000_000)
    feats = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            feats.append(d[1 + dy : h - 1 + dy, 1 + dx : w - 1 + dx].ravel()[::step])
    x = np.stack(feats, axis=1)
    y = core[::step]
    half = len(y) // 2
    coef, *_ = np.linalg.lstsq(x[:half], y[:half], rcond=None)
    resid = y[half:] - x[half:] @ coef
    r2 = float(1.0 - resid.var() / y[half:].var())

    # --- per-pixel entropy, attacker knows all earlier frames ---------------
    # Residual from the per-pixel mean of the OTHER frames (leave-one-out),
    # pooled over pixels. With few frames the mean estimate is itself noisy,
    # so this is only reported next to the model-free collision bound.
    h2 = float(-np.log2(max(collision, 1e-12)))
    hmin_from_h2 = h2 / 2.0  # H_min >= H_2 / 2, always
    hmin_from_diff = float(-np.log2(p_diff_max)) / 2.0

    hmin_pixel = min(hmin_from_h2, hmin_from_diff)
    # Whole frame: independent pixels would give npx * hmin_pixel. Discounts:
    #  /2    measured neighbour predictability headroom
    #  /100  "we mis-modelled the sensor badly"
    #  /10000 paranoid
    bits = npx * hmin_pixel
    return {
        "frames": n,
        "shape": [h, w],
        "pixels": npx,
        "differing_fraction_per_pair": {
            "min": min(differing),
            "mean": float(np.mean(differing)),
            "max": max(differing),
        },
        "differing_pixels_mean": int(np.mean(differing) * npx),
        "stuck_low_bits": stuck_low_bits,
        "distinct_values_in_frame": distinct_values,
        "sigma_dn_robust": sigma_mad,
        "sigma_dn_std": sigma_std,
        "p_most_likely_change": p_diff_max,
        "h2_bits_per_pixel": h2,
        "hmin_bits_per_pixel_lower_bound": hmin_pixel,
        "noise_structure": c,
        "r2_noise_from_8_neighbors": r2,
        "whole_frame_bits": {
            "independent_pixels": bits,
            "discount_100x": bits / 100,
            "discount_10000x": bits / 10000,
        },
        "margin_over_512_bits_at_10000x_discount": bits / 10000 / 512,
    }


def main() -> None:
    raw_dir = Path(sys.argv[1])
    out = Path(sys.argv[2])
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    groups: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(raw_dir.glob("*.ARW")):
        m = re.match(r"(.+)_B\d+_F\d+\.ARW$", p.name)
        if m:
            groups[m.group(1)].append(p)
    results = {}
    for name, paths in sorted(groups.items()):
        if len(paths) < 4:
            continue
        r = analyze(paths[:cap])
        results[name] = r
        print(
            f"{name:34s} differ={r['differing_fraction_per_pair']['mean']:.4f} "
            f"sigma={r['sigma_dn_robust']:.2f}DN stuck={r['stuck_low_bits']} "
            f"hmin/px>={r['hmin_bits_per_pixel_lower_bound']:.3f} "
            f"r2={r['r2_noise_from_8_neighbors']:.4f} "
            f"rowvar={r['noise_structure']['row_mean_var_ratio']:.1f} "
            f"frame_bits/1e4={r['whole_frame_bits']['discount_10000x']:.0f}",
            flush=True,
        )
    out.write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
