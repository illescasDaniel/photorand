---
id: DOC-003
title: Random generation contracts
summary: Exact byte derivations of PhotoRandEngine (camera digest + OS randomness) and DeterministicPhotoRandEngine (ChaCha20), budgets, fork and failure behaviour
type: reference
status: current
updated: 2026-12-08
verified:
covers: [src/photorand/high_level/engine.py, src/photorand/low_level/csprng.py, src/photorand/high_level/_values.py]
related: []
supersedes: [DOC-023]
superseded_by:
---
# Random generation contracts

Version 2 separates OS-backed values from reproducible camera-only expansion. The [historical report](../research/photorand-validation/IMPLEMENTATION_REVIEW.md) describes the version-1 counter, salt, replay and fork defects; those results have not been rewritten.

## Secure default

For the 64-byte camera context C, fixed at construction, and request length n:

```text
mask = SHAKE256(b"PhotoRand/v2/secure-mask\0" || uint64_be(len(C)) || C).digest(n)
fresh = os.urandom(n)
output = fresh XOR mask
```

Mask computation precedes OS acquisition. Each nonempty byte call obtains exactly n fresh OS bytes; empty calls return empty. Mask or OS errors, wrong lengths and wrong types fail closed. No clock/PID input, cached secret seed, cipher state or fallback is used. Known-mask XOR preserves the independent OS security assumption; it does not establish camera entropy or repair a compromised OS. Secure split/whole requests need not produce matching prefixes.

## Deterministic research mode

```text
material = SHAKE256(b"PhotoRand/v2/deterministic-chacha20\0" || uint64_be(len(C)) || C).digest(44)
key = material[:32]
nonce = material[32:44]
cipher_parameter = uint32_le(0) || nonce
```

All 64 digest bytes affect derivation. `cryptography>=50.0.2` supplies the IETF 32-bit counter / 96-bit nonce contract. The initial counter is zero, with 64-byte blocks and a maximum 2**32 * 64 bytes. A lock serializes byte reads; rejected conversion candidates consume bytes too. Forked objects reject before acquiring an inherited lock. Counter exhaustion, an over-budget request or backend error disables the instance. No state export/restore or erasure promise is provided. A new instance from the same source intentionally restarts the stream.

```python
from photorand import DeterministicPhotoRandEngine
research = DeterministicPhotoRandEngine("capture.ARW")  # unsafe for secrets
sample = research.next_bytes(1024)
```

Integer mapping uses exact rejection rather than modulo bias, with at most 128 attempts; a failure emits no candidate. Strings map unique alphabet positions. These statements assume uniform input and successful acceptance. Unit tests use controlled candidates and published/reference vectors, not output appearance as a secrecy argument. Floats use 53 bits in [0,1), finite scaling and upper-endpoint clamping; arbitrary real/representable floats are not promised equiprobable.

For bounds, compatibility and removed salt arguments, see [migration](migration-v2.md). Use Python [secrets](https://docs.python.org/3/library/secrets.html) when a camera interface is unnecessary.
