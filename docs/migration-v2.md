---
id: DOC-004
title: Migrating from PhotoRand 1 to 2
summary: v1 to v2 breaking changes: removed salt, new digest profile, deterministic engine, health reference, CLI output and limits
type: how-to
status: current
updated: 2026-12-09
verified:
covers: [src/photorand/]
related: []
supersedes:
superseded_by:
---
# Migrating from PhotoRand 1 to 2

Version 2.0.0 is a breaking change: the same RAW gives a different digest, and the default engine is no longer reproducible.

| v1 caller/assumption | v2 behavior |
|---|---|
| `PhotoRandEngine(source)` | SHAKE256 combiner of the camera digest and fresh OS bytes per read; no reproducible secure stream |
| `PhotoRandEngine(source, salt=False)` | Raises a migration error; use `DeterministicPhotoRandEngine(source)` for replay |
| `salt=True` or explicit `salt=None` | Raises; time/PID salting is removed |
| `expand_entropy_chacha20(seed, n)` | Versioned deterministic derivation using exactly 64 digest bytes; different stream from v1 |
| Longer/48-byte direct ChaCha seed | Rejected; the v2 camera digest contract is exactly 64 bytes |
| Same RAW → same digest | Still deterministic, but the value changed: the whole frame is hashed (`photorand/raw-full-frame-v2`) instead of a stride-64 low-nibble grid |
| `sample_entropy_grid` as default sampler | Kept as a legacy function; `whole_frame_pool` is the default in `generate_true_random_number` and `PhotoRandSeed` |
| No source health check | Optional `PhotoRandSeed(path, health_reference=second_shot)` / `--health-reference`; refuses sources where too few pixels differ |
| Arbitrary decoded RAW layout | High-level ingestion rejects unsupported linear/component/non-Bayer layouts |
| Constant frame | High-level extraction rejects; constant low-bit planes are reported as diagnostics |
| `--deterministic` | Explicit research engine plus stderr warning; unsafe for secrets |
| Existing `--out` path | Refused, including aliases and races; no overwrite flag |
| Unlimited output | Bounded requests/counts/digits/strings and CLI serialization |

Use the separate class explicitly:

```python
from photorand import DeterministicPhotoRandEngine
replayable = DeterministicPhotoRandEngine("capture.ARW")
```

A version-2 deterministic stream includes the complete digest in a SHAKE256 domain-separated key/nonce derivation, starts the IETF ChaCha20 counter at zero and enforces a finite budget. v1 output is intentionally not reproduced. Historical experiments must use the frozen source instructions in the [research README](../research/photorand-validation/README.md).

Inspect `seed.assessment` for retained metadata and diagnostics; `seed.assessment.repeated_in(previous_assessments)` supports explicit reuse checking. No sidecars or hidden persistent source registry are written. Fingerprints/source paths can be sensitive and should not be logged or shared automatically.

Finite float bounds and unique alphabets are enforced. Equal float bounds preserve the existing constant result; integer bounds are inclusive. Zero byte/string length and zero batch count remain supported. Decimal output uses small chunks instead of changing the interpreter's process-wide integer-string limit. Integer argument parsing continues to respect that guard.

The secure-mode argument assumes an independent functioning OS random service and trusted application code. It does not claim camera entropy, certification, secure erasure or protection while the OS/process is compromised. Use `secrets` directly if you do not need a camera interface.
