---
id: DOC-006
title: Published article claim audit
summary: Claim-by-claim audit of the original PhotoRand article (true randomness, uniformity, backtracking, starvation, fairness)
type: reference
status: current
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by:
---
# Article and repository claim audit

Audit date: 2026-12-05. Tested production revision: `896043ca8bcd2204582c4fae673ba9e030f00e02`. The live article was retrieved successfully by direct HTTP despite failure of the web text tool. Its user-authored text is preserved in [article-body.txt](sources/article-body.txt); [retrieval metadata](sources/article-retrieval.json) records the HTML hash. The page displays “Mar 1”; a year is not inferred.

Verdicts concern the actual code and evidence available now. Suggested corrections are technical editorial guidance, not PyCon submission text. The original article and production documentation were not edited.

| ID / location or claim paraphrase | Verdict and reason | Defensible correction / evidence |
|---|---|---|
| A01 Introduction: algorithms are predictable given initial state | Supported with scope | Deterministic output is reproducible given complete initial state and parameters. This does not imply an observer can recover an unknown secure key from output. See [state review](IMPLEMENTATION_REVIEW.md). |
| A02 Introduction/title: day-to-day photos yield true random numbers | Plausible source mechanism; output security unestablished | Say the library investigates sensor-derived entropy. A stored file is fixed; unpredictability depends on source uncertainty and who holds it. [Threat model](THREAT_MODEL.md). |
| A03 Physics: shot noise follows photon Poisson statistics | Supported under ordinary light/source model | Separate expected physics from what these files measure. No quantum entropy fraction is established. [EMVA](https://www.emva.org/wp-content/uploads/EMVA1288General_4.0Release.pdf), [calibrated camera study](https://arxiv.org/html/1405.0435v1). |
| A04 Physics: dark current is thermal agitation and impossible to predict | Overly absolute; terminology needs precision | Distinguish mean dark signal, fluctuating thermally generated charge, read electronics and stable defects. Predictable structure coexists with stochastic variation. [EMVA Linear](https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf). |
| A05 Physics: read noise is unpredictable ADC artifacts | Too broad | Readout contains multiple noise and systematic components; quantization itself is deterministic given analog input. Do not assign all recorded variation to independent entropy. [R06–R07](REFERENCES.md). |
| A06 Visualization: each frame is a unique, non-repeating quantum fingerprint | Unsupported | Different frames demonstrate variation, not uniqueness, non-repetition guarantees or certified quantum origin. Known/repeated input reproduces the seed. [Research results](EXPERIMENT_NOTES.md). |
| A07 Visualization: images amplify the LSB noise floor | Incorrect for the checked example code | `examples/noise/noise.py` takes a full-valued 256×256 patch, separately rescales each frame by its own minimum/maximum, quantizes to uint8, then differences those rendered PNGs. It never masks LSBs. Call these normalized patch images; use signed, common-scale RAW differences and actual LSB maps for the scientific figure. [Code](../../examples/noise/noise.py). |
| A08 Delta heatmap illustrates unpredictable physical changes | Not established by visualization | Scene/motion/brightness/CFA and scaling differences remain. Use matched settings, stationary scene, temporal sequences, explicit preprocessing and numerical statistics. [Capture protocol](CAPTURE_PROTOCOL.md). |
| A09 Extraction: RAW preserves every bit of entropy as naked voltage readings | Incorrect | RAW values are decoded digital codes, not voltages. Camera preprocessing, saturation, quantization and lossy RAW can already have discarded information. `raw_image` bypasses subsequent postprocessing, not prior camera/codec behavior. [Sony](https://helpguide.sony.net/ilc/2020/v1/en/contents/TP1000153457.html), [rawpy API](https://letmaik.github.io/rawpy/api/rawpy.RawPy.html). |
| A10 Grid stride ensures absence of sensor-pattern influence | Unsupported; concrete alignment risk | Code uses `[::64, ::64]` at fixed origin. On a 2×2 Bayer array this visits one phase. Margins and readout periodicity can matter. No spacing theorem proves independence. [Sampler](../../src/photorand/low_level/sample.py), [measurements](EXPERIMENT_NOTES.md). |
| A11 Four low bits are the physical noise component | Unestablished for these modes | The mask is real; the physical interpretation is conditional. Fixed/biased bits and compression artifacts must be measured before hashing. Li's cited paper uses a different RGB pipeline and conservatively selects one bit. [Li manuscript](https://borntoleave.github.io/resource/RzL_TRNG_final.pdf). |
| A12 SHA3 avalanche: changing one electron makes a different digest | Overstated causal claim | Only a change that survives acquisition, digitization, sampling and the low-bit mask changes hash input. Unsampled pixels and discarded high bits have no effect. Hash collisions are also possible. State avalanche in terms of changed input bits, with probabilistic output diffusion. [Actual sampler/hash](../../src/photorand/low_level/). |
| A13 64-byte digest is a physical root of trust | Conditional | It is a deterministic digest of the selected bytes. Length does not measure source entropy; a constant input also yields 64 bytes. [Synthetic experiments](EXPERIMENT_NOTES.md). |
| A14 Expansion uses 32 key bytes and next 16 nonce bytes | Slice description correct, terminology incomplete | The 16-byte API argument includes a counter. Versions 46–48 use 64-bit counter+64-bit nonce; 49+ use 32-bit counter+96-bit nonce. No separate random nonce is generated. Final 16 digest bytes are ignored for unsalted expansion. [Version-specific review](IMPLEMENTATION_REVIEW.md), [changelog](https://cryptography.io/en/latest/changelog/#v49-0-0). |
| A15 Effectively infinite indistinguishable stream | Incorrect as an unrestricted promise | Stream is finite; initial counter is taken from digest, with version-dependent exhaustion. Computational indistinguishability assumes an unknown unpredictable key, correct primitive use, bounded adversary and no state leakage. It is not more physical entropy. [RFC8439](https://www.rfc-editor.org/rfc/rfc8439), [review](IMPLEMENTATION_REVIEW.md). |
| A16 Prediction resistance follows automatically from ChaCha20 | Incorrect in the state-compromise sense | Output security under a secret key differs from recovery after compromise. There is no live entropy collection/reseed path. Retained seed/state permits reproduction; distinguish these threat models explicitly. [Review tests and state analysis](IMPLEMENTATION_REVIEW.md). |
| A17 Backtracking resistance: past output remains safe after state compromise | Contradicted by architecture | Fixed key and retained seed lack one-way state evolution/erasure. In unsalted mode `engine.seed.to_bytes()` suffices to recreate earlier output. Timestamp/PID salting does not add state evolution. [Threat model](THREAT_MODEL.md). |
| A18 Prevents entropy starvation | Unsupported as a general claim | A photograph can be supplemental input if useful and secret. Replaying a file supplies no fresh entropy. OS generators already expand securely seeded state; PhotoRand does not diagnose boot entropy or fix deficient devices automatically. [Cloudflare comparison](LITERATURE_NOTES.md). |
| A19 Physics makes encryption unbreakable / impossible to crack | Incorrect | Unpredictable keys are one requirement, not a proof of cipher, protocol, implementation, endpoint or key-management security. Remove absolute security claims. [Threat model](THREAT_MODEL.md). |
| A20 True randomness is essential for accurate simulations | Incorrect as a general requirement | Many simulations deliberately use reproducible PRNGs. Assess generator quality and model/estimator correctness separately. Physical origin alone supplies neither simulation validity nor useful independence. [Applications](LITERATURE_NOTES.md). |
| A21 Dice, shuffles, lotteries guaranteed unbiased and impossible to rig | Incorrect | Integer rejection sampling avoids modulo bias only under a uniform input model. Source control, replay, state leakage and selective draws can rig outcomes. Float range rounding and duplicated custom alphabets have additional limits. [Behavior tests](IMPLEMENTATION_REVIEW.md). |

## Repository documentation and public API text

These are separate from the live article, even where wording overlaps.

| Location | Finding | Correction needed |
|---|---|---|
| Root README and package description | Label library a TRNG without the source-model conditions. | State experimental status and link the validation report and threat assumptions. |
| `docs/entropy-extraction.md`, source descriptions | RAW described as before compression, “pure” hardware values; LSBs said to be dominated by physical noise. | Qualify by camera mode/codec; show measured low-bit structure. A decoded RAW file alone establishes neither statement. |
| `sample_entropy_grid` docstrings/log | Claims reduction of correlation and “dense entropy”; one masked nibble is stored in each byte. | Describe the actual grid and representation; upper four bits of each byte are zero. Do not call byte count an entropy count. |
| `docs/entropy-extraction.md`, `hash.py`, `PhotoRandSeed` | Perfect uniformity, any small entropy spread across output, secure 64-byte seed. | Describe deterministic SHA3 conditioning; state input entropy limits and missing lower bound. Avalanche is not an entropy proof. |
| `docs/entropy-expansion.md` | Unlimited output,128-bit nonce, prediction and backtracking resistance. | Specify dependency variant/counter bounds; remove state-compromise claims unsupported by tests. |
| Engine salting docstrings | Timestamp/PID ensure a unique sequence and are called environmental entropy. | They may vary but are predictable/guessable in common threat models; collisions and forked state remain possible. No cryptographic OS entropy is mixed. |
| `PhotoRandSeed.to_int_range` | Rejection described as astronomically unlikely and fairness absolute. | Correct for small ranges under a uniform 512-bit input; rejection can be substantial near large bounds or inevitable beyond 2^512. Seed entropy is not known to be 512 bits. |
| Integer/string/bool/float API claims | Uniformity depends on an ideal random input stream. | Describe the mapping guarantees and edge cases separately from source trust. See review reproductions for duplicated alphabets, advertised CLI alphabets and floating range endpoints. |
| Noise example comments | Assert quantum fluctuations and lack of correlation based on a normalized patch. | Label visualization as illustrative; it does not isolate those mechanisms. |

Priority before public presentation: correct the backtracking/prediction claims, distinguish SHA3 length from entropy, fix the LSB visualization description, explain compressed/padded low bits, and state that a disclosed RAW file is a disclosed seed in deterministic mode. Production behavior changes should be designed and reviewed separately from this baseline study.
