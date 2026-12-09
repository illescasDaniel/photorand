---
id: DOC-001
title: Whole-frame camera entropy: method, evidence and limits
summary: Collision-entropy lower bound for a whole RAW frame (Sony a7C, 237 dark frames, 19 modes), a NIST SP 800-90B non-IID check on all 19 conditions, independence checks, assumptions, health check thresholds and open work
type: explanation
status: current
updated: 2026-12-09
verified: 2026-12-09 4c59fd3
covers: [src/photorand/low_level/sample.py, src/photorand/low_level/assess.py, src/photorand/contracts.py, src/photorand/high_level/seed.py, research/photorand-validation/scripts/whole_frame_entropy.py, research/photorand-validation/scripts/health_check_replay.py, research/photorand-validation/scripts/whole_frame_90b.py]
related: []
supersedes: [DOC-014, DOC-015, DOC-016, DOC-017, DOC-018, DOC-019, DOC-020, DOC-021, DOC-022]
superseded_by:
---
# Whole-frame camera entropy: method, evidence and limits

Status: 2026-12-09, PhotoRand 2.0.0. This is the reference document for the current extractor. It is written so that a new contributor, another agent or a paper draft can start from it without reading the earlier reports.

Short operational summary: [entropy-extraction.md](entropy-extraction.md). Earlier investigation, kept as historical evidence: [research/photorand-validation](../research/photorand-validation/SUMMARY.md).

## 1. Summary

PhotoRand derives a 64-byte digest from one RAW photograph. The question was whether that digest can be defended as unpredictable.

- **Claim.** A RAW frame from the measured camera, taken privately, contains at least about 777 bits of min-entropy after a 10,000× safety discount, in every tested mode. That is the NIST SP 800-90B non-IID estimate for the weakest of 19 conditions (ISO 100, 1 s; section 6.4), and it is above the 576 bits (512 + 64) that a full-entropy 512-bit output needs. SHA3-512 of the whole frame therefore yields a 512-bit digest an attacker cannot predict, under the assumptions in section 7.
- **Second method.** A collision bound from two consecutive shots (section 6.1) gives at least 1,832 bits per frame, with compressed RAW the weakest mode. It is higher than the 90B figure for four ISO 100 conditions (1/1000 s to 1 s) and lower for the rest. The two methods rank modes differently; the lower figure is the one quoted first. The shipped health check computes the collision bound.
- **Method.** Compare two consecutive shots at identical settings. The share of pixels that repeat exactly bounds the collision entropy of the frame, which bounds its min-entropy.
- **Change in direction.** Earlier work sampled one pixel in 4,096 and kept four low bits. That discarded almost all the data and created dependence between the kept bits. Hashing every pixel at full bit depth removes both problems.
- **Not claimed.** "True" or quantum randomness, certification, or security when the RAW file is known to the attacker.

![Credited bits per frame for all 19 conditions by both methods, every one above the 576 needed](figures/whole-frame-bits.png)

Figure: both estimates per condition after the 10,000× discount, from `summary.json` and the 90B logs, drawn by `research/photorand-validation/scripts/plot_whole_frame_bits.py`.

## 2. What can and cannot be proven

No test of a generator's output can prove it is random. A hash of a counter passes every statistical battery and is fully predictable. Earlier reports in this repository kept ending in "no claim established" for that reason: they were looking for a proof in the wrong place.

What can be established is the standard used for hardware random generators (NIST SP 800-90B): identify a noise source, give a conservative lower bound on its min-entropy against an attacker who knows everything except the noise, monitor the source with health tests, and condition the raw data with a vetted hash. The result is a statement of the form "at least N bits, under assumptions A, B, C". This document provides that statement for one camera.

Terms used below, in plain language:

- **Min-entropy** of a value: `-log2` of the probability of the attacker's single best guess. 512 bits means the best guess succeeds with probability 2^-512.
- **Collision entropy**: `-log2` of the probability that two independent draws are equal. It is easy to measure and never more than twice the min-entropy.
- **Conditioning**: hashing a long, uneven input into a short output. It concentrates uncertainty; it cannot create any.

## 3. Why the low-bit sampler was a dead end

The v1 extractor took one pixel every 64 rows and columns and kept its four lowest bits.

- **It slices a small number.** A lens-cap pixel at ISO 100 reads the black level (512) plus noise of about one code unit. A whole dark frame contains only 59 distinct values. The four low bits of "512 ± 1" are not four independent coins: once the two lowest are known, the upper two follow. The [predictability study](../research/photorand-validation/PREDICTABILITY_REPORT.md) measured exactly this: bit 3 predicted at 97.5%, bit 2 at 80.4%, while bits 0 and 1 stayed at 50%.
- **It discards the data.** The grid keeps 5,985 of 24,337,152 pixels. The NIST SP 800-90B tools then report the sample as undersized, and no bound follows.
- **Mode changes break it.** Compressed RAW fixes the lowest bit; long-exposure noise reduction fixes two. A bit mask sees constant planes. The full value still varies.

None of these are weaknesses of the sensor. They are artifacts of choosing bits and pixels in advance.

## 4. Data

Sony ILCE-7C (a7C), one body, one powered session on 2026-12-08, lens cap on, f/8, manual focus, tethered over USB. 244 saved frames: 237 study frames in 19 conditions and seven excluded setup frames. Acquisition details and the per-frame manifest are in the [dark capture report](../research/photorand-validation/DARK_CAPTURE_REPORT.md).

The decoded array is 4024 × 6048 unsigned 16-bit values (24,337,152 pixels) holding 14-bit data with black level 512, including sensor margins. Conditions vary ISO (100 to 51200), exposure (1/1000 s to 10 s), RAW compression and long-exposure noise reduction.

The whole-frame analysis uses the first eight frames of each condition, seven consecutive pairs. The RAW files are private and not in the repository; results and scripts are.

## 5. Method

### 5.1 The bound

Let pixel `i` have value distribution `p_i` for a fixed camera state. This distribution already includes everything stable: black level, fixed-pattern offsets, hot pixels. An attacker is allowed to know every `p_i` exactly, for example from earlier frames.

Two independent shots give the same value at pixel `i` with probability `c_i = Σ_k p_i(k)²`. Then:

1. Collision entropy of the pixel is `H2_i = -log2(c_i)`.
2. Min-entropy satisfies `Hmin_i ≥ H2_i / 2`, because the largest probability is at most `sqrt(c_i)`.
3. The measured share of repeating pixels between two frames is `c = mean(c_i)`. With 24 million pixels its sampling error is negligible.
4. By convexity of `-log2`, `Σ H2_i ≥ N · -log2(c)`.
5. If pixels are independent, frame min-entropy is the sum over pixels, so

   `Hmin(frame) ≥ N · -log2(c) / 2`

This is model-free about the shape of the noise. It needs no Gaussian or Poisson assumption, no conversion gain and no knowledge of which bits carry noise. It does need independence between pixels and between frames, which section 5.2 measures.

The estimate is then divided by 10,000. That discount is deliberately far larger than any dependence found, and stands in for what was not measured.

### 5.2 Checking the assumptions

All statistics are computed on the difference of two consecutive frames, which cancels the fixed pattern and leaves noise.

- **Neighbouring pixels.** Correlation of noise with the right, lower, diagonal and same-colour neighbours.
- **Any linear dependence on neighbours.** A least-squares predictor of a pixel's noise from its eight neighbours' noise, fitted on half the pixels and scored on the other half.
- **Banding.** Variance of row means and column means of the noise, relative to what white noise would give. A ratio of 1 means no shared row or column component.
- **Time.** For independent frames, successive differences `f2 − f1` and `f3 − f2` correlate at exactly −0.5, and disjoint differences at 0.

## 6. Results

### 6.1 Entropy per frame

| Condition | Pixels differing between shots | Noise σ (code units) | Hmin per pixel ≥ | Estimated bits per frame | Credited (÷10,000) |
|---|---:|---:|---:|---:|---:|
| ISO 100, 1/1000 s | 72.0% | 1.06 | 0.919 | 22.4 M | 2,236 |
| ISO 100, 1/60 s | 71.9% | 1.05 | 0.908 | 22.1 M | 2,210 |
| ISO 100, 1/30 s | 72.0% | 1.06 | 0.914 | 22.2 M | 2,224 |
| ISO 100, 1 s | 70.4% | 1.01 | 0.878 | 21.4 M | 2,136 |
| ISO 100, 10 s | 72.0% | 1.00 | 0.909 | 22.1 M | 2,212 |
| ISO 800, 1/1000 s | 81.3% | 1.85 | 1.208 | 29.4 M | 2,941 |
| ISO 800, 1/60 s | 81.2% | 1.84 | 1.204 | 29.3 M | 2,930 |
| ISO 800, 1/60 s (24-frame series) | 81.3% | 1.85 | 1.210 | 29.4 M | 2,945 |
| ISO 800, 1/60 s (early session) | 81.1% | 1.84 | 1.200 | 29.2 M | 2,921 |
| ISO 800, 1/30 s | 81.2% | 1.85 | 1.195 | 29.1 M | 2,908 |
| ISO 800, 1 s | 83.8% | 2.10 | 1.311 | 31.9 M | 3,190 |
| ISO 800, 10 s | 89.3% | 2.78 | 1.612 | 39.2 M | 3,922 |
| ISO 3200, 1/60 s | 94.5% | 6.92 | 2.095 | 51.0 M | 5,098 |
| ISO 6400, 1/60 s | 97.1% | 12.99 | 2.552 | 62.1 M | 6,211 |
| ISO 12800, 1/60 s | 98.5% | 24.33 | 3.002 | 73.1 M | 7,306 |
| ISO 25600, 1/60 s | 99.2% | 44.10 | 3.449 | 83.9 M | 8,393 |
| ISO 51200, 1/60 s | 99.5% | 83.03 | 3.787 | 92.2 M | 9,217 |
| Compressed RAW, ISO 800, 1/60 s | 64.8% | 1.92 | 0.753 | 18.3 M | 1,832 |
| Long-exposure NR on, ISO 800, 10 s | 75.0% | 4.55 | 1.000 | 24.3 M | 2,434 |

The worst mode, compressed RAW, keeps 3.6 times the 512 bits needed after the discount. The spread across the seven pairs of a condition is small: for ISO 100 at 1/60 s the differing share ranges from 71.6% to 72.0%.

Compressed RAW has one constant low bit and long-exposure NR two. Both still pass, because the bound counts whole values.

### 6.2 Structure of the noise

| Check | Range over all 19 conditions | Independent noise would give |
|---|---|---|
| Largest neighbour correlation | 0.011 to 0.136 | 0 |
| Noise variance explained by eight neighbours | 0.06% to 2.4% | 0% |
| Row-mean variance ratio | 9.5 to 73 | 1 |
| Column-mean variance ratio | 1.06 to 9.5 | 1 |
| Correlation of successive differences | −0.531 to −0.481 | −0.5 |
| Correlation of disjoint differences | −0.005 to +0.005 | 0 |

Reading these:

- Neighbour dependence is weak and strongest at low ISO. At ISO 3200 and above the largest correlation is under 0.02.
- Row banding is real: row means vary 10 to 73 times more than white noise would. As a share of each pixel's variance this shared row component is at most 1.2%. Column banding appears in some conditions, mostly the longer exposures, and is at most 0.2% of pixel variance.
- Frames behave as independent in time.

A 2.4% linear dependence and a 1.2% shared row component cost a few percent of the estimate. The discount is a factor of 10,000.

### 6.3 Production replay

The shipped health check was run on the first two frames of each condition through the real `PhotoRandSeed(first, health_reference=second)` path. All 19 pass, crediting between 1,832 and 9,495 bits, in about 0.26 s per pair including decoding and hashing. Results: [health-replay.json](../research/photorand-validation/results/whole-frame-20261208/health-replay.json).

### 6.4 SP 800-90B non-IID estimates (spatial stream)

The NIST tools `ea_iid` and `ea_non_iid` (the cached SP800-90B_EntropyAssessment build) were run on one 1,000,000-value stream for each of the 19 capture conditions. Construction in `scripts/whole_frame_90b.py`:

- **Frame and region:** frame 1 of the first eight in each condition, rows 2000–2250 and columns 1000–5000.
- **Fixed pattern:** residual = frame minus the integer mean of the other seven frames. The tools would otherwise count per-pixel offsets as entropy. The residual carries about one-seventh extra noise variance, so the literal estimates are slightly optimistic (about 0.1 bit).
- **Mapping:** where the values fit in 8 bits, offset by the minimum, which is lossless (5 to 7 bits per symbol). The ISO 3200-and-above conditions span more than 8 bits, so they keep the low byte of the residual (8 bits). That is a deterministic function, so it is conservative, but those rows are not like-for-like with the others.

| Condition | Mapping | Bits per symbol | 90B non-IID (bits/pixel) | Bits per frame after discount |
|---|---|---:|---:|---:|
| ISO 100, 1 s | offset | 6 | 0.319 | 777 |
| ISO 100, 1/60 s | offset | 6 | 0.322 | 784 |
| ISO 100, 1/30 s | offset | 6 | 0.323 | 786 |
| ISO 100, 1/1000 s | offset | 6 | 0.325 | 790 |
| ISO 800, 10 s | offset | 6 | 0.739 | 1,800 |
| ISO 100, 10 s | offset | 5 | 1.113 | 2,708 |
| Compressed RAW, ISO 800, 1/60 s | offset | 7 | 1.479 | 3,599 |
| ISO 800, 1/1000 s | offset | 7 | 1.555 | 3,786 |
| ISO 800, 1/60 s (24-frame series) | offset | 7 | 1.571 | 3,824 |
| ISO 800, 1/60 s | offset | 7 | 1.576 | 3,836 |
| ISO 800, 1/60 s (early session) | offset | 7 | 1.579 | 3,842 |
| ISO 800, 1/30 s | offset | 7 | 1.654 | 4,025 |
| ISO 800, 1 s | offset | 7 | 1.709 | 4,160 |
| ISO 3200, 1/60 s | low byte | 8 | 1.920 | 4,672 |
| ISO 6400, 1/60 s | low byte | 8 | 2.548 | 6,200 |
| Long-exposure NR, ISO 800, 10 s | offset | 7 | 2.751 | 6,695 |
| ISO 12800, 1/60 s | low byte | 8 | 3.387 | 8,244 |
| ISO 25600, 1/60 s | low byte | 8 | 4.452 | 10,836 |
| ISO 51200, 1/60 s | low byte | 8 | 5.967 | 14,521 |

"Bits per frame" is the 90B figure × 24,337,152 ÷ 10,000.

Reading the table:

- **The bitstring step sets the ISO 100 figure.** The 90B non-IID value is the smaller of the literal estimate and a bitstring estimate times the symbol width. At ISO 100 the bitstring Compression estimate binds, at about 6 × 0.054.
- **Control.** The ISO 100, 1/60 s values with pixels shuffled (same distribution, no spatial order) give 0.330. The low figure therefore comes from the bitstring step on a 33-value alphabet, not from pixel order. Shuffled literal H_original is 1.501 against 1.467 for real data, about 2% and in line with the dependence cost in 6.2.
- **IID track not used.** All 19 IID runs fail the permutation tests on the real streams; the shuffled control passes. The permutation test shuffles the sequence many times and checks whether the estimate changes. A failure means the order of the values carries information. Here that is pixel-order structure, explained in 6.5. The IID numbers are therefore not reported.
- **Ranking differs by method.** Under the collision bound compressed RAW is the weakest mode. Under the 90B non-IID estimate ISO 100 is the weakest.
- **Per frame.** Every condition clears 512 bits. The lowest is ISO 100, 1 s at 0.319 bits per pixel, about 777 bits per frame after the discount, which also clears the 576 bits in assumption 6. Four ISO 100 conditions (1/1000 s to 1 s) come out below their collision-bound figures in section 6.1, and ISO 800, 10 s is about level with its figure there. This is why the headline in section 1 is 777 bits, not 1,832.

Limits: one frame and one 250-row region per condition; spatial stream only; no per-pixel temporal stream; no restart test (which needs about 1,000 cold starts); no IID result is relied on. This is not a formal SP 800-90B validation. Runtimes were about 100 s per IID run and 8 s per non-IID run. Results for all 19 conditions: [whole-frame-90b-all-20261209](../research/photorand-validation/results/whole-frame-90b-all-20261209/). The earlier four-condition run is in [whole-frame-90b-20261208](../research/photorand-validation/results/whole-frame-90b-20261208/).

### 6.5 Why the IID test fails

The IID permutation test fails on all 19 dark conditions on the real streams and passes on a shuffled copy. So the order of the values carries information. We looked into what makes up that order, on ISO 100, 1/60 s (scripts `whole_frame_90b_iid_diag.py` and `whole_frame_90b_structure.py`; results in `whole-frame-90b-iid-diag-20261209` and `whole-frame-90b-structure-20261209`).

Ruled out as the whole cause:

- **Colour sites alone.** Each of the four 2×2 Bayer positions, taken alone, still fails the test.
- **Integer rounding.** A residual without the integer floor, `8·frame₁ − total`, also fails.
- **Row averages alone.** Removing each row's median still fails. This step is inconclusive for row banding, because median removal leaves row averages uneven.

Found in the data:

- **Local correlation two pixels apart.** Same-colour pixels two steps apart in a row correlate at r ≈ 0.12, and 0.11 after row averages are removed. Immediate neighbours correlate at about 0.01.
- **Row banding.** Row averages spread about five times more than independent noise would give (0.097 against 0.018 on the stored stream).
- **Colour sites differ.** Residual averages are about 0.42 at two sites and 0.17 at the other two.
- **Non-identical pixels.** Each pixel's variance over the eight frames correlates 0.27 with the pixel directly below it. The pixels are not identically distributed, which the IID test assumes.
- **Not drift.** Column and row averages are flat across the frame, within 0.05 counts.

The source of the local correlation is not identified. It looks like in-camera raw processing or readout, but that is not shown. The failure is structural and does not by itself invalidate the non-IID estimate, which makes no independence assumption.

**The 0.32 figure depends on bit packing.** The official non-IID value is the smaller of the literal estimate, 1.44 to 1.47 per pixel at ISO 100, and a bitstring estimate times six bits. The bitstring term depends on how values are packed into bits: most values sit between 12 and 18, so the top bits are nearly fixed and flip together at 16. The floor-free residual packs differently and gives 2.72 per 8-bit symbol. So 0.32 is a conservative figure, partly set by packing. Report the literal 1.44 to 1.47 alongside it.

**Robustness and colour sites.** The non-IID figure holds at 0.321 to 0.322 on other row bands (rows 500–750 and 3500–3750) and 0.324 on the independent frames 9–16. The weakest single colour site gives 0.312 per pixel, about 759 bits per frame, still above the 576 that assumption 6 requires.

## 7. Assumptions and threat model

The claim holds against an attacker who knows the camera model, the settings, the scene, the sensor's fixed pattern and every earlier frame, and who does not have the frame itself.

1. **The frame is private.** Anyone with the RAW file reproduces the digest. The photograph is the secret and must be handled as one. A published or shared photo has zero entropy for this purpose.
2. **The noise is physical.** Read noise and dark current are thermal and electronic. No statistical analysis can exclude firmware that adds deterministic pseudo-noise; this rests on how the sensor works, and on the observation that the measured noise scales with ISO and exposure as physical noise does.
3. **Pixels are approximately independent**, measured in section 6.2, with the 10,000× discount as margin.
4. **Frames are independent in time**, measured in section 6.2.
5. **The decoder is honest.** LibRaw returns the stored values. Camera-side processing before storage is part of the measured source.
6. **SHA3-512 behaves as a good conditioner.** The usual requirement for a full-entropy output is input entropy of at least the output length plus 64 bits (NIST SP 800-90C), so 576 bits for SHA3-512. The lowest condition keeps about 777 bits under the 90B non-IID estimate (ISO 100, 1 s, section 6.4) and 1,832 under the collision bound (compressed RAW, section 6.1). Both meet it.

## 8. The construction

```
RAW file ── LibRaw ──> full sensor array (all pixels, margins included, 14-bit values)
                         │
                         ├─ optional: compare with a second shot ──> refuse if too similar
                         │
                         └─ header(profile, type, shape) ‖ little-endian values ──> SHA3-512 ──> 64-byte digest
```

- **Serialization** (`whole_frame_pool`): the header binds the profile string `photorand/raw-full-frame-v2`, the integer type and the array shape, so arrays of different shape with equal bytes cannot collide. Values follow in C order, little-endian.
- **Health check** (`compare_frames`, `require_healthy`): counts differing pixels between the frame and a reference shot, computes the bound of section 5.1 with the per-pixel estimate capped at 4 bits, divides by 10,000, and refuses the source when fewer than 30% of pixels differ or fewer than 512 bits are credited. The reference must be a different file with the same sensor layout. Only the primary frame is hashed.
- **Use of the digest**: `PhotoRandEngine` hashes the digest together with 32 fresh operating-system bytes and a per-read nonce on every read ([DOC-003](entropy-expansion.md)). The output is unpredictable while either the OS bytes or the photograph stay secret, so it is never weaker than the OS source and survives an OS RNG failure while the RAW is private. `DeterministicPhotoRandEngine` expands the digest with ChaCha20 for reproducible research and is as secret as the photograph.

Constants live in `src/photorand/contracts.py`: `MIN_DIFFERING_FRACTION = 0.30`, `ENTROPY_SAFETY_DISCOUNT = 10_000`, `REQUIRED_SOURCE_BITS = 512`, `MAX_ESTIMATED_BITS_PER_PIXEL = 4.0`.

### Is camera randomness better than the operating system's?

Not in general. A healthy OS generator (`os.urandom`, `secrets`) is already computationally indistinguishable from uniform; no extra input makes it measurably better, and statistical tests cannot show a difference. The defensible claim is narrower:

- **Never worse.** `PhotoRandEngine` always includes 32 fresh OS bytes, so with a public photo it is as strong as the OS.
- **Survives an OS RNG failure.** If the OS bytes are predictable to the attacker for any reason (a broken or backdoored kernel generator, for example), a private RAW still contributes the entropy measured in section 6 and output stays unpredictable. This needs a fresh, private photo that passed the two-shot health check; without `health_reference` nothing is measured or credited.
- **Such failures are rare on current platforms.** Since Python 3.6 (PEP 524) `os.urandom` blocks on Linux until the kernel generator is seeded, which removes the early-boot case for Python. Historical incidents (weak keys from freshly booted headless devices; randomness reused after a virtual machine is reset to a snapshot) are why "hedging" with an extra secret input is studied at all. Against a VM reset the per-read nonce keeps outputs distinct, but whoever holds the snapshot also holds the digest.
- **Not protected:** an attacker who controls the OS or the Python process, or who has the RAW file.

The fixed XOR mask used before 2026-12-08 did not have the second property: the same mask was applied to every read, so it cancelled between any two outputs.

### Why these thresholds

- **30% differing.** The lowest measured mode is 64.8%. A threshold at 30% leaves room for cameras with lower noise or coarser quantization while still rejecting replayed, synthetic and dead sources.
- **4-bit cap.** The noisiest measured mode gives 3.8 bits per pixel. Two photographs of different scenes differ almost everywhere; the cap stops that from earning more credit than real noise ever did.
- **512 bits after discount.** At exactly 30% differing a sensor needs about 20 million pixels to pass. Smaller sensors pass only with a higher differing share.

## 9. Limitations and open work

- **One camera, one session, one temperature.** Other bodies, phones, cold starts and hot sensors are unmeasured. The per-capture health check is the guard; the table in section 6 is evidence for this camera only.
- **Dark frames only.** Illuminated scenes add photon shot noise, which should increase entropy, and clipped highlights, which carry none. Neither is measured. Fully clipped regions would lower the differing share and be caught by the health check.
- **The health check cannot tell noise from a changed scene.** Two different photographs pass it. It is a failure detector, not an entropy meter for arbitrary pairs.
- **Independence is tested linearly and locally.** Eight-neighbour linear prediction and banding statistics do not exclude every nonlinear or long-range dependence. The discount is the answer to that, not a proof.
- **SP 800-90B only partly done.** Section 6.4 gives a non-IID estimate on a spatial stream for all 19 conditions. Not done: the restart test (about 1,000 cold starts), a per-pixel temporal stream, and an IID track that passes on the real data. The earlier runs on the legacy sampler were undersized and are not comparable.
- **Without a reference shot nothing is measured.** The digest is still computed, and the assessment carries a warning that no entropy is credited.
- **Eight frames per condition** were analyzed, not all 237.

Suggested next steps, in order of value for a paper:

1. A second session from a cold start and one on a warm sensor, about ten frames each, to show the bound is not session-specific.
2. A second camera and one phone that stores genuine single-frame RAW.
3. Run the SP 800-90B non-IID test on a per-pixel temporal stream, and the restart test on cold-start captures, both reported next to the collision bound. The spatial non-IID run is done for all 19 conditions (section 6.4).
4. An illuminated flat-field series to confirm that light adds rather than removes entropy.
5. Extend the dependence checks: mutual information between neighbours on quantized noise, and a nonlinear predictor of the kind used in the predictability study, applied to whole values.

## 10. Reproducing

From the repository root, with the private RAW frames in `research/photorand-validation/data/dark-20261208/raw`:

```bash
.venv/bin/python research/photorand-validation/scripts/whole_frame_entropy.py research/photorand-validation/data/dark-20261208/raw research/photorand-validation/results/whole-frame-20261208/summary.json 8
```

```bash
PYTHONPATH=src .venv/bin/python research/photorand-validation/scripts/health_check_replay.py research/photorand-validation/data/dark-20261208/raw research/photorand-validation/results/whole-frame-20261208/health-replay.json
```

SP 800-90B non-IID and IID runs (section 6.4). The NIST binaries must be built first in `research/photorand-validation/cache/SP800-90B_EntropyAssessment/cpp`:

```bash
.venv/bin/python research/photorand-validation/scripts/whole_frame_90b.py research/photorand-validation/data/dark-20261208/raw research/photorand-validation/data/whole-frame-90b-all-20261209 --assess
```

Without the private frames, the method can be run on any two RAW shots taken at identical settings:

```bash
photorand extract hex --from first.ARW --health-reference second.ARW
```

| What | Where |
|---|---|
| Serialization | `src/photorand/low_level/sample.py` (`whole_frame_pool`) |
| Assessment and health check | `src/photorand/low_level/assess.py` |
| Constants and result types | `src/photorand/contracts.py` (`HealthCheck`, `SourceAssessment`) |
| Tests | `tests/low_level/test_health.py`, `test_sample.py`, `test_assessment.py` |
| Analysis script and results | `research/photorand-validation/scripts/whole_frame_entropy.py`, `results/whole-frame-20261208/summary.json` |
| SP 800-90B script and results | `research/photorand-validation/scripts/whole_frame_90b.py`, `results/whole-frame-90b-all-20261209/` (all 19 conditions), `results/whole-frame-90b-20261208/` (first four) |
| Local quality gate | `scripts/quality/checks.sh` |

## 11. How this relates to the earlier reports

The reports under `research/photorand-validation` describe the legacy stride-64, four-low-bit sampler and remain accurate for it. Their main findings and how they stand now:

| Earlier finding | Status |
|---|---|
| No positive entropy bound for the camera | Superseded for the measured a7C modes by section 6 |
| Upper bits of the sampled nibble are predictable | Explained in section 3; not applicable to whole values |
| Compressed and NR modes fix low bit planes | Still true; both modes pass the whole-frame bound |
| NIST runs undersized, IID tests fail | Still true for the legacy sampler. Whole-frame non-IID run done for all 19 conditions (section 6.4); IID still fails on the real pixel order |
| A known RAW reproduces all output | Still true, and stated as assumption 1 |
| Predictable synthetic input produces random-looking output | Still true; the reason output statistics are not used as evidence |
| One-LSB candidate, illuminated 24-photo pilot | No longer needed for this claim |
