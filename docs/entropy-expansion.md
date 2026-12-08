---
id: DOC-003
title: Random generation contracts
summary: Exact byte derivations of PhotoRandEngine (SHAKE256 combiner of camera digest, OS bytes and nonce; why not XOR) and DeterministicPhotoRandEngine (ChaCha20), budgets, fork and failure behaviour
type: reference
status: current
updated: 2026-12-08
verified: 2026-12-08 52b3e92
covers: [src/photorand/high_level/engine.py, src/photorand/low_level/csprng.py, src/photorand/high_level/_values.py]
related: []
supersedes: [DOC-023]
superseded_by:
---
# Random generation contracts

Version 2 separates OS-backed values from reproducible camera-only expansion. The [historical report](../research/photorand-validation/IMPLEMENTATION_REVIEW.md) describes the version-1 counter, salt, replay and fork defects; those results have not been rewritten.

## Secure default

For the 64-byte camera digest C, fixed at construction, and request length n > 0:

```text
fresh  = os.urandom(32)                                  # new on every read
nonce  = uint64_be(counter) || uint64_be(pid) || uint96_be(time_ns)   # process-wide counter, unique per read
frame(x) = uint64_be(len(x)) || x
output = SHAKE256(b"PhotoRand/v2/secure-combiner\0" || frame(C) || frame(fresh) || frame(nonce)).digest(n)
```

Each nonempty read obtains 32 fresh OS bytes; empty reads return empty and do not call the OS. OS errors, wrong lengths and wrong types fail closed; there is no camera-only fallback. The instance keeps only the digest: no OS seed, key or keystream. A child process after `fork` has a different pid and calls the OS again.

**Why a hash combiner.** Modelling SHAKE256 as a random oracle, the output is unpredictable to anyone who lacks at least one of the two secret inputs:

- OS healthy, photo public: `fresh` carries 256 unknown bits, as with `secrets`.
- OS predictable to the attacker, photo private: C carries the whole-frame entropy measured in [DOC-001](whole-frame-entropy.md), which is credited only for a fresh photo that passed the two-shot health check. The nonce keeps reads distinct even if the OS returns the same bytes every time.
- Both known: output is reproducible. Nothing can help here.

The v2.0 draft XORed a fixed mask SHAKE256(C) into `os.urandom(n)`. That gave exactly uniform output when the OS was healthy, but the mask was the same on every read, so two outputs XORed to the XOR of the OS bytes and the photo cancelled out. With a predictable OS one observed output revealed the mask. The combiner replaces it; the price is that the healthy-OS case now rests on SHAKE256 being a good hash, the same assumption every CSPRNG makes.

Not claimed: protection against an attacker who controls the OS or the Python process, erasure of output buffers, or certification. This is the "robustness" goal studied for generators with input by Dodis et al. (ACM CCS 2013, "Security Analysis of Pseudo-Random Number Generators with Input: /dev/random is not Robust"); PhotoRand does not implement or prove their model.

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
