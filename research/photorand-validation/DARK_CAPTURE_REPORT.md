---
id: DOC-009
title: Sony a7C dark capture campaign
summary: Acquisition record of the 2026-12-08 lens-cap campaign: 244 RAWs, 19 conditions, settings, manifest, audit and preservation limits
type: reference
status: current
updated: 2026-12-08
verified:
covers: [research/photorand-validation/scripts/capture_dark.py, research/photorand-validation/scripts/audit_dark.py]
related: []
supersedes:
superseded_by:
---
# Sony a7C controlled dark-frame study

2026-12-08. Local, uncommitted `codex/security-hardening` checkout, PhotoRand 2.0.0. This supplements the frozen [original report](REPORT.md); it does not replace its unfavorable results. Production code was not changed to improve these measurements.

Later analysis of these saved frames is recorded separately in the [predictability report](PREDICTABILITY_REPORT.md): stronger held-out predictors, within-nibble dependence, fresh grid verification and a candidate for future testing. It adds no photography or production changes and does not replace the acquisition evidence below.

## Findings

The completed campaign contains **244 saved RAWs: 237 study frames and seven excluded setup/pilot frames**, below the user's 250-photo ceiling. Every study frame was checked against PhotoRand's actual default sampler and SHA3-512 implementation, with exact agreement. The source varies across repeated cap-on captures, but the four extracted bits are strongly dependent on camera mode:

- All eight compressed RAWs have a constant zero lowest bit on the default grid.
- All eight uncompressed, 10-second, long-exposure-NR-on RAWs have two constant zero lowest bits. EXIF reports 12 bits/sample in this mode, versus 14 with NR off.
- Low-ISO dark frames have biased nibble distributions and readily predictable symbols. High-ISO distributions approach uniformity without establishing adversarial unpredictability.
- The 24-frame controlled temporal sequence produces only 143,640 default symbols. Official NIST tools warn that it is undersized; IID permutation tests fail. No positive cryptographic camera entropy budget follows from these runs.

These are direct observations of this camera, firmware, decoder and extractor. They support using PhotoRand to investigate camera noise and expose failure conditions. They do not establish camera-only cryptographic security. The separate [OS-backed v2 security argument and software checks](../../docs/validation-v2.md) remain the basis for secure generation.

## Acquisition, preservation and stopping point

One Sony ILCE-7C, firmware 2.03, connected by USB; the user confirmed the lens cap remained on. Study captures use manual exposure, f/8, manual focus, fixed Daylight white balance, single-shot drive, RAW Large and DRO off. High-ISO NR is off in study-frame EXIF. Long-exposure NR is off except for the final designated comparison. Uncompressed RAW is used except for the designated compressed group.

The initial 529-capture plan was abandoned when the user raised shutter-wear concerns. At 204 saved photos, acquisition stopped safely. The user then explicitly authorized up to 250 saved photos total. The [revised plan](results/dark-20261208/revised-plan-250.json) added 24 temporal, eight compressed and eight NR-on photographs, targeting 244. The remaining six-photo allowance was not used. No cold/warm campaign or 256-frame sequence was undertaken. The old [plan](results/dark-20261208/acquisition-plan.json) is retained as abandoned provenance, not a completion claim.

The first saved RAW reports shutter count 5839, implying 5838 immediately before it. The last reports 6084: **246 reported increments**, including two failed setup requests that returned no photo. This is the camera's reported counter, not an independently measured number of mechanical cycles or a shutter-life assessment. Internal NR dark acquisitions are not separately counted by this study.

All saved files are local, exclusively created and SHA256-verified. Acquisition requested PC-only (`sdram`) throughout the recorded manifest; no card-save, deletion, formatting, movie or upload commands were issued by the acquisition path. No existing camera media was intentionally changed. PC Remote mode did not provide an independent before/after inventory of all card files, so that stronger preservation claim was not independently measured. Nothing in `/mnt` was written.

At **12:02:18 UTC**, original allowlisted settings were restored with readback: ISO640, 1/160s, f/4.5, AF-A, automatic white balance and Continuous Shooting Mid, plus the unchanged RAW Large, DRO-off and PC-only settings. The user had already restored Uncompressed RAW and Long Exposure NR On before the final eight exposures; their EXIF confirms those modes. The USB session was closed. **No further photography is scheduled by this study; the camera may be disconnected.**

## Actual coverage

| Module | Conditions | Study frames | Coverage |
|---|---|---:|---|
| Early powered-session reference | ISO800, 1/60s | 16 | Initial reference; USB reconnection between these frames is not a physical restart |
| Essential dark ISO comparison | ISO100, 800, 3200; 1/60s | 48 | 16 per ISO |
| ISO extension | ISO6400, 12800, 25600, 51200; 1/60s | 64 | 16 per ISO |
| Exposure comparison | ISO100 and 800; 1/1000s, 1/30s, 1s, 10s | 69 | Eight per condition, except ISO800 at 1/30s has 13 |
| Controlled temporal sequence | ISO800, 1/60s | 24 | Consecutive fixed-condition captures |
| Compressed RAW | ISO800, 1/60s | 8 | Compared with the final eight temporal reference frames |
| Long-exposure NR On | ISO800, 10s, Uncompressed | 8 | Compared with eight NR-off 10s frames |
| **Total study** | | **237** | Seven additional setup/pilot RAWs retained and excluded |

The exposure matrix was cut short at the user's stopping point and is not a completed balanced two-block design. Acquisition order is retained, including the seeded order in the initial plan. Compression and NR comparisons are small, time-ordered comparisons, not randomized crossover trials. Sensor/ambient temperatures and prior thermal history are unknown. This is one powered session and one camera body, without controlled cooling or independent days. The camera's EXIF clock differs from host time; it was not adjusted. Ordering uses host UTC, and transfer durations use a monotonic clock.

## Measurements follow the real implementation

`rawpy.raw_image` decodes to a 4024×6048 unsigned-16-bit array. The default pool is exactly `(array[::64, ::64] & 15).astype(uint8).tobytes()`: **63×95 = 5,985 byte-stored nibble symbols per frame**, not 5,985 independent four-bit secrets. SHA3-512 is checked against the actual `hash_entropy_pool` output. Source hashes are in [frames.csv](results/dark-20261208/frames.csv), production hashes in [environment.json](results/dark-20261208/environment.json), and research-script hashes in [research-code-provenance.json](results/dark-20261208/research-code-provenance.json).

The decoded Bayer pattern is `[[0,1],[3,2]]`, RGBG. Even stride64 fixes a single CFA phase; full-array sampling includes margins. Per-frame caches also measure all four starting phases, visible-array sampling and four grid regions. These are comparison diagnostics, not changes to the production pool. Rawpy/LibRaw output is processed digital camera data, not a direct measurement of electrons or an untouched ADC stream.

Every one of the 237 study pools and digests matches the actual low-level production path. Assessed high-level ingestion was also exercised on 27 preselected first-frame representatives across conditions/blocks; none refused. The compressed and NR-on representatives emitted the expected constant-bit-plane warnings. Partial constant planes warn rather than cause refusal; acceptance does not certify entropy. File and pool uniqueness was 237/237, which establishes differences, not secrecy or freshness against an adversary.

## ISO and exposure observations

Per-frame medians below use the exact default grid. Shannon entropy is the marginal histogram statistic. Plug-in min-entropy is `−log2(max observed symbol frequency)`, without a confidence correction, dependence adjustment or adversary model. Neither column is a secure-bit budget.

| ISO, NR off, 1/60s | Frames | Marginal Shannon, bits/symbol | Plug-in marginal min-entropy | Median temporal grid variance, RAW codes² |
|---|---:|---:|---:|---:|
| 100 | 16 | 2.0655 | 1.4301 | 0.9333 |
| 800 | 16 | 2.7345 | 2.0319 | 2.2292 |
| 3200 | 16 | 3.9747 | 3.5770 | 30.0667 |
| 6400 | 16 | 3.9973 | 3.8537 | 104.1958 |
| 12800 | 16 | 3.9979 | 3.8554 | 346.6958 |
| 25600 | 16 | 3.9976 | 3.8783 | 1149.1625 |
| 51200 | 16 | 3.9957 | 3.8226 | 4371.0500 |

![Default-grid entropy across dark-frame ISO conditions; medians and observed ranges, not confidence intervals](results/dark-20261208/figures/dark-iso-entropy.png)

At ISO800, default-grid temporal variance rises from 2.1250 codes² at 1/1000s to 7.0714 at 10s with NR off. At ISO100 it is approximately 0.84–0.86 across the exposure groups. This does not isolate dark-current noise from read noise, gain, quantization or camera processing. No noise contribution is assigned a calibrated entropy value.

Whole-array temporal analysis uses Welford variance across all 24,337,152 decoded positions, separately for four fixed-condition sequences. Median pixel variances are 2.2319 codes² for temporal24, 0.8571 for ISO100/10s NR off, 6.7857 for ISO800/10s NR off, and 18.2857 for ISO800/10s NR on. Corresponding observed constant-position counts are 171, 12,852, 183 and 7,376. Those are finite-sequence counts, not permanently dead-pixel diagnoses. The larger NR-on code variance is not evidence that NR creates more usable entropy: processing and effective bit depth changed. [Sensor summaries](results/dark-20261208/sensor-summary.json) retain phase statistics, percentile ranges, brightest persistent-position candidates and input hashes. Complete maps and row/column profiles remain private local caches.

## Camera modes invalidate a universal four-random-bit assumption

| ISO800 condition | Frames | EXIF bits/sample | Constant zero planes on every default pool | Median Shannon | Median plug-in min-entropy |
|---|---:|---:|---|---:|---:|
| Uncompressed, NR off, 1/60s temporal reference | 24 | 14 | None | 2.7511 | 2.0403 |
| Compressed, NR off, 1/60s | 8 | 14 | Bit0 | 1.8197 | 1.1594 |
| Uncompressed, NR off, 10s | 8 | 14 | None | 3.5362 | 2.8467 |
| Uncompressed, NR on, 10s | 8 | 12 | Bits0 and1 | 1.9403 | 1.5206 |

![Sampled low-bit one-fractions comparing compressed and uncompressed RAW, and NR off/on](results/dark-20261208/figures/dark-mode-bit-planes.png)

The compressed group has Sony RAW type2 and the NR-on group has `LongExposureNoiseReduction=65537`, formatted by ExifTool as “On (dark subtracted).” A generic RAW type label still contains “14-bit” for the latter; the specific BitsPerSample tag reports12. The decoder white level changes from16383 to16380. This illustrates why filename extensions and generic format labels are insufficient to establish effective low-bit content.

The first-frame dense-array sweeps also find the same zero planes across the entire decoded array for each changed mode, so these first-frame observations are not confined to grid64. The evidence does not establish that every future scene or other Sony model must behave identically, nor isolate the exact firmware/decoder stage responsible. It does establish failure of the assumption that four selected LSBs are four fresh independent random bits in all accepted RAWs.

## Temporal structure, predictions and sampling alternatives

The 24-frame sequence uses chronological first-half training and second-half evaluation. On the 12 held-out frames, exact-nibble prediction succeeds at **24.24%** for the global training mode, **21.84%** for per-position training modes, **18.40%** for previous-frame copying and **24.18%** for a global first-order transition model. A uniform four-bit guess succeeds at6.25%. These are empirical success rates, without independent-trial confidence intervals. The predictors are exploratory analysis choices, not a preregistered source certification. Failure of any stronger predictor was not tested or assumed.

Subtracting training pixel means leaves held-out residual standard deviation1.9516 RAW codes and pooled lag correlations about0.08–0.09 at the measured lags. This removes one estimated offset, not all predictable structure. Disjoint frame-pair diagnostics and raw/nibble lag results are retained per condition in [summary.json](results/dark-20261208/summary.json); [temporal-details.json](results/dark-20261208/temporal-details.json) records the residual analysis. Difference pictures alone do not prove unpredictable entropy, and differencing was not substituted for the production extractor.

![Training mean, held-out temporal variance and signed difference in a fixed center patch](results/dark-20261208/figures/dark-temporal-maps.png)

The [sampling sweep](results/dark-20261208/sampling-sweeps.csv) contains **880 configurations**: ten settings-selected first frames ×11 strides ×eight LSB counts. Strides are1,2,4,8,16,32,64,128,256,63,65. Selection uses module/ISO/exposure/frame number, never favorable entropy outcomes. For the first temporal frame at four bits, stride1 gives marginal Shannon2.7260, stride64 gives2.7556, stride63 gives2.7062 and stride65 gives2.7038. Their sample volumes and CFA mixtures differ. No optimum or independence guarantee follows; increasing spacing to256 leaves just384 symbols. Marginal histograms use all sampled symbols; expensive serial/run/compression diagnostics use a fixed prefix of at most262,144, and spatial correlation/MI use a top-left rectangular crop of at most262,144. These subsets are computational limits, not random independent samples. Default64/four-LSB parameters remain a research heuristic, not a validated extraction rate.

## Official NIST diagnostics and their negative result

The exact temporal24 default pools were concatenated in chronological frame-major order: **143,640 symbols, four bits/symbol**, input SHA256 `25dc3d9a80561ce7460464cac3b1d60b6b51d349e83400088680215cd65473fa`. No settings were pooled and no dense-sampler replacement was used to inflate this count. [Input manifest](results/dark-20261208/nist-input.json) records all frame IDs.

The official implementation revision is `87c104d0ed4cbc96103e7b8b38d6f2c7e0a6b289`, with exact commands and log hashes in [nist-runs.json](results/dark-20261208/nist-runs.json). Both logs explicitly warn of fewer than1,000,000 samples:

- [Non-IID log](results/dark-20261208/nist-temporal24-non_iid.txt): `H_original=1.923611`, `H_bitstring=0.264725`, combined printed result1.058900 bits/symbol.
- [IID diagnostic log](results/dark-20261208/nist-temporal24-iid_diagnostic.txt): printed result2.024241; chi-square and longest-repeated-substring tests pass, **IID permutation tests fail**.

Both processes exited0. That is successful execution, not an IID pass or source validation. The printed numbers are **undersized diagnostic outputs, not admissible source entropy bounds**. There is no physical restart dataset, calibrated source model, conservative adversarial conditional bound or certification. The analysis command refuses an undersized NIST run unless explicitly given `--allow-undersized-diagnostic`. See [references R01/R04](REFERENCES.md) for the standard and official implementation.

## Failures and verification retained

Initial USB setup included two unsuccessful shutter requests without a returned photo. Repeated Sony capture initially failed until startup properties were refreshed and stale notifications drained after verified downloads; early reference frames used reconnect-per-frame operation. None of these reconnects is labeled a sensor restart. An overly strict NR label check stopped after the first valid NR-on download because ExifTool reported “On (dark subtracted)” rather than “On.” That file was preserved and the corrected script skipped it when saving the remaining seven. Failed attempts, mode readbacks and completed-download events remain in append-only local logs. There were no silent replacement photos.

The independent [audit](results/dark-20261208/audit.json) rereads all 243 manifest downloads plus the separately recorded initial pilot, checks SHA256/size, actual ISO/exposure/aperture/NR/RAW tags, exact study pool/digest matches, host ordering, unique files/pools, user ceilings and restored settings. It reports **zero issues**. Manifest downloads occupy11,680,119,296 bytes, plus48,838,144 bytes for the initial pilot.

[Analysis tests](results/dark-20261208/analysis-tests.txt) pass13 cases, including known predictable processes with uniform marginals. [Acquisition guard tests](results/dark-20261208/camera-preservation-tests.txt) pass nine fake-camera cases covering no overwrite, pending objects, low battery, persisted hashes, unexpected downloads, path traversal, saved-photo/counter ceilings and continuous-drive refusal. These tests do not actuate the real camera and do not establish physical entropy. The separate v2 six-environment software gates and independent review remain as recorded in [v2 validation](../../docs/validation-v2.md).

## Reproduction without further photography

Use the existing repo `.venv` and the analysis versions in [requirements.txt](requirements.txt) / [environment.json](results/dark-20261208/environment.json). ExifTool13.65 is also required. The optional camera binding is separate in [requirements-camera.txt](requirements-camera.txt), tested with Python3.11.18 and bundled libgphoto2 2.5.34; analysis used Python3.15.1, rawpy0.28.0/LibRaw0.22.2. No global installation is needed for analysis.

From the repository root, in Bash:

```bash
# Existing saved RAWs only: decode missing per-frame caches, then summarize.
.venv/bin/python research/photorand-validation/scripts/analyze_dark.py
.venv/bin/python research/photorand-validation/scripts/finish_dark.py sweeps
.venv/bin/python research/photorand-validation/scripts/finish_dark.py temporal
.venv/bin/python research/photorand-validation/scripts/finish_dark.py sensor
.venv/bin/python research/photorand-validation/scripts/finish_dark.py plots
.venv/bin/python research/photorand-validation/scripts/audit_dark.py
# Optional: explicitly undersized diagnostic; completed recorded runs are reused.
.venv/bin/python research/photorand-validation/scripts/finish_dark.py nist --allow-undersized-diagnostic
```

These commands do not connect to the camera. They reuse private RAWs, manifests and complete caches in ignored `data/dark-20261208/`, and regenerate derived reports under `results/dark-20261208/`. The acquisition script is preserved for review, **not an instruction to resume either saved capture plan**. Preserve original caches/logs when investigating a discrepancy; cached computations are not automatically invalidated by code changes. A clean recomputation requires a separate directory containing this exact source snapshot and the original RAWs/manifests/configuration logs, without analysis/sweep/sensor caches or derived reports. Retain the completed NIST logs as the original execution record. Exact numerical reproduction by another person requires the same private RAWs; they are not published or uploaded. Hashes alone cannot recreate them.

## Defensible conclusion and remaining work

**High confidence:** this real extractor encounters mode-dependent constant bits, low-ISO bias and detectable temporal structure on this Sony a7C; SHA3 output length cannot be interpreted as physical entropy collected. **Moderate, qualified evidence:** repeated controlled dark measurements exhibit temporal variation consistent with sensor/camera noise. This experiment does not identify a quantum contribution or distinguish all stochastic and deterministic processing. **Unestablished:** a positive conservative entropy rate conditional on an informed adversary, especially one possessing the exact RAW.

Knowing the RAW makes the camera digest reproducible. Even excellent source statistics cannot make a shared file secret. OS-backed v2 generation therefore continues to depend on fresh trustworthy OS randomness; these findings neither remove that dependency nor demonstrate an improvement over it. Camera-only deterministic output remains research-only.

The completed cap-on study provides material for an honest technical discussion at PyCon. Stronger physical claims would need later, separately budgeted static lit scenes and phone RAW comparisons, independent sessions with controlled thermal history, a specified source/adversary model and adequate sequential/restart datasets. The [capture protocol](CAPTURE_PROTOCOL.md) remains a planning reference; its larger counts are not current shooting authorization. **No additional captures are needed to finish this report, and none should be taken without a new agreed photo budget.**
