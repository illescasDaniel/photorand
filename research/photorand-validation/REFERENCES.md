---
id: DOC-008
title: Primary references
summary: Numbered primary sources (R1-R21): papers, NIST standards, LavaRand patent, Cloudflare posts, Python secrets
type: reference
status: current
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by:
---
# References

Verified on 2026-12-05. These are primary sources, standards, author manuscripts, or maintainers' documentation. References describe their systems; none validates PhotoRand. Drafts are distinguished from final publications. Local experimental results are cited separately in the report.

| ID | Source and version | Relevant scope |
|---|---|---|
| R01 | [NIST SP 800-90B, January 2018](https://doi.org/10.6028/NIST.SP.800-90B), [publication page and errata notice](https://csrc.nist.gov/pubs/sp/800/90/b/final) | Entropy-source design, IID/non-IID tracks, conditioning, health tests. Publication page identifies two potential corrections, May 29, 2025; consult errata before a compliance assessment. |
| R02 | [NIST SP 800-90A Rev. 1, June 2015](https://doi.org/10.6028/NIST.SP.800-90Ar1) | Defined DRBG mechanisms and state/reseed requirements. Publication page links Rev. 2 as a draft; do not silently substitute it. |
| R03 | [NIST SP 800-90C, September 2025 final](https://doi.org/10.6028/NIST.SP.800-90C) | Complete RBG constructions combining qualified entropy sources and specified deterministic mechanisms. Calling this document merely a draft is stale. |
| R04 | [NIST official entropy assessment implementation](https://github.com/usnistgov/SP800-90B_EntropyAssessment) | C++ assessment tools; record the exact revision actually run in experimental results. Tool execution is not source validation. |
| R05 | [NIST SP 800-22 Rev. 1a, April 2010](https://csrc.nist.gov/pubs/sp/800/22/r1/upd1/final) | Output statistical tests. The abstract explicitly says statistical tests cannot replace cryptanalysis. |
| R06 | [EMVA 1288 Release 4.0 Linear, June 16, 2021](https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf) | Sensor model, shot/read/dark noise, DSNU/PRNU, defects, and temporal variance from frame differences. Sections 2–4. |
| R07 | [EMVA 1288 Release 4.0 General, June 16, 2021](https://www.emva.org/wp-content/uploads/EMVA1288General_4.0Release.pdf) | Nonlinear camera pipelines and quantization limitations; use when the linear model fails. |
| R08 | Rongzhong Li, [A True Random Number Generator Algorithm From Digital Camera Image Noise For Varying Lighting Conditions](https://borntoleave.github.io/resource/RzL_TRNG_final.pdf), IEEE SoutheastCon 2015, [DOI](https://doi.org/10.1109/SECON.2015.7132901) | The paper linked by the article; author-hosted manuscript was read in full. Processed RGB, boundary exclusion, one-LSB default, alternate-frame flipping and transposition. |
| R09 | B. Sanguinetti, A. Martin, H. Zbinden, N. Gisin, [Quantum random number generation on a mobile phone](https://arxiv.org/abs/1405.0435), 2014, [author manuscript HTML](https://arxiv.org/html/1405.0435v1) | Characterized illumination/sensor response and extractor; separates modeled quantum contribution from classical effects. Related published article: Physical Review X 4, 031056, DOI 10.1103/PhysRevX.4.031056. |
| R10 | L. C. Noll, R. G. Mende, S. Sisodiya, [US5732138A](https://patents.google.com/patent/US5732138A/en), SGI, filed 1996, published 1998 | Original LavaRand primary design record: digitize chaotic system, hash, seed PRNG. A patent is a design record, not a security evaluation. |
| R11 | Cloudflare, [Randomness 101: LavaRand in Production](https://blog.cloudflare.com/randomness-101-lavarand-in-production/), 2017 | Physical-source motivation and deployment context. |
| R12 | Cloudflare, [LavaRand in Production: The Nitty-Gritty Technical Details](https://blog.cloudflare.com/lavarand-in-production-the-nitty-gritty-technical-details/), 2017 | Additional entropy, multi-source mixing, threat model, integration with OS randomness. Historical account; not a claim about their current fleet. |
| R13 | [cryptography 46.0.3 symmetric encryption docs](https://cryptography.io/en/46.0.3/hazmat/primitives/symmetric-encryption/) | Original ChaCha20 contract: 64-bit little-endian counter followed by 64-bit nonce. |
| R14 | [cryptography current symmetric encryption docs](https://cryptography.io/en/latest/hazmat/primitives/symmetric-encryption/), [49.0.0 changelog](https://cryptography.io/en/latest/changelog/#v49-0-0), [51.0.1 documentation source](https://raw.githubusercontent.com/pyca/cryptography/51.0.1/docs/hazmat/primitives/symmetric-encryption.rst) | Contract changed in 49.0.0 (2026-06-12): 32-bit little-endian counter, 96-bit nonce; overflow raises ValueError. Match interpretation to installed version. |
| R15 | [RFC 8439, June 2018](https://www.rfc-editor.org/rfc/rfc8439), especially §§2.3–2.4 | IETF ChaCha20: 256-bit key, 32-bit block counter, 96-bit nonce, 64-byte blocks. |
| R16 | [rawpy source, `_rawpy.pyx`](https://github.com/letmaik/rawpy/blob/main/rawpy/_rawpy.pyx), [RawPy API](https://letmaik.github.io/rawpy/api/rawpy.RawPy.html) | `raw_image` accesses decoded sensor storage including margins; not `postprocess()` output. Pin installed version for precise behavior. |
| R17 | [LibRaw source definitions](https://github.com/LibRaw/LibRaw/blob/master/libraw/libraw_types.h), [decoder source](https://github.com/LibRaw/LibRaw/blob/master/src/decoders/decoders_dcraw.cpp) | Primary implementation evidence for camera-specific unpacking and Sony compressed RAW modes. Moving branches are pointers; record installed LibRaw version. |
| R18 | [Sony a7C file format guide](https://helpguide.sony.net/ilc/2020/v1/en/contents/TP1000153457.html), [RAW file type](https://helpguide.sony.net/ilc/2020/v1/en/contents/TP1000147776.html) | a7C 14-bit/12-bit mode restrictions and compressed/uncompressed selection; settings materially change what low bits mean. |
| R19 | [Apple AVFoundation: RAW and Apple ProRAW](https://developer.apple.com/documentation/avfoundation/capturing-photos-in-raw-and-apple-proraw-formats.md) | Standard RAW and ProRAW differ; ProRAW incorporates multi-image fusion. DNG extension alone does not establish a single sensor exposure. |
| R20 | [Android CameraMetadata API](https://developer.android.com/reference/android/hardware/camera2/CameraMetadata) | RAW capability, RAW_SENSOR, hardware metadata. Verify the actual phone, app and selected output mode. |
| R21 | [Python secrets documentation](https://docs.python.org/3/library/secrets.html), [os.urandom](https://docs.python.org/3/library/os.html#os.urandom) | Established OS-backed application baselines; `secrets` is recommended for security-sensitive random values. |
| R22 | [Adobe: Understanding Digital Raw Capture](https://www.adobe.com/digitalimag/pdfs/understanding_digitalrawcapture.pdf) | CFA sampling and RAW/JPEG distinction. Introductory whitepaper, not a guarantee of modern camera unprocessedness. |
| R23 | [Published PhotoRand article](https://www.daniel-ir.eu/blog/photorand) | Object of audit, not independent evidence. Retrieval record and user-authored text snapshot in `sources/`. |
| R24 | [Sony ARW2 compression: artifacts and credible repair](https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/28/2/art00020), Electronic Imaging, 2016 | Peer-reviewed analysis of lossy ARW2 reconstruction; distinguish from lossless RAW formats and unrelated newer Sony modes. |

Web text extraction sometimes failed (article, rawpy old domain, Sony guessed URL); direct HTTP retrieval or canonical alternative succeeded where described. NIST PDF direct download returned HTTP 403 while the web tool could read it. No unavailable full text is represented as read. Live URLs can change; environment and article snapshot hashes support this investigation's provenance.

## 2026-12-08 security-assessment addition

| ID | Primary source | Relevant scope |
|---|---|---|
| R25 | M. Tomamichel, C. Schaffner, A. Smith, R. Renner, [Leftover Hashing Against Quantum Side Information](https://arxiv.org/html/1002.2436v1), Lemma 1 | Conditional min-entropy and independently seeded two-universal hashing. The illustrative block requirements in CAMERA_SECURITY_ASSESSMENT.md are not measured camera budgets or guarantees for fixed SHA3. |
