---
id: DOC-014
title: Validation summary (legacy sampler)
summary: Original findings for the stride-64 four-LSB sampler: no entropy bound, predictable-input and replay failures
type: explanation
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# PhotoRand validation: findings and next actions

> **Superseded on 2026-12-08 by DOC-001.** This document describes the legacy stride-64, four-low-bit sampler. Its conclusions about camera entropy are replaced by the whole-frame analysis ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

**PhotoRand is a useful camera-entropy experiment, but the inspected implementation is not established as a standalone cryptographic entropy source.** We verified the real production pipeline, analyzed the samples before hashing and reproduced security-relevant failure behavior. Production code was preserved; no commit or push was made by this investigation. The full [report](REPORT.md), [reproduction guide](README.md) and [verification record](VERIFICATION.md) provide the evidence.

| Finding | Confidence | Evidence and meaning |
|---|---|---|
| The experiment measures the actual code. | High | All 16 analyzed paths match production sampling and digest/API checks. Stride 64 acts on both spatial axes; four LSBs are stored one nibble per byte. [API proof](results/production_api_proof.json). |
| Broad inventory does not equal controlled source validation. | High | 6012 RAW paths, six camera models; detailed analysis covers 16 paths but 15 unique files, with 1416 metric rows. No documented controlled dark/temperature/lighting series was identified for this study. [Inventory](results/inventory.csv), [selection](results/selection.json). |
| Low-bit quality depends on the stored representation. | High for tested files | Default marginal Shannon estimates span 3.442799–3.999390 bits/symbol; plug-in marginal min-entropy spans 1.544390–3.901436. Two iPhone 14 Pro DNGs decode to four components, with every sampled fourth component zero; production includes it. Two iPhone 7 Plus files at ISO 20 also differ substantially. These are descriptive statistics, not secret-bit budgets. [Defaults](results/default_summary.json). |
| No positive cryptographic source bound is established. | High | The official NIST default run has only 5985 symbols and warns it is undersized. Dense one-million-symbol diagnostics use a different sampler and fail IID permutation tests. Marginal estimates cannot be multiplied by pixel count without justified dependence assumptions. [NIST evidence](results/nist_runs.json). |
| Predictable input can yield random-looking output. | High | All seven synthetic sources are accepted; five yield the same zero pool. A known-input SHA3 ensemble looks ordinary in simple tests. Three 16 MiB streams remain reproducible. The known-zero stream's small chi-square p-value 0.000596 is retained; a following disjoint chunk gives 0.214194. Neither result measures source secrecy or proves a cipher break. [Failure evidence](results/synthetic_failures.json), [output](results/output_statistics.json), [follow-up](results/output_followup.json). |
| Cipher wiring works, but compromise resistance claims fail. | High for reproduced behavior | RFC ChaCha20 vectors match. Retained seed/fixed state permits replay; process forks clone the stream. No reseeding or key evolution exists. The counter/nonce contract changes between allowed library versions. [Review](IMPLEMENTATION_REVIEW.md). |
| Several practical defects are independently actionable. | High | CLI `alpha`/`ascii` are literal biased alphabets; output paths can overwrite input; scaled floats can hit excluded endpoints or overflow. Rejection sampling for integers is correct conditional on uniform inputs. Passing characterization tests reproduce these flaws rather than fix them. [Exact reproductions](IMPLEMENTATION_REVIEW.md). |

The central correction is that **physical noise, marginal variability, SHA3 digest length and ChaCha20 computational expansion are different claims**. A public RAW file is a known seed in deterministic mode. Timestamp/PID salting often changes a stream but is not measured secret entropy and does not provide recovery after state compromise. The article's blanket claims about true/quantum randomness, perfect uniformity, prediction/backtracking resistance, unlimited output, guaranteed fairness and unbreakable encryption need qualification or correction. See the [claim audit](ARTICLE_AUDIT.md).

The strongest defensible conclusion is that this exact implementation demonstrates both camera-sample conditioning and the limits of trusting its appearance. Consumer sensors have plausible stochastic mechanisms, but the selected files do not isolate an adversary-unpredictable component or justify a universal stride-64/four-LSB rule. Educational/research use is supported. Additional-source use is a plausible future OS-backed design; current PhotoRand does not mix OS entropy. For real keys, tokens and passwords, use Python's [OS-backed `secrets`](https://docs.python.org/3/library/secrets.html).

Your next actions are concrete:

1. Review the [article audit](ARTICLE_AUDIT.md) and [implementation findings](IMPLEMENTATION_REVIEW.md); prioritize claim corrections, charset aliases, overwrite prevention, float bounds and an explicit cipher-version/output-limit contract.
2. Collect the [essential capture protocol](CAPTURE_PROTOCOL.md): 96 Sony a7C exposures covering dark/static scenes at ISO 100, 800 and 3200, plus 32 controlled smartphone RAWs if genuine single-frame RAW is available. Preserve originals and capture/settings logs. No new equipment is assumed.
3. Evaluate prehash temporal behavior, clipping, CFA/components and repeatability before selecting new sampling defaults or claiming a bit budget. Temperature, compression effects, long exposure, stationarity and formal restart assessment require the documented extended experiments.

No numerical standalone security strength or certification is claimed. [REQUIREMENTS_COVERAGE.md](REQUIREMENTS_COVERAGE.md) distinguishes completed evidence, limited diagnostics and blocked controlled experiments.
