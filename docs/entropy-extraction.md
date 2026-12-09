---
id: DOC-002
title: Camera frame extraction
summary: Short operational summary of whole-frame SHA3-512 extraction, the two-shot health check and the per-mode entropy budget table
type: reference
status: current
updated: 2026-12-09
verified: 2026-12-09 4c59fd3
covers: [src/photorand/low_level/sample.py, src/photorand/low_level/assess.py, src/photorand/low_level/ingest.py, src/photorand/high_level/seed.py]
related: []
supersedes:
superseded_by:
---
# Camera frame extraction

PhotoRand hashes the **whole decoded RAW frame** with SHA3-512: every pixel, at full bit depth. An optional two-shot health check measures how much the frame differs from a second shot and refuses sources that change too little. The claim is an entropy budget under stated assumptions, not a certification and not "true randomness". On the measured camera the weakest of 19 dark modes keeps about 777 bits per frame by the NIST SP 800-90B non-IID estimate, and 1,832 by the collision bound, after a 10,000× discount; 576 are needed.

The full method, measurements, assumptions and open work are in [whole-frame-entropy.md](whole-frame-entropy.md).

## What the code does

1. `rawpy.imread` delegates decoding to LibRaw. `raw.raw_image.copy()` keeps the decoded full array, including margins. PhotoRand does not call `postprocess()`; camera processing, compression and decoder reconstruction can already have changed the values.
2. `whole_frame_pool` serializes the array: a header binding the profile `photorand/raw-full-frame-v2`, integer type and shape, then every value little-endian in C order. No stride, no bit mask.
3. SHA3-512 hashes that into a 64-byte digest. Hashing concentrates the uncertainty already in the frame; it does not create any.
4. With a health reference (`PhotoRandSeed(path, health_reference=other)` or `--health-reference other.ARW`), `compare_frames` counts the pixels that differ between the two shots. The source is refused when fewer than 30% differ or the credited bits fall below 512. Only the primary frame is hashed; the reference is recorded in `assessment.health`.

High-level `PhotoRandSeed` accepts flat uint16 two-dimensional 2×2 RGBG Bayer data and rejects other layouts, constant frames, invalid visible rectangles and oversized or changing files. It retains source SHA256, dimensions, CFA, black/white levels, decoder versions, the clipped fraction and constant low-bit planes. `assessment.repeated_in(previous)` compares fingerprints without persistent sidecars.

## Why the whole frame

A dark pixel reads roughly "black level ± noise". Cutting out four low bits splits that small number across bit planes, so the upper bits of the nibble follow from the lower ones: the [predictability study](../research/photorand-validation/PREDICTABILITY_REPORT.md) predicted bit 3 at 97%. That is an artifact of slicing, not a sensor weakness. The old stride-64 grid also discarded all but 5,985 of 24.3 million pixels, leaving too little data to assess. Hashing complete values keeps the noise wherever it falls.

## Entropy budget

Measured on the Sony a7C lens-cap frames (first eight per condition, consecutive shots at identical settings, all 24,337,152 pixels) by [whole_frame_entropy.py](../research/photorand-validation/scripts/whole_frame_entropy.py); results in [summary.json](../research/photorand-validation/results/whole-frame-20261208/summary.json).

| Mode | Pixels that change between two shots | Estimated bits per frame | Credited after ÷10,000 |
|---|---:|---:|---:|
| ISO 100, 1/60 s | 71.9% | 22.1 M | 2,210 |
| ISO 800, 1/60 s | 81.2% | 29.3 M | 2,930 |
| ISO 3200, 1/60 s | 94.5% | 51.0 M | 5,098 |
| ISO 51200, 1/60 s | 99.5% | 92.2 M | 9,217 |
| Compressed RAW, ISO 800 | 64.8% | 18.3 M | 1,832 |
| Long-exposure NR on, 10 s, ISO 800 | 75.0% | 24.3 M | 2,434 |

The estimate works like this. If a share `c` of pixels repeats exactly between two shots, each pixel has on average at least `-log2(c)` bits of collision entropy, and min-entropy is always at least half of that. Summing over pixels gives the estimate. Dividing by 10,000 absorbs dependence between pixels and modelling error. SHA3-512 needs 512 bits of input uncertainty, 576 with the usual 64-bit margin. By this method the worst measured mode keeps 1,832 bits after the discount.

The NIST SP 800-90B non-IID estimate, run on all 19 conditions, is lower for four ISO 100 conditions: about 777 bits per frame at ISO 100, 1 s. That is the lowest figure from either method and the one to quote first ([whole-frame-entropy.md, section 6.4](whole-frame-entropy.md)). The health check credits the collision bound, so at ISO 100 it reports about 2,100 bits where the 90B estimate gives about 780.

The assumptions, and what the data says about each:

- **Pixels are nearly independent.** Noise correlation between neighbouring pixels is at most 0.14; a linear predictor using all eight neighbours explains at most 2.4% of a pixel's noise. Row banding is at most 1.2% of the variance.
- **Frames are independent in time.** Correlations between successive frame differences are −0.53 to −0.48 and within 0.005 of zero for disjoint ones; independent frames give −0.5 and 0.
- **The frame is private.** Anyone holding the RAW file reproduces the digest exactly. The photograph is the secret.
- **The noise is physical.** No data can exclude deterministic pseudo-noise added by firmware; this rests on sensor physics.

## Limits

- One camera body, one session, one temperature. Other cameras, phones and operating conditions are unmeasured; the health check is the per-capture guard.
- The health check cannot tell sensor noise from a changed scene. Two different photographs pass it. It detects dead, replayed and synthetic sources; the per-pixel estimate is capped at 4 bits so a changed scene earns no more than the noisiest measured mode.
- Without a health reference no entropy is credited, and the assessment says so.
- The thresholds are not calibrated NIST SP 800-90B health tests, and the earlier undersized NIST runs on the legacy sampler remain as recorded.
- `PhotoRandEngine` hashes the digest with fresh OS randomness on every read ([DOC-003](entropy-expansion.md)). Camera entropy is defence in depth against an OS RNG failure, not a replacement for it.

`sample_entropy_grid` (stride 64, four low bits, profile `photorand/raw-full-grid64-lsb4-v1`) remains as a legacy research function. Digests from that profile are not reproduced by the current default.
