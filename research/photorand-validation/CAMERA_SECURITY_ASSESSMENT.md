---
id: DOC-017
title: Camera-only security assessment (bit widths)
summary: 1-8 bit extraction-width comparison on the grid sampler and known-RAW replay
type: explanation
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# Camera-only security assessment and extraction widths

> **Superseded on 2026-12-08 by DOC-001.** This document describes the legacy stride-64, four-low-bit sampler. Its conclusions about camera entropy are replaced by the whole-frame analysis ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

2026-12-08. Current uncommitted PhotoRand v2 source snapshot, using only the completed Sony a7C dark study. All 237 study RAWs are retained. The campaign remains at 244 saved files including seven excluded pilots. No new photos, camera operations, production changes, NAS writes, deletion, publishing or commits were performed in this phase.

## Decision

**These photos have not been established as a standalone source for secure secret generation.** The private, honest-camera case remains scientifically open; it has not been disproved. The unconditional promise that any accepted or unique RAW can seed secret output is rejected when an attacker knows or chooses the source. Those cases replay in the actual implementation.

| Scenario | Present conclusion | Evidence |
|---|---|---|
| Exact RAW or sampled pool known | Camera-only secrecy fails | All 237 actual camera digests replay; 19 independent high-level stream comparisons replay |
| Attacker chooses the input | No camera-only guarantee | An attacker can choose a known accepted RAW; successful ingestion authenticates no fresh physical entropy |
| Private RAW from honest Sony camera; settings/scene/history known | No positive security allowance justified yet | Source variation and empirical prediction results exist; a conservative block conditional min-entropy bound does not |
| Secure OS-backed v2 engine | Separate conditional computational argument remains | Previously tested fresh OS construction; no camera entropy credit or improvement over a healthy OS claimed |

This decision concerns secrecy relative to an adversary. It does not assert that the camera contains zero physical entropy. Security must specify assumptions, attacker information, output use and an error/security target; “completely secure” without those qualifications is not an experimentally certifiable property.

## More bits: the completed held-out comparison

The new [frozen protocol](results/widebits-20261208/protocol.json) compares 1, 2, 4, 6 and 8 low bits and each individual bit 0–7. All 19 original conditions are fitted separately: 221 uncompressed NR-off frames and 16 processing-mode controls. The original chronological splits remain 118 training, 59 validation and 60 test frames overall; temporal24 uses 12/6/6. No width is selected using its own final test score.

Seven models are considered: global frequencies, smoothed per-position frequencies, previous-byte and previous-two-byte tables, left/above-byte tables, and classification trees of depths 3 and 6. Tables use sparse observed contexts and return the training prior for unseen contexts. Tree features extend the previous causal features through bit 7. Current targets and later positions/frames remain excluded; parameters use training only. Lowest validation log loss selects the model for each target, then later test frames score that frozen choice.

The expanded context uses previous **bytes**, rather than only previous nibbles in the earlier report. The comparison below is within this new run. All of these data were previously inspected, so this is post-hoc analysis, not independent confirmation. One-bit symbols and bit 0 are identical targets and are explicitly counted as aliases, not separate replication.

The table shows **held-out predictive log loss, bits per sampled symbol**. It is the average negative log probability assigned by the selected model to each actual outcome—not a measured lower bound on secret entropy.

| ISO, Uncompressed, NR off, 1/60s | 1 bit | 2 bits | 4 bits | 6 bits | 8 bits |
|---|---:|---:|---:|---:|---:|
| 100 | 0.9987 | 1.8726 | 2.0614 | 2.0645 | 2.0691 |
| 800 | 1.0000 | 1.9991 | 2.7540 | 2.7883 | 2.7902 |
| 3200 | 0.9999 | 1.9995 | 3.9771 | 4.6491 | 4.6808 |
| 12800 | 1.0000 | 2.0000 | 4.0006 | 5.9567 | 6.4281 |
| 51200 | 0.9999 | 1.9998 | 3.9996 | 5.9935 | 7.8795 |

ISO 800 uses the primary temporal24 sequence, with six test frames; other rows use four. At ISO 800, retaining eight instead of four bits barely changes predictive loss, 2.7540→2.7902. At ISO 12800 it rises 4.0006→6.4281; at ISO 51200 it rises 3.9996→7.8795. Thus extra bits can preserve substantial measured variation at high ISO. Four is neither a validated optimum nor a universal ceiling. Gain, quantization and processing can change the digital distribution, so this is not a recommendation to obtain secure keys by increasing ISO.

![Held-out log loss for different extraction widths](results/widebits-20261208/figures/width-predictive-loss.png)

Higher planes are often redundant. In the primary ISO 800 test, selected conditional prediction after lower-bit disclosure reaches 99.53%, 99.88%, 99.98%, 99.98% for bits 4–7. At ISO 12800 bit 7 is predicted at 98.91%. At ISO 51200 it falls to 66.68%. Every figure is an observed finite-sample score, not a population guarantee; rounded heatmap labels can display 100.0% for values just below 100%.

![Conditional prediction for eight low-bit planes](results/widebits-20261208/figures/conditional-eight-bits.png)

Conditional-bit results disclose only lower current bits and optionally the previous byte. To avoid falsely treating that disclosure as whole-symbol prediction, the experiment enumerates all 256 candidate bytes, constructs a normalized joint distribution, and marginalizes it to each width. Realized binary losses sum to the corresponding joint-symbol loss. Tests cover this distinction with eight identical bit planes: higher bits become perfectly predictable after disclosure, but the undisclosed whole symbol stays approximately 50% predictable to the fitted model.

The [machine-readable summary](results/widebits-20261208/summary.json) retains all models, source fingerprints, exact splits, per-frame scores and conditional chains. [scores.csv](results/widebits-20261208/scores.csv) has 3,458 model/target/partition rows, including the explicitly duplicated bit 0/low1 target.

## Why good scores cannot establish secure randomness

All three synthetic controls are fully reproducible: a constant, an eight-bit cycling sequence with uniform marginals, and uniform-looking codes from public seed 20261208. The selected eight-bit predictor scores 100%, 100% and**0.293%** respectively. The seeded control's log loss is 8.0410 bits/sample, yet known-process replay reproduces its exact entire array. None is physical-source evidence.

Consequently, a high predictive loss, a near-uniform histogram or failure of a finite model collection cannot by itself establish adversarial unpredictability. The difference between high measured variation and proven secret entropy remains necessary even at eight bits. No log loss is multiplied by 5,985 to invent a per-photo security budget.

The temporal source still contains only 143,640 sampled positions, regardless of extraction width. Interpreting eight bits instead of four cannot manufacture additional independent source observations. The existing official NIST run is undersized and fails IID permutations. It was not repeated under larger alphabets as a way to imply stronger validation. [NIST SP800-90B](https://csrc.nist.gov/pubs/sp/800/90/b/final) and its [official tool](https://github.com/usnistgov/SP800-90B_EntropyAssessment) distinguish entropy-source assessment from a test of attractive-looking output.

## Exact-RAW replay against the actual code

For every study frame, `check_camera_security.py` verifies its unchanged RAW/cache hashes, reconstructs the sampled pool, calls actual `sample_entropy_grid` on that grid at spacing 1 to check its byte encoding, calls actual `hash_entropy_pool`, and matches the original saved seed fingerprint. This is 237/237 exact production-digest replays. Calling spacing 1 on the already sampled grid preserves the original source positions; it does not substitute a dense source experiment.

For the first frame of each condition, two separate `PhotoRandSeed` ingestions and two fresh `DeterministicPhotoRandEngine` instances reproduce the same first 1024 bytes. All 19 comparisons pass. Only fingerprints and comparison flags are retained, not seed/stream bytes. This confirms a known-input property, not a cryptographic break: an exact RAW is sufficient to reconstruct camera-only deterministic output. Changing how many bits are retained cannot hide an input already known in full.

[security-assessment.json](results/widebits-20261208/security-assessment.json) records the cases, actual replay results and missing requirements. The OS-backed engine is deliberately outside this replay claim; its current draws require fresh OS randomness.

## What a positive claim would need

Let X be the **whole selected source block** and E the attacker's information. We need a conservative lower bound on `H_min(X | E)`, rather than merely an average surprise score of one predictor. That bound must account for spatial/temporal dependence, known scene/sensor structure, processing, leakage and the source conditions being claimed.

As an illustrative extraction target, an independently seeded two-universal hash family with an established block bound k and output length m satisfies a distance bound `delta <= 0.5 * 2^((m-k)/2)`. For 256 output bits, sufficient illustrative bounds are 384, 512 or 768 bits for requested distances 2^-64, 2^-128 or 2^-256 respectively. These are hypothetical requirements, **not estimates for our photos**. A 256-bit output length is not automatically 256-bit security; statistical distance contributes separately to an attacker's advantage. The randomly chosen public extractor seed must be independent of the source and side information. The fixed SHA3-512 implementation is not that seeded family. [Tomamichel et al., Lemma1](https://arxiv.org/html/1002.2436v1).

The [illustrative target table](results/widebits-20261208/illustrative-extraction-targets.json) makes this gap concrete: there is currently no established source-block k to insert. No new extractor or camera-only output allowance has been implemented. Secure v2 remains dependent on the OS source.

The next evidence step is physical characterization, not more testing of hashed output. A published camera QRNG characterized the sensor response under illumination and separated modeled shot noise from technical noise known to an adversary. Its experiment does not validate our camera or sampler. [Sanguinetti et al.](https://arxiv.org/html/1405.0435v1). Our [source-model feasibility plan](SOURCE_MODEL_PLAN.md) specifies a small matched illumination/dark pilot, the model it would investigate, failure conditions and the further assumptions needed. It requires a new photo budget; nothing is scheduled or authorized by this report.

## Verification and reproduction

Seven new analysis checks pass in [tests.txt](results/widebits-20261208/tests.txt), covering eight-bit labels/context encoding, sparse backoff, current/future target exclusion, validation-only selection, a predictable eight-bit cycle and conditional/joint normalization. [verification.json](results/widebits-20261208/verification.json) checks 3,458 score rows, synthetic replay, 237 real digest replays, 19 independent stream replays and all 55 unchanged production source/configuration hashes. It reports zero issues. The earlier full-uint16 grid re-decode proof is linked by hash in [run.json](results/widebits-20261208/run.json); source and cache hashes were reread for this run.

From the repository root in Bash, using the existing analysis environment:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python research/photorand-validation/scripts/predict_widebits.py
.venv/bin/python research/photorand-validation/scripts/check_camera_security.py
MPLCONFIGDIR="$PWD/research/photorand-validation/cache/matplotlib" OPENBLAS_NUM_THREADS=1 .venv/bin/python research/photorand-validation/scripts/finish_widebits.py
.venv/bin/python -m pytest research/photorand-validation/tests/test_widebits.py -q
```

The scripts read saved local data and import no camera control interface. Complete condition results are reused only with matching run/input provenance. Changed model code or protocol requires a new result location. Original study and earlier predictor evidence remain preserved. Reproduction requires the same private RAWs/caches. No wider extraction profile is adopted as a production default; no positive camera-only security claim follows from these results.
