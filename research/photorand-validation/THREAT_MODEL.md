---
id: DOC-022
title: Original threat model (v1)
summary: Threat model written for v1, before OS mixing and the whole-frame extractor
type: explanation
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# PhotoRand threat model

> **Superseded on 2026-12-08 by DOC-001.** This document describes the legacy stride-64, four-low-bit sampler. Its conclusions about camera entropy are replaced by the whole-frame analysis ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

Scope: revision`896043ca8bcd2204582c4fae673ba9e030f00e02`, reviewed2026-12-05. See [implementation review](IMPLEMENTATION_REVIEW.md) for precise source locations and reproduced tests. The security objective is unpredictable secret material for an attacker, which differs from visually complicated images, empirical marginal entropy, or statistically balanced output.

## Assets and trust boundaries

Potential secrets are the exact sampled RAW values, derived digest, salted session digest/key, cipher state and generated application secrets. The scene itself, camera model, settings and algorithms should be assumed public. Source bytes cross a camera/firmware boundary, a storage/backup boundary, and a rawpy/LibRaw decoder boundary before the sampling algorithm sees them. A file can be copied, edited, substituted, publicly shared, or supplied by an adversary. Successful RAW decoding authenticates none of that provenance. Full-state compromise includes Python seed objects and native cipher key/state; output-only observation is a weaker attacker.

The current implementation uses **no OS random input**, source min-entropy lower bound, hardware provenance check, health gate, reseed, key evolution, secure erasure or cross-process clone detection. These are observed design facts, not claims that SHA3 or ChaCha has been broken.

## Adversarial scenarios

| Attacker / failure | What can be concluded now | Confidence and required action |
| --- | --- | --- |
| Knows scene only | Scene knowledge may explain spatial structure, but need not reveal per-capture shot/read/dark-current noise. A single ordinary image cannot separate those from scene and fixed-pattern variation with a defensible lower bound. | High confidence in limitation; physical conditional entropy remains unmeasured. Use controlled repeated captures and sensor/noise models. |
| Knows camera, settings and algorithm | No secrecy should be credited to stride64, low4bits, SHA3 choice or proprietary format. CFA/readout/compression structure may lower effective unpredictability. | High confidence from deterministic code. Validate each source condition before crediting entropy. |
| Has exact RAW or sampled pool | Can recompute the unsalted seed and stream exactly. For salted mode, also needs time/PID, which are neither designed nor measured as secret entropy; observed output provides an offline candidate-check oracle. | High, direct known-input replay tests. A public RAW is not a cryptographic secret seed. |
| Has exact seed digest | Unsalted past/future streams are reconstructible. Salted session still depends on time/PID, so base-seed disclosure alone is not literally identical to full session-state disclosure, but has no assessed security strength. | High for unsalted; salt search effort depends on uncertainty and external knowledge. Do not assign a generic entropy credit to nanoseconds. |
| Supplies/manipulates RAW | Can select known sources, alter unsampled values without affecting seed, preserve sampled low nibbles while changing higher bits, or replay a file. No entropy insufficiency or replay refusal occurs. | High, synthetic callback/source tests; actual arbitrary RAW crafting feasibility is format-specific. Successful decoding alone is insufficient. |
| Knows output only | Under a sufficiently secret unpredictable key, correct cipher operation and bounded stream use, ChaCha20 is intended to resist feasible prediction from known output. Test results alone do not prove this or establish key entropy. | Conditional computational argument based on [RFC8439](https://www.rfc-editor.org/rfc/rfc8439), not a newly demonstrated security theorem. |
| Compromises complete current state | Can predict future stream; fixed key permits earlier counter blocks to be recomputed. Unsalted retained`engine.seed` alone already reconstructs the stream from its beginning. No future independent entropy is collected. | High, source trace and replay tests. Prediction resistance, backtracking resistance and autonomous recovery after full compromise are absent. |
| Clock/PID repeat, VM snapshot or checkpoint | Same source+same salt reinitializes the same stream. Nanosecond units are not a guarantee of effective clock resolution or unique time values. | High for controlled identical salt test; real incidence not estimated. Use a source with an explicit OS-supported freshness/lifecycle policy. |
| Process forks after initialization | Child and parent inherit identical stream state even if the original engine used salting. | High, POSIX fork reproduced for salted and unsalted engines. Reinitialize afterfork using fresh OS entropy or use OS random APIs directly. |
| Reuses a source by accident | Unsalted repetitions are identical; seed conversion calls do not advance. Salted runs often differ but predictable-input risk persists. | High, deterministic behavior. Do not equate different outputs with additional physical entropy. |
| RAW leaks via backups/cloud/gallery | Exact source disclosure can expose all unsalted outputs and weaken salted runs. A rendered JPEG is not the same as the RAW and need not reveal exact sensor samples, though known public RAWs do. | High distinction, source-specific leakage otherwise unquantified. Treat source RAW and seeds as sensitive whenever security relies on their secrecy; education/public demonstrations must never seed real secrets. |
| Logs/CLI output leak | Verbose logs expose input paths and metadata about operation; seed/key output can be printed intentionally. CLI output files use process umask and ordinary overwrite behavior, without a dedicated secret-file policy. | High code observation. Avoid logging secret outputs, choose storage permissions deliberately and prevent input/output path collisions. |
| Counter exhausted | Supported cryptography versions differ.51 raises at its32-bit limit;46 can wrap its64-bit counter without a PhotoRand guard. | High, boundary probes; see [review](IMPLEMENTATION_REVIEW.md). Define a variant, initialcounterzero, outputbudget and exhaustion policy. |
| Malformed/truncated input | Tested small malformed fixtures raise normalized`ValueError`; real decoder attack surface is substantially larger. Memory/resource denial of service for enormous inputs/output requests is not bounded in the API. | High for fixtures only, not comprehensive parser security. Keep decoder dependencies current and restrict untrusted workloads. |

## Conditioning and expansion limits

Deterministic hashing cannot manufacture uncertainty about an input already known to the attacker. If`X` is an uncertain source and`E` the adversary's information, the output`H(X)` cannot have more conditional min-entropy than`X` under the same model. A fixed hash can diffuse source differences and suppress visible bias under suitable source/cryptographic assumptions. Its512-bit representation is not evidence of512 unpredictable bits. For a known source and known supplementary inputs, conditional entropy is zero even when its digest or ChaCha stream passes ordinary statistical checks.

There is no physical-entropy accumulation after a static RAW has been captured. A longer ChaCha stream expands computationally from fixed state; it adds no fresh physical entropy. PhotoRand's chosen construction is not one of the specified mechanisms in [SP800-90A Rev1](https://csrc.nist.gov/pubs/sp/800/90/a/r1/final), and no SP800-90B/90C validation or certification was performed.

No standalone cryptographic seed-strength claim is currently supported. The best-supported use is an educational/research tool and deterministic camera-seeded experiment. An additional-source design is plausible under an explicitly OS-backed construction, but the currently shipped implementation does not do that mixing.

## Comparison with an operating-system-backed construction

For application secrets today, prefer [`secrets`](https://docs.python.org/3/library/secrets.html), which uses the most secure OS randomness source available, or [`os.urandom`](https://docs.python.org/3/library/os.html#os.urandom). Camera processing should not block an application from using its OS CSPRNG. General simulations and procedural content can use established reproducible software PRNGs; a static RAW is unnecessary as their secret entropy source.

A **design direction, not an implemented or validated replacement**, is to obtain a fresh secret256-bit OS value, then incorporate a camera digest as length-delimited additional input through a well-reviewed keyed derivation interface with a fixed domain tag. The intended claim would be that a public/failed camera source does not remove the security inherited from the independent OS secret. That requires an explicit keyed-primitive assumption and implementation review, not merely concatenating values and counting input bits. Never add a claimed camera entropy budget without a source model and evidence; never call this extra physical entropy in the generated stream.

For ongoing outputs or compromise recovery, fresh independent OS randomness and a separately designed lifecycle/reseed/key-erasure policy are necessary. Simply adding OS randomness once does not make a fixed-key stream backtracking resistant. Prefer using the OS interface directly for ordinary key generation; justify any custom mixing construction before using it. A sensor-only embedded system would need dedicated acquisition controls, online health monitoring, restart assessment and adversarial evaluation before it could rely on PhotoRand's extraction idea.

## Concrete security claim boundaries

- Defensible: deterministic extraction/conditioning of decoded samples; reproducible seed from the same sampled values; correct rejection sampling under uniform-bit assumptions; ChaCha20-based pseudorandom expansion under a secret-key assumption and documented limits.
- Plausible but unestablished: enough adversary-conditional physical entropy in selected camera/settings/compression configurations for a given security target.
- Unsupported for this implementation: guaranteed512-bit source entropy; unconditional perfectly uniform output; guaranteed unique sessions from time/PID; standalone cryptographic entropy suitability; complete source-health detection; prediction/backtracking resistance after state compromise; infinite output; guaranteed fairness or unbreakable encryption.

The next evidence needed is controlled camera characterization, including repeated captures and black/saturation/compression effects, alongside the concrete API/CLI corrections identified in [IMPLEMENTATION_REVIEW.md](IMPLEMENTATION_REVIEW.md). None of these corrections substitutes for measuring physical source unpredictability.
