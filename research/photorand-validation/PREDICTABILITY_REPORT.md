---
id: DOC-018
title: Predictability of saved grid samples
summary: Bit-level prediction of the four-LSB grid samples (bit 3 at 97%), with synthetic controls
type: explanation
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# Predictability of saved PhotoRand samples

> **Superseded on 2026-12-08 by DOC-001.** This document describes the legacy stride-64, four-low-bit sampler. Its conclusions about camera entropy are replaced by the whole-frame analysis ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

Follow-up: the [camera security assessment](CAMERA_SECURITY_ASSESSMENT.md) extends the comparison through eight bits, verifies actual-code known-RAW replay and defines the remaining source-model requirements. The earlier experiment below is preserved as its own evidence.

2026-12-08. Follow-up to the [controlled dark study](DARK_CAPTURE_REPORT.md), using the same private saved RAWs and the current uncommitted v2 source snapshot. No new photographs, camera operations, production changes, source deletions, NAS writes, uploads or commits were made for this phase.

## What the experiment establishes

The lowest sampled bit was difficult for the tested predictors to forecast in the main ISO800 sequence: the validation-selected model scored **50.30% exact-bit accuracy**, near the 50% uniform-bit reference. Higher bits were substantially redundant: after disclosing the lower bits and previous frame, bit2 was predicted at **80.37%** and bit3 at **97.46%**. This is measured dependence within PhotoRand's actual four-LSB samples, even with uncompressed RAW and both NR settings off.

The result supports investigating the lowest bit separately. It establishes neither physical unpredictability nor a positive cryptographic entropy allowance. A fully reproducible seeded synthetic control fooled these fitted predictors while known-seed replay recovered every value. Source variation, file uniqueness and difficulty for a finite collection of predictors remain distinct claims.

## Dataset, partitions and provenance

All **237 study frames in 19 original conditions** were used, with each condition fitted and scored separately. This includes221 uncompressed NR-off frames and16 compressed/NR-on negative-control frames; seven setup/pilot files remain excluded. Every input is the actual full-array stride64 grid:63×95=5,985 uint16 positions, with low nibbles matching the verified production pool. No hashed output was used as source evidence.

The first floor(n/2) frames train, the next floor(n/4) validate, and the rest test. Across conditions this gives118 training,59 validation and60 test frames. The primary temporal24 condition has12/6/6; most16-frame groups have8/4/4; eight-frame groups have4/2/2. Acquisition order follows the original manifest. Models never pool ISO, exposure, compression or NR modes.

A [fresh source check](results/predictability-20261208/source-verification.json) rehashed and independently re-decoded **all237 RAWs**, confirming equality of the complete uint16 grids, including the higher bits used by contextual predictors. This goes beyond matching the low nibble alone. The [run manifest](results/predictability-20261208/run.json) records source-manifest, previous-audit, script and protocol hashes, Python3.15.1 and NumPy2.5.5. Original files and cached study evidence remain preserved.

The [seven-model design](results/predictability-20261208/protocol.json) was frozen before those new model results were computed. However, the dataset had already undergone descriptive analysis; this is a **post-hoc study, not preregistered or independent physical validation**. The subsequent [bit-chain protocol](results/predictability-20261208/bit-chain-protocol.json) was explicitly recorded after inspecting the first prediction run. It is an explanatory follow-up on the same split, not independent confirmation.

## Predictors and information they may use

Six targets are evaluated: each of bits0–3 separately, the lowest two-bit symbol, and the complete lowest four-bit symbol. Seven models are retained: global training frequencies; smoothed per-position frequencies; tables conditioned on the previous nibble or previous two nibbles; a table conditioned on the left/above nibbles; and quantile-binned classification trees of depths3 and6. Tree leaves have at least256 training examples. Smoothing, depth choices and thresholds are specified in the frozen protocol.

Tree features include training pixel means/deviations, training row/column means, coordinates, earlier RAW frames, left/above RAW values, the current row prefix mean excluding the target, previous-row mean, context bits and boundary flags. Statistics and thresholds use training frames only and remain fixed. Current targets, future positions and future frames cannot enter the current prediction. Training-derived pixel statistics can encode training labels and overfit them; later-frame scoring is therefore essential.

The hypothetical observer knows training data and preceding RAW frames. Spatial models additionally see earlier full-value positions in the current row-major sampled grid. This is an explicit conditional disclosure model, not an assertion that an outside user can access those values in a deployed application. Past test-frame values may supply context for later predictions, but they never update fitted parameters.

For every condition and target, the lowest **validation log loss** selects the model, with fixed model-order tie breaking. Only then is its test performance reported as selected. All candidates' validation/test scores remain available, including failures and test regressions. Selection optimizes probabilistic calibration rather than accuracy, so a selected model need not have the largest test accuracy.

## Held-out predictions

In the primary sequence, the selected bit0 model is global frequency:50.30% test accuracy, with observed per-frame values48.77–50.78%. Neither tree supplied a reliable improvement. The selected full-nibble model uses the previous nibble:24.24% accuracy, versus24.25% for global frequency and6.25% for a uniform16-way guess. Its test log loss is2.7517 bits/nibble, versus2.7540 for the global baseline: a small descriptive difference, without a significance claim.

The global baseline wins validation selection in83 of114 condition-target cases. Deeper trees and per-position estimates often worsen test log loss. That negative result is retained; greater model complexity did not establish a stronger attack here.

| ISO, uncompressed NR off, 1/60s | Selected bit0 test accuracy | Selected whole-nibble test accuracy | Whole-nibble predictive log loss |
|---|---:|---:|---:|
| 100 | 52.33% | 37.39% | 2.0614 |
| 800 | 49.98% | 24.31% | 2.7404 |
| 3200 | 50.56% | 8.25% | 3.9771 |
| 6400 | 50.47% | 6.54% | 4.0001 |
| 12800 | 50.33% | 6.18% | 4.0006 |
| 25600 | 50.59% | 6.44% | 3.9995 |
| 51200 | 50.62% | 6.67% | 3.9996 |

Each ISO row has four test frames. Across all17 uncompressed NR-off conditions, selected bit0 accuracy ranges49.46–52.41%. Those ranges are empirical observations under these conditions, not confidence bounds. The changed-mode controls retain100% observed predictability of their constant bit planes. Small positive log loss for a constant plane reflects smoothing, not observed physical entropy.

![Separate-bit and whole-nibble prediction across ISO](results/predictability-20261208/figures/held-out-iso-prediction.png)

[summary.json](results/predictability-20261208/summary.json) retains all models, per-frame scores, source hashes and splits. [scores.csv](results/predictability-20261208/scores.csv) contains1,596 condition/target/model/partition rows.

## Dependence inside the extracted nibble

The follow-up predicts bit i after disclosing bits0 through i−1. It compares global frequency, lower-bit-conditioned tables, and lower bits plus the previous-frame nibble. Beta(0.5,0.5) smoothing is fixed; validation selects the model independently for each bit. Higher bits remain hidden.

| Current bit | Global-frequency test accuracy | Selected conditional test accuracy | Conditional predictive log loss, bits/bit | Selected context |
|---|---:|---:|---:|---|
| 0 | 50.30% | 50.30% | 1.0000 | global |
| 1 | 50.71% | 50.71% | 0.9999 | global |
| 2 | 63.65% | 80.37% | 0.6270 | lower_bits_and_previous_nibble |
| 3 | 64.97% | 97.46% | 0.1255 | lower_bits_and_previous_nibble |

![Conditional prediction reveals redundancy in the higher sampled bits](results/predictability-20261208/figures/conditional-bit-prediction.png)

Lower bits alone already predict bit3 at97.45%; adding the previous nibble changes this only slightly to97.46%. In the ISO100 essential group, conditional prediction reaches95.86% for bit2 and99.65% for bit3. At ISO3200 the selected accuracies are51.75% and57.86%, showing that dependence changes with settings.

Disclosing lower bits is legitimate for measuring within-nibble dependence, but cannot be presented as forecasting the entire nibble while keeping those bits secret. The implementation therefore separately enumerates all16 candidate nibbles, multiplies their conditional bit probabilities and verifies that the resulting distribution sums to1. The primary whole-nibble joint prediction accuracy is24.23%, with log loss2.7524. Its realized binary losses sum to the same joint log loss. The four bit planes cannot be counted as independent contributions.

[bit-chain.json](results/predictability-20261208/bit-chain.json) contains all conditional tables' scores and joint results. A synthetic test with four identical balanced bit planes checks this distinction: the disclosed higher bits become perfectly predictable, while the undisclosed whole nibble remains only about50% predictable to the fitted model.

## What the reported numbers mean

Accuracy is the fraction of correct class guesses. Predictive log loss is the average `−log2(probability assigned by this fitted model to the actual outcome)`. Brier score measures probability errors and is retained in the machine-readable output. These are **empirical predictive scores**, not calibrated entropy estimates.

A high loss can reflect an inadequate model. A low observed prediction rate does not bound a stronger adversary's success. The primary conditional loss sum of2.7524 must not be relabeled as2.7524 secure bits per sample, multiplied by5,985, or converted into a security claim about a512-bit digest. It is also a different quantity from the earlier undersized NIST non-IID min-entropy diagnostic; the two numbers are not interchangeable.

Frame-level ranges are descriptive. Two to six test frames per condition, spatial/temporal dependence, repeated testing, one camera body, unknown temperature and one powered session prevent independent-trial confidence arguments. Tree depth, binning, smoothing, finite history and limited features restrict the tested adversary class. Other RAW phases, dense unsampled neighbors and independent-session transfer were not tested by this follow-up. No stochastic/quantum contribution is isolated.

## A deliberately predictable counterexample

Three controls use8192 synthetic uint16 positions each: constant, deterministic cycling nibbles with uniform marginals, and uniform-looking codes generated with public NumPy seed20261208. Their test partitions contain2048 positions each. They are labeled synthetic throughout.

The fitted selected predictors score100%,100% and**5.37%** whole-nibble accuracy respectively. Yet reconstructing each known generating process reproduces its exact saved array hash: the known-process replay recovers every value. The seeded control's4.0029-bit predictive loss therefore cannot represent physical entropy or secrecy from an observer who knows its seed.

![Known-process replay exposes the limit of fitted-predictor failures](results/predictability-20261208/figures/synthetic-predictor-limits.png)

The [controls](results/predictability-20261208/synthetic-controls.json) and independent replay checks preserve this counterexample. It is the reason no positive cryptographic entropy allowance is assigned from these results. This does not assert that the real camera contains zero physical entropy; it states that this experiment cannot certify a positive bound.

## Candidate and next validation

The [frozen candidate](results/predictability-20261208/candidate-profile.json) takes **one LSB at the existing origin/stride64**, alongside two- and four-LSB controls. Uncompressed RAW, NR-off, single-shot, documented manual settings and actual14-bit EXIF are conditions to verify. This is a simple way to investigate the least predictable plane while avoiding the measured redundancy in higher planes. It is not a validated optimum, processing-free guarantee, new production default or safe camera-only generator.

The candidate was chosen **after reviewing these results, including test outcomes**, and requires fresh independent validation. Stride and CFA parity are held fixed to avoid changing several variables at once. Using one bit may discard useful entropy; this study does not optimize entropy yield. No numerical entropy rate or health-test threshold is invented.

Future work is a separately budgeted matched dark/lit session and independent thermal/session checks, followed by a specified source/adversary model. The candidate and both controls should all be evaluated with the fixed methods; no future rule should be selected using its own final test outcomes. The camera remains released and no captures are scheduled. Knowing the exact RAW still makes every camera-derived sample/digest reproducible. Secure v2 continues to require fresh OS randomness.

## Verification and reproduction

Eight predictor/split/causality checks pass, recorded in [tests.json](results/predictability-20261208/tests.json); three conditional-chain checks pass in [bit-chain-tests.txt](results/predictability-20261208/bit-chain-tests.txt). Checks cover chronological partitions, target/future exclusion, train-only feature statistics, held-out selection, known deterministic processes, probability arithmetic and the distinction between conditional-bit and whole-nibble prediction. This phase did not need another production gate: all55 source/config hashes still match the previously tested v2 snapshot. [verification.json](results/predictability-20261208/verification.json) records provenance and arithmetic checks with zero issues.

From the repository root in Bash, using the existing analysis environment:

```bash
# Saved local RAWs only; no camera interface is imported by these scripts.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python research/photorand-validation/scripts/predict_samples.py
.venv/bin/python research/photorand-validation/scripts/predict_bit_chain.py
.venv/bin/python research/photorand-validation/scripts/verify_predict_sources.py
MPLCONFIGDIR="$PWD/research/photorand-validation/cache/matplotlib" .venv/bin/python research/photorand-validation/scripts/plot_predictions.py
.venv/bin/python research/photorand-validation/scripts/verify_predict_results.py
.venv/bin/python -m pytest research/photorand-validation/tests/test_predict_samples.py research/photorand-validation/tests/test_bit_chain.py -q
```

Completed condition results are reused only when recorded script/protocol/input hashes match; changed provenance stops rather than silently mixing experiments. Original outputs remain available. A changed experiment needs a new result directory and preserved input snapshot. Reproduction requires the same private RAWs and study caches; hashes alone cannot recreate them. The original acquisition and NIST evidence are unchanged.
