---
id: DOC-021
title: Original validation checkpoint
summary: 2026-12-06 status snapshot of the original study
type: reference
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# Validation checkpoint

> **Superseded on 2026-12-08 by DOC-001.** This document describes the legacy stride-64, four-low-bit sampler. Its conclusions about camera entropy are replaced by the whole-frame analysis ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

Updated: 2026-12-06

> Historical baseline checkpoint. Active follow-up is on `codex/security-hardening`; see [HARDENING.md](../../HARDENING.md). Production changes after this study are documented there.

## Current state
The requested research deliverables and existing-asset investigation are complete. Start with SUMMARY.md, REPORT.md, README.md, REQUIREMENTS_COVERAGE.md and VERIFICATION.md. No production fixes were applied; this is a measured baseline with explicit negative findings and acquisition limitations.

## Verified evidence
- Original revision: 896043ca8bcd2204582c4fae673ba9e030f00e02; original tracked files unchanged.
- 6,012 RAW paths inventoried; 16 analyzed paths, 15 unique source files, six camera models, 1,416 metric rows, 16 exact production API proofs, ten figures.
- Original baseline: 82 passed. Final combined original/research/characterization suite: 126 passed, 1 legacy-only skip on cryptography 51.0.1. Separate legacy 46 characterization: 31 passed.
- Independent arithmetic, source identity, temporal and output checks documented in VERIFICATION.md. results/final_artifact_audit.json verifies deliverables and local links.
- Official NIST runs retained, including undersized default and dense IID permutation failure. No positive cryptographic entropy lower bound or certification established.
- Actual four-component iPhone sources include a zero component. Synthetic predictable sources are accepted; fixed-state replay/fork duplication and concrete CLI/float defects are reproduced.

## Follow-up choices for the user
1. Review ARTICLE_AUDIT.md and IMPLEMENTATION_REVIEW.md before correcting claims or production defects.
2. Acquire CAPTURE_PROTOCOL.md essential series: 96 Sony exposures, plus 32 phone RAWs if suitable single-frame RAW is supported.
3. Evaluate controlled prehash/temporal evidence before claiming an entropy budget or changing sampling defaults.

## Standing constraints for any later work
- All of /mnt is read-only. Work and any small copied batches stay inside this repository; data/cache/tmp folders are ignored.
- No commits or pushes without approval. Do not write a PyCon proposal, abstract or submission text.
- Focus on real production code; do not modify it merely to improve experimental results.
- During active work check Codex account usage limits every five minutes. At 5% or less remaining in any usage window, gracefully stop work, save a checkpoint, and mark the goal paused. Use mcp__codex_app__get_usage_limits; remaining is 100 minus usedPercent; missing values are unknown.
