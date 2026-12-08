---
id: DOC-020
title: Original capture protocol
summary: Planned 96 Sony + 32 phone RAW captures for the legacy-sampler study
type: how-to
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# Additional photography protocol

> **Superseded on 2026-12-08 by DOC-001.** This plan was written for the legacy sampler and was not carried out. Current method and open work are in ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

This is a proposed acquisition plan, not completed experimental evidence. It targets the existing production pipeline first: full decoded sensor array, origin `(0,0)`, stride 64 on both axes, four LSBs, one nibble stored per byte, SHA3-512. Analyze prehash samples before experimenting with alternatives. No proposed number of photographs guarantees security or certification.

## Common setup and records

Use the Sony a7C and a smartphone already available. Rest the camera on a stable table or other existing support; a tripod is helpful but not required. Choose an unmoving indoor target or wall lit steadily by daylight; avoid people, leaves, changing shadows and flickering screens. A plain wall is a practical flat-field surrogate, not calibrated homogeneous illumination. Keep the camera and target in place. Use lens cap for dark frames; do not use fingers, which transmit light and can warm the lens. With a phone use an opaque cover without pressing/heating the device, and describe it.

Sony baseline: manual exposure, fixed focus, fixed white balance, single-shot drive, mechanical shutter if available, full-resolution uncompressed RAW, Auto ISO off, long-exposure noise reduction off, high-ISO noise reduction off where selectable, DRO/HDR and multi-frame modes off. Record firmware, shutter/drive mode and every setting even if believed irrelevant. Use self-timer or a light touch if no remote is available. Do not silently substitute compressed burst files.

Sony documents normal a7C RAW as 14-bit, with 12-bit restrictions for BULB, Long Exposure NR, and compressed continuous shooting. This makes recording mode a controlled variable. [Sony guide](https://helpguide.sony.net/ilc/2020/v1/en/contents/TP1000153457.html), [RAW type guide](https://helpguide.sony.net/ilc/2020/v1/en/contents/TP1000147776.html).

For every run record: run ID; camera make/model/serial alias; firmware; phone model/OS/app/version/API output mode; lens/focal length; aperture; ISO; shutter time; RAW compression; drive/shutter/NR/HDR settings; wall-clock start/end including timezone; monotonic capture order if app provides it; lighting/scene; warm-up duration; camera temperature metadata if available; ambient temperature only if a thermometer already exists. Otherwise temperature is **unknown**. Do not treat ambient temperature as sensor temperature. Record pauses and live-view/video activity as heating proxies, without claiming measured heat.

Preserve original RAWs and metadata. Copy to a project-local ignored folder when analyzing; never write into the existing NAS collection. Keep originals elsewhere under your own photography workflow. Use aliases in public manifests if images identify people/locations. A RAW intended to seed secrets and its sampled pool/digest must remain secret; demonstration datasets should never seed real credentials.

Naming: `PRV_20261205_A7C_S01_DARK_ISO0800_T0033333us_UC_B01_F0001.ARW`. Use one run directory and an accompanying `captures.jsonl` or CSV with one record per capture. Keep original camera filename in the record. Include image SHA256, file size, EXIF capture time, black/white levels, decoded/visible dimensions, CFA pattern and decoder versions in the analysis manifest. A filename states intended settings; metadata and a written log verify them. Never invent absent sensor temperature, exact ADC depth or preprocessing status.

## Essential preliminary evidence

### E1: Sony matched temporal sequences — 96 captures

Capture 16 independently exposed files for each of six conditions: dark and static lit scene at ISO 100, 800 and 3200. Use a fixed shutter time such as 1/60 s and fixed aperture such as f/8 throughout a paired ISO comparison. Start with a few pilot files solely to choose illumination so ISO 3200's target region is not saturated; label and exclude pilot files from the planned analysis. If the light level makes a meaningful comparison impossible, record the obstruction and choose a new fixed shutter/aperture for **all** conditions before collecting them.

Hold incident light, geometry and exposure constant across ISO so the gain effect can be examined. This makes decoded brightness change; that is intentional. A second design that keeps decoded brightness fixed by changing exposure answers a different question and belongs in the extended study. Do not mix the two designs in one plot labeled simply “ISO effect.” Dark captures use the same shutter/aperture and cap.

For each condition take two blocks of eight captures, about 1–2 seconds apart within blocks, with an explicit pause and recorded start/end times. Randomize the six condition orders within each block using a fixed recorded shuffle. Do not discard files that look noisy, uniform or unfavorable. Do not refocus/reframe between blocks. If a necessary change occurs, start a new run ID and preserve both runs. Two blocks help reveal drift; they do not prove independence.

Sixteen frames provide eight disjoint paired differences per condition and repeated estimates across frames. That is a practical discovery study, not a min-entropy bound. Analyze corresponding pixels across frames; a million spatial pixels cannot turn 16 time samples into a million independent temporal samples.

### E2: Smartphone comparison — 32 captures, conditional on real RAW support

Take 16 covered-lens and 16 static-lit captures at one fixed supported ISO and shutter. Record the chosen numeric values and keep focus, exposure and lens fixed. Disable HDR/night/beautification, scene optimization, temporal stacking and denoising where possible. Request single-frame Bayer RAW/DNG through an app that exposes manual RAW capture. Inspect the result's CFA/sample dimensions and metadata; do not trust a `.dng` suffix as proof of sensor mosaics.

On iPhone distinguish standard Bayer RAW from Apple ProRAW, which incorporates multi-image fusion. [Apple reference](https://developer.apple.com/documentation/avfoundation/capturing-photos-in-raw-and-apple-proraw-formats.md). On Android record RAW_SENSOR support and the capture metadata exposed by the app. [Android reference](https://developer.android.com/reference/android/hardware/camera2/CameraMetadata).

If the phone cannot deliver suitable RAW or manual controls, mark the comparison blocked and document precisely which model/app/mode was tried. Optionally collect the processed DNG as a separately labeled pipeline experiment; do not call it equivalent to a Sony Bayer RAW.

### Predeclared analysis for E1–E2

1. Verify file hashes, settings, decoded dimensions, black/white levels, CFA and compression. Report duplicates and failures. Analyze both production full-array samples and a separately labeled visible-only diagnostic.
2. Run the exact default sampler first on every frame. Report nibble counts, bit frequencies, constant bit planes, Shannon and plug-in min-entropy, horizontal/vertical/serial statistics, source repeats, and per-frame/condition variation. Label those estimates as empirical descriptions.
3. Use signed int32 RAW differences with a common display scale; separately reproduce the existing normalized-PNG delta to show the distinction. Compare disjoint pairs; use overlapping pairs only with explicit shared-frame dependence.
4. Inspect the four Bayer phases and center/edge regions separately. Check black/saturated fractions and row/column patterns. Build temporal pixel means/variance and residuals using held-out frames where possible. Do not learn and evaluate a prediction model on the same samples.
5. Only then sweep stride, offset and bit count. Select any candidate rule using the first block; report performance on the second block and on independent later runs. Include the default even when it performs poorly.
6. Publish all planned comparisons and outlier files. Use frame/block-level uncertainty summaries; do not bootstrap individual correlated pixels as independent observations. Count the many tests, emphasize effect sizes, and avoid declaring the source healthy because some p-values exceed a threshold.

## Extended investigation before the conference

These modules are independent; take them in the listed order if time/storage are limited. Record the actual deadline separately; no conference submission date is assumed here.

| Module | Captures | Controls / question |
|---|---:|---|
| X1 independent replication | Repeat E1's 96 Sony captures on 3 separate sessions/days (288 new files) | Same recorded setup, independently established each session. Tests reproducibility across session drift rather than treating one burst as general evidence. |
| X2 compression | 16 uncompressed +16 compressed at each of dark and static-lit ISO800 (64) | Fixed shutter/aperture, single shot, alternate order in small blocks. Different physical exposures mean arrays should not match; compare bit structure/conditional statistics. Do not reencode an existing file and call it a new acquisition. |
| X3 lighting and clipping | 16 per condition at ISO800: near black, ordinary exposure, near saturation, deliberately clipped target patch (64) | Fixed scene/aperture, vary shutter explicitly; record clipping fraction. Never point directly at the sun/laser. Ordinary room light or a bright wall suffices. |
| X4 exposure/dark current | 16 cap-on at each ISO100/800 and 1/1000s,1/30s, 1s, 10s (128) | NR off, no BULB, fixed drive. Block/randomize order; note warm-up. Exposure and temperature can interact. |
| X5 NR/mode effect | 16 per baseline/Long Exposure NR on, matched 1s cap-on (32), optional compressed single vs burst 16+16 | Explicit changed mode may change resolution or preprocessing. A noise-reduction dark subtraction can introduce its own correlations. Do not conflate with the baseline source. |
| X6 warm-up proxy |16 cap-on immediately after a long off period +16 after 15 min of ordinary live view at fixed settings (32) | Treat as elapsed-operation contrast; sensor temperature stays unknown unless actually measured. Do not externally heat/cool equipment. |
| X7 stronger temporal model |256 consecutive static frames and256 dark frames at one selected mode (512) | Finite per-pixel time series permit held-out predictors, temporal autocorrelation and stationarity analysis. Split chronologically; quantify remaining uncertainty and environmental drift. |
| X8 phone processing |16 standard RAW +16 computational RAW under matched settings where supported (32) | Distinguish exposure, app behavior, dimensions and per-frame processing. Keep unsupported modes explicitly unavailable. |

Counts provide replication and model diagnostics, not a universal security sample-size theorem. For full source assessment, define a stationary symbol stream and physical restart event first. SP800-90B calls for at least 1,000,000 sequential source samples and 1000 × 1000 restart data; see §§3.1.1–3.1.4 of [the standard](https://doi.org/10.6028/NIST.SP.800-90B). These requirements are different from “take one megapixel photo.”

For a production frame of dimensions H×W the default collects `ceil(H/64)*ceil(W/64)` symbols. Estimate required frame volume as `ceil(1_000_000 / symbols_per_frame)` only after defining how frames form the source sequence. This is a storage/planning calculation, not justification that these samples are IID or stationary. Do not concatenate camera models, ISO modes, offsets or repeated copies to satisfy a minimum size. The restart design may require controlled power cycles, decoder/source initialization definitions and hundreds or thousands of captures; obtain a source-review plan before attempting a formal campaign.

## Optional specialized work

- Stable characterized illumination, integrating sphere or diffuser and calibrated photodiode: separate photon statistics from lighting drift and establish a photon-transfer model. A wall/daylight surrogate cannot establish quantum-only min-entropy.
- Controlled sensor temperature monitoring/chamber: measure actual temperature dependence and dark signal; ordinary consumer body thermometers do not establish die temperature.
- Raw ADC/electronics access or manufacturer processing documentation: understand black calibration, defective-pixel correction, gain changes and coding. This may require unsupported hardware; no camera modification is assumed.
- Independent entropy-source/cryptography review: validate a conditional min-entropy model, thresholds, extractor budget and state-management design. Treat official-tool results and output batteries as components of the evidence, not proof by themselves.

Bring back the essential 128 files (or 96 Sony files if phone RAW is unavailable), capture log and settings screenshots or transcriptions. That is the smallest proposed next study that directly tests the current implementation over light/dark, gain and temporal behavior with replication.
