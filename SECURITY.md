# Security status

This version-2 checkout implements an OS-backed default and explicitly separate deterministic research mode. It is not a published release or a certified random bit generator. For application secrets without a camera, use Python `secrets` directly.

`PhotoRandEngine` hashes, on every read, the camera digest, 32 fresh `os.urandom` bytes and a unique per-read nonce with SHAKE256 ([exact derivation](docs/entropy-expansion.md)). Output stays unpredictable while either the OS bytes or the RAW photograph stay secret, modelling SHAKE256 as a random oracle. With a healthy OS this equals OS-only security; the photo adds protection only when the OS random source fails and the RAW file is private. There is no camera-only fallback. OS/mask errors or wrong result lengths/types fail without successful output. A later healthy call can retry independently.

The secure object retains a camera digest, not a secret OS seed/key or deterministic keystream. This avoids retained-engine-state replay under the stated model; it does not promise secure erasure, protection of retained output buffers, safety against malicious application code, or recovery while the process/OS remains compromised. Fresh calls after fork obtain OS bytes again; the nonce counter lock is replaced in the child. A private photo keeps output unpredictable if the OS returns predictable bytes; it does not help against an attacker who controls the OS or process.

`DeterministicPhotoRandEngine` and low-level `expand_entropy_chacha20` are for reproducible research only. Known camera input reproduces all output. The versioned full-digest derivation uses IETF ChaCha20, initial counter zero, a 256 GiB budget, serialized reads and fork refusal before lock acquisition. Backend failure/exhaustion disables the instance. These are correctness protections, not prediction/backtracking resistance or secrecy after state disclosure. v1 time/PID salting has been removed.

High-level extraction accepts an explicit Bayer representation, hashes the whole frame and rejects constant frames. An optional two-shot health check refuses a source unless at least 30% of pixels differ from a second shot and the discounted estimate reaches 512 bits; see the [entropy budget](docs/entropy-extraction.md). That budget holds only while the RAW file stays private, was measured on one camera, and is not a certification; a changed scene also passes the check. Fingerprints, clipping and constant-bit diagnostics are not entropy estimates or calibrated continuous health tests. Repetition comparison is caller-controlled and creates no hidden database. The low-level research sampler/hash still accept synthetic arrays and do not imply source assessment. A 64-byte digest does not establish 512 bits of entropy. See the [baseline report](research/photorand-validation/REPORT.md), which remains historical evidence for v1.

Input file/pixel ceilings do not sandbox LibRaw: native decode may allocate or process data before dimensions are known. Hostile-upload services require separate process isolation, time/memory limits and deployment review. Source metadata and logs may reveal private paths; opt into verbose logging only when appropriate. Keep private captures out of public bug reports.

CLI output refuses existing files, aliases and destination races and uses owner permissions on POSIX. An I/O error can leave a partial newly created file. Windows permission behavior is OS-dependent. CLI resource checks bound serialized output and do not change the process's integer-string guard.

See [HARDENING.md](HARDENING.md), the [implementation spec](specs/security-hardening/SPEC.md) and [migration notes](docs/migration-v2.md) for verified scope and remaining work. Controlled physical-source captures and independent implementation review are separate from a statistical output test.

## Reporting a vulnerability

Contact the maintainer using the project contact in `pyproject.toml`. Include a minimal reproduction, version/environment and impact. Do not put real secrets or private RAWs in public reports. No response-time or certification commitment is implied.
