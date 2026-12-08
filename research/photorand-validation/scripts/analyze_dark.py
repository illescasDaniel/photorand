#!/usr/bin/env python3
"""Incremental prehash analysis of the December 2026 controlled dark campaign.

All estimates are descriptive, not calibrated conditional min-entropy bounds.
Only completed capture-manifest records are read. Original baseline is untouched.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import time

import numpy as np
import rawpy

from analyze import diagnostics, correlation, entropy

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/dark-20261208"
OUT = ROOT / "results/dark-20261208"
CACHE = DATA / "analysis"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()


def save(path, value):
    # Analysis outputs can be regenerated; acquisitions always use exclusive writes.
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+"\n")


def exif(path):
    tags = ["Model", "FirmwareVersion", "ISO", "ExposureTime", "FNumber", "SonyRawFileType", "RAWFileType", "BitsPerSample", "LongExposureNoiseReduction", "HighISONoiseReduction", "DriveMode", "ShutterType", "SilentShooting", "LensModel", "DateTimeOriginal", "SubSecTimeOriginal", "MechanicalShutterCount", "ShutterCount", "ImageCount", "ReleaseMode", "ElectronicFrontCurtainShutter", "SonyDateTime", "FocusMode"]
    result = json.loads(subprocess.check_output(["exiftool", "-j", "-G1", "-n", *["-"+t for t in tags], str(path)], text=True))[0]
    result.pop("SourceFile", None)
    return result


def analyze(record):
    from photorand import sample_entropy_grid, hash_entropy_pool, PhotoRandSeed
    from photorand.contracts import SourceError
    item = record["item"]
    path = ROOT / record["file"]
    if sha256(path) != record["sha256"]:
        raise ValueError(f"capture changed: {path}")
    with rawpy.imread(str(path)) as raw:
        a = raw.raw_image.copy()
        meta = {"shape": list(a.shape), "dtype": str(a.dtype), "black": raw.black_level_per_channel, "white": raw.white_level, "pattern": raw.raw_pattern.tolist(), "color_desc": raw.color_desc.decode(), "sizes": raw.sizes._asdict()}
    values = a[::64, ::64].copy()
    pool = sample_entropy_grid(a)
    assert pool == (values & 15).astype(np.uint8).tobytes()
    digest = hash_entropy_pool(pool)
    assert digest == hashlib.sha3_512(pool).digest()
    # A predeclared representative per block/condition exercises assessed ingestion
    # too, while the actual production low-level path is checked on every frame.
    assessment = None
    if item["frame"] == 1:
        try:
            assessed = PhotoRandSeed(str(path))
        except SourceError as e:
            assessment = {"accepted": False, "error": str(e)}
        else:
            assert assessed.to_bytes() == digest
            assessment = {"accepted": True, "matches": True, "warnings": list(assessed.assessment.warnings)}
    core = diagnostics((values & 15).astype(np.uint8), 4)
    regions = {name: diagnostics((v & 15).astype(np.uint8), 4) for name,v in {"top_left":values[:values.shape[0]//2,:values.shape[1]//2], "top_right":values[:values.shape[0]//2,values.shape[1]//2:], "bottom_left":values[values.shape[0]//2:,:values.shape[1]//2], "bottom_right":values[values.shape[0]//2:,values.shape[1]//2:]}.items()}
    parity = {}
    for y,x in [(0,0),(0,1),(1,0),(1,1)]:
        parity[f"{y}{x}"] = diagnostics((a[y::64,x::64]&15).astype(np.uint8),4)
    sizes=meta["sizes"]
    visible=a[sizes["top_margin"]:sizes["top_margin"]+sizes["height"],sizes["left_margin"]:sizes["left_margin"]+sizes["width"]]
    visible_diag=diagnostics((visible[::64,::64]&15).astype(np.uint8),4)
    h,w=a.shape
    patch=a[h//2:h//2+256,w//2:w//2+256].copy()
    np.savez_compressed(CACHE/f"{item['id']}.npz", values=values, patch=patch)
    result={"item":item,"file":record["file"],"sha256":record["sha256"],"captured_utc":record["utc"],"elapsed_seconds":record["elapsed_seconds"],"settings":record["settings"],"metadata":meta,"exif":exif(path),"default":core,"visible":visible_diag,"regions":regions,"phases":parity,"grid_values_mean":float(values.mean()),"grid_values_std":float(values.std()),"grid_value_percentiles":np.percentile(values,[0,1,25,50,75,99,100]).tolist(),"sampled_at_or_below_black_fraction":float(np.mean(values<=meta["black"][meta["pattern"][0][0]])),"sampled_saturated_fraction":float(np.mean(values>=meta["white"])),"production_pool_sha256":hashlib.sha256(pool).hexdigest(),"seed_sha256":hashlib.sha256(digest).hexdigest(),"actual_production_pool_and_digest_match":True,"assessment":assessment}
    save(CACHE/f"{item['id']}.json",result)
    return result


def records():
    p=DATA/"captures.jsonl"
    if not p.exists():return []
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]


def group_key(row):
    i=row["item"]
    return (i["module"],i["iso"],i["shutterspeed"])


def predict(values):
    """Simple chronological predictors, evaluated only on held-out frames.

    Predictability found is evidence against naive budgets. Failure of these
    predictors establishes no lower bound against stronger adversaries.
    """
    x=(values.reshape(values.shape[0],-1)&15).astype(np.uint8)
    split=len(x)//2
    if split<2:return None
    train,test=x[:split],x[split:]
    hist=np.bincount(train.ravel(),minlength=16)
    global_mode=int(hist.argmax())
    per_pixel=np.stack([(train==s).sum(axis=0) for s in range(16)]).argmax(axis=0)
    previous=x[split-1:-1]
    transition=np.bincount((train[:-1].ravel()*16+train[1:].ravel()),minlength=256).reshape(16,16)
    predicted=transition.argmax(axis=1)[previous]
    success={"global_symbol_mode":np.mean(test==global_mode,axis=1),"per_pixel_mode":np.mean(test==per_pixel,axis=1),"previous_frame_copy":np.mean(test==previous,axis=1),"global_markov1":np.mean(test==predicted,axis=1)}
    return {"training_frames":len(train),"test_frames":len(test),"uniform_four_bit_guess_probability":1/16,"note":"These are empirical held-out prediction rates; no independence or confidence bound assumed. Models selected in code before acquisition completed.","predictors":{k:{"mean_accuracy":float(v.mean()),"min_frame_accuracy":float(v.min()),"max_frame_accuracy":float(v.max())} for k,v in success.items()}}


def group_summary(rows):
    values=np.stack([np.load(CACHE/f"{r['item']['id']}.npz")["values"] for r in rows])
    symbols=(values&15).astype(np.uint8)
    # Disjoint frame pairs avoid sharing an exposure between pair differences.
    paired=[]
    for j in range(0,len(rows)-1,2):
        d=values[j+1].astype(np.int32)-values[j].astype(np.int32)
        paired.append({"a":rows[j]["item"]["id"],"b":rows[j+1]["item"]["id"],"equal_raw_fraction":float(np.mean(d==0)),"equal_nibble_fraction":float(np.mean(symbols[j]==symbols[j+1])),"difference_mean":float(d.mean()),"difference_std":float(d.std()),"raw_correlation":correlation(values[j],values[j+1]),"nibble_correlation":correlation(symbols[j],symbols[j+1]),"difference_nibble_shannon":entropy(np.bincount((d&15).ravel(),minlength=16))})
    temporal={str(lag):{"raw_corr_pooled":correlation(values[:-lag],values[lag:]),"nibble_corr_pooled":correlation(symbols[:-lag],symbols[lag:]),"nibble_equal_fraction":float(np.mean(symbols[:-lag]==symbols[lag:]))} for lag in [1,2,4,8,16,32,64] if len(rows)>lag}
    stats={key:{"min":float(min(r["default"][key] for r in rows)),"median":float(np.median([r["default"][key] for r in rows])),"max":float(max(r["default"][key] for r in rows))} for key in ["shannon","plugin_min_entropy","symbol_max_probability"]}
    variance=values.astype(float).var(axis=0,ddof=1) if len(rows)>1 else None
    return {"module":rows[0]["item"]["module"],"iso":rows[0]["item"]["iso"],"shutterspeed":rows[0]["item"]["shutterspeed"],"frames":len(rows),"symbols_per_frame":int(values[0].size),"source_symbols_total":int(values.size),"unique_files":len({r['sha256'] for r in rows}),"unique_sample_pools":len({r['production_pool_sha256'] for r in rows}),"per_frame_descriptive_stats":stats,"pooled_nibble_histogram":np.bincount(symbols.ravel(),minlength=16).tolist(),"temporal_pixel_variance_median":float(np.median(variance)) if variance is not None else None,"constant_grid_positions_in_observed_sequence":int(np.count_nonzero(variance==0)) if variance is not None else None,"disjoint_pairs":paired,"temporal_lags":temporal,"held_out_prediction":predict(values),"row_ids":[r['item']['id'] for r in rows]}


def summarize():
    rows=[]
    for rec in records():
        p=CACHE/f"{rec['item']['id']}.json"
        if p.exists():rows.append(json.loads(p.read_text()))
    rows=[r for r in rows if not r["item"]["module"].startswith("pilot")]
    groups={}
    for r in rows:groups.setdefault(group_key(r),[]).append(r)
    summary={"note":"Controlled cap-on observations; no positive cryptographic conditional min-entropy bound or certification. Sensor temperature unknown. Spatial and temporal dependence remain modeled limitations.","frames":len(rows),"unique_files":len({r['sha256'] for r in rows}),"production_matches":all(r['actual_production_pool_and_digest_match'] for r in rows),"rawpy_version":rawpy.__version__,"libraw_version":rawpy.libraw_version,"groups":[group_summary(g) for g in groups.values()]}
    save(OUT/"summary.json",summary)
    fields=["id","module","iso","shutterspeed","block","frame","captured_utc","sha256","symbols","shannon","plugin_min_entropy","horizontal_corr","vertical_corr","bit_one_fractions","histogram","raw_mean","raw_std","at_or_below_black_fraction","elapsed_seconds"]
    with (OUT/"frames.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in rows:
            d=r['default'];w.writerow({**{k:r['item'][k] for k in ['id','module','iso','shutterspeed','block','frame']},"captured_utc":r['captured_utc'],"sha256":r['sha256'],"symbols":d['n'],**{k:d[k] for k in ['shannon','plugin_min_entropy','horizontal_corr','vertical_corr','bit_one_fractions','histogram']},"raw_mean":r['grid_values_mean'],"raw_std":r['grid_values_std'],"at_or_below_black_fraction":r['sampled_at_or_below_black_fraction'],"elapsed_seconds":r['elapsed_seconds']})
    print('SUMMARIZED',len(rows),'frames',len(groups),'groups',flush=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--watch',action='store_true');p.add_argument('--summarize',action='store_true');args=p.parse_args()
    CACHE.mkdir(exist_ok=True,parents=True);OUT.mkdir(exist_ok=True,parents=True)
    if args.summarize:
        summarize();return
    while True:
        for rec in records():
            target=CACHE/f"{rec['item']['id']}.json"
            if target.exists():continue
            analyze(rec);print('ANALYZED',rec['item']['id'],flush=True)
        if not args.watch or (DATA/'acquisition-finished.json').exists():break
        time.sleep(3)
    summarize()


if __name__=='__main__':main()
