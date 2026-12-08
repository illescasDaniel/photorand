---
id: DOC-007
title: Camera RNG literature notes
summary: Sensor noise physics, prior camera RNG papers, LavaRand and Cloudflare, NIST SP 800-90A/B/C and how each applies to PhotoRand
type: reference
status: current
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by:
---
# Sensor entropy, standards and prior systems

## What physical mechanism could supply entropy?

### Takeaway
Consumer sensors can record stochastic variation, but a spatial histogram of a stored photograph cannot isolate its unpredictable part. PhotoRand needs a camera/mode/source model before a numerical cryptographic entropy claim is defensible.

### Cited findings
- Photon counting under the ordinary illumination model has Poisson fluctuations; read electronics and thermally generated charge add variation. Quantization and saturation affect the digitized distribution. Stable offsets and sensitivities differ by pixel (DSNU/PRNU); they are not fresh temporal noise. The EMVA standard explicitly separates temporal noise from nonuniformity and uses paired images to remove stable components. [R06](REFERENCES.md), [R07](REFERENCES.md).
- Camera-specific RAW decoding and reconstruction exist before `raw_image` is exposed; bypassing demosaicing does not reverse camera-side changes. Sony ARW2 can be lossy, and a7C recording mode can change effective resolution. [LibRaw source](https://github.com/LibRaw/LibRaw/blob/master/src/decoders/decoders_dcraw.cpp), [Sony guide](https://helpguide.sony.net/ilc/2020/v1/en/contents/TP1000153457.html), [ARW2 study](https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/28/2/art00020).
- Smartphone ProRAW applies multi-image fusion; a DNG need not be an untouched Bayer frame. [Apple](https://developer.apple.com/documentation/avfoundation/capturing-photos-in-raw-and-apple-proraw-formats.md).

### Inferences for PhotoRand
- Model a pixel schematically as a scene-dependent mean plus stable pixel/row/column terms plus time-varying noise, followed by gain, clipping, digitization and encoding. This is a working measurement model, not an established distribution for the assets.
- Shot noise and fluctuating dark/read components are candidate entropy contributors. Fixed patterns, hot-pixel locations, gradients and ADC code structure are potentially predictable. Defects can have stochastic components, but merely seeing a defect is not evidence of fresh entropy.
- Four low bits could vary richly when digitized fluctuations cover many codes. That fails with clipping, very low temporal variation, padded/shifted codes, lossy reconstruction, denoising, correlated readout, or known/replayed files. ISO can amplify existing noise without adding independent physical uncertainty.
- Dark current is not synonymous with thermal agitation: distinguish its mean, shot fluctuations, and electronic read noise. Photons are absent in an ideal dark exposure; calling all dark-frame variation quantum shot noise from light is incorrect.
- A frame difference cancels an unchanged scene and stable additive pattern only approximately. Registration, flicker, exposure drift, moving objects and gain changes remain. Overlapping differences D(t)=X(t+1)-X(t) share a frame and can have lag-one correlation even if X frames are independent; compare disjoint pairs too.
- For an adversary holding the exact decoded file, source uncertainty is zero. Historical physical randomness does not make a public stored bitstring secret.

### Gaps
No current evidence isolates a quantum component or bounds it against an adversary. Native ADC resolution, camera preprocessing, temperature, scene knowledge and capture independence need explicit verification per asset/mode. Even a high marginal LSB entropy value cannot supply those missing facts.

## What do previous camera RNG systems establish?

### Takeaway
They establish feasibility under their designs and assumptions. They do not establish the soundness of PhotoRand's 64/4 rule.

### Cited findings
- Li's 2015 paper studies 8-bit RGB from a ThinkPad webcam and iPhone 5s. It excludes boundary values, normally uses one low bit, flips alternate frames and transposes output. It reports output test passes; its model-specific noise table gives a four-bit threshold of standard deviation 11.43 levels. [Author manuscript](https://borntoleave.github.io/resource/RzL_TRNG_final.pdf).
- Sanguinetti et al. characterize illuminated sensors, separate a modeled photon contribution, and apply an extractor with a compression factor chosen from that characterization. [Author manuscript](https://arxiv.org/html/1405.0435v1).
- SGI's original patent hashes digitization of a chaotic system to seed a PRNG. [Original design record](https://patents.google.com/patent/US5732138A/en).
- Cloudflare's 2017 deployment description mixes camera-derived input with other sources and injects additional randomness into OS systems; it analyzes observation/manipulation of sources. [Technical account](https://blog.cloudflare.com/lavarand-in-production-the-nitty-gritty-technical-details/).

### Inferences for PhotoRand
Li's RGB sample units and camera pipeline differ from decoded Sony/Canon RAW values. Its threshold cannot justify choosing four RAW bits. Alternating bits and reordering data do not themselves create entropy, and passing output tests is not a conditional min-entropy bound. PhotoRand's simpler fixed single-file pipeline lacks the calibrated illumination/extractor analysis of Sanguinetti and the multiple secret inputs of Cloudflare. Do not copy their security or throughput claims.

### Gaps
This study does not independently reproduce those papers' acquisitions or test suites. Their reported rates are not PhotoRand performance measurements.

## How should standards and cryptographic conditioning be interpreted?

### Takeaway
Use standards to structure evidence. Do not equate invoking SHA3 or ChaCha20 with a validated entropy source or DRBG.

### Cited findings
- SP 800-90B defines source assessment, IID/non-IID tracks and health tests. Sequential assessment calls for at least one million source samples; restart assessment uses 1000 restarts × 1000 samples. Its conditioning sections require assessed input entropy. [R01](REFERENCES.md), §§3.1.1–3.1.5, 4, 6.
- SP 800-90A Rev. 1 specifies particular hash/block-cipher DRBGs; SP 800-90C became final in September 2025 and specifies complete RBG constructions. [R02–R03](REFERENCES.md).
- `cryptography` changed ChaCha20's counter/nonce contract in version 49.0.0. Compare [46.0.3](https://cryptography.io/en/46.0.3/hazmat/primitives/symmetric-encryption/) with [51.0.1 source](https://raw.githubusercontent.com/pyca/cryptography/51.0.1/docs/hazmat/primitives/symmetric-encryption.rst); [RFC 8439](https://www.rfc-editor.org/rfc/rfc8439) specifies the IETF variant.
- SP 800-22 cautions that statistical testing cannot replace cryptanalysis. [NIST publication](https://csrc.nist.gov/pubs/sp/800/22/r1/upd1/final).

### Inferences for PhotoRand
- Deterministic processing cannot manufacture entropy. A 512-bit digest has at most 512 bits of entropy and at most the source's conditional entropy; neither upper bound is a lower bound. Avalanche measures sensitivity, not uniformity for arbitrary input distributions.
- The vetted-hash analysis of SP 800-90B can inform a future design once its source assumptions, entropy input budget and conditioning rules are met. Merely using an approved hash does not establish those premises. A seeded universal-hash extractor could offer a different formal argument given a valid conditional min-entropy bound and an appropriate independent seed; it cannot repair an unmeasured source by itself.
- File-level duplicate detection and simple health checks would catch gross errors. Repetition-count/adaptive-proportion tests must run on a defined preconditioning symbol stream with source-specific thresholds. Reinitializing tests per file, reading pixels in an arbitrary order, and lacking a bound on healthy behavior limit their interpretation. Deterministic noise can pass them.
- Marginal Shannon entropy, plug-in min-entropy, conditional frequency estimates and a source security lower bound are different quantities. Do not multiply marginal values by pixel count on the basis of spacing alone.
- ChaCha's computational expansion relies on a sufficiently unpredictable secret key. It does not collect more physical entropy. The current retained seed, fixed key and absent reseed mechanism preclude blanket state-compromise recovery claims; see [implementation review](IMPLEMENTATION_REVIEW.md).

### Gaps
No full 90B validation or 90C conformance is claimed. The default grid has far fewer samples per frame than a million; aggregating scenes/modes cannot silently substitute for a stationary source. A shutter actuation is not automatically a defined source restart. Exact official-tool run status belongs in [experimental notes](EXPERIMENT_NOTES.md).

## Which applications follow from the evidence?

### Takeaway
PhotoRand is well suited to education and research now. Additional-source use is a plausible engineering direction; standalone key generation needs evidence absent here.

### Cited findings
Python provides OS-backed `secrets` for security-sensitive values and `os.urandom` for random bytes. [Python documentation](https://docs.python.org/3/library/secrets.html), [OS interface](https://docs.python.org/3/library/os.html#os.urandom).

### Inferences
| Application | Assessment |
|---|---|
| Keys, tokens, passwords | Prefer OS-backed APIs. Do not rely on an unassessed photograph alone. |
| Supplemental entropy | Investigate a reviewed combiner with independent secret OS randomness and domain separation; do not credit camera bits without a model. |
| Embedded collection | Requires live acquisition, health checks, isolation from attacker input, resource measurements and recovery design. Existing files are not continuous collection. |
| Scientific Monte Carlo | Reproducible, well-studied PRNGs are often preferable. Validate the simulation and generator separately. Physical origin is not a scientific accuracy requirement. |
| Games/procedural content | Reproducible streams are useful; photo-derived seeding can be an artistic interface. |
| Lotteries/adversarial games | Need governance, auditability, commitment/verification and trusted sampling as well as an unpredictable generator. A photo cannot guarantee fairness. |
| Education | Strong fit: visualize correlations, demonstrate predictable hashes that look random, distinguish physical collection from deterministic expansion. |

### Gaps
No application-specific certification, production deployment review or replacement for the OS CSPRNG is justified by this investigation.
