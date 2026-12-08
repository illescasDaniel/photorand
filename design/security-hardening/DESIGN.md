# PhotoRand security hardening — system design

> **Amended 2026-12-08.** The secure engine's fixed XOR mask was replaced by a SHAKE256 combiner of the camera digest, fresh OS bytes and a per-read nonce, because a fixed mask cancels between reads. Current contract: [docs/entropy-expansion.md](../../docs/entropy-expansion.md).

- **Status:** approved 2026-12-06; implementation and verification in progress.
- **Branch:** `codex/security-hardening`.
- **Baseline:** [full validation report](../../research/photorand-validation/REPORT.md), production revision `896043ca8bcd2204582c4fae673ba9e030f00e02`.
- **Track:** system design with a Python/CLI interface sketch. There is no website or database.
- **Spec:** [implementation spec](../../specs/security-hardening/SPEC.md).
- **Design approved:** 2026-12-06 in chat; user explicitly authorized autonomous SDD decisions and all subsequent stages without manual approval stops.
- **Diagrams:** all three passed Mermaid 11.4.1 rendering with CLI 11.4.2. Offline exports: [main flow](diagrams/main-flow.svg), [components](diagrams/components.svg), [state and concurrency](diagrams/state.svg). See [validation record](diagram-check.txt).

## Summary

Make the default engine rely on fresh operating-system randomness for every byte request, supplementing it with an independently computed camera-derived mask. Put reproducible camera-only expansion in a visibly separate experimental class. Correct the concrete API/CLI defects, source representation assumptions, lifecycle handling, documentation and verification gates identified by the report.

This keeps camera input part of generation while making a public or predictable photograph insufficient to reconstruct secure-mode output. It does not claim that a camera adds a measured number of secret bits, makes the OS stronger, or becomes a certified physical entropy source. For applications needing only ordinary secure randomness, Python `secrets` remains the simpler recommendation.

## Security boundary and construction

### Secure default

For camera context `C` and a request of `n` bytes:

1. Validate the request and assessed camera representation before obtaining output.
2. Compute `M = SHAKE256(domain || encode_length(C) || C).digest(n)`.
3. Obtain exactly `n` fresh bytes `O = os.urandom(n)`. Do not cache them on the engine.
4. Return `R = O XOR M`, byte for byte. Fail without output if the OS call, mask generation or length check fails.

`domain` is a fixed versioned tag, `b"PhotoRand/v2/secure-mask\x00"`; the exact encoding is fixed in the spec. `C` is the 64-byte camera digest computed before generation. No time, PID, user salt, mutable request counter or clock resolution is credited as secret entropy. Reusing the public mask is safe under the OS assumption; secure-mode calls do not promise deterministic concatenation across different request boundaries.

**Reasoning, not a certification claim:** for a fixed adversary-known `C`, XOR with a known mask is a bijection. If `O` is uniform independent of camera input, `R` is uniform under that same conditional model. With an OS CSPRNG, security inherits the OS computational assumption. Camera bytes must never be selected as a function of secret current OS bytes. The OS is called only after the mask/context is fixed. SHAKE is a standard function, but this particular combiner still requires implementation review and independent grading; FIPS 202 does not validate PhotoRand.

This deliberately avoids implementing another stateful DRBG, relying on time/PID, or claiming a custom reseeding/key-erasure scheme. It consumes one OS byte per output byte. It is not a remedy for a compromised OS randomness source. A leaked Python object reveals its camera context, but contains no retained OS key/seed that can replay prior secure outputs. A live compromised process or retained output buffers remain outside that guarantee; Python does not provide a secure-erasure promise.

### Separate deterministic research engine

`DeterministicPhotoRandEngine(source)` explicitly provides replayable output for research/simulation, never secret generation. It uses a versioned domain-separated derivation that includes the entire camera digest, a documented IETF ChaCha20 key/nonce layout, initial counter zero, and an enforced byte budget before counter exhaustion. The minimum cryptography version will explicitly support the selected contract (`>=50.0.2`, raised after auditing the original proposal), with boundary/vector tests in the supported dependency matrix. The exact KDF bytes and stream identifier belong in the approved spec.

This engine retains deterministic state, serializes access, and rejects use after a process fork before acquiring an inherited lock. Starting a new deterministic engine from the same source intentionally repeats output. There is no prediction/backtracking resistance claim for this mode, even after adding a limit or lock. Secure mode has no Python keystream or lock to clone: each call obtains OS bytes again.

## Camera source policy

Keep the original 64-pixel/four-LSB extraction as a versioned **research profile**, not an optimized or proven entropy extractor. Do not select defaults by maximizing the current sample's statistics.

High-level source ingestion will retain decoded dimensions, visible rectangle, CFA/representation, black/white levels, decoder version and settings when available. Start with an explicit supported two-dimensional unsigned-integer Bayer representation. Reject unknown layouts, including the observed four-component linear DNGs, instead of silently consuming padding or guessing RGB channels. A later linear profile requires documented component semantics and independent evidence. Low-level research access remains available and clearly labeled.

Reject empty, malformed, incompatible and wholly constant sampled inputs. Report clipping, repeated source fingerprints and deterministic bit planes as diagnostics with known limits. Do not turn uncalibrated RCT/APT thresholds into a default NIST health certification. A repeated file may be used for secure-mode generation because fresh OS bytes protect the output; repetition must never be represented as new camera entropy. No hidden persistent database or writes to the source directory are introduced.

This policy detects gross failures and mistakes. It cannot recognize every predictable source, establish a min-entropy bound, or replace controlled capture experiments. Metadata absent from the source stays unknown.

Fingerprint comparison requires caller-provided prior assessments or the research manifest; a stateless extraction call cannot detect every earlier use of a photograph. File-size/decoded-dimension checks also do not sandbox a native decoder. Hostile upload services require separate process isolation, memory/time limits and deployment review; this library does not claim that metadata checks prevent decoder exploits.

## Main flow

```mermaid
sequenceDiagram
    autonumber
    actor U as Python caller or CLI
    participant API as PhotoRand API
    participant RAW as rawpy and source assessment
    participant MASK as Camera mask
    participant OS as os.urandom
    participant DET as Deterministic engine
    participant OUT as Exclusive CLI output
    U->>API: source and requested output operation
    alt F1 invalid argument or resource limit
        API-->>U: ValueError or TypeError before expensive work
    else valid request
        API->>RAW: decode and retain representation metadata
        alt F2 missing malformed or unsupported source
            RAW-->>U: source error without output
        else decoded supported source
            RAW->>RAW: compute profile and gross failure diagnostics
            alt F3 constant or unusable sampled source
                RAW-->>U: source assessment error without output
            else assessed context available
                RAW-->>API: versioned camera digest and assessment
                alt secure default
                    API->>MASK: compute public mask for requested length
                    alt F4 mask or OS bytes unavailable or wrong length
                        API->>OS: request fresh bytes when mask succeeds
                        OS-->>U: generation error with no fallback
                    else both inputs complete
                        API->>OS: request fresh bytes
                        OS-->>API: fresh OS output
                        API->>API: XOR with camera mask
                    end
                else explicit deterministic class
                    API->>DET: request bounded stream bytes
                    alt F5 forked object or exhausted stream budget
                        DET-->>U: explicit error before state advances
                    else F6 unsupported cipher backend contract
                        DET-->>U: backend error with no fallback
                    else deterministic operation valid
                        DET-->>API: replayable experimental bytes
                    end
                end
                opt CLI output file requested after successful generation
                    API->>OUT: create new file with owner permissions
                    alt F7 destination exists or races with another writer
                        OUT-->>U: refuse without changing existing contents
                    else F8 filesystem write failure
                        OUT-->>U: error with possible partial new file
                    else write succeeds
                        OUT-->>U: completed output file
                    end
                end
                API-->>U: bytes or converted values on success only
            end
        end
    end
```

Errors above are logical branches, not fallthrough: no success value is emitted after any failure. CLI arguments and output collisions are validated before decoding; exclusive creation checks the destination again at publication. Source decoding can still fail before a later request. The spec will map each F-number to concrete exception and CLI exit behavior.

## Components

```mermaid
flowchart LR
    classDef added fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef changed fill:#fef9c3,stroke:#a16207,color:#713f12
    classDef removed fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d,stroke-dasharray:5 3
    CLI[CLI and Python API]:::changed --> ASSESS[RAW metadata and source assessment]:::added
    ASSESS --> PROFILE[Versioned camera research profile]:::changed
    PROFILE --> SECURE[PhotoRandEngine secure default]:::changed
    SECURE --> MASK[Domain separated SHAKE camera mask]:::added
    SECURE --> OS[Fresh os.urandom per request]:::added
    MASK --> XOR[Bytewise XOR combiner]:::added
    OS --> XOR
    PROFILE --> DET[DeterministicPhotoRandEngine explicit research]:::added
    DET --> CHACHA[Specified ChaCha20 contract and byte budget]:::changed
    XOR --> VALUES[Validated integer string and float conversions]:::changed
    CHACHA --> VALUES
    VALUES --> OUTPUT[Exclusive owner private CLI files]:::changed
    OLD[Time PID salt and fixed secret stream in default mode]:::removed
    SECURE -. replaces .-> OLD
```

## State and concurrency

No persistence of secure generator keys, byte streams or OS seed material is introduced. Camera assessment/context may live on the object and must not be logged automatically. Secure calls use local buffers and fresh OS requests; an object copied to another process does not cache future output. Deterministic mode has a lock, PID and consumed-byte count; check the PID before taking the lock to avoid deadlock in a forked child. Do not add a persistence or restore interface for its cipher state.

```mermaid
stateDiagram-v2
    [*] --> SourceAssessment
    SourceAssessment --> Rejected: F2 or F3
    SourceAssessment --> SecureReady: secure class
    SecureReady --> SecureReady: validated call obtains fresh OS bytes
    SecureReady --> FailedRequest: F1 or F4
    FailedRequest --> SecureReady: later explicit retry with OS available
    SourceAssessment --> DeterministicReady: explicit experimental class
    DeterministicReady --> DeterministicReady: consume bounded stream
    DeterministicReady --> Unusable: F5 fork or exhaustion
    SourceAssessment --> Rejected: F6 unsupported deterministic backend
    Rejected --> [*]
    Unusable --> [*]
```

## Interface sketch and migration

These are the version-2 interfaces:

```python
from photorand import PhotoRandEngine, DeterministicPhotoRandEngine, PhotoRandSeed

engine = PhotoRandEngine("capture.ARW")  # OS backed, camera supplement
key = engine.next_bytes(32)
password = engine.next_string(24, charset="alphanumeric")

simulation = DeterministicPhotoRandEngine("capture.ARW")
replayable = simulation.next_bytes(1024)  # public source reproduces this

camera = PhotoRandSeed("capture.ARW")
camera.to_bytes()  # camera digest, not a measured 512-bit secret
```

- Treat the secure default and deterministic stream change as a **major-version migration**, 2.0. No release or publish is authorized by this design.
- Remove the ambiguous `salt` parameter in the new major version with an explicit migration error/help. `salt=False` callers move to the named deterministic engine. Default callers get OS-backed results, never a secret seeded solely by a file.
- Keep current CLI command shapes. Default `generate` uses the secure engine; `--deterministic` selects the named research engine and emits an explicit stderr warning. `extract` produces a camera digest and documents its deterministic nature.
- `alpha` means ASCII letters. `ascii`/`all` mean the 94 visible ASCII letters, digits and punctuation. `alphanumeric`, `numeric` and `hex` get explicit documented CLI choices. Custom Python alphabets require unique characters.
- Define finite binary64 ranged-float semantics, including the existing equal-bound constant case; do not promise uniform sampling of every representable float. Integer rejection mapping remains unbiased under uniform input.
- CLI exports refuse all existing destinations, including input aliases, use exclusive creation and owner permissions, and return a nonzero error without a traceback. I/O failure may leave only a partial newly created file; there is no overwrite flag or implied atomic-content guarantee.
- Version camera and deterministic derivation profiles so changes are explicit and reproducibility is not silently claimed across releases.

## Proposed acceptance and resource decisions

Decisions finalized under the user’s autonomous authorization; exact contracts are in the spec:

| Decision | Proposed answer |
|---|---|
| Success | Public/constant camera knowledge cannot replay secure outputs without OS bytes. OS failure produces no output/fallback. Forked secure calls obtain OS data afresh. All C1–C9 findings have regression evidence or explicit source-research limitations. |
| Failures | Validate early, use typed errors and concise CLI failures, refuse unsupported sources and existing destinations. Never fall back to camera-only generation. |
| Resources | Maximum 16 MiB per byte draw, 4096 digits/string/alphabet characters, 100000 batch/CLI items and 64 MiB serialized CLI output. Source limits are 512 MiB and 100 million pixels; native decode remains whole-frame, not sandboxed. Integer rejection stops after 128 attempts. Larger workloads use explicit repeated calls. |
| Trust | Source file/metadata, camera context, arguments, filesystem and deterministic mode are untrusted. OS random service and maintained primitive implementations are security dependencies. Compromise of the OS or live process is outside the secure-output claim. |
| Rollout | Major version with explicit migration, current baseline evidence preserved, no accidental update of historical results, no publish/push without approval. External article edits are proposed text corrections only, not website changes. |

## Full-report remediation map

| Report item | Action and evidence needed |
|---|---|
| C1 biased CLI aliases | Regression-tested immediate fix, explicit alphabet mapping and duplicate custom alphabet rejection. |
| C2 output destroys source | Immediate exclusive creation, input/alias/race tests and private output permissions. |
| C3 source/freshness/compromise claims | Secure OS-backed default, no cached secret stream, explicit deterministic class, source diagnostics and precise claims. Gross-source checks do not certify entropy. |
| C4 cipher variant and exhaustion | Fix one deterministic contract, initial counter zero, enforced limit, published vectors and boundary tests across supported versions. |
| C5 float bounds | Immediate shared finite-range validation and overflow-safe interpolation, endpoint/adjacent-float tests. |
| C6 input/resource validation | Immediate invalid-size/stride checks, then approved resource ceilings and type/boundary tests. |
| C7 CLI failures | Immediate early validation and controlled error reporting, including conversion and write failures. |
| C8 examples | Correct API/CLI syntax and false claims now, test documented commands after the redesigned interfaces are approved. |
| C9 source formats | Metadata assessment and explicit supported representations, rejection of unknown linear layouts, visible/full-array distinctions retained. |
| Source entropy and sampling | Keep all baseline results, collect controlled protocol data, evaluate held-out frames and modes, and refuse a numerical entropy budget until supported. |
| Conditioning/threat model | Document OS-based guarantee and known-camera case, no multiplication of marginal entropy, no quantum-only or 512-bit assurance claim. |
| Testing and maintenance | Regression, vector, failure, fork/thread and real-fixture integration tests; Python/dependency CI matrix, Ruff/type/shell checks, dependency/secret scans, package-content checks and security guidance. Preserve baseline characterization separately from current correctness tests. |
| Further statistical batteries | Optional preregistered output diagnostics for regressions, never a source-entropy or security proof. Keep the existing unfavorable result. |
| Photography blockers | User acquisition of the linked essential and extended protocol, no writes to the NAS or invented captures. Code hardening cannot complete this physical validation. |

## Review and verification plan

The user approved the design and explicitly delegated all subsequent SDD decisions on 2026-12-06. Keep design, spec, architecture, tests and implementation in sync without further approval stops, then obtain a fresh read-only security/code grade. Release readiness requires all quality gates, migration examples, secure-mode failure behavior and reviewed claims to pass. No formal NIST certification, physical entropy lower bound or Python memory-erasure guarantee is promised.

Independent review must examine the combiner's OS/camera independence, masking lengths and failure paths, backend selection, mode boundaries, fork/thread safety, byte exhaustion, secret exposure and denial-of-service limits. The mathematical mask argument does not excuse implementation review.

## Resolved decisions

The user approved the recommended OS-backed default and explicitly delegated later SDD decisions on 2026-12-06. The spec fixes all byte encodings, limits and failure semantics. Additional controlled captures are still required for physical-source claims; no camera entropy credit is assigned by the software.

## Primary references checked for this design

- [Python OS randomness](https://docs.python.org/3/library/os.html#os.urandom) and [secrets](https://docs.python.org/3/library/secrets.html): application security baseline and errors.
- [Python SHAKE interface](https://docs.python.org/3/library/hashlib.html#shake-variable-length-digests), [FIPS 202](https://csrc.nist.gov/pubs/fips/202/final): standardized XOF, not approval of this combiner.
- [RFC 8439](https://www.rfc-editor.org/rfc/rfc8439), [cryptography change record](https://cryptography.io/en/latest/changelog/#v49-0-0): explicit deterministic primitive contract.
- [Full report and primary bibliography](../../research/photorand-validation/REFERENCES.md): source models, NIST constructions and camera limitations.
