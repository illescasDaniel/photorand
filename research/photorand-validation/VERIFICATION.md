---
id: DOC-012
title: Original study verification record
summary: Independent re-check of the original study's arithmetic and production identity
type: reference
status: current
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by:
---
# Independent evidence verification

Reviewed 2026-12-06 against production revision `896043ca8bcd2204582c4fae673ba9e030f00e02`. This was a bounded review of saved evidence, not a new entropy study. Production files were not edited; `/mnt` was read only. The new isolated checks are [test_evidence_verification.py](tests/test_evidence_verification.py).

## Coverage and provenance check

The completed snapshot contains **16 paths, 15 unique source SHA-256 values, 1,416 metric rows**. Each path has all 72 stride/LSB combinations. Each ordinary frame has 88 rows; the two linear RAWs, `frame_08` and `frame_14`, have 92 each. Both decode to **3024×4032×4**, not three components. Grid slicing retains all four components in C order. Parity subsets on these files are not identified Bayer color channels.

`frame_03` and `frame_10` are byte-identical copies of `IMG_6775.CR2`; their production pools and seeds also match. Sixteen paths must not be described as sixteen independent physical trials. Source convenience selection by metadata is documented; it does not support archive-wide population inference.

All 1,416 CSV rows were compared field by field with their corresponding per-frame JSON rows and agree. All sixteen production proof records have unique matching IDs/paths, successful pool/master pipeline/high-level seed equivalence, replay/continuity checks, matching default sample counts, and matching saved pool/seed hashes where present in metadata.

For all four repository RAWs, independent explicit coordinate loops (`int(a[y,x]) % 16`) reproduce the actual production byte pool, saved default histograms, pool hashes and seed hashes. The Sony fixtures give 5,985 byte symbols; the Canon fixture gives **4,620**, consistent with full-array dimensions. The two linear files give 12,096 symbols each. Source SHA-256 values for the four local files were recomputed. NAS decoding/proof results were checked for internal consistency rather than independently repeating all NAS reads.

## Statistical arithmetic check

Every saved histogram has the expected alphabet size, nonnegative counts and total `n`. Independent scalar probability calculations verify Shannon entropy, plug-in marginal min-entropy, maximum symbol frequency, total variation from uniform, and bit-one fractions. Maximum observed floating arithmetic discrepancy in the initial 1,236-row snapshot was below `1.8e-15`; the final complete snapshot also passes the same assertions. Prefix lengths and spatial crop sizes obey the configured 262,144-symbol cap.

The implementation of mutual information agrees with the direct joint-probability definition in a small independently computed example. Conditional Shannon entropy uses the second-symbol marginal from the actual adjacent-pair sequence, as required. A deterministic repeated enumeration of 0..15 has marginal Shannon/min-entropy of four bits and zero first-order conditional Shannon entropy: high marginal entropy is not evidence of unpredictability.

Spatial correlation/MI use horizontal or vertical neighbors in the top-left crop. Serial diagnostics use adjacent row-major symbols in a prefix, including row-boundary transitions; for linear RAWs they also include component transitions. These are different pair populations. Correlation is undefined for a constant input and is correctly recorded as null.

Empirical MI has finite-sample upward bias. Under suitable IID/full-support large-sample assumptions its leading null bias for sixteen symbols is approximately `225 / (2 N ln(2))`: about 0.0271 bits for 5,984 pairs and 0.000619 bits for 262,143 pairs. These are illustrative reference scales, not a correction or hypothesis test for the actual camera data. Small positive MI alone does not establish physical dependence; low linear correlation does not establish independence.

The longest-run and aligned repeated-block counts have the meanings implemented. APT/RCT flags are exploratory: configured cutoffs were described for **four-bit symbols** and should not be interpreted across the entire 1..8-bit sweep, as validated NIST health tests, or as production protection. Production does not run them. Zlib ratios also reflect four fixed zero upper bits per byte; a ratio below one is not by itself evidence of source dependence.

## Temporal evidence check

An independent decode of the two Sony files reproduces full-frame difference mean, standard deviation, percentiles and equality fraction; both saved temporal correlations; and the dense/default difference histograms. Differences use signed int32, avoiding unsigned subtraction wraparound. Saved patches exactly equal their signed source differences, and their separately normalized 8-bit absolute difference matches the article-style visualization calculation.

This verifies the arithmetic, not a noise model. The pair lacks documented scene, illumination and camera-motion control. Two images cannot separate shot/read/quantization/scene effects or establish temporal independence. Low-four-bit modular differences are not a physical sensor-noise isolation method.

## Output statistics check

The entire saved zero-source stream equals the actual unsalted production expander applied to `SHA3-512(4096 zero bytes)`. The synthetic result's pool/digest hashes match that known construction.

The saved 16 MiB zero-source stream hash and statistics were independently recomputed. Monobit uses `erfc(abs(2*ones-nbits)/sqrt(2*nbits))`; byte chi-square uses 255 degrees of freedom; the runs formula uses the first 1 MiB and the stated frequency prerequisite. Saved runs count, p-values, one fraction and prefix lag-one correlation agree. The reported byte chi-square **p=0.0005963052837626515** is a genuine calculation, not a transcription error. A subsequent diagnostic chunk must retain this original result and its selection history.

The deterministic 16,384-counter SHA3-512 ensemble was reconstructed independently; its 1 MiB hash and all the same statistics agree. Plausible test results on this wholly predictable input illustrate why output tests establish neither secret entropy nor source quality. The zero-source example does not pass every reported statistic.

The review found and the experiment utility maintainer fixed unequal lag-one slice lengths for inputs shorter than 1 MiB: both lag arrays now derive from the same capped prefix. Empty output is explicitly rejected. Two regression tests verify the five-byte calculation, one-byte undefined correlation, and empty-input rejection. All saved inputs reviewed here are at least 1 MiB; their results are unchanged. This was an experimental utility defect, not a production defect.

## Official NIST invocation check

The cached official tool source has remote `usnistgov/SP800-90B_EntropyAssessment`, recorded revision `87c104d0ed4cbc96103e7b8b38d6f2c7e0a6b289`, and a clean source checkout. Saved commands use `ea_non_iid` or `ea_iid`, **`-i -a <file> 4`**: initial assessment, all available bits, four low bits per byte symbol. The official reader converts each symbol to four bits, most significant of those four first. It does not interpret the fixed upper byte bits as additional samples. Input lengths, ranges and SHA-256 hashes agree with the recorded cases. Both default and first-million dense byte inputs were independently reproduced from the actual Sony fixture.

| Input and route | Symbols | Logged combined estimate, bits/symbol | Interpretation |
| --- | ---: | ---: | --- |
| Production default, non-IID | 5,985 | 2.793028 | Explicit fewer-than-one-million warning; undersized diagnostic |
| First million dense pixels, non-IID | 1,000,000 | 3.549276 | Changed sampler; diagnostic only |
| First million dense pixels, IID | 1,000,000 | 3.969627 | **IID permutation tests fail**, despite return code zero |

The dense IID log also reports passing chi-square and longest-repeated-substring tests. Its numeric entropy estimate does not override the failed IID decision. The tool's combined result is `min(H_original, 4*H_bitstring)`; `H_bitstring` is per bit, `H_original` and the combined result are per original symbol. These are SP800-90B assessment tools, not the SP800-22 output test suite.

`nist_selftest.txt` contains only `biased-random-bits.bin:` and does **not** document a completed official self-test. A general claim that the official tool self-tests passed is unsupported by that file. Actual assessment invocations have saved logs and return codes. No restart dataset, submitter source-entropy model, validated health calibration or positive adversary-conditioned entropy bound is established.

## Implementation characterization check

The saved JUnit XML and logs resolve the historical count: **31 collected** in each environment; **30 passed and one legacy-only skip on cryptography 51.0.1**, **31 passed on 46.0.0**. Original baseline log records **82 passed**. No reinstall or repeated characterization run was needed. Review of the tests confirms the published ChaCha block-vector and version-boundary cases, masked/unsampled-input invariance, predictable source acceptance, controlled timestamp/PID replay, retained-seed reconstruction, fork duplication, integer rejection branches and float/CLI failures.

The overwrite demonstration uses a synthetic temporary stand-in with extraction mocked; it does not demonstrate decoder execution followed by destruction of a real RAW. CLI charset tests retain a real engine while replacing its input bytes and initialization. These are deliberately passing **characterization tests that reproduce defects**, not evidence that the defects were fixed.

Reproduce the bounded additional checks from repository root:

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider research/photorand-validation/tests/test_evidence_verification.py research/photorand-validation/tests/test_metrics.py
```

Observed on the completed frame snapshot after the utility correction: **14 passed in 3.29 seconds** (five independent evidence checks plus nine metric utility checks). No massive run was repeated.

## Entropy interpretation and residual gaps

Final integration check on 2026-12-06 ran the original suite, research utility/evidence tests and production characterization together: **126 passed, 1 skipped in 8.26 seconds**. The skip is the legacy-only cipher-wrap case in the version 51 environment. See [final_checks.txt](results/final_checks.txt). The separate [artifact audit](results/final_artifact_audit.json) records required files, ten figures, local-link resolution, ten research answers and unchanged original tracked files.

One default symbol occupies one byte but has at most four bits of alphabet information. Neither `4*n`, `n*plugin_min_entropy`, a 64-byte digest length nor a long expanded stream is an established secret entropy budget. Empirical frequency estimates lack a validated IID/source model, confidence bound and conditioning on adversarial knowledge. Even an accurately estimated marginal distribution need not describe fresh independent draws; a completely known stored image is deterministic for an adversary who has it. SHA3/ChaCha can obscure patterns without creating fresh secret entropy.

No positive cryptographic entropy lower bound has been proved. Raw decoding provenance, camera processing/compression effects, controlled repeated captures, component semantics for linear RAW, source stationarity, attacks with side information, restart assessment and calibrated health tests remain open. No NIST source validation or cryptographic certification is claimed.
