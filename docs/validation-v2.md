---
id: DOC-005
title: Version-2 validation record
summary: 2026-12-06 software gate matrix (Python 3.11-3.15, cryptography minimum), dependency audit result and the legacy-sampler camera findings
type: reference
status: current
updated: 2026-12-08
verified:
covers: [pyproject.toml, scripts/quality/checks.sh]
related: []
supersedes:
superseded_by:
---
# Version-2 validation record

> **Partly superseded (2026-12-08).** The software gate matrix below is the 2026-12-06 record for that snapshot. The camera paragraphs under "Reproduction and remaining physical work" describe the legacy stride-64, four-low-bit sampler; the current extractor hashes the whole frame and its entropy bound is in [DOC-001](whole-frame-entropy.md).

2026-12-06, `codex/security-hardening`, uncommitted local version 2.0.0. The exact source/configuration SHA256 values and package versions are in the [matrix manifest](../research/photorand-validation/results/v2_python_matrix.json). These results describe the actual implementation, not evidence transferred from a different camera method or paper.

## Observed software results

| Local Linux configuration | Tests | Line coverage | Full gate |
|---|---:|---:|---|
| Python 3.11.18, latest installed cryptography | 178 | 92% | Passed |
| Python 3.12.13, latest installed cryptography | 178 | 92% | Passed |
| Python 3.13.18, latest installed cryptography | 178 | 92% | Passed |
| Python 3.14.10, latest installed cryptography | 178 | 92% | Passed |
| Python 3.15.1, latest installed cryptography | 178 | 92% | Passed |
| Python 3.11.18, cryptography 50.0.2 | 178 | 92% | Passed |

Every gate includes Ruff, ShellCheck/shfmt, strict basedpyright, dependency audit, source/wheel builds, isolated installed-wheel imports and the full test suite. Typing targets Python3.11 with the configured repository .venv for imports. Coverage measures executed lines, not cryptographic assurance. The local unpublished PhotoRand2.0.0 package is skipped by advisory lookup; its code is reviewed separately. Fork tests intentionally exercise inherited locks and emit a Python deprecation warning on affected runtimes. Hosted GitHub CI and other operating systems have not been tested here.

All three shipped examples executed successfully; logs are in `results/v2_*_example.txt`. Both real four-component iPhone RAWs from the baseline now reject through high-level ingestion; the [refusal record](../research/photorand-validation/results/v2_real_component_refusals.json) records source hashes and read-only access. Existing Bayer fixtures preserve their original research-profile digest. No user RAW was modified.

## Security argument and its limits

> **Superseded (2026-12-08).** The secure engine now uses a hash combiner instead of the XOR mask described below; see [DOC-003](entropy-expansion.md).

For independently fixed camera context C, the mask M(C,n) is public and fixed before obtaining OS bytes O. The mapping O → O XOR M is a bijection. Thus uniform independent O gives uniform output, and a secure OS CSPRNG transfers its computational security under that independence assumption. Known camera input cannot cancel secret current OS bytes that were obtained afterward. This is a construction argument with explicit trusted dependencies, not a proof of camera entropy or certification.

Exact-XOR, ordering, wrong-result/error and immutable-context tests check the implementation against that argument. The secure instance retains no OS seed/cipher stream. The claim excludes malicious application code, compromised OS/processes and retained output buffers; Python does not guarantee erasure. Deterministic output remains replayable and unsafe for secrets. Independent RFC8439 reference and frozen full-domain vectors verify its derivation/variant; budget, rejected-byte accounting, thread and real-fork tests verify its lifecycle protections.

The first independent review identified an overly broad CFA color-count check and missing controlled integer/lifecycle/vector evidence. These were fixed: only RGGB/BGGR/GRBG/GBRG arrangements pass, adjacent greens reject, and focused behavioral tests now cover the reported gaps. The [verbatim independent re-grade and scorecard](../research/photorand-validation/V2_CODE_REVIEW.md) records PASS with no findings; this is a model code review, not a formal third-party cryptographic certification.

## Negative dependency result retained

The proposed cryptography49.0.0 minimum failed pip-audit with two records of the same unique advisory, PYSEC-2026-3552. It concerns a PKCS7 decryption oracle, a path PhotoRand does not use; this was not evidence of a PhotoRand ChaCha20 attack. The supported minimum was raised to50.0.2 and audited/tested explicitly. See the [retained failure](../research/photorand-validation/results/v2_rejected_dependency49_gate.txt), [machine-readable audit](../research/photorand-validation/results/v2_rejected_dependency49_audit.json) and the [official security/maintenance changelog](https://cryptography.io/en/50.0.2/changelog/). Audits are point-in-time checks and require continued dependency maintenance.

## Reproduction and remaining physical work

Install this checkout with `python -m pip install -e '.[dev]'` in a fresh virtual environment for the selected Python, then run `CI=true bash scripts/quality/checks.sh` (Bash syntax). For the minimum-version run, also install `cryptography==50.0.2` before the gate. The configured GitHub matrix expresses the same six configurations; running it remotely requires a later authorized push. Source archive allowlists exclude private research/data/caches.

The original [report](../research/photorand-validation/REPORT.md), unfavorable output p-value and prehash/NIST limitations are unchanged. The [2026-12-08 controlled dark study](../research/photorand-validation/DARK_CAPTURE_REPORT.md) adds 237 Sony a7C study frames plus seven retained pilots, within the user's 250-photo ceiling. Every study pool/digest matches the actual production path. All eight compressed-mode default pools have a constant lowest bit; all eight uncompressed long-exposure-NR-on pools have two constant low bits and EXIF reports12 bits/sample. Assessed representative ingestion warns about these planes; acceptance is not source validation.

The controlled 24-frame sequence provides143,640 default symbols: official NIST diagnostics are undersized and IID permutation tests fail. No positive adversary-conditional camera entropy bound existed for that grid sampler; the whole-frame bound in [DOC-001](whole-frame-entropy.md) replaces this conclusion. The camera settings are restored and the USB session closed; no further captures are scheduled. Later lit-scene/phone, independent-session, thermal and source-model work from the [protocol](../research/photorand-validation/CAPTURE_PROTOCOL.md) would require a separately agreed photo budget. The original paper's different extractor does not validate this grid64/four-LSB profile. Software hardening and dark-frame variation do not substitute for a calibrated source model.

The subsequent [saved-sample prediction study](../research/photorand-validation/PREDICTABILITY_REPORT.md) freshly verifies all237 grids and separates chronological training, validation and test frames. In its primary ISO800 test, selected bit0 prediction is50.30%; conditional bit3 prediction reaches97.46% after disclosing lower bits and the previous frame. Reproducible synthetic controls demonstrate why predictor failure cannot establish entropy. Eleven new analysis checks pass; production source/configuration still matches the six-gate snapshot. A one-LSB experimental candidate is frozen for later independent validation; production defaults and the OS security dependency are unchanged.

The later [camera security assessment](../research/photorand-validation/CAMERA_SECURITY_ASSESSMENT.md) compares 1/2/4/6/8-bit profiles across all 19 conditions. Extra bits preserve additional measured variation at high ISO; that variation is not a conditional entropy lower bound. Actual-code replay reproduces all 237 camera digests and 19 independently ingested deterministic streams when the RAW is known. Seven new analysis checks pass, and all 55 production source/configuration hashes remain unchanged. The private-source case remains unestablished. A [24-photo source-model pilot](../research/photorand-validation/SOURCE_MODEL_PLAN.md) is proposed for later consideration and requires a new capture budget; no photos were taken in this phase.
