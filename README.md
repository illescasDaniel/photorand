# photorand

[![PyPI version](https://img.shields.io/pypi/v/photorand)](https://pypi.org/project/photorand/)
[![Quality](https://github.com/illescasDaniel/photorand/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/illescasDaniel/photorand/actions/workflows/ci.yml)

PhotoRand hashes a whole RAW photograph into a 64-byte digest and mixes it with fresh operating-system randomness on every read. A separate deterministic mode replays a photo's output for research.

Version 1 called itself a "True Random Number Generator". Our own measurements did not support that claim, so version 2 changes both the extractor and the claim. It now states how much entropy one camera's frames contain, how that was measured, and where the argument stops.

![PhotoRand v2: whole RAW frame hashed with SHA3-512, then mixed with fresh OS bytes and a per-read nonce by SHAKE256](https://raw.githubusercontent.com/illescasDaniel/photorand/main/docs/figures/architecture-v2.webp)

| Interface | Behavior | Security boundary |
|---|---|---|
| `PhotoRandEngine` | SHAKE256 of the camera digest, 32 fresh `os.urandom` bytes and a per-read nonce, on every read | Never weaker than the OS generator. Stays unpredictable if the OS bytes fail while the RAW stays private (camera side credited only after a passed `health_reference` check) |
| `DeterministicPhotoRandEngine` | Versioned camera-derived IETF ChaCha20 stream | Anyone with the RAW reproduces every byte; research only |
| `PhotoRandSeed` | Assessed RAW → whole frame, full bit depth → SHA3-512; optional two-shot health check | Deterministic digest; unpredictable only while the RAW stays private |

For ordinary keys, passwords and tokens, Python [`secrets`](https://docs.python.org/3/library/secrets.html) is simpler and enough. A healthy OS generator is not improved by a photograph. PhotoRand is defence in depth against an OS generator failure, and a worked example of measuring a physical entropy source.

## Evidence

![Credited bits per frame for 19 dark capture conditions, by two methods, all above 576](https://raw.githubusercontent.com/illescasDaniel/photorand/v2.0.0/docs/figures/whole-frame-bits.png)

Measured on 237 lens-cap RAW frames from one Sony a7C, in 19 capture conditions (ISO 100 to 51200, 1/1000 s to 10 s, compressed RAW, long-exposure noise reduction):

- Between two consecutive shots at identical settings, 65% to 99.5% of the 24.3 million pixels change.
- After a 10,000× safety discount, the weakest condition keeps **about 777 bits per frame** by the NIST SP 800-90B non-IID estimate (ISO 100, 1 s), and **1,832 bits** by a collision bound from two shots (compressed RAW). A full-entropy SHA3-512 digest needs 576 (512 + 64).
- Neighbouring pixels share at most 2.4% of their noise variance in a linear predictor, and frames behave as independent in time.

What this does **not** establish: "true", quantum or certified randomness; a formal SP 800-90B validation; results for any other camera; security once the RAW file is known. The SP 800-90B IID test fails on every condition, and a correlation between same-colour pixels two apart (r ≈ 0.12) has no identified cause. Both are documented and covered by the discount, not explained away.

| Read | For |
|---|---|
| [Whole-frame entropy: method, evidence and limits](https://github.com/illescasDaniel/photorand/blob/v2.0.0/docs/whole-frame-entropy.md) | The full argument, every table, assumptions and open work |
| [Camera frame extraction](https://github.com/illescasDaniel/photorand/blob/v2.0.0/docs/entropy-extraction.md) | Short version: what the code does and the entropy budget |
| [Output generation](https://github.com/illescasDaniel/photorand/blob/v2.0.0/docs/entropy-expansion.md) | The SHAKE256 combiner and the deterministic stream |
| [Results](https://github.com/illescasDaniel/photorand/tree/v2.0.0/research/photorand-validation/results) | `whole-frame-20261208/summary.json`, `whole-frame-90b-all-20261209/` (raw NIST tool output) and `health-replay.json` |
| [Analysis scripts](https://github.com/illescasDaniel/photorand/tree/v2.0.0/research/photorand-validation/scripts) | `whole_frame_entropy.py`, `whole_frame_90b.py`, `health_check_replay.py`, `plot_whole_frame_bits.py` |

The RAW frames are private and not in the repository; the scripts, logs and summaries are. You can run the same measurement on your own camera with two shots at identical settings:

```bash
photorand extract hex --from first.ARW --health-reference second.ARW
```

## Quick start

Requires Python 3.11 or newer.

```bash
python -m pip install "photorand>=2"
```

```python
from photorand import PhotoRandEngine, DeterministicPhotoRandEngine, PhotoRandSeed

camera = PhotoRandSeed("capture.ARW", health_reference="second_shot.ARW")  # reference is optional
print(camera.assessment.metadata, camera.assessment.health)

secure = PhotoRandEngine(camera)
key = secure.next_bytes(32)
password = secure.next_string(24, charset="alphanumeric")
number = secure.next_int_range(1, 6)
values = secure.generate_batch(secure.next_float, n=5)

research = DeterministicPhotoRandEngine(camera)  # reproducible; unsafe for secrets
replayable = research.next_bytes(128)
```

The secure engine snapshots the digest before obtaining OS bytes and keeps no OS key or keystream on the instance. To predict its output an attacker needs both the OS bytes and the photograph. Output buffers and a compromised Python process are outside that guarantee.

## CLI

```bash
photorand generate bytes --from capture.ARW --length 32
photorand generate string --from capture.ARW --charset alphanumeric --length 24
photorand generate int --from capture.ARW --digits 100
photorand generate int-range --from capture.ARW --min 1 --max 6
photorand generate float-range --from capture.ARW --min 0 --max 1
photorand extract hex --from capture.ARW
photorand extract hex --from capture.ARW --health-reference second_shot.ARW
photorand generate bytes --from capture.ARW --length 32 --deterministic
```

`--deterministic` prints a research-mode warning. Generated `bytes` are hexadecimal text; `extract --binary --out new.bin` writes the 64-byte digest. `--out` refuses existing paths, including links, and creates owner-private files on POSIX; a write failure may leave a partial new file. `alpha` means ASCII letters; `ascii` and `all` mean the 94 visible ASCII characters; `alphanumeric`, `numeric` and `hex` are also available.

## Requirements and limits

Input must be a flat unsigned 16-bit, two-dimensional 2×2 RGBG Bayer RAW. Other layouts, malformed files and constant frames are rejected. Every pixel of the full array, margins included, is hashed at full bit depth.

The health check (`--health-reference` or `health_reference=`) compares a second shot at the same settings. It refuses the source unless at least 30% of pixels differ and the discounted collision bound reaches 512 bits. It cannot tell sensor noise from a changed scene: two different photographs pass. Without a reference, nothing is credited and the assessment says so.

Limits: 16 MiB per byte draw; 4,096 decimal digits, string characters or alphabet characters; 100,000 batch or CLI items; 64 MiB of CLI output; 512 MiB input files; 100 million decoded pixels. LibRaw decodes the file in native code before dimensions can be checked, so these limits do not sandbox hostile files.

The deterministic backend requires `cryptography>=50.0.2`, starts the IETF counter at zero, caps the stream at 256 GiB, serializes reads and rejects instances inherited across `fork`. See [security notes](https://github.com/illescasDaniel/photorand/blob/v2.0.0/SECURITY.md) and [migration from v1](https://github.com/illescasDaniel/photorand/blob/v2.0.0/docs/migration-v2.md): the same RAW gives a different digest in v2.

## Tests

204 tests cover OS failure, exact mixing, independent ChaCha20 vectors, the health check, source representation, fork and thread lifecycle, bounded conversions and non-destructive CLI output. CI runs the full gate (Ruff, strict basedpyright, dependency audit, package build, tests) on Python 3.11 to 3.15.

```bash
python -m pip install -e '.[dev]'
bash scripts/quality/checks.sh
```

## History: what version 1 got wrong

Version 1 sampled one pixel in every 64 × 64 block (5,985 of 24.3 million) and kept its four lowest bits. A dark pixel reads "black level ± about one unit", so those four bits are not four coins: the top one was predicted correctly 97% of the time. Compressed RAW fixes one low bit and long-exposure noise reduction fixes two. The NIST runs on that sample were undersized, and no entropy bound followed. It also claimed backtracking resistance it did not have: anyone with the photo could replay every output.

The studies that found this are kept unchanged as history in [`research/photorand-validation`](https://github.com/illescasDaniel/photorand/tree/v2.0.0/research/photorand-validation), starting from the [summary](https://github.com/illescasDaniel/photorand/blob/v2.0.0/research/photorand-validation/SUMMARY.md). They describe the legacy sampler, not the current extractor.

## Project structure

- `src/photorand/`: engines, source assessment and low-level functions.
- `docs/`: method and evidence, generation contracts, migration; [index](https://github.com/illescasDaniel/photorand/blob/v2.0.0/docs/INDEX.md).
- `research/photorand-validation/`: analysis scripts, results and the historical v1 studies.
- `tests/`, `examples/`, `scripts/quality/`: tests, runnable examples and the local quality gate.

MIT license; see [LICENSE](https://github.com/illescasDaniel/photorand/blob/v2.0.0/LICENSE).
