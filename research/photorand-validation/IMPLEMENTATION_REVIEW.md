---
id: DOC-023
title: v1 implementation review
summary: Review of the v1 code: counter/salt/replay/fork defects, biased charsets, overwrite and float bugs (fixed in v2)
type: explanation
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-003
---
# PhotoRand implementation and security review

> **Superseded on 2026-12-08 by DOC-003.** This review describes the v1 code. The defects it lists were fixed in v2; the current generation contracts are in ([DOC-003](../../docs/entropy-expansion.md)). Kept unchanged below as historical evidence.

Reviewed revision: `896043ca8bcd2204582c4fae673ba9e030f00e02` (version1.1.0), 2026-12-05. Production source, original tests, examples and existing documentation were read before writing research tests. Production behavior was preserved. All experimental inputs in this document's new behavior tests are **synthetic**, except where an original test explicitly loads a repository RAW. No synthetic result demonstrates physical entropy.

## What the actual pipeline does

The diagram source is [architecture.mmd](architecture.mmd). Its text equivalent is: stored RAW → LibRaw unpack via rawpy → copy decoded full sensor array → fixed grid → low-four-bit mask → one byte per selected symbol → SHA3-512 → retained seed → either direct conversion or optional session hash → ChaCha20 encryption of zero bytes → stream conversion methods. There is no source quality gate, duplicate detector, operating-system entropy input, reseeding or key evolution in that path.

| Stage | Actual behavior and source | Consequence |
| --- | --- | --- |
| Ingest | [`ingest.py:22`](../../src/photorand/low_level/ingest.py#L22) checks exists/file, then `rawpy.imread` and `raw.raw_image.copy()`; decoder exceptions become `ValueError`. | The copy survives closing rawpy correctly. Errors for missing files/directories are distinct. RAW decoding success is not a source-health assessment. |
| Decoder data | [`ingest.py:29`](../../src/photorand/low_level/ingest.py#L29) does not call `postprocess()`. | Avoids that later development pipeline, but does not undo camera processing, compression, unpack-time reconstruction, or unknown format transformations. `raw_image` includes margins and can be three-dimensional for some formats; the code does not validate Bayer/2D shape. See [rawpy API](https://letmaik.github.io/rawpy/api/rawpy.RawPy.html#rawpy.RawPy.raw_image) and [LibRaw unpack/API notes](https://www.libraw.org/docs/API-notes.html). |
| Metadata | Only the array is returned; black levels, white levels, CFA, bit depth, compression and settings are discarded. | No saturation, optical-black, precision-loss, color-channel or camera-model validation influences extraction. A uint16 container does not establish16 effective ADC bits. |
| Grid | [`sample.py:20`](../../src/photorand/low_level/sample.py#L20): `[::64, ::64]`, origin(0,0), full array. | `ceil(height/64)*ceil(width/64)` values for a 2D array; **one position in each64×64 grid cell**, approximately1/4096 pixels, not1/64 of all pixels. On a2×2 Bayer array every chosen position has the same CFA phase. Physical separation does not prove independence. Margins may be selected. |
| Low bits and encoding | [`sample.py:24`](../../src/photorand/low_level/sample.py#L24): `&0x0F`, uint8 cast, C-order flatten. | Values0..15: four upper bits of every output byte are zero. Nibbles are **not bit-packed**. `N` output bytes carry at most4N bits even before considering dependence and predictability. Keeping one nibble per byte is a valid deterministic encoding, but the log's byte count is not an entropy count. |
| Conditioning | [`hash.py`](../../src/photorand/low_level/hash.py): `hashlib.sha3_512(pool).digest()`. | A64-byte digest, not a measured512-bit entropy claim. The same pool gives the same seed. Empty, constant and predictable pools are accepted. |
| Seed object | [`seed.py:24`](../../src/photorand/high_level/seed.py#L24) stores `_raw_seed`; `to_bytes()` exposes it. | Conversions do not gather new entropy or advance state. Repeated dice rolls on one seed repeat exactly. |
| Session salting | [`csprng.py:15`](../../src/photorand/low_level/csprng.py#L15): SHA3-512(seed + decimal wall-clock nanoseconds + decimal PID). Engine/CLI defaultTrue; standalone `expand_entropy_chacha20` defaultFalse. | Time/PID can diversify sessions. They are not independent secret random inputs or a uniqueness guarantee. Salt mode accepts even an empty seed. Concatenation is not length-delimited; timestamps/PIDs are not recorded for exact salted replay. |
| Cipher initialization | [`csprng.py:29`](../../src/photorand/low_level/csprng.py#L29): first32 bytes key, bytes32:48 passed as16-byte cipher parameter. | Unsalted bytes48 onward do not affect the cipher. Salted mode incorporates all original seed bytes in the session hash, then ignores that hash's final16 bytes. The counter/nonce split is version-dependent; details below. |
| Stream | [`engine.py:35`](../../src/photorand/high_level/engine.py#L35) retains cipher context and seed, encrypts requested zero bytes, never rotates/reseeds. | Calls continue a single stream. Standalone expansion constructs a new context every call and repeats the same prefix for the same unsalted seed. Entire zero-payload and output buffers are allocated, so memory is proportional to request size. |
| CLI output | [`extract.py:37`](../../src/photorand/cli/extract.py#L37), [`generate.py:81`](../../src/photorand/cli/generate.py#L81) use ordinary write/truncate opens after extraction. | `--out` can overwrite the input path. No atomic/exclusive-write or restrictive file-permission policy is provided. Generated bytes are hexadecimal text; extract `--binary --out` writes the complete digest, regardless of selected display conversion. |

## ChaCha20 contract: important version dependence

`pyproject.toml` permits `cryptography>=46.0.0` without an upper bound. The baseline environment installed51.0.1. A separate local virtual environment tested the minimum46.0.0; the original environment was preserved.

| Property | cryptography46.0.0 | cryptography51.0.1 |
| --- | --- | --- |
| Backend measured | OpenSSL3.5.3 (2025-09-16) | OpenSSL4.1.1 (2026-12-01) |
|16-byte parameter |8-byte little-endian counter +8-byte nonce |4-byte little-endian counter +12-byte nonce |
| Documented stream domain |64-bit block counter,64-byte blocks |32-bit block counter,64-byte blocks |
| Remaining bytes before first wrap, initialcounter`c` | `(2^64-c)*64` mathematically | `(2^32-c)*64`, enforced by library |
| Measured at initial low32counter`0xffffffff` |64 bytes followed by more bytes accepted; counter carries into next word |64 bytes accepted, next byte raises`ValueError`;65-byte single request also raises |
| Measured at complete64-bit counter`0xffffffffffffffff` | Second block repeats counterzero output for the same key/nonce | Legacy-only test skipped because its contract does not apply |

The contract changed in [cryptography49.0.0](https://cryptography.io/en/latest/changelog/#v49-0-0), dated2026-06-12. Verify against [version46 documentation](https://cryptography.io/en/46.0.0/hazmat/primitives/symmetric-encryption/#cryptography.hazmat.primitives.ciphers.algorithms.ChaCha20) and [exact51.0.1 documentation source](https://github.com/pyca/cryptography/blob/51.0.1/docs/hazmat/primitives/symmetric-encryption.rst). [RFC8439§2.3](https://www.rfc-editor.org/rfc/rfc8439#section-2.3) specifies the32/96 state layout.

PhotoRand takes the initial counter from the digest instead of initializing it to zero. On51 this means its limit can be much less than256GiB; an adversarial direct seed can leave only64 bytes. There is no PhotoRand byte budget, reseed policy or graceful exhaustion handling. On46 it has no guard against eventual counter wrap. The first blocks agree across versions because identical16-byte parameters produce the same initial16-word ChaCha state; differences emerge at the32-bit counter carry boundary. A short golden-output test alone cannot distinguish the contracts.

Both environments passed the RFC8439§2.3.2 published64-byte block vector through the **actual PhotoRand expander**. This verifies primitive wiring at that vector, not seed unpredictability or every possible implementation state.

Measured vectors and environment information: [chacha-version-46.json](results/chacha-version-46.json), [chacha-version-51.json](results/chacha-version-51.json). These contain only known synthetic seeds. A256-bit key does not establish512-bit cryptographic security; seed entropy, derivation and adversarial knowledge remain limiting factors. Secret nonce/counter bits may complicate a particular attack, but are not a justification for a512-bit strength claim.

## Correct mechanics and their assumptions

1. **Bounded engine integers.** [`engine.py:102`](../../src/photorand/high_level/engine.py#L102) masks a uniform candidate to `range_size.bit_length()` bits and rejects candidates≥range_size. Conditional on fresh uniformly distributed candidate bits, every accepted integer has equal probability. Exhaustive enumeration of256 controlled input bytes confirms32 accepted preimages per outcome for a six-outcome example, including a forced rejected draw. The algorithm avoids modulo bias; it cannot repair a predictable or biased source. Powers of two and singleton ranges unnecessarily reject half the draws because `range_size.bit_length()` is one larger than necessary in those cases. This is inefficiency, not bias.
2. **Bounded seed integers.** [`seed.py:82`](../../src/photorand/high_level/seed.py#L82) accepts integers below `2^512-(2^512 mod range_size)` then takes a remainder. This is uniform **conditional on acceptance and a uniform512-bit seed**, not unconditional proof of fair physical dice. The same rejected seed always raises again. Ranges larger than2^512 always reject. Rejection can approach1/2 for range sizes just above2^511; calling it astronomically unlikely only holds for much smaller ranges.
3. **Unscaled floats.** [`engine.py:181`](../../src/photorand/high_level/engine.py#L181), [`seed.py:115`](../../src/photorand/high_level/seed.py#L115) take53 bits then multiply by2^-53. This is exact binary64 arithmetic on the53-bit dyadic lattice, with0 included and1 excluded, conditional on uniform input bits. It is not a uniform draw from all real numbers.
4. **Strings.** For a distinct-character alphabet and uniform bounded integer, selecting one integer in `[0,base^length)` and base-converting gives uniform strings (least-significant digit first merely defines the ordering). Duplicated alphabet characters weight the visible symbols; no uniqueness check exists. Very large requested lengths build large integers and buffers.
5. **Booleans.** One low bit of a byte is used. It is fair under the same uniform-input assumption; this conversion creates no new entropy.

## Confirmed practical defects and limitations

Severity below is a review priority, not a CVSS score. Tests deliberately **pass when the baseline reproduces a flaw**. Passing this suite means its observations were reproduced, not that those flaws were fixed.

| ID / priority | Reproduction / observed behavior | Location and proposed next action |
| --- | --- | --- |
| C1 High, security-related CLI | `--charset alpha` enumerates `a,l,p,h,a`; `--charset ascii` enumerates `a,s,c,i,i`. Five equiprobable accepted indices therefore give2/5 to`a` or`i`, respectively. | [`generate.py:57`](../../src/photorand/cli/generate.py#L57) passes aliases as literal custom alphabets to [`engine.py:143`](../../src/photorand/high_level/engine.py#L143). Map aliases explicitly to intended alphabets, document exact character sets, and cover the real engine in CLI tests. |
| C2 High, safety of local data | `extract hex --from input.ARW --out input.ARW` overwrites that path after extraction; verified only using a synthetic stand-in file and mocked extraction in repository test temp storage. | [`extract.py:42`](../../src/photorand/cli/extract.py#L42); same write pattern in generate. Reject paths referring to the input (including aliases/hardlinks) before writing; make overwrite semantics explicit. No user RAW was overwritten during this investigation. |
| C3 High, unsupported security claim | Constant/zero/saturated/empty synthetic arrays all produce a64-byte seed; same input+same salt repeats stream; retained unsalted seed reconstructs past and future; a fork duplicates both salted and unsalted engines. | No health/reuse/reseed mechanisms anywhere in the pipeline. Correct claims first; design source health and state-lifecycle policies before offering security-sensitive use. Statistical-looking output does not detect these cases. |
| C4 Medium, finite stream/version contract | Near the32-bit counter boundary,46 accepts while51 raises.46 wraps full64-bit counter without a PhotoRand check. | [`csprng.py:30`](../../src/photorand/low_level/csprng.py#L30). Explicitly specify supported variant/dependency range, zero initialcounter, output budget, and exhaustion behavior. Keep versioned regression vectors. |
| C5 Medium, bounds contract | Both float-range methods yield`2.0` for input factor`1-2^-53` and declared range`[1.0,2.0)`. With finite`[-1e308,1e308]`, factor0.5 yields`inf`;NaN bounds pass validation. | [`engine.py:199`](../../src/photorand/high_level/engine.py#L199), [`seed.py:135`](../../src/photorand/high_level/seed.py#L135). Define finite range semantics, guard overflow, and handle rounding at the upper endpoint. |
| C6 Low, validation | `next_bytes(-1)==b''`;`next_int(-1)==0`; standalone expansion of negative length returns empty; negative batchcount returns`[]`. Negative gridspacing reverses the array, zero raises NumPy error. | Public input validation is inconsistent. Reject invalid lengths/types/strides explicitly; preserve documented zero-length behavior if intended. |
| C7 Low, CLI errors | A valid initialization followed by`generate int-range --min10 --max1` raises uncaught`ValueError`; errors in conversion/file output lie outside the initialization try-block. | [`generate.py:63`](../../src/photorand/cli/generate.py#L63), extract likewise. Validate arguments before expensive RAW decoding; provide concise errors and nonzero exit codes. |
| C8 Low, examples | README `generate_batch(...,count=5,...)` raises`TypeError` because API requires`n`. `examples/cli_example.sh` and expansion-doc example use obsolete positional CLI syntax. | Update examples after behavior choices are resolved; exercise documented commands in integration checks. |
| C9 Architectural, evidence needed | No validation of dimensionality, integerdtype, CFA phase, active area, black/saturation levels, provenance or repeated source. | Broader rawpy format support is not demonstrated by four fixture files. Add format-specific preconditions or document supported sensor representations. |

No production changes are proposed merely to improve entropy statistics. Grid/LSB defaults should only change after controlled evidence, not because a chosen result looks favorable.

## Security properties actually supported

**Output-only prediction:** ChaCha20 provides a credible computational pseudorandom expansion assumption when its key has sufficient secret unpredictability, its variant limits are respected, and the attacker does not learn state. This is an assumption-based security argument; a few passing statistical tests are not a proof.

**Prediction resistance after state compromise:** absent. There is no fresh entropy collection or reseed at all after initialization. An attacker knowing current key/state can compute future stream. This is different from the output-only property above. [NIST SP800-90A Rev1](https://csrc.nist.gov/pubs/sp/800/90/a/r1/final) distinguishes DRBG state and reseeding properties; PhotoRand does not instantiate one of that publication's specified DRBGs.

**Backtracking resistance after full state compromise:** absent. A fixed ChaCha key can generate earlier counter blocks. Unsalted mode additionally retains the entire seed on the Python object, making a replay trivial; the research test reconstructs117 previous and93 future bytes from `engine.seed.to_bytes()`. In salted mode, possession of full cipher key/state still permits earlier block computation; learning the base seed alone requires knowing or recovering time/PID to reproduce the salted session. Output disclosure alone must not be conflated with full-state disclosure.

**Recovery after compromise:** absent without external intervention and fresh secret entropy. Reinitializing from the same known image plus guessable time/PID has no documented security recovery guarantee.

**Fork safety:** absent. A process fork after engine initialization clones the stream position; parent and child produce identical next64 bytes in tests even when the engine originally used default salting. Salting at initialization does not reseed a cloned context.

**Persistence:** no explicit save/load state or duplicate-state protection. Restarting unsalted from the same RAW restarts the stream. The seed object remains in memory and exposes conversions; there is no erasure/zeroization policy. Python immutable copies make erasure claims particularly inappropriate without a separately designed lifecycle.

## What existing tests establish

The baseline original suite is reported in the [experiment notes](EXPERIMENT_NOTES.md) and its raw results. All original test files were reviewed. Their strongest evidence is reproducible RAW→digest fixtures, public API shapes/ranges and deterministic stream continuity. They do not measure sensor entropy.

| Original test area | Actually established | Material gaps |
| --- | --- | --- |
| `low_level/test_ingest.py` | One real array exists, is2D and nonempty; missing/directory/non-RAW errors. | Compression/processing provenance, metadata checks, varied cameras/formats, malformed/truncated decoder resilience. |
| `low_level/test_sample.py` | Bytes type, samplecount at stride10, repeatability. | Exact sampled coordinates/values, nibbles vs packed bits beyond comments, CFA effects, bias, correlations, invalidparameters. |
| `low_level/test_hash.py` |64-byte length; determinism; one-byte input change changes digest. | The so-called avalanche test only asserts inequality, not approximate half-bit changes; neither property establishes source entropy or uniformly random digest distribution. |
| `low_level/test_generate.py` |64-byte real output, same-image repeatability, custom callback pipeline. | No source-health, repeated-input, adversarial-source, min-entropy or freshness checks. |
| `low_level/test_csprng.py` |Length/type, same/different seed behavior, salted differs from unsalted, prefix relation, minimumlength unsalted, broad bytevalue/mean sanity on a public synthetic seed. | Published vectors, salted emptyseed behavior, ignoredseedtail, counter layout/exhaustion, statecompromise/fork/reseed properties. Broad byte sanity explicitly runs a known deterministic seed. |
| `high_level/test_seed.py` |Conversion shapes and ordinary ranges on one RAW. | Independent draws, rejected seeds, giant ranges, boundaryfloats, public-image threat. Ten repeated rangechecks on the same seed are not ten independent trials. |
| `high_level/test_engine.py` |Basic API types/ranges and stream changes with wall-clock salting; several alphabets; both booleans appear in100 draws. | Exhaustive rejection branches, outputbounds at binary64 edges, duplicatealphabets, fork/statecompromise, bytebudget, salting uniqueness under clock control. |
| `cli/test_main.py` |Parser/routing and text/binary file formatting with both seed and engine classes mocked. | It mocks `next_string` as`'a'*length`, so its alpha test passes even when the real CLI alphabet is wrong. The helper swallows`SystemExit`, reducing exit-status coverage. |
| `cli/test_generate_integration.py` |Golden extracted integer/remainder for four named RAW files; types/shapes and basic ranges; deterministic and wall-clock-diversified runs. | Digest fixtures depend on decoder normalization versions. Some float assertions allow max despite documented exclusion. Comments describing different-session equality as statistically impossible are unsupported: identical salt can deterministically repeat the stream. |

The noise-visualization example normalizes a center **full-value patch**, not fourLSBs or an identified noise component. It saves each frame after independently mapping its minimum/maximum to8-bit display intensity, then differences those8-bit maps. Its heatmap therefore includes scene variation, CFA structure, scaling and quantization; it does not isolate a quantum or stochastic noise floor. Importing that example also executes writes immediately. It was inspected as code rather than imported or run against source assets.

## Reproduce the review evidence

From repository root, after the documented research environment is installed:

```bash
PYTHONPATH=src .venv/bin/python -m pytest -q research/photorand-validation/scripts/test_implementation_review.py --basetemp=research/photorand-validation/tmp/implementation-51 --junitxml=research/photorand-validation/results/implementation-tests-51.xml
PYTHONPATH=src .venv/bin/python research/photorand-validation/scripts/probe_chacha_versions.py > research/photorand-validation/results/chacha-version-51.json
```

The local optional minimum-version comparison (uses`uv`; caches and environments stay under the research directory):

```bash
UV_CACHE_DIR="$PWD/research/photorand-validation/cache/uv" uv venv --python .venv/bin/python research/photorand-validation/cache/cryptography46-venv
UV_CACHE_DIR="$PWD/research/photorand-validation/cache/uv" uv pip install --python research/photorand-validation/cache/cryptography46-venv/bin/python cryptography==46.0.0 numpy==2.5.5 rawpy==0.28.0 pytest==9.2.0
PYTHONPATH=src research/photorand-validation/cache/cryptography46-venv/bin/python -m pytest -q research/photorand-validation/scripts/test_implementation_review.py --basetemp=research/photorand-validation/tmp/implementation-46 --junitxml=research/photorand-validation/results/implementation-tests-46.xml
PYTHONPATH=src research/photorand-validation/cache/cryptography46-venv/bin/python research/photorand-validation/scripts/probe_chacha_versions.py > research/photorand-validation/results/chacha-version-46.json
```

Observed: **51.0.1:30 passed,1 skipped** (the legacy-only64-bit wrap case); **46.0.0:31 passed**. See [51 log](results/implementation-tests-51.log), [46 log](results/implementation-tests-46.log) and the correspondingJUnit XML. POSIX fork cases require`os.fork`; they skip on systems without it. These are baseline characterization tests with independent published vectors, exhaustive small-domain checks and controlled adversarial inputs, not an absence-of-bugs guarantee.
