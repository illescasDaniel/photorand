#!/usr/bin/env python3
"""Additional sampling diagnostics, figures and NIST runs for cap-on captures."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import numpy as np
import rawpy

from analyze import diagnostics, correlation
from analyze_dark import ROOT,DATA,OUT,CACHE,save,sha256,records,summarize


def sweeps():
    # Selection is by module/settings/frame number, never by measured entropy.
    rows=[]
    chosen=[]
    for rec in records():
        i=rec['item']
        if i['frame']!=1 or i['block']!=1:continue
        if i['module']=='essential_dark' or (i['module']=='iso_extension' and i['iso'] in ['12800','51200']) or (i['module']=='exposure_dark' and i['shutterspeed']=='10') or i['module'] in ['temporal_24','compressed_dark','nr_on_10s']:
            chosen.append(rec)
    dest=DATA/'sweeps';dest.mkdir(exist_ok=True)
    for rec in chosen:
        i=rec['item'];cache=dest/f"{i['id']}.json"
        if cache.exists():rows.extend(json.loads(cache.read_text()));continue
        with rawpy.imread(str(ROOT/rec['file'])) as raw:a=raw.raw_image.copy()
        frame=[]
        for stride in [1,2,4,8,16,32,64,128,256,63,65]:
            for bits in range(1,9):
                d=diagnostics((a[::stride,::stride]&((1<<bits)-1)).astype(np.uint8),bits)
                frame.append({'id':i['id'],'module':i['module'],'iso':i['iso'],'shutterspeed':i['shutterspeed'],'stride':stride,'bits':bits,**{k:d[k] for k in ['n','shannon','plugin_min_entropy','bit_one_fractions','horizontal_corr','vertical_corr','serial_mi_1','zlib_ratio']}})
        save(cache,frame);rows.extend(frame);print('SWEPT',i['id'],flush=True)
    if rows:
        with (OUT/'sampling-sweeps.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def temporal_details():
    rows=[json.loads((CACHE/f"{r['item']['id']}.json").read_text()) for r in records() if r['item']['module']=='temporal_24' and (CACHE/f"{r['item']['id']}.json").exists()]
    if len(rows)!=24:
        raise ValueError(f'wait for all 24 budget-approved analyzed temporal frames; have {len(rows)}')
    v=np.stack([np.load(CACHE/f"{r['item']['id']}.npz")['values'] for r in rows]).astype(float)
    patches=np.stack([np.load(CACHE/f"{r['item']['id']}.npz")['patch'] for r in rows]).astype(float)
    split=len(v)//2;train=v[:split];held=v[split:];pixel_mean=train.mean(axis=0);residual=held-pixel_mean
    detail={'frames':len(rows),'training_frames':split,'held_out_frames':len(held),'training_pixel_mean_range':[float(pixel_mean.min()),float(pixel_mean.max())],'held_out_residual_mean':float(residual.mean()),'held_out_residual_std':float(residual.std()),'residual_lag_correlations':{str(lag):correlation(residual[:-lag],residual[lag:]) for lag in [1,2,4,8,16,32] if len(residual)>lag},'per_frame_grid_means':[float(x.mean()) for x in v],'per_frame_grid_stds':[float(x.std()) for x in v],'note':'Subtracting training pixel means removes an estimated fixed offset, not all predictable structure or camera-side processing. Correlations remain descriptive pooled diagnostics.'}
    save(OUT/'temporal-details.json',detail)
    np.savez_compressed(DATA/'temporal-maps.npz',mean=patches[:split].mean(axis=0),variance=patches[split:].var(axis=0,ddof=1),difference=patches[1]-patches[0],grid_difference=v[1]-v[0],grid_a=v[0],grid_b=v[1],frame_means=v.mean(axis=(1,2)),frame_stds=v.std(axis=(1,2)))
    stream=(v.astype(np.uint16)&15).astype(np.uint8).tobytes()
    path=DATA/'temporal24-default-symbols.bin'
    if path.exists() and path.read_bytes()!=stream:raise ValueError('existing NIST input differs; preserve it and use a new name')
    if not path.exists():
        with path.open('xb') as f:f.write(stream)
    save(OUT/'nist-input.json',{'source':'Exact production full-array stride64/four-LSB pool, frame-major chronological order within temporal_24 only','frames':len(rows),'symbols':len(stream),'bits_per_symbol':4,'undersized_for_90B':len(stream)<1_000_000,'sha256':hashlib.sha256(stream).hexdigest(),'input_file':str(path.relative_to(ROOT)),'frame_ids':[r['item']['id'] for r in rows],'limitation':'User capped total photographs. This sequence is below one million symbols and cannot support an admissible 90B assessment. No physical restart dataset, calibrated source/adversary model or certification.'})


def plots():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out=OUT/'figures';out.mkdir(exist_ok=True)
    s=json.loads((OUT/'summary.json').read_text());g=s['groups']
    selected=sorted([x for x in g if x['module'] in ['essential_dark','iso_extension']],key=lambda x:int(x['iso']))
    if selected:
        fig,ax=plt.subplots(1,2,figsize=(11,4),layout='constrained')
        for metric,label in [('shannon','Marginal Shannon (bits/symbol)'),('plugin_min_entropy','Plug-in marginal min-entropy')]:
            k=0 if metric=='shannon' else 1
            med=np.array([x['per_frame_descriptive_stats'][metric]['median'] for x in selected]);lo=np.array([x['per_frame_descriptive_stats'][metric]['min'] for x in selected]);hi=np.array([x['per_frame_descriptive_stats'][metric]['max'] for x in selected])
            ax[k].errorbar([int(x['iso']) for x in selected],med,yerr=[med-lo,hi-med],fmt='o-');ax[k].set_xscale('log',base=2);ax[k].set_ylim(0,4.1);ax[k].set_xlabel('ISO');ax[k].set_ylabel(label);ax[k].grid(alpha=.25)
        fig.suptitle('Dark RAW default sampler: frame medians and ranges; no secret-bit bound');fig.savefig(out/'dark-iso-entropy.png',dpi=150);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,4),layout='constrained')
        for x in selected:
            hist=np.array(x['pooled_nibble_histogram']);ax.plot(range(16),hist/hist.sum(),marker='.',label=f"ISO{x['iso']}")
        ax.axhline(1/16,color='black',linestyle='--',label='uniform reference');ax.set(xlabel='Extracted low nibble',ylabel='Observed fraction',title='Dark-frame prehash symbols');ax.legend(ncol=3);fig.savefig(out/'dark-nibble-histograms.png',dpi=150);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,4),layout='constrained')
        for name in ['global_symbol_mode','per_pixel_mode','previous_frame_copy','global_markov1']:
            ax.plot([int(x['iso']) for x in selected],[x['held_out_prediction']['predictors'][name]['mean_accuracy'] for x in selected],marker='o',label=name.replace('_',' '))
        ax.axhline(1/16,color='black',linestyle='--',label='uniform four-bit reference');ax.set_xscale('log',base=2);ax.set(xlabel='ISO',ylabel='Held-out exact-symbol prediction rate',title='Predictability measured before hashing');ax.legend();fig.savefig(out/'dark-predictors.png',dpi=150);plt.close(fig)
    exposures=[x for x in g if x['module']=='exposure_dark']
    if exposures:
        from fractions import Fraction
        fig,ax=plt.subplots(figsize=(9,4),layout='constrained')
        for iso in sorted({x['iso'] for x in exposures},key=int):
            ss=sorted([x for x in exposures if x['iso']==iso],key=lambda x:float(Fraction(x['shutterspeed'])))
            ax.plot([float(Fraction(x['shutterspeed'])) for x in ss],[x['temporal_pixel_variance_median'] for x in ss],marker='o',label=f'ISO{iso}')
        ax.set_xscale('log');ax.set(xlabel='Exposure (seconds)',ylabel='Median temporal variance at default grid (RAW codes²)',title='Dark exposure comparison; NR off, temperature unknown');ax.legend();fig.savefig(out/'dark-exposure-variance.png',dpi=150);plt.close(fig)
    maps=DATA/'temporal-maps.npz'
    if maps.exists():
        z=np.load(maps);fig,ax=plt.subplots(1,3,figsize=(13,4),layout='constrained')
        for a,k,title in zip(ax,['mean','variance','difference'],['Training pixel mean (RAW codes)','Held-out temporal variance (codes²)','Signed RAW difference, frames 2−1']):
            v=z[k];lo,hi=np.percentile(v,[1,99]);im=a.imshow(v,vmin=lo,vmax=hi,cmap='coolwarm' if k=='difference' else 'viridis');a.set_title(title);fig.colorbar(im,ax=a,shrink=.7)
        fig.suptitle('Fixed 256×256 center patch; color limits at 1st/99th percentiles');fig.savefig(out/'dark-temporal-maps.png',dpi=150);plt.close(fig)
        fig,ax=plt.subplots(1,2,figsize=(11,4),layout='constrained')
        im=ax[0].imshow(z['grid_difference'],cmap='coolwarm');fig.colorbar(im,ax=ax[0]);ax[0].set_title('Signed difference on actual default grid')
        im=ax[1].imshow(z['grid_difference'].astype(np.int32)&15,vmin=0,vmax=15,cmap='viridis');fig.colorbar(im,ax=ax[1]);ax[1].set_title('Four LSBs of signed difference (diagnostic)')
        fig.savefig(out/'dark-default-grid-difference.png',dpi=150);plt.close(fig)
        fig,ax=plt.subplots(2,1,figsize=(10,6),layout='constrained',sharex=True)
        ax[0].plot(z['frame_means']);ax[0].set_ylabel('Spatial grid mean (codes)');ax[1].plot(z['frame_stds']);ax[1].set_ylabel('Spatial grid standard deviation');ax[1].set_xlabel('Frame index');fig.suptitle('Temporal24: frame-level drift diagnostics');fig.savefig(out/'dark-temporal-drift.png',dpi=150);plt.close(fig)
    comparisons=[('Compression, ISO800 at 1/60s',('temporal_24','1/60'),('compressed_dark','1/60')),('Long-exposure NR, ISO800 at 10s',('exposure_dark','10'),('nr_on_10s','10'))]
    if all(any(x['module']==m and x['iso']=='800' and x['shutterspeed']==t for x in g) for _,a,b in comparisons for m,t in [a,b]):
        fig,ax=plt.subplots(1,2,figsize=(11,4),layout='constrained')
        for a,(title,ref,changed) in zip(ax,comparisons):
            labels=('Uncompressed','Compressed') if changed[0]=='compressed_dark' else ('NR Off (14-bit)','NR On (12-bit)')
            for offset,mode,label in [(-.18,ref,labels[0]),(.18,changed,labels[1])]:
                group=next(x for x in g if x['module']==mode[0] and x['iso']=='800' and x['shutterspeed']==mode[1])
                ids=group['row_ids'][-8:]
                fractions=np.array([json.loads((CACHE/f'{i}.json').read_text())['default']['bit_one_fractions'] for i in ids])
                avg=fractions.mean(axis=0);lo=fractions.min(axis=0);hi=fractions.max(axis=0)
                a.bar(np.arange(4)+offset,avg,width=.35,label=label,yerr=[avg-lo,hi-avg],capsize=3)
            a.axhline(.5,color='black',linestyle='--',linewidth=.8);a.set(xticks=range(4),xlabel='Bit position in extracted nibble (0 = lowest)',ylabel='Observed one-fraction',ylim=(0,.6),title=title);a.legend()
        fig.suptitle('Eight frames per mode: means and ranges; time-ordered comparisons');fig.savefig(out/'dark-mode-bit-planes.png',dpi=150);plt.close(fig)
    print('FIGURES',len(list(out.glob('*.png'))),flush=True)


def nist(allow_undersized=False):
    manifest=json.loads((OUT/'nist-input.json').read_text())
    undersized=manifest['symbols']<1_000_000
    if undersized and not allow_undersized:raise ValueError('undersized: use explicit --allow-undersized-diagnostic only for exploratory output, never a source bound')
    tool=ROOT/'cache/SP800-90B_EntropyAssessment';revision=subprocess.check_output(['git','-C',str(tool),'rev-parse','HEAD'],text=True).strip()
    cases=[]
    for kind,exe in [('non_iid','ea_non_iid'),('iid_diagnostic','ea_iid')]:
        log=OUT/f'nist-temporal24-{kind}.txt';record=OUT/f'nist-temporal24-{kind}.json'
        if record.exists():cases.append(json.loads(record.read_text()));continue
        if log.exists():raise FileExistsError(f'preserve incomplete existing NIST log {log}')
        command=[str(tool/'cpp'/exe),'-i','-a',str(ROOT/manifest['input_file']),'4'];start=time.monotonic()
        with log.open('x') as f:
            try:result=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'OMP_NUM_THREADS':'2'},timeout=600).returncode
            except subprocess.TimeoutExpired:result='timeout600seconds'
        row={'command':command,'returncode':result,'seconds':time.monotonic()-start,'revision':revision,'input_sha256':manifest['sha256'],'symbols':manifest['symbols'],'undersized_for_90B':undersized,'log_sha256':sha256(log),'limitation':'Below one million symbols; exploratory output only, not an admissible source entropy estimate. Uncalibrated source/restart model. A zero exit status is not an IID test pass or certification.'};save(record,row);cases.append(row);print('NIST',kind,result,flush=True)
    save(OUT/'nist-runs.json',{'cases':cases,'note':'Exact default sampler with controlled temporal captures, but below required sequential count after user photo-budget restriction. No physical restart dataset; no cryptographic entropy bound established.'})


def sensor():
    """Welford variance over the complete decoded array; bounded frame storage."""
    targets=[('temporal_24','800','1/60',24),('exposure_dark','100','10',8),('exposure_dark','800','10',8),('nr_on_10s','800','10',8)]
    dest=DATA/'sensor';dest.mkdir(exist_ok=True)
    reports=[]
    for module,iso,shutter,expected in targets:
        rows=[r for r in records() if r['item']['module']==module and r['item']['iso']==iso and r['item']['shutterspeed']==shutter]
        name=f'{module}_ISO{iso}';report=OUT/f'sensor-{name}.json'
        if report.exists():reports.append(json.loads(report.read_text()));continue
        if len(rows)!=expected:
            print('SENSOR WAIT',name,len(rows),'of',expected,flush=True);continue
        mean=None;m2=None;row_profiles=[];column_profiles=[]
        for n,r in enumerate(rows,1):
            with rawpy.imread(str(ROOT/r['file'])) as raw:a=raw.raw_image.astype(np.float64)
            if mean is None:mean=np.zeros_like(a);m2=np.zeros_like(a)
            delta=a-mean;mean+=delta/n;m2+=delta*(a-mean)
            row_profiles.append(a.mean(axis=1));column_profiles.append(a.mean(axis=0))
        variance=m2/(len(rows)-1)
        top=np.argpartition(mean.ravel(),-20)[-20:];top=top[np.argsort(mean.ravel()[top])[::-1]]
        outliers=[{'row':int(j//mean.shape[1]),'column':int(j%mean.shape[1]),'temporal_mean_raw_code':float(mean.ravel()[j]),'temporal_variance_raw_codes2':float(variance.ravel()[j])} for j in top]
        q=[0,1,25,50,75,99,99.9,100]
        result={'module':module,'iso':iso,'shutterspeed':shutter,'frames':len(rows),'shape':list(mean.shape),'percentiles':q,'mean_percentiles':np.percentile(mean,q).tolist(),'variance_percentiles':np.percentile(variance,q).tolist(),'observed_constant_pixels':int(np.count_nonzero(variance==0)),'brightest_temporal_mean_positions':outliers,'phase_variance_medians':{f'{y}{x}':float(np.median(variance[y::2,x::2])) for y,x in [(0,0),(0,1),(1,0),(1,1)]},'source_hashes':[r['sha256'] for r in rows],'note':'Decoded RAW-code units, not calibrated electrons or direct ADC output. Persistent bright positions are candidates, not identified hardware defects. Pixels/timepoints are not assumed independent; sensor temperature unknown.'}
        save(report,result);np.savez_compressed(dest/f'{name}.npz',mean=mean.astype(np.float32),variance=variance.astype(np.float32),row_profiles=np.asarray(row_profiles,dtype=np.float32),column_profiles=np.asarray(column_profiles,dtype=np.float32));reports.append(result)
        print('SENSOR COMPLETE',name,flush=True)
    save(OUT/'sensor-summary.json',reports)


def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['sweeps','temporal','plots','nist','sensor']);p.add_argument('--allow-undersized-diagnostic',action='store_true');a=p.parse_args()
    if a.action=='nist':nist(a.allow_undersized_diagnostic)
    else:{'sweeps':sweeps,'temporal':temporal_details,'plots':plots,'sensor':sensor}[a.action]()


if __name__=='__main__':main()
