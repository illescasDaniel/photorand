# photorand

[![PyPI version](https://img.shields.io/pypi/v/photorand)](https://pypi.org/project/photorand/)

PhotoRand combines a camera-derived digest with fresh operating-system randomness, with a separate reproducible research mode. This checkout prepares **version 2.0.0**; it has not been published. The PyPI badge describes the published package, which may have different behavior.

| Interface | Behavior | Security boundary |
|---|---|---|
| `PhotoRandEngine` | SHAKE256 of the camera digest, 32 fresh `os.urandom` bytes and a per-read nonce, on every read | Unpredictable while either the OS bytes or the RAW stays secret (camera side credited only with a passed `health_reference` check); equals OS security when the photo is public |
| `DeterministicPhotoRandEngine` | Versioned camera-derived IETF ChaCha20 stream | Known input reproduces every byte; research only |
| `PhotoRandSeed` | Assessed RAW → whole frame, full bit depth → SHA3-512; optional two-shot health check | Deterministic 64-byte digest; unpredictable only while the RAW stays private. See the [entropy budget](docs/entropy-extraction.md) |

For ordinary keys, passwords and tokens without a camera, Python [`secrets`](https://docs.python.org/3/library/secrets.html) is simpler. PhotoRand does not claim to improve a healthy OS random source or repair a compromised OS/process. See [security guidance](SECURITY.md), the [whole-frame entropy analysis](docs/whole-frame-entropy.md) and the [docs index](docs/INDEX.md). The [original validation report](research/photorand-validation/REPORT.md) describes the legacy sampler and is kept as history.

## Quick start

Install this checkout in a virtual environment using Python 3.11 or newer:

```bash
python -m pip install -e .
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

The secure engine snapshots the digest before obtaining OS bytes; no OS key or keystream is retained on the instance. Its security argument is a hash combiner: an attacker must know both the OS bytes and the photograph to predict output ([details](docs/entropy-expansion.md)). It is not a certification. Output buffers and a live compromised Python process remain outside that guarantee.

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

`--deterministic` emits a research-mode warning. Generated `bytes` are hexadecimal text; `extract --binary --out new.bin` writes the complete 64-byte digest. `--out` refuses existing paths, including links, and creates owner-private files on POSIX. Write failure may leave a partial newly created file. `alpha` means ASCII letters; `ascii`/`all` mean 94 visible ASCII characters. `alphanumeric`, `numeric` and `hex` are also explicit choices.

## Requirements and limits

High-level ingestion accepts flat unsigned 16-bit, two-dimensional 2×2 RGBG Bayer RAWs. Unknown/component/linear layouts, malformed files and constant frames are rejected. Every pixel of the full array, margins included, is hashed at full bit depth. `--health-reference` (or `health_reference=`) takes a second shot at the same settings and refuses the source unless at least 30% of pixels differ and the discounted estimate reaches 512 bits. Metadata, fingerprints, constant bit planes and clipping are retained as diagnostics. Explicit assessment comparisons can detect file reuse; there is no hidden registry or calibrated NIST health-test claim.

Limits: 16 MiB per byte draw, 4096 decimal digits/string characters/alphabet characters, 100000 batch or CLI items, 64 MiB conservative CLI serialized output, 512 MiB input files and 100 million decoded pixels. A complete RAW is still decoded in native code before dimensions can be checked; these checks do not sandbox hostile files. Applications handling untrusted uploads need separate process isolation and deployment limits.

The deterministic backend requires `cryptography>=50.0.2`, starts the IETF counter at zero, caps the stream at 256 GiB, serializes reads and rejects inherited instances after fork before taking their lock. This prevents accidental lifecycle misuse; it does not make camera-only output secret or provide state-compromise recovery. See [migration from v1](docs/migration-v2.md).

## Evaluation and tests

The [baseline study](research/photorand-validation/SUMMARY.md) analyzed 15 unique RAWs across six models and demonstrated predictable sources, component padding, replay and unsupported security claims. Its unfavorable results remain unchanged. The [controlled Sony dark study](research/photorand-validation/DARK_CAPTURE_REPORT.md) adds237 study frames checked against the real extractor: compressed RAW has one constant sampled low bit and long-exposure NR has two in all eight tested frames per mode. Its controlled NIST sequence is undersized and fails IID permutation tests. No positive adversary-conditional camera entropy bound has been established; further physical work requires a calibrated model and separately budgeted captures.

The whole-frame analysis of the same dark frames is the basis for the current extractor: between consecutive shots 65–99.5% of all 24.3 million pixels change, which leaves 1,800–9,200 credited bits per frame after a 10,000× safety discount, against 512 needed. The NIST SP 800-90B non-IID estimate across all 19 conditions is lower at dark ISO 100, about 777 bits per frame, which still clears 512 ([section 6.4](docs/whole-frame-entropy.md)). Assumptions and limits are in the [entropy budget](docs/entropy-extraction.md). The studies above and below describe the legacy stride-64 four-LSB sampler.

The [saved-sample prediction study](research/photorand-validation/PREDICTABILITY_REPORT.md) measures temporal/spatial prediction and dependence between the four extracted bits. It identifies a one-LSB candidate for future independent testing, without changing production defaults or claiming a source entropy rate.

The [camera security assessment](research/photorand-validation/CAMERA_SECURITY_ASSESSMENT.md) extends this to 1/2/4/6/8 bits. Extra bits can preserve variation at high ISO, but no positive camera-only secret-output allowance is established. Known RAWs reproduce the deterministic output; private-source claims need a physical source model. The [next experimental plan](research/photorand-validation/SOURCE_MODEL_PLAN.md) requires a separately agreed photo budget.

Run the [quality gate](QUALITY.md) after installing development dependencies:

```bash
python -m pip install -e '.[dev]'
bash scripts/quality/checks.sh
```

Tests cover OS failure, exact mixing, independent ChaCha vectors, source representation, fork/thread lifecycle, bounded conversions and non-destructive CLI output. Current work and remaining verification are tracked in [HARDENING.md](HARDENING.md). GitHub workflows are configured; no remote CI result is claimed before an authorized push.

## Project structure

- `src/photorand/`: high-level engines, assessment and low-level research functions.
- `docs/`: [camera extraction](docs/entropy-extraction.md), [generation contracts](docs/entropy-expansion.md) and [migration](docs/migration-v2.md).
- `research/photorand-validation/`: reproducible historical scientific evidence, separate from current correctness tests.
- `tests/`, `examples/`, `scripts/quality/`: regression/integration checks, executable demonstrations and local gates.

MIT license; see [LICENSE](LICENSE).
