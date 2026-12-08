---
id: DOC-016
title: Original requirements coverage
summary: Map of the 16 original research requests to evidence for the legacy sampler
type: reference
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# Requirements coverage and unresolved experiments

> **Superseded on 2026-12-08 by DOC-001.** This document describes the legacy stride-64, four-low-bit sampler. Its conclusions about camera entropy are replaced by the whole-frame analysis ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

This maps the original 16-section research request to concrete evidence. **Completed** means the stated review, diagnostic or deliverable exists; it does not mean PhotoRand is secure. **Limited** means useful evidence exists but cannot establish the broader claim. **Blocked** identifies an unavailable controlled dataset or measurement and a precise resolution. Production revision `896043ca8bcd2204582c4fae673ba9e030f00e02` was characterized without production changes, commit or push. NAS paths under `/mnt` were read only.

## All sixteen requested areas

| Request | Status | Authoritative evidence | Remaining limitation and resolution |
|---|---|---|---|
| 1. Entire implementation, data flow, APIs, tests, actual architecture | Completed review; limited assurance | [IMPLEMENTATION_REVIEW.md](IMPLEMENTATION_REVIEW.md), [REPORT §1](REPORT.md#1-the-actual-pipeline-has-no-entropy-or-freshness-gate), [diagram](architecture.mmd), [version probes](scripts/probe_chacha_versions.py), [behavior tests](scripts/test_implementation_review.py), [API proof](results/production_api_proof.json) | Published vectors and reproduced branches do not prove all-state correctness. Production defects are characterized, not repaired. Supported RAW representations and library contract need explicit decisions. |
| 2. Physical mechanisms, camera RNG literature and standards | Completed synthesis; source attribution limited | [LITERATURE_NOTES.md](LITERATURE_NOTES.md), [REFERENCES.md](REFERENCES.md), [REPORT §2](REPORT.md#2-sensor-physics-supports-a-hypothesis-not-a-four-bit-entitlement) | No measured quantum fraction or sensor transfer model. Controlled paired dark/flat captures and optional calibrated illumination are required. Prior systems do not validate this sampler. |
| 3. RAW inventory and comparable captures | Completed inventory; limited deep analysis | [inventory.csv](results/inventory.csv), [raw EXIF](results/inventory_exif.json), [inventory summary](results/inventory_summary.json), [decoded metadata/hashes](results/analyzed_inventory.json), [selection](results/selection.json) | 6012 paths inventoried; 16 analyzed paths, 15 unique files, six models. This metadata-stratified preliminary batch demonstrates adverse format/code behavior without claiming archive-wide condition robustness. Scene type, temperature and some sensor-depth/processing metadata unknown. Preserve this distinction; acquire logged new captures. |
| 4. Physical-source metrics and entropy assessment before hashing | Completed diagnostics; cryptographic bound blocked | [source_metrics.csv](results/source_metrics.csv), [per-frame JSONs](results/analyzed_inventory.json), [default summary](results/default_summary.json), [NIST commands/hashes](results/nist_runs.json), [verification](VERIFICATION.md) | Marginal entropy, bit/symbol bias, correlations, MI, run/repeat/compression and conditional diagnostics exist. Default NIST input is undersized; dense input changes sampling and fails IID permutations. No positive adversary-conditional bound, stationary-source/restart model or certification. Collect source-specific sequential/restart data. |
| 5. Sampling strategy and performance trade-offs | Completed sweep; optimum unestablished | [config](config/experiment.json), [analysis](scripts/analyze.py), [1416 metric rows](results/source_metrics.csv), [performance proof](results/production_api_proof.json), [plots](figures/entropy_by_stride.png) | All nine requested strides and eight bit counts, offsets, parity, regions, visible area and odd strides are included. No held-out controlled comparison or secure-bit throughput. First four legacy total-analysis timing fields undercount sweeps; use per-configuration/API timings. |
| 6. Temporal randomness and article delta | Limited; controlled temporal evidence blocked | [temporal.py](scripts/temporal.py), [pair results](results/temporal_comparison.json), [delta visualization](figures/temporal_difference.png), [example review](IMPLEMENTATION_REVIEW.md) | One uncontrolled pair shares settings/timestamp second. Raw signed difference and normalized-display delta are distinguished; no identification of stochastic causes or temporal entropy. Acquire E1/E2 repeated stationary captures and disjoint paired differences. |
| 7. Robustness and failure/health conditions | Completed synthetic characterization; controlled condition effects blocked | [synthetic cases](results/synthetic_failures.json), [malformed fixtures](results/malformed_inputs.json), [health config](config/experiment.json), [implementation tests](scripts/test_implementation_review.py) | All seven synthetic source types, repeated input, gross degradation and malformed/truncated inputs covered. Synthetic cases prove behavior only. RCT/APT thresholds are uncalibrated four-bit diagnostics. ISO/lighting/dark/temperature/compression effects need controlled E1/E2/X2–X6. |
| 8. SHA3 conditioning | Completed review and counterexample; output entropy bound blocked | [REPORT §4](REPORT.md#4-predictable-inputs-survive-conditioning-and-expose-the-security-boundary), [hash ensemble](results/predictable_hash_ensemble.json), [failure results](results/synthetic_failures.json), [literature](LITERATURE_NOTES.md) | Predictable and zero inputs hash successfully; repeated input repeats seed. No assessed input lower bound exists, so no conditioned secret-bit budget. Alternative conditioners/mixing are design directions with stated assumptions, not tested security improvements. |
| 9. ChaCha20 and cryptographic properties | Completed code/boundary/vector/state review | [review](IMPLEMENTATION_REVIEW.md), [46 probe](results/chacha-version-46.json), [51 probe](results/chacha-version-51.json), [tests](scripts/test_implementation_review.py) | Exact counter layouts, version switch, reuse, fork, compromise, missing reseed/evolution and finite limits documented. No SP 800-90A/90C conformance or cryptographic proof. Specify one contract and design lifecycle separately. |
| 10. Threat model and OS comparison | Completed | [THREAT_MODEL.md](THREAT_MODEL.md), [application analysis](REPORT.md#the-threat-model-changes-practical-suitability) | Covers scene/camera knowledge, exact RAW, manipulation, output observation, state compromise, leaks, reuse/fork and OS-backed mixing. Proposed OS mixing is not implemented. Use `secrets` for current application secrets. |
| 11. Conditioned/expanded output statistics | Completed limited Python diagnostics | [hash ensemble](results/predictable_hash_ensemble.json), [three 16 MiB streams](results/output_statistics.json), [next-chunk follow-up](results/output_followup.json), [scripts](scripts/failures_and_output.py) | No complete PractRand/TestU01/SP 800-22 battery run is claimed. One unfavorable chi-square p-value is retained; exploratory follow-up and multiple-testing caveats documented. Batteries are optional extensions, not solutions to missing source entropy. |
| 12. Practical applications | Completed assessment | [REPORT application table](REPORT.md#the-threat-model-changes-practical-suitability), [literature applications](LITERATURE_NOTES.md), [threat model](THREAT_MODEL.md) | Keys, supplemental entropy, embedded/hardware, science/Monte Carlo, games/lotteries, procedural generation and education distinguished. No application certification or recommendation to replace OS randomness. |
| 13. Published article audit | Completed | [ARTICLE_AUDIT.md](ARTICLE_AUDIT.md), [retrieval metadata](sources/article-retrieval.json), [user-authored article text](sources/article-body.txt) | Live article was successfully retrieved, so a PDF was unnecessary. Claim-by-claim corrections cover physics, hashing, state compromise, starvation, fairness and absolute security. Article remains unchanged. |
| 14. Additional photography experiments | Completed practical plan; acquisition blocked | [CAPTURE_PROTOCOL.md](CAPTURE_PROTOCOL.md) | Essential 96 Sony +32 optional-supported phone RAW captures, extended modules and specialized optional work have counts/settings/controls/logs/naming/bias avoidance/sample-size rationale. User must acquire independent exposures; synthetic data or reused archive copies cannot substitute. |
| 15. Reproducible research deliverables and visualizations | Completed deliverable set; bounded scope | [README.md](README.md), [EXPERIMENT_NOTES.md](EXPERIMENT_NOTES.md), [environment](results/environment.json), [dependencies](requirements.txt), tables below | No large RAWs added. Private archive paths require the user's mounted originals or replacement acquisitions; repository-only commands provide portable baseline. Source hashes and deterministic recreation instructions are preserved. |
| 16. Ten central questions, evidence/confidence/limits/references/actions | Completed answers; unresolved questions explicit | [REPORT §5](REPORT.md#5-ten-research-answers-define-the-next-defensible-step), [SUMMARY.md](SUMMARY.md) | Each answer states results, confidence, limitations, references and next steps. Strongest conclusion concerns demonstrated code behavior and missing guarantees; no proposal, abstract or submission text is supplied. |

## Requested files and executable evidence

| Deliverable | Location | Scope/status |
|---|---|---|
| Reproduction instructions | [README.md](README.md) | Environment, bounded commands, archive/repository modes and provenance caveats. |
| Comprehensive findings | [REPORT.md](REPORT.md) | Real code, physics, source/output results and ten explicit answers. |
| Concise findings and personal actions | [SUMMARY.md](SUMMARY.md) | Confidence and evidence with practical next steps. |
| Article audit | [ARTICLE_AUDIT.md](ARTICLE_AUDIT.md) | Factual claim-by-claim audit; original text unchanged. |
| Threat model | [THREAT_MODEL.md](THREAT_MODEL.md) | Assets, adversaries, secrecy, lifecycle and OS baseline. |
| Acquisition protocol | [CAPTURE_PROTOCOL.md](CAPTURE_PROTOCOL.md) | Consumer-equipment practical plan; blocked experiments resolved by new captures. |
| Primary references | [REFERENCES.md](REFERENCES.md), [LITERATURE_NOTES.md](LITERATURE_NOTES.md) | Primary literature/official documents; applicability limits. |
| Inventory automation | [inventory.py](scripts/inventory.py) | Discovery/header collection; [CSV](results/inventory.csv) and [EXIF JSON](results/inventory_exif.json). |
| Source analysis | [analyze.py](scripts/analyze.py), [summarize.py](scripts/summarize.py) | Full sweep and default/cross-model summaries; [source CSV](results/source_metrics.csv), [default JSON](results/default_summary.json), per-frame JSONs. |
| Actual production API comparison | [production_proof.py](scripts/production_proof.py) | All 16 paths' sampler/hash/master/high-level/replay checks; [JSON proof](results/production_api_proof.json). |
| Synthetic, malformed, hashed and stream experiments | [failures_and_output.py](scripts/failures_and_output.py), [followup_output.py](scripts/followup_output.py) | Explicitly labeled synthetic data, deterministic recreation and saved output hashes/statistics. |
| Temporal experiment | [temporal.py](scripts/temporal.py) | Signed RAW differences and independent normalized example reproduction; [JSON](results/temporal_comparison.json). |
| Official entropy-tool setup/execution | [build_nist.sh](scripts/build_nist.sh), [run_nist.py](scripts/run_nist.py) | Pinned official revision and three saved runs; [run manifest](results/nist_runs.json). Incomplete self-test log is not a claimed successful upstream self-test suite. |
| Cipher version/boundary probe | [probe_chacha_versions.py](scripts/probe_chacha_versions.py) | Minimum and installed dependency contracts, vector and wrap/exhaustion evidence. |
| Configuration | [experiment.json](config/experiment.json) | Strides/bits, diagnostic caps, stream sizes and limited health thresholds. |
| Research tests | [test_metrics.py](tests/test_metrics.py), [test_implementation_review.py](scripts/test_implementation_review.py) | Nine metric utility checks plus five independent evidence checks pass in the final bounded run; version-dependent baseline characterization is separate. Details in [VERIFICATION.md](VERIFICATION.md). |
| Existing suite baseline | [baseline_tests.txt](results/baseline_tests.txt) | 82 original tests passed; not sensor validation. |
| Characterization results | [51 log](results/implementation-tests-51.log), [46 log](results/implementation-tests-46.log), XML counterparts | 30 passed/1 legacy-only skipped on 51; 31 passed on 46. Tests reproduce baseline defects. |
| Environment/dependencies | [requirements.txt](requirements.txt), [environment.json](results/environment.json) | Exact Python/package/LibRaw/ExifTool versions; optional native official-tool build instructions in README. |
| Architecture | [architecture.mmd](architecture.mmd), [inline actual diagram](REPORT.md#the-sampled-bytes-match-production-including-its-unusual-formats) | Full array, unpacked symbols, salting and cipher state shown. |
| Experimental record and independent verification | [EXPERIMENT_NOTES.md](EXPERIMENT_NOTES.md), [VERIFICATION.md](VERIFICATION.md) | Provenance, limitations, command scope and independently reviewed arithmetic/production identity. |

## Every requested visualization and its boundary

| Requested visualization | Existing evidence | Interpretation/remaining blocker |
|---|---|---|
| RAW sensor noise maps | [raw_and_lsb_maps.png](figures/raw_and_lsb_maps.png) | RAW/LSB patch maps, not an isolated noise component. A genuine temporal noise map requires E1/E2 repeated controlled frames. |
| Frame difference heatmaps | [temporal_difference.png](figures/temporal_difference.png) | One uncontrolled pair; signed RAW vs normalized-display delta distinguished. |
| LSB histograms | [default_histograms_and_bias.png](figures/default_histograms_and_bias.png) | Production default distributions. |
| Bit bias charts | [default_histograms_and_bias.png](figures/default_histograms_and_bias.png) | Bit one-frequencies, not a conditional entropy bound. |
| Spatial correlation heatmaps | [correlation_diagnostics.png](figures/correlation_diagnostics.png) | Default horizontal/vertical correlation heatmap across analyzed frames; source noise covariance is not established. |
| Autocorrelation plots | [correlation_diagnostics.png](figures/correlation_diagnostics.png) | Serial lags from defined diagnostic prefixes; 3D component transitions included. |
| Entropy across strides | [entropy_by_stride.png](figures/entropy_by_stride.png) | Empirical marginal values, finite-sample effects and no optimality claim. |
| Entropy across LSB counts | [entropy_by_lsb_count.png](figures/entropy_by_lsb_count.png) | Descriptive estimates over 1–8 bits. |
| Comparisons across ISO | [camera_and_iso_comparison.png](figures/camera_and_iso_comparison.png) | Existing observations labeled by ISO; scene/exposure/model confounding prevents causal ISO conclusions. Controlled E1 comparisons remain blocked. |
| Comparisons across cameras | [camera_and_iso_comparison.png](figures/camera_and_iso_comparison.png) | Six models, uneven convenience sample. Does not rank intrinsic camera entropy. |
| Synthetic failures | [synthetic_failures.png](figures/synthetic_failures.png) | Behavior/counterexample evidence only, never physical randomness evidence. |
| Performance | [analysis_performance.png](figures/analysis_performance.png) | Per-configuration and actual-API timing/memory; no secure-bit throughput estimate. |
| Additional linear-RAW diagnosis | [linear_raw_components.png](figures/linear_raw_components.png) | Shows constant fourth components included by production. |

No plot for controlled sensor-temperature effects, calibrated quantum-only entropy, a stationary temporal entropy rate or formal restart behavior is claimed. Those require the specific new captures, measurements and source model in [CAPTURE_PROTOCOL.md](CAPTURE_PROTOCOL.md); inventing those results would weaken rather than complete this investigation.
