# Security hardening progress

Updated: 2026-12-08. Branch: `codex/security-hardening`. Local package version 2.0.0; no commits, pushes or releases.

## Authorization and scope

The user approved the [security design](design/security-hardening/DESIGN.md) and explicitly delegated all subsequent SDD decisions: “all approved, be independent.” The spec/architecture are recorded in [SPEC.md](specs/security-hardening/SPEC.md) and [ARCHITECTURE.md](specs/security-hardening/ARCHITECTURE.md). No further manual stage approvals are required. Standing restrictions on /mnt, publishing and source data still apply.

The OS-backed implementation is present. Six local full gates pass (178 tests,92% coverage each); the [independent re-grade](research/photorand-validation/V2_CODE_REVIEW.md) records PASS with no findings. This is not a physical-camera entropy proof, certification or permission to replace OS randomness. Historical [REPORT.md](research/photorand-validation/REPORT.md) and its negative results remain frozen v1 evidence.

## Report remediation

| Item | Implementation and evidence |
|---|---|
| C1 biased alphabet aliases | Explicit named alphabets and unique custom positions; exhaustive real-converter/CLI index tests |
| C2 destructive output | Early collision checks, exclusive destination creation, owner permissions, race/link/write-failure regressions |
| C3 source/freshness/compromise | Fresh OS input for every nonempty secure byte call, hash combiner with the camera digest (amended 2026-12-08, see docs/entropy-expansion.md), no camera-only fallback or retained OS cipher state; separate deterministic class; failure/snapshot/fork tests |
| C4 cipher variant/budget | Full-digest versioned SHAKE derivation, cryptography >=50.0.2 IETF counter zero, 256 GiB limit, lock/PID checks and permanent backend-failure handling; independent RFC/reference and boundary tests |
| C5 float bounds | Shared finite validation, overflow-safe interpolation, endpoint/adjacent/extreme tests; equal-bound compatibility |
| C6 validation/resources | Explicit types/lengths/strides, bounded byte/string/digit/alphabet/count/output/source sizes, capped rejection sampling and impossible seed-range rejection |
| C7 CLI failures | Validate before decode; OS/conversion/write failures publish no successful output; chunked decimal formatting does not weaken the interpreter guard |
| C8 examples/claims | Updated examples, README, security guidance and migration contracts; no source entropy or state-erasure promises |
| C9 RAW representation | Explicit flat uint16 2D 2×2 RGBG Bayer profile, retained immutable metadata/diagnostics/fingerprints, changing/unsupported/constant-source refusal; explicit reuse comparison, no hidden registry |

Source diagnostics are gross checks, not calibrated continuous NIST health tests. Predictable deterministic noise can pass them. Camera model, compression, exposure, ISO and temperature remain unknown if the decoder does not expose them. Input/pixel ceilings do not sandbox the native decoder.

## Verification record

Before the redesign, five local Python gates passed 123 tests with 92% line coverage. Those results remain in `results/hardening_python_matrix.json` and do not validate v2. The original 40 regression cases first gave 39 failures and one existing pass; the additional logging regression also failed before its fix.

Version-2 source/security tests were run red before implementation (`.quality/secure-red.txt`), then 23 passed. The final complete suite passes 178 tests with 92% line coverage on Python3.11–3.15 and a separate Python3.11/cryptography50.0.2 minimum-dependency configuration. All six full gates and the independent review are complete; [v2 validation](docs/validation-v2.md) links the distinct `v2_*` evidence. Hosted GitHub CI remains unrun.

Three design diagrams render with Mermaid 11.4.1 / CLI 11.4.2; offline SVGs are linked in the design. Rendering validates syntax, not the security argument. The initial renderer failure is preserved. Historical baseline replay remains 30 passed, 1 legacy-only skip on the isolated original source.

## Remaining work

- Completed: full quality gates on five Python versions and cryptography50.0.2 minimum; all examples executed. See [final validation](docs/validation-v2.md).
- Completed: fresh read-only review found CFA and test-evidence gaps, now fixed; the [final scorecard](research/photorand-validation/V2_CODE_REVIEW.md) is saved alongside distinct v2 evidence.
- Completed: [controlled Sony dark campaign](research/photorand-validation/DARK_CAPTURE_REPORT.md), 244 saved RAWs (237 study + seven pilots), below the user's250-photo ceiling. Real-code matches pass; compression/NR reveal constant low planes; the controlled NIST sequence is undersized and fails IID permutation tests. Settings restored, camera released; no further photography scheduled.
- Completed: [saved-sample predictors](research/photorand-validation/PREDICTABILITY_REPORT.md),19 separate conditions,237 freshly verified grids,11 new analysis checks. Higher low-bit planes show strong within-nibble redundancy; failure to predict the lowest bit does not establish entropy. A one-LSB candidate is recorded for future independent validation, without new photos or production changes.
- Completed: [eight-bit comparison and security replay](research/photorand-validation/CAMERA_SECURITY_ASSESSMENT.md), 19 conditions, 237 digest/19 stream replays, seven new checks; no new photos or production changes.
- Physical-source claims still need a conservative block conditional entropy bound. The [source-model plan](research/photorand-validation/SOURCE_MODEL_PLAN.md) proposes a 24-photo feasibility pilot requiring a new budget, followed by separately justified calibration/validation. The [capture protocol](research/photorand-validation/CAPTURE_PROTOCOL.md) is a reference, not authorization for more photos; any future shooting needs a new agreed budget. Code hardening cannot establish camera entropy.
- Remote CI/release remains a later explicitly authorized action; no hosted success is claimed.

## Whole-frame extractor (2026-12-08)

The default extractor now hashes the whole RAW frame at full bit depth (profile `photorand/raw-full-frame-v2`), with an optional two-shot health check. This supersedes the "no positive bound" status above for the measured a7C dark modes: the [entropy budget](docs/entropy-extraction.md) credits 1,800–9,200 bits per frame after a 10,000× discount, under stated assumptions. The one-LSB candidate and the illuminated 24-photo pilot are no longer needed for this claim. Digests differ from the legacy profile. Local suite: 198 tests, 94% coverage on Python 3.15; the other interpreter gates have not been rerun since this change.

## Constraints and monitoring

All of /mnt is read-only. Work and caches stay in this repository. No commits/pushes/releases, proposal/submission text or website edits are authorized. Check usage every five minutes during active work; gracefully checkpoint/pause at 5% or less remaining in any window. Missing data is unknown, not zero.
