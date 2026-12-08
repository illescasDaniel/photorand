---
id: DOC-019
title: Source-model feasibility plan
summary: Proposed 24-photo illuminated pilot for a block min-entropy bound; not run
type: explanation
status: superseded
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by: DOC-001
---
# Source-model feasibility plan

> **Superseded on 2026-12-08 by DOC-001.** This plan was written for the legacy sampler and was not carried out. Current method and open work are in ([DOC-001](../../docs/whole-frame-entropy.md)). Kept unchanged below as historical evidence.

2026-12-08. Proposed follow-up to the [camera security assessment](CAMERA_SECURITY_ASSESSMENT.md). This is a reviewable experimental plan, not an active acquisition job. **No new photos have been taken or scheduled.**

## Question and acceptance standard

Can a specified, private Sony a7C RAW capture retain a conservatively bounded amount of uncertainty for an attacker who knows the scene, settings, sensor characteristics and earlier captures? Exact-RAW disclosure and attacker-supplied sources already fail camera-only secrecy by replay. This plan investigates only the honest-camera, private-capture case.

Let X be the whole selected source block and E the attacker's information. The eventual requirement is a defensible lower bound on `H_min(X | E)`, with explicit source conditions, confidence/estimation error, leakage and dependence assumptions. A predictor's loss, a unique file hash or a single-pixel entropy estimate cannot supply that block bound. Multiplying an estimated per-pixel quantity by 5,985 requires a justified dependence model.

The first pilot would assess whether a physical model is feasible. **It would not establish a cryptographic entropy allowance.** A positive final result would additionally need a suitable extraction construction and budget, source monitoring and independent technical review. A failed or inconclusive model leaves the camera allowance unestablished; the OS-backed engine remains the secure application path.

## What is missing from the saved dark data

Dark frames reveal temporal digital variation and processing effects. They do not determine conversion gain in electrons per code, a photon count distribution or the amount of quantum noise hidden from an adversary. Amplifying a digital signal at higher ISO does not measure additional physical entropy.

A candidate model relates each digital code to pixel offset, sensor gain, incident photons, technical noise, quantization and the actual firmware/decoder transformation. Poisson arrivals, Gaussian read noise, independence, linearity and stationary illumination are hypotheses to investigate, not facts assumed from the RAW extension or NR-off setting. Classical/technical fluctuations must be treated conservatively as attacker-known when claiming a quantum contribution.

The published [camera QRNG experiment](https://arxiv.org/html/1405.0435v1) characterized its illuminated sensor response and modeled the quantum contribution separately. Its results cannot be transferred to this Sony model, firmware or four-LSB sampler. The [EMVA sensor-characterization framework](REFERENCES.md) is relevant to mean/variance measurements, but applying that framework alone is not a cryptographic proof.

## Proposed 24-photo pilot

This proposal exceeds the previous budget: the completed campaign saved 244 files, and the user's ceiling was 250. Taking this pilot would require a **new explicit budget of 24 additional saved photos, total 268**, plus renewed camera access. No camera commands should be run from this document. Preserve all camera media and every downloaded file; PC-only download remains the intended destination.

| Condition | Frames | Purpose |
|---|---:|---|
| Matched lens-cap dark reference | 6 | Offset and temporal technical-noise comparison |
| Uniform scene, low illumination/exposure | 6 | First illuminated mean/variance point |
| Same scene, middle illumination/exposure | 6 | Response change with exposure |
| Same scene, higher illumination/exposure | 6 | Check linearity and saturation margin |
| Total | 24 | Feasibility only |

Use the middle lit exposure time for the dark reference; it is matched only to that lit condition. Do not subtract this dark variance from other exposure times without a validated model.

Use fixed ISO 3200, uncompressed RAW, Long Exposure NR off, DRO off, manual exposure/focus/white balance and single shooting. Confirm actual bit depth and processing metadata on every frame. This ISO has an existing dark comparison; choosing it is not an entropy optimization. Fix aperture, camera position, illumination and target geometry. Use ordinary non-BULB shutters. Exact shutter times must be recorded before acquisition after the scene/light is chosen; arbitrary preset times cannot guarantee usable illumination levels.

Acquire two blocks of three frames per condition, recording order, times and available temperature information. Retain the complete acquisition order for drift analysis. Avoid auto settings and lighting that visibly flickers; record light source and any available stability measurements. A wall/daylight scene could establish basic feasibility, but would not provide calibrated photon flux or prove immunity to flicker or drift. Light stability must be measured or conservatively bounded before a security model uses it.

The first designated lit frame is a validity gate, counts toward the 24, and must be retained. Stop if it shows saturation, severe clipping, unhelpful exposure or incorrect processing; do not silently replace it or take extra setup photos. Saved invalid frames count toward the ceiling. Any future controller must also bound shutter attempts, log timeouts without blind retries, and preserve the previous campaign's two failed attempts in the actuation history. A saved-file ceiling does not by itself bound shutter use.

## Analysis declared before capture

Keep decoded full uint16 data and metadata. Analyze the active array, optical margins and individual CFA phases separately. Preserve the current stride-64 origin-(0,0) profile and the frozen one-LSB candidate as explicit comparison profiles; do not choose a security profile using the most favorable result.

Use three disjoint frame pairs per condition to examine temporal difference variance alongside frame means. Frame differences can suppress stable pixel offsets under a stable scene; temporal drift and correlated noise can invalidate the usual variance interpretation. Examine row/column structure, spatial and temporal covariance, clipping, quantization steps and mean/variance response. Values below a metadata black level are not automatically hard ADC clipping.

Use the first three frames per condition for exploratory model fitting and the later three for an initial check of its predictions. This tiny holdout has little statistical power. Account explicitly for timing and pair construction; the third disjoint pair spans the two blocks. Fit no positive security allowance from this pilot. Keep failed model checks and alternative explanations in the results.

Stop a linear-response model if illumination drift, nonlinear firmware behavior, unexplained clipping or dependence prevents a conservative interpretation. A more complex fit must earn independent validation; it cannot repair missing physical knowledge merely by matching the observed histogram. Uncompressed and NR-off do not establish that all internal processing is absent.

## Decisions after the pilot

If the response model is plausible, specify the additional calibration needed: conversion gain and ADC mapping, illumination statistics/stability, technical-noise treatment, dependence bounds and operating conditions. Consult relevant sensor documentation or a specialist where the camera's undocumented pipeline prevents a defensible inference. Quantify uncertainty in each parameter and propagate it into a conservative whole-block conditional bound.

Only then design a separately budgeted validation dataset, including independent sessions and relevant operating extremes. A standards assessment may require substantially more data and physical restarts; concatenating extra bits or pretending rows are restarts does not satisfy those requirements. The old 529-photo plan remains inactive.

The next deliverable would be a source model that either supports a bounded claim under explicit assumptions or explains why this camera/profile cannot support that claim. More photographs alone cannot guarantee either outcome. Until that work succeeds, no positive camera-only secret-output budget is justified.
