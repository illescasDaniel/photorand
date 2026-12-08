# PhotoRand 2 secure generation

> **Amended 2026-12-08.** The secure engine's fixed XOR mask was replaced by a SHAKE256 combiner of the camera digest, fresh OS bytes and a per-read nonce, because a fixed mask cancels between reads. Current contract: [docs/entropy-expansion.md](../../docs/entropy-expansion.md).

## Metadata

- **Feature:** OS-backed generation with a camera supplement; explicit reproducible research mode; assessed RAW ingestion and bounded output.
- **System design:** [design/security-hardening/DESIGN.md](../../design/security-hardening/DESIGN.md). **Design approved** 2026-12-06 (chat).
- **Design decisions approved:** 2026-12-06, standing authorization to resolve details independently.
- **Spec approved:** 2026-12-06 under the user's explicit “all approved, be independent” instruction. This overrides the skill's per-stage approval stops; implementation and independent grading remain required.
- **Baseline:** [full report](../../research/photorand-validation/REPORT.md). Historical evidence is preserved.

## Design decisions

### Success criteria

Default byte generation obtains fresh OS bytes on every nonempty call. Knowing the exact camera digest and all persistent engine fields cannot reproduce output without OS bytes under the stated independent-OS assumption. There is no camera-only fallback. All C1–C9 defects have correctness tests or explicit research limitations. Deterministic replay is a separately named class.

### Failure handling

Invalid arguments raise TypeError/ValueError before output or expensive allocation. SourceError (ValueError) rejects unsupported/grossly unusable sources. RandomnessError (RuntimeError) reports OS/mask failure without output; a later independent request may retry. StreamError (RuntimeError) permanently disables a deterministic instance on fork, exhaustion or uncertain backend state. CLI errors are nonzero and concise. Existing files are never replaced; failed writes can leave a partial newly created owner-private file.

### Performance & resource budget

16 MiB per byte draw, 4096 decimal digits, 4096 characters/string, 4096 alphabet characters and 100000 batch/CLI items. CLI conservatively checks a 64 MiB serialized-output budget before decoding and checks actual UTF-8 bytes before publishing. Integer rejection is capped at 128 attempts; failure returns no candidate. Decode accepts regular files up to 512 MiB and arrays up to 100 million pixels. These are allocation ceilings, not decoder sandboxing or latency guarantees. RAW decode/copy remains whole-frame; this library is not a hostile-upload service. No network or disk persistence is part of generation.

### Trust boundary

Untrusted paths, decoded arrays/metadata and arguments are validated. High-level extraction accepts a nonempty unsigned 16-bit, two-dimensional, flat, 2×2 RGBG Bayer representation only. The OS randomness service, Python process and maintained cryptographic implementation are trusted. Camera context is fixed before OS acquisition and never selected from current secret OS bytes. Caller-supplied Python subclasses/monkeypatches are trusted application code, not an adversarial API boundary. No writes to /mnt or source folders are permitted in this task.

### Compatibility & rollout

Prepare version 2.0.0 locally; do not publish, push or commit. `salt` is removed with a migration error; use DeterministicPhotoRandEngine for replay. Camera research profile remains byte-for-byte compatible with the original full-array grid64/low-four-bit/SHA3-512 digest on supported inputs. Deterministic expansion deliberately changes to a versioned derivation and is not v1 replay. Low-level raw-array/sampler/hash research access remains available and does not imply assessment. cryptography >=50.0.2 is required for the IETF 32/96 contract.

## Triggers & routing

- **Entry:** PhotoRandSeed(path), PhotoRandEngine(path_or_seed), DeterministicPhotoRandEngine(path_or_seed), existing extract/generate CLI commands.
- **Exit:** camera digest, fresh OS-backed values, or explicitly reproducible research values; errors publish no successful value.

## Interfaces & contracts

`PhotoRandSeed` retains an immutable SourceAssessment containing profile `photorand/raw-full-grid64-lsb4-v1`, SHA256 of file bytes, sample count, constant low-bit planes, sampled clipping fraction and RAW metadata. Metadata includes dimensions, dtype, visible rectangle, CFA, black/white levels and rawpy/LibRaw versions. Exposure/ISO/model/temperature/compression remain unknown when unavailable through the decoder. Caller-provided previous assessments support explicit fingerprint comparison, with no global registry. File identity/size/mtime are checked around hashing and decode using one open file handle. Gross failure means an empty or wholly constant sampled low-nibble pool, not a min-entropy decision. Fixed planes/clipping are warnings, not certified RCT/APT tests.

`PhotoRandEngine(source)` snapshots exactly 64 digest bytes at construction. For n>0, compute SHAKE256(`b"PhotoRand/v2/secure-mask\0" || len(C).to_bytes(8,"big") || C`).digest(n), then obtain exactly n bytes from os.urandom, then XOR. Wrong type/length or exceptions fail closed. No OS bytes, secret key or keystream are retained on the instance. n=0 returns empty without an OS call. No deterministic concatenation across secure request boundaries is promised.

`DeterministicPhotoRandEngine(source)` derives 44 bytes with SHAKE256(`b"PhotoRand/v2/deterministic-chacha20\0" || len(C).to_bytes(8,"big") || C`).digest(44). First 32 bytes are key; next 12 are nonce. The cipher parameter is four zero counter bytes followed by that nonce. Budget is 2**32 * 64 bytes; every consumed byte counts, including rejected candidates. Access is serialized with a lock. Check PID before taking the lock, so a forked child rejects even if a lock was inherited held. Any over-budget request, completed budget or backend failure permanently disables subsequent reads. Invalid request sizes do not advance state. Zero reads are allowed on a live instance only.

Conversion methods share integer/float/alphabet validation. Integer ranges are inclusive, use (size-1).bit_length with rejection, and singleton ranges require no draw. Floats use 53 bits and finite half-open scaling; equal bounds preserve the existing constant result. Strings map a uniform integer to unique alphabet positions, subject to resource limits. Uniformity is conditional on uniform input and successful acceptance, not a physical entropy claim. `generate_batch` caps count and validates a callable; arbitrary user callbacks remain trusted application code.

CLI defaults to the secure engine. --deterministic selects the named research engine and emits a stderr warning. Named alphabets include all/ascii, alpha, alphanumeric, numeric and hex. Decimal formatting uses bounded chunks without changing sys.set_int_max_str_digits. Parsing still respects the interpreter's existing decimal-input guard. Secure secrets without a camera are better served directly by Python secrets.

## Data & migration

No database, persisted state, source-directory sidecars or hidden duplicate registry. Immutable assessment values can be compared explicitly by the caller. Camera profile and stream derivation are versioned; any later incompatible change requires a new profile/domain. Old evidence uses the frozen v1 source instructions. Update README, security guidance, examples, migration notes, package metadata and post-hardening evidence together.

## Acceptance criteria

### Scenario: secure bytes use fresh independent OS input

**Given** a known digest and fake OS service **When** successive nonempty reads occur **Then** each invokes the service after fixing the mask, returns the specified XOR, and retains no OS bytes or cipher state.

### Scenario: invalid requests and budgets (F1)

**Given** negative, boolean, noninteger or oversized sizes/counts, reversed/nonfinite bounds or excessive CLI output **When** called **Then** rejection precedes decoding, OS acquisition and allocation where applicable; no output destination is created.

### Scenario: unsupported or malformed RAW (F2)

**Given** a missing, malformed, changing, oversized, signed, linear/component or unsupported-CFA source **When** high-level ingestion runs **Then** it rejects cleanly without a digest or output file.

### Scenario: gross source failure (F3)

**Given** empty or constant sampled low nibbles **When** assessed **Then** SourceError rejects it; deterministic synthetic noise may pass and is never claimed physical entropy.

### Scenario: OS or mask failure (F4)

**Given** a failing mask or OS service returning an error/short/wrong-type result **When** secure generation runs **Then** RandomnessError returns no output or fallback; mask failure never calls the OS, and a later healthy request can succeed.

### Scenario: deterministic replay and complete digest derivation

**Given** the same known digest **When** fresh deterministic engines read split/whole streams **Then** bytes replay under the specified domain and IETF contract; changing the last digest byte affects output, and a recorded golden vector matches.

### Scenario: fork and exhausted deterministic stream (F5)

**Given** an inherited locked object or an exhausted/over-budget stream **When** it is read **Then** StreamError is raised without acquiring the inherited lock or wrapping the counter; the object stays unusable.

### Scenario: unsupported backend or failed cipher (F6)

**Given** a pre-50.0.2 backend or a cipher update failure **When** deterministic generation runs **Then** it rejects the contract or disables the stream with no fallback and no later output.

### Scenario: exclusive destination creation (F7)

**Given** existing input/output aliases, hardlinks, symlinks or a raced destination **When** CLI publication runs **Then** existing bytes remain unchanged and the command fails nonzero.

### Scenario: filesystem write failure (F8)

**Given** an output write error **When** CLI publication runs **Then** no successful stdout value is emitted, the exit is nonzero, and at most a partial newly created owner-private file remains.

### Scenario: representation diagnostics and explicit reuse

**Given** an accepted real Bayer file **When** read twice and compared **Then** its original digest is preserved, metadata/diagnostics are retained, fingerprints identify repetition, and secure generation still draws fresh OS bytes. No positive entropy budget is inferred.

### Scenario: deterministic concurrent reads

**Given** one deterministic stream **When** threads read fixed-size chunks **Then** completed chunks match the serial stream partition with no state races. Concurrent ordering is unspecified.

### Scenario: value conversion correctness

**Given** controlled byte candidates **When** generating integer endpoints/rejections, alphabet indices and finite/adjacent/extreme floats **Then** accepted integers/indices are unbiased under uniform input, alphabets have unique positions and float results respect bounds.

### Scenario: explicit CLI migration and bounded decimal output

**Given** a CLI or v1 salt caller **When** selecting a mode or formatting a large supported integer **Then** default uses OS-backed generation, deterministic use warns, salt raises a migration error, and the process decimal limit remains unchanged.

## Out of scope

Formal NIST/FIPS certification; a camera min-entropy lower bound; a guarantee against malicious native RAW decoders; repair of a compromised OS/process; Python secure erasure; PRNG replacement advice; hidden persistent freshness tracking; rewriting historical results; website edits; proposal/submission text; commits, pushes or releases. Controlled physical-source captures remain a user acquisition requirement, not a software hardening promise.
