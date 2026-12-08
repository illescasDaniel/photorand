---
id: DOC-013
title: v2 code review record
summary: Verbatim independent re-grade and scorecard of the v2 security hardening
type: reference
status: current
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by:
---
## Verdict: PASS
Pre-checks: 0 hard failure(s), 0 warning(s)

| # | Criterion | Score | Key evidence |
|---|-----------|-------|--------------|
| 1 | Spec conformance | PASS | All 14 scenarios and F1–F8 map below. Earlier CFA, integer, lifecycle and golden-vector gaps are addressed: `src/photorand/low_level/assess.py:28`; `tests/high_level/test_secure_generation.py:149`; `tests/high_level/test_vectors.py:65`. |
| 2 | Design decisions honoured | PASS | Exact snapshot/mask/OS ordering and fail-closed behavior: `src/photorand/high_level/engine.py:17`, `:42`; budgets/lifecycle: `src/photorand/low_level/csprng.py:38`; inbound validation: `src/photorand/low_level/assess.py:16`, `:52`, `src/photorand/cli/_limits.py:30`; migration: `docs/migration-v2.md:5`. Corresponding tests are mapped below. |
| 3 | Architecture & layering | PASS | Architecture allocation (`specs/security-hardening/ARCHITECTURE.md:5`) matches I/O-free domain contracts (`src/photorand/contracts.py:1`), RAW adapter (`src/photorand/low_level/assess.py:52`), ByteStream use (`src/photorand/high_level/engine.py:71`) and shared conversions (`src/photorand/high_level/_values.py:13`). |
| 4 | Test quality | PASS | Actual converters receive controlled candidates: `tests/high_level/test_secure_generation.py:149`; independent RFC/reference and frozen vectors: `tests/high_level/test_vectors.py:11`, `:38`, `:65`; real fork coverage: `tests/high_level/test_fork_integration.py:38`. Descriptive test names match surrounding conventions. Inspected six gate logs: each records 178 passing tests and 92% coverage, including `.quality/v2-final-gate311.txt:438` and `.quality/v2-gate50.txt:438`. Reviewer did not rerun tests/builds. |
| 5 | Design fidelity | PASS | Exact encoding/lifecycle contracts (`specs/security-hardening/SPEC.md:42`, `:44`) match `src/photorand/high_level/engine.py:49` and `src/photorand/low_level/csprng.py:24`, `:38`; immutable assessment contract (`SPEC.md:40`) matches `src/photorand/contracts.py:36`, `:54` and `src/photorand/low_level/assess.py:85`. No production UI exists. |
| 6 | Scope discipline | PASS | Approvals recorded: `specs/security-hardening/SPEC.md:6`; local 2.0.0 metadata: `pyproject.toml:7`; physical-source/certification limitations retained: `SECURITY.md:3`, `:11`; explicit reuse without hidden registry: `src/photorand/contracts.py:64`. No production debug/TODO leftovers or unrelated application refactors identified. |
| 7 | Conventions & maintainability | PASS | Typed, tab-indented implementation follows tooling: `pyproject.toml:43`, `:64`; documentation/migration updated: `README.md:5`, `docs/migration-v2.md:5`. Final convention fixes verified directly: `examples/install-dev.sh:1` now uses the required Bash shebang; `memory/NOW.md:16` records cryptography 50.0.2. |

### Scenario map
| Scenario | Test | Code |
|----------|------|------|
| secure bytes use fresh independent OS input | `tests/high_level/test_secure_generation.py:18`, `:50`; `tests/high_level/test_engine.py:30` | `src/photorand/high_level/engine.py:17`, `:42` |
| invalid requests and budgets (F1) | `tests/high_level/test_secure_generation.py:66`, `:210`; `tests/cli/test_v2_contract.py:31`; `tests/high_level/test_hardening_regressions.py:50` | `src/photorand/_validation.py:6`; `src/photorand/cli/_limits.py:30`; `src/photorand/high_level/_values.py:203` |
| unsupported or malformed RAW (F2) | `tests/low_level/test_assessment.py:31`, `:59`, `:83`, `:93`, `:100` | `src/photorand/low_level/assess.py:16`, `:52`, `:100` |
| gross source failure (F3) | `tests/low_level/test_assessment.py:20`, `:38` | `src/photorand/low_level/assess.py:33` |
| OS or mask failure (F4) | `tests/high_level/test_secure_generation.py:34`, `:43`, `:50`; `tests/cli/test_v2_contract.py:55` | `src/photorand/high_level/engine.py:48`; `src/photorand/cli/main.py:21` |
| deterministic replay and complete digest derivation | `tests/high_level/test_secure_generation.py:82`; `tests/high_level/test_vectors.py:38`, `:49`, `:65` | `src/photorand/low_level/csprng.py:18`; `src/photorand/high_level/engine.py:69` |
| fork and exhausted deterministic stream (F5) | `tests/high_level/test_secure_generation.py:102`, `:114`, `:196`, `:210`; `tests/high_level/test_fork_integration.py:38`; `tests/high_level/test_vectors.py:56` | `src/photorand/low_level/csprng.py:38` |
| unsupported backend or failed cipher (F6) | `tests/high_level/test_secure_generation.py:127`, `:141` | `src/photorand/low_level/csprng.py:20`, `:54` |
| exclusive destination creation (F7) | `tests/cli/test_safety.py:29`, `:51`, `:65` | `src/photorand/cli/_output.py:6`, `:15` |
| filesystem write failure (F8) | `tests/cli/test_v2_contract.py:82`; `tests/cli/test_safety.py:65` | `src/photorand/cli/_output.py:22`; `src/photorand/cli/main.py:21` |
| representation diagnostics and explicit reuse | `tests/low_level/test_assessment.py:48`, `:69`; `tests/high_level/test_engine.py:30` | `src/photorand/low_level/assess.py:37`, `:85`; `src/photorand/contracts.py:54`; `src/photorand/high_level/engine.py:54` |
| deterministic concurrent reads | `tests/high_level/test_secure_generation.py:92` | `src/photorand/low_level/csprng.py:46` |
| value conversion correctness | `tests/high_level/test_secure_generation.py:149`, `:158`, `:168`, `:176`, `:185`; `tests/high_level/test_hardening_regressions.py:31`, `:40`, `:60`, `:97`, `:104`; `tests/cli/test_safety.py:93` | `src/photorand/high_level/_values.py:59`, `:93`, `:161`; `src/photorand/_validation.py:30`, `:42` |
| explicit CLI migration and bounded decimal output | `tests/high_level/test_secure_generation.py:77`; `tests/cli/test_v2_contract.py:42`, `:55`, `:68` | `src/photorand/high_level/engine.py:37`; `src/photorand/cli/generate.py:15`; `src/photorand/cli/_limits.py:14` |

### Findings (most severe first)
None.
