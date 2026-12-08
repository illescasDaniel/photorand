---
id: DOC-011
title: Experiment notes
summary: Provenance and command log of the original validation experiments
type: reference
status: current
updated: 2026-12-08
verified:
covers: []
related: []
supersedes:
superseded_by:
---
# Experiments on actual PhotoRand code

## What was measured, and how closely does it match production?

### Takeaway

All 16 selected paths now have complete results, covering 15 unique RAW file contents and six camera models. Byte-for-byte equality with the actual production default and all relevant high-level APIs is verified for each path; a research-only failure on linear RAW was corrected without changing production.

### Cited findings

The complete archive inventory contains 6,012 paths: Sony ILCE-7C 4,592; Canon EOS 600D 784; Canon EOS M200 562; iPhone 14 Pro 58; Pixel 10a 11; iPhone 7 Plus 5. Only the 16 selected paths were decoded for source experiments. Preview and RAW metadata remain grouped by IFD; unknown scene type, temperatures and ambiguous sensor bit depth remain unknown. Source: [inventory.csv](results/inventory.csv), [inventory_summary.json](results/inventory_summary.json).

Selection used metadata before source statistics: all four fixtures, then the median ISO observation for every model, then the lowest ISO observation for every model, capped at 12 NAS paths. Filename sorting resolves ISO ties; it does not select independent or controlled captures. No highest-ISO tier fits after these first 12 NAS observations. `frame_03` and `frame_10` have identical source SHA256, so 16 paths represent 15 unique files. Source: [selection.json](results/selection.json), [coverage.json](results/coverage.json), [default_summary.json](results/default_summary.json).

For each frame the source analysis measures all 72 stride/mask combinations: strides 1,2,4,8,16,32,64,128,256 and 1–8 low bits. It also measures five starting offsets, four row/column parity subsets, four quadrants, the visible rectangle, and odd strides 63 and 65. The two linear RAWs add four separate component rows each. Total: 1,416 rows, including 1,152 full-grid rows. The merged CSV is rebuilt from the complete selected per-frame outputs; the resume preserved nine completed frames and completed seven, including the previously failed linear frame. Source: [config](config/experiment.json), [analyze.py](scripts/analyze.py), [source_metrics.csv](results/source_metrics.csv), [coverage.json](results/coverage.json).

Production computes `(a[::64, ::64] & 15).astype(np.uint8).flatten().tobytes()`: one byte per four-bit symbol, with zero high nibble, no nibble packing. It slices the first two axes of whatever `rawpy.raw_image` exposes, including every component of a linear RAW. The research utility initially unpacked the shape as two values and failed on the iPhone's `(3024,4032,4)` array; that was a research error. The corrected diagnostics preserve the actual interleaved byte order and spatial axes and separately report each component. Tests cover a multi-component array and crop sample cap. Source: [production sampler](../../src/photorand/low_level/sample.py), [research utility tests](tests/test_metrics.py), [utility_tests.txt](results/utility_tests.txt).

All 16 API proof records assert equality between research bytes and production bytes, SHA3-512 and the master pipeline, the high-level `PhotoRandSeed` digest, and the 2,000-byte stream generated in one call versus two 1,000-byte calls on repeated salt-disabled initialization. The first and next blocks differ within one initialized engine. These checks cover compatibility and deterministic reuse, not physical entropy. Source: [production_proof.py](scripts/production_proof.py), [production_api_proof.json](results/production_api_proof.json).

### Inferences and limits

The exact default corresponds to 5,985 symbols on the Sony fixtures and 4,620 on the Canon EOS 600D; the Canon visible rectangle has 4,510, so using visible data silently changes the algorithm. Source: [frame_00](results/frame_00.json), [frame_03](results/frame_03.json). The library's documentation describes 2D data, but its actual NumPy operations accept the observed 3D layout; flattening away a component or selecting only RGB would be a different sampler.

## What do the pre-hash measurements support?

### Takeaway

Several conventional-camera samples have nearly uniform low-bit marginals. The smartphone results expose substantial bias, a deterministic zero component, and sensitivity to fixed-grid parity. No number here is a defensible cryptographic entropy lower bound.

### Cited findings

The following are descriptive plug-in estimates from default stride64/LSB4 bytes. `H` is marginal Shannon entropy and `Hmin` is `−log2(max observed symbol frequency)`, both in bits per four-bit symbol. The repeated Canon copy is deliberately retained and labeled.

| Frame | Camera | ISO | Symbols | H | Hmin |
|---|---|---:|---:|---:|---:|
|00|Sony ILCE-7C|100|5985|3.999390|3.896084|
|01|Sony ILCE-7C|2500|5985|3.998308|3.832890|
|02|Sony ILCE-7C|2500|5985|3.997721|3.846696|
|03|Canon EOS 600D|100|4620|3.997256|3.833827|
|04|Canon EOS 600D|100|4620|3.997930|3.874469|
|05|Canon EOS M200|640|6336|3.998721|3.901436|
|06|Sony ILCE-7C|160|5985|3.998658|3.899677|
|07|Pixel 10a|53|3185|3.996684|3.829723|
|08|iPhone 14 Pro|800|12096|3.442799|1.544390|
|09|iPhone 7 Plus|20|3024|3.994661|3.710493|
|10|Canon EOS 600D, duplicate03|100|4620|3.997256|3.833827|
|11|Canon EOS M200|100|6336|3.995868|3.758992|
|12|Sony ILCE-7C|50|5985|3.997459|3.888924|
|13|Pixel 10a|29|2961|3.995789|3.797159|
|14|iPhone 14 Pro|25|12096|3.578578|1.688414|
|15|iPhone 7 Plus|20|3024|3.688602|2.579249|

Source for every table cell: [default_summary.json](results/default_summary.json), with full distributions and diagnostics in the corresponding `frame_*.json` files and [source_metrics.csv](results/source_metrics.csv).

Both iPhone 14 Pro arrays expose four interleaved components, `raw_pattern=None`, decoder color description `RGBG`, black levels all zero and white level 65535. At default sampling component3 contributes exactly 3,024 zero symbols to each 12,096-byte pool. Its empirical Shannon and min-entropy are zero. The first three components' empirical marginal min-entropy ranges are 2.932886–3.066387 at ISO800 and 3.556618–3.667425 at ISO25; treating all components as the actual production pool reduces the result to 1.544390 and 1.688414 respectively. The zero component's role in this decoder layout is consistent with padding/unused storage, not evidence of stochastic measurements. The experiment establishes the zeros, not camera internals. Source: [frame_08](results/frame_08.json), [frame_14](results/frame_14.json), [linear component figure](figures/linear_raw_components.png).

For the iPhone 7 Plus frame15, odd strides63/65 produce Hmin3.2013/3.2745, compared with default64 Hmin2.5792. Default-grid offsets(0,1)/(1,0) produce3.0192/3.0946. This is a material fixed-grid sensitivity in the existing sample. The same-model same-ISO frame09 has default Hmin3.7105, so the results do not identify ISO as the cause. The other scene, processing and capture conditions are uncontrolled. Source: [frame_15](results/frame_15.json), [frame_09](results/frame_09.json), [camera/ISO comparison](figures/camera_and_iso_comparison.png).

Default horizontal/vertical pooled correlations for iPhone14Pro frame08 are0.4770/0.4794 and frame14 are0.4235/0.3979. These correlations pool the same-position component values and reflect component distribution differences, including the zero component; they must not be interpreted as isolated physical spatial noise correlation. The individual component diagnostics are available separately. For conventional mosaic samples most measured correlations are small, which does not demonstrate independence. Source: [correlation diagnostics](figures/correlation_diagnostics.png), [source_metrics.csv](results/source_metrics.csv).

The official NIST tool revision `87c104d0ed4cbc96103e7b8b38d6f2c7e0a6b289` reported, on the 5,985-symbol production pool, `H_original=3.727324`, `H_bitstring=0.698257`, and combined result2.793028. It explicitly warns of fewer than1,000,000 samples: this is an undersized diagnostic and cannot be accepted as a validated bound. On a different dataset consisting of the first1,000,000 dense LSB4 samples, the non-IID combined result is3.549276; the IID path reports3.969627 but **fails IID permutation tests**, despite exit code0. Neither result transfers to the default sampler or establishes a physical source model. No restart tests or documented passed official selftests are available. Source: [run manifest](results/nist_runs.json), [default output](results/nist_default_non_iid.txt), [dense non-IID output](results/nist_dense_non_iid.txt), [dense IID output](results/nist_dense_iid.txt).

The Sony DSC03088/03089 pair shares capture timestamp second and reported settings, without controlled acquisition records. Corresponding raw values are equal at0.6891% of positions, raw temporal correlation sampled every8 pixels is0.983903, and default LSB4 temporal correlation is0.002389. Differences have mean−1.00935 and standard deviation98.64355 sensor units. Default difference low-nibble H=3.998043, Hmin=3.864141. Motion, scene and lighting changes remain confounders. The article-style normalized absolute-difference heatmap is reproduced separately from the signed raw-value difference. Source: [temporal results](results/temporal_comparison.json), [temporal.py](scripts/temporal.py), [difference figure](figures/temporal_difference.png).

Fresh production API timings across16paths: ingest0.0432–0.6091s, sampling58–327µs, hash18–64µs; sensor arrays23,944,032–97,542,144bytes. These are single-run hardware/cache-dependent observations; decode generally dominates the default extraction. Process peakRSS is a cumulative per-process maximum, not per-frame memory cost. The four oldest fixture records contain invalid `total_analysis_seconds` values smaller than the sum of their per-configuration timings. Original numbers are retained with `total_analysis_seconds_valid=false` and explanatory quality fields in frame/inventory/summary JSON. Figures use per-configuration timings, not those invalid totals. Source: [production API measurements](results/production_api_proof.json), [performance chart](figures/analysis_performance.png), [summarize.py](scripts/summarize.py).

### Inferences and gaps

Frequency estimates use all grid symbols, while serial/run/compression/MI diagnostics use at most the first262,144 row-major symbols. Spatial diagnostics use a top-left crop within the same scalar-symbol cap, including components on linear arrays. These fixed subsets are not independent random samples. Empirical conditional Shannon is `H(next)−I(previous;next)` on a one-lag empirical joint distribution, not conditional min-entropy against an adversary. MI estimates have finite-sample bias, especially when eight-bit alphabets are sparse. Source: [diagnostics implementation](scripts/analyze.py), [config](config/experiment.json).

Larger strides decrease sample count and increase plug-in sampling uncertainty; this alone can lower the observed min-entropy estimate. Even strides fix Bayer parity on ordinary two-period mosaics; the `parity_00` etc subsets identify row/column parity, not a fully calibrated color/noise model. On linear RAW these are simply spatial parity subsets. Odd strides and offsets are alternatives to investigate, not proven optimal replacements. Source: [stride figure](figures/entropy_by_stride.png), [mask-count figure](figures/entropy_by_lsb_count.png), [frame_15](results/frame_15.json).

The zlib ratio is compressed bytes divided by the unpacked one-byte-per-symbol representation. For LSB4, high nibbles are always zero, so substantial compression is expected even with uniform symbols. The repetition/adaptive-proportion diagnostics use arbitrary exploratory thresholds32 and100 in512-symbol windows; interpret those flags **only for four-bit rows**. Flags are also present on1–8bit rows but are not calibrated for those alphabets, or even a validated four-bit source. None is a production health check. Source: [config](config/experiment.json), [analyze.py](scripts/analyze.py).

No controlled dark/flat-field sequence, exposure/temperature sweep, restart dataset, long repeated static-scene series, or calibrated sensor noise model is available. The archive has observational exposure/ISO variation, but cannot isolate those effects. A positive cryptographic lower bound, a justified total-bit multiplication, adversarial conditional entropy, and optimal stride/mask remain unestablished. The [capture protocol](CAPTURE_PROTOCOL.md) supplies the missing experiment plan.

## What do predictable inputs and output tests demonstrate?

### Takeaway

Production accepts deliberately predictable sensor arrays and produces deterministic hashes and streams. Statistical appearance can conceal complete predictability; the retained output anomaly does not change that conclusion.

### Cited findings

The actual sampler accepts all-zero, constant512, repeating0–15, gradient, and row-correlated synthetic arrays. At stride64 these five inputs all collapse to the same all-zero4,096-byte source pool, identical SHA3 digest and replayed stream. Deliberately biased LSBs give Hmin0.415037, while known-seeded deterministic noise gives Hmin3.870717 and passes the exploratory source health flags despite being fully reproducible. These are synthetic inputs, not evidence of physical randomness. Empty, truncated4,096-byte ARW and fake RAW files raise ValueError on ingestion. Source: [synthetic cases](results/synthetic_failures.json), [malformed files](results/malformed_inputs.json), [failure script](scripts/failures_and_output.py), [failure comparison](figures/synthetic_failures.png).

A1MiB ensemble of16,384 SHA3-512 digests of public consecutive8-byte integer encodings has monobit p0.710774, byte chi-square p0.736236 and runs p0.400335, with zero secrecy relative to an observer who knows that construction. Separately, each of three salt-disabled ChaCha20 streams was measured for16MiB: zero-derived, deterministic-noise-derived and a repository-RAW-derived stream. Monobit and byte chi-square use the full16MiB; runs and lag-one byte correlation use the first1MiB. These are three Python exploratory tests, not PractRand, TestU01 or a completed SP800-22 battery. Source: [predictable hash ensemble](results/predictable_hash_ensemble.json), [stream results](results/output_statistics.json).

The first zero-derived16MiB stream has byte chi-square statistic334.567169 (255df), p0.0005963053. This unfavorable result is retained; no all-tests-passed claim is appropriate. After noticing it, a single explicitly labeled followup tested the next nonoverlapping16MiB from the **same cipher context**, first verifying that the initial chunk matched the recorded SHA256. The next chunk gives chi-square272.611633, p0.214194; monobit p0.116512; prefix runs p0.561246. This followup did not reproduce the small byte-frequency p-value, but does not diagnose a cipher flaw, prove uniformity, or erase the original observation. Both chunks are completely predictable from the known zero-derived seed. Source: [original results](results/output_statistics.json), [followup results](results/output_followup.json), [followup script](scripts/followup_output.py).

### Inferences and gaps

No hash or deterministic expansion can supply missing source secrecy. A512-bit digest length cannot establish512bits of entropy. The closest defensible conclusion from the measurements is that the code can harvest statistically varied low bits from many real files, while some real formats and simple synthetic sources violate uniform/independence assumptions. Security still depends on a secret, appropriately modeled and monitored source plus the exact cipher/state construction. The associated [implementation review](IMPLEMENTATION_REVIEW.md), [threat model](THREAT_MODEL.md), and [primary references](REFERENCES.md) cover those distinct questions.
