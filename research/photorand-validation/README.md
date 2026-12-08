---
id: DOC-010
title: Research reproduction guide
summary: How to rerun the validation scripts, environment, private-data layout and provenance caveats
type: how-to
status: current
updated: 2026-12-08
verified:
covers: [research/photorand-validation/scripts/]
related: []
supersedes:
superseded_by:
---
# PhotoRand validation research

**Latest security assessment:** the [1/2/4/6/8-bit study](CAMERA_SECURITY_ASSESSMENT.md) compares all 19 conditions and verifies 237 exact camera-digest and 19 deterministic-stream replays. More retained bits preserve additional variation at high ISO, but no positive conditional entropy bound has been established. The [source-model feasibility plan](SOURCE_MODEL_PLAN.md) describes the next physical question and a proposed 24-photo pilot requiring a new budget; no additional captures are authorized or scheduled.

**Saved-sample follow-up:** the [predictability report](PREDICTABILITY_REPORT.md) evaluates seven predictors and conditional bit dependence across all237 study frames, with chronological train/validation/test splits and fresh RAW-grid verification. The lowest bit remains near the uniform-bit reference for the tested models; higher bits show strong redundancy at low ISO. The report freezes a one-LSB candidate for future independent testing without assigning a positive camera entropy budget or changing production code. No new photos were taken.

**2026-12-08 follow-up:** the [controlled Sony a7C dark-frame report](DARK_CAPTURE_REPORT.md) documents 244 saved RAWs (237 study, seven pilots), exact current-code comparisons, mode-dependent constant low bits, and the undersized NIST/IID failure. Start there for the completed USB campaign. Its [results](results/dark-20261208/audit.json) and reproduction commands are separate from the historical baseline below. Photography is finished; saved acquisition plans are not instructions to take more photos.

This directory records an investigation of the unmodified production revision `896043ca8bcd2204582c4fae673ba9e030f00e02`. Start with [SUMMARY.md](SUMMARY.md), [REPORT.md](REPORT.md), and [EXPERIMENT_NOTES.md](EXPERIMENT_NOTES.md). No source-entropy lower bound or security certification is claimed.

## Evidence and scope

- `results/inventory.csv`: 6,012 RAW paths and grouped EXIF metadata; metadata inventory does not imply 6,012 decoded/entropy-tested photographs.
- `results/selection.json`: deterministic metadata-selected convenience sample: all four repository fixtures, then median-ISO examples for six models and lowest-ISO examples for six models (12 NAS paths total). ISO ties use lexical filename order. No selection used entropy outcomes.
- `results/frame_00.json` through `frame_15.json`: 16 selected paths, 15 unique source file SHA256 values, six camera models. `frame_03` and `frame_10` are duplicate file copies.
- `results/source_metrics.csv`: 1,416 rows, including 1,152 full-grid measurements (9 strides × 8 bit counts × 16 paths), 256 offset/parity/region/odd-stride diagnostics, and 8 component-specific diagnostics for the two linear RAWs.
- `results/production_api_proof.json`: 16 exact sampler/hash/public-API/replay comparisons. Original source file SHA256 values, decoded shapes, black/white levels and metadata are in `analyzed_inventory.json`; compact default results are in `default_summary.json`.
- `results/code_provenance.json`: SHA256 hashes of production Python files, research scripts, config and requirements; `environment.json` records the run environment. `coverage.json` validates coherent merged coverage.
- `results/nist_*.txt`, `nist_runs.json`: official NIST source-estimator output, with sample-size and IID failures retained. `nist_selftest.txt` contains an attempted invocation's filename, not evidence that the official selftests passed.
- `results/synthetic_failures.json`, `output_statistics.json`, `predictable_hash_ensemble.json`, `output_followup.json`: explicit synthetic counterexamples and separate output tests.
- `figures/`: ten PNG charts, including the actual four-component linear RAW layout and observational ISO/model comparisons.

## Reproduction environment

The recorded run used Linux, Python 3.15.1, PhotoRand 1.1.0, rawpy 0.28.0/LibRaw 0.22.2, NumPy 2.5.5, cryptography 51.0.1, SciPy 1.18.1, Matplotlib 3.11.2, pytest 9.2.0, and ExifTool 13.65. Exact Python dependency pins are in `requirements.txt`; the repository's existing `.venv` is ready. Some builds/platforms may lack wheels for these precise versions; changing versions is a new environment, and decoding/cipher behavior must be rechecked. The separate ignored `cache/cryptography46-venv` records the explicitly compared legacy cipher environment.

All commands below are Bash, run from the repository root. In fish, enter `bash` first. All temporary files, output, builds and caches stay inside this repository. All of `/mnt` is read-only. Do not copy files into it, write sidecars, or modify its metadata.

```bash
mkdir -p research/photorand-validation/{data,cache,tmp,results,figures}
export TMPDIR="$PWD/research/photorand-validation/tmp"
export MPLCONFIGDIR="$PWD/research/photorand-validation/cache/matplotlib"
export PIP_CACHE_DIR="$PWD/research/photorand-validation/cache/pip"
export UV_CACHE_DIR="$PWD/research/photorand-validation/cache/uv"
# Only for a new environment:
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m pip install -r research/photorand-validation/requirements.txt
```

The fixture RAW files are already in `tests/data`. NAS files are private user assets, not publicly downloadable datasets; the exact paths, sizes and selected-source hashes are recorded locally. Reproduction of their numerical results requires those exact private files. Do not publish the source images, source-derived seeds/streams, private paths or image patches without an explicit user decision. Fingerprints in results are evidence, not fresh entropy. Repository fixtures are already public inputs and cannot be secret seeds.

## Reproduce the experiments

The full EXIF inventory is already complete. **Do not rerun it to resume analysis.** Only if intentionally rebuilding the archive inventory, run the following expensive read-only scan (ExifTool required):

```bash
.venv/bin/python research/photorand-validation/scripts/inventory.py
# Reformat existing EXIF without rescanning the NAS:
.venv/bin/python research/photorand-validation/scripts/inventory.py --format-only
```

Normal continuation uses complete cached per-frame JSON and local patch files, skips those frames, and rewrites merged results from the selected set. It retries failed/incomplete frames. It does not silently combine previous merged CSVs. Cached sources are assumed immutable; compare source SHA256 values before using a changed archive. To force a fresh measurement, first move the relevant frame JSON and local patch to another directory inside the repo or use `trash` (never `rm`); then rerun. Preserve original evidence when investigating differences.

```bash
.venv/bin/python research/photorand-validation/scripts/analyze.py
.venv/bin/python research/photorand-validation/scripts/production_proof.py
.venv/bin/python research/photorand-validation/scripts/temporal.py
.venv/bin/python research/photorand-validation/scripts/failures_and_output.py
.venv/bin/python research/photorand-validation/scripts/followup_output.py
.venv/bin/python research/photorand-validation/scripts/plots.py
.venv/bin/python research/photorand-validation/scripts/summarize.py
```

The first two commands resume safely. The others regenerate small local results; the existing 16 MiB output tests and temporal analysis need no rerun unless their code/input changes. For fixture-only source analysis, `analyze.py --repo-only` writes frames 00–03 and a four-path merged CSV; it does not remove existing NAS frame files. Do not run full-coverage `summarize.py` or interpret glob-based plots as fixture-only after that command. Rerun normal `analyze.py` to restore the full merged CSV.

## Official NIST entropy assessment

The pinned [official tool](https://github.com/usnistgov/SP800-90B_EntropyAssessment) revision is `87c104d0ed4cbc96103e7b8b38d6f2c7e0a6b289`. The existing local build is reusable. The optional build script pins libdivsufsort (`5f60d6f026c30fb4ac296f696b3c8b0eb71bd428`) and JsonCpp (`93acc7b155048f1a66c43235cc205519f1e7a6ea`) in ignored local cache directories. Host prerequisites are Git, CMake, Make, C++ with OpenMP, and development headers/libraries for bzip2, OpenSSL, GMP and MPFR. It performs local builds without administrative installation. Review the pinned upstream code before execution.

```bash
# Only when rebuilding tools; existing build/results already complete:
bash research/photorand-validation/scripts/build_nist.sh
# Generates inputs from DSC02111.ARW and invokes -i -a with four bits/symbol:
.venv/bin/python research/photorand-validation/scripts/run_nist.py
```

`run_nist.py` records exact commands, input hashes, sample counts, revision, return status and elapsed time. The 5,985-symbol production pool is undersized; the dense first-million-symbol data uses another sampler and cannot validate the production default. Inspect tool text: return code 0 does not mean IID tests passed. No restart dataset or complete validated SP 800-90B source model is available. The upstream official selftest suite was not established as passed in this investigation.

## Checks

```bash
# Research utility tests (including exact multicomponent pool/hash and crop bounds):
.venv/bin/python -m pytest research/photorand-validation/tests -q
# Production behavior characterization, separate from ordinary baseline tests:
PYTHONPATH=src .venv/bin/python -m pytest research/photorand-validation/scripts/test_implementation_review.py -q
# Existing baseline (recorded 82 passed before research):
.venv/bin/python -m pytest tests -q
# Explicit legacy behavior characterization, in the pre-existing alternate venv:
PYTHONPATH=src research/photorand-validation/cache/cryptography46-venv/bin/python -m pytest research/photorand-validation/scripts/test_implementation_review.py -q
# Version-specific boundary evidence:
PYTHONPATH=src .venv/bin/python research/photorand-validation/scripts/probe_chacha_versions.py
# Coherent rows, per-frame grids, histogram totals, all API proof flags, timing quality/provenance:
.venv/bin/python research/photorand-validation/scripts/summarize.py
```

The raw timing field `total_analysis_seconds` in the four oldest fixture records is inconsistent with their per-configuration timings. It is retained with `total_analysis_seconds_valid: false` and an explanation. Use the per-configuration timing fields and separate fresh API timing records with their single-run/cache/hardware limitations. Statistical tests measure the stated sample only; neither balanced output nor high marginal entropy demonstrates adversarial unpredictability.

## Historical baseline versus the hardening branch

The published measurements and defect-characterization logs describe revision `896043ca8bcd2204582c4fae673ba9e030f00e02`. The `codex/security-hardening` branch now changes some of those behaviors. Keep this study as historical evidence: do not overwrite its original hashes/results by rerunning current code and labeling it the baseline. In particular, its intentionally defect-reproducing characterization tests are expected to fail after the corresponding fixes. Current progress is in [HARDENING.md](../../HARDENING.md).

To inspect the historical Python implementation without changing branches or writing to the NAS, export only baseline source into an ignored local directory:

```bash
mkdir -p research/photorand-validation/cache/baseline-source
git archive 896043ca8bcd2204582c4fae673ba9e030f00e02 src | tar -x -C research/photorand-validation/cache/baseline-source
PYTHONPATH="$PWD/research/photorand-validation/cache/baseline-source/src" .venv/bin/python -m pytest research/photorand-validation/scripts/test_implementation_review.py -q
```

This targets the original implementation with current research tests and the existing environment; the separate cached cryptography-46 environment is still needed for the recorded legacy variant. It does not create new captures, rerun the archive inventory, or certify source entropy.
