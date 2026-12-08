#!/usr/bin/env python3
import csv,json,os
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).resolve().parents[1]/'cache/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from analyze import ROOT
plt.rcParams.update({'font.size':9,'figure.dpi':130})

def finish(fig,name):
    fig.tight_layout();fig.savefig(ROOT/f'figures/{name}.png',bbox_inches='tight');plt.close(fig)

def main():
    frames=[json.loads(p.read_text()) for p in sorted((ROOT/'results').glob('frame_*.json'))]
    fig,ax=plt.subplots(figsize=(9,4))
    for frame in frames:
        m=frame['metadata']; rows=[x for x in frame['metrics'] if x['kind']=='full_grid' and x['bits']==4]
        ax.plot([x['stride'] for x in rows],[x['plugin_min_entropy'] for x in rows],marker='.',label=m['id']+' '+Path(m['path']).name)
    ax.set(xscale='log',xlabel='Grid stride (pixels each axis)',ylabel='Empirical marginal min-entropy (bits/symbol)',title='LSB4 frequency estimate across strides; no independence or lower bound')
    ax.legend(fontsize=6,bbox_to_anchor=(1,1));finish(fig,'entropy_by_stride')
    fig,ax=plt.subplots(figsize=(9,4))
    for frame in frames:
        rows=[x for x in frame['metrics'] if x['kind']=='full_grid' and x['stride']==64]
        ax.plot([x['bits'] for x in rows],[x['plugin_min_entropy'] for x in rows],marker='.',label=frame['metadata']['id'])
    ax.set(xlabel='Number of low bits retained',ylabel='Empirical marginal min-entropy (bits/symbol)',title='Production grid stride64, varying bit mask; descriptive estimates');ax.legend(fontsize=6,bbox_to_anchor=(1,1));finish(fig,'entropy_by_lsb_count')
    defaults=[[x for x in f['metrics'] if x['kind']=='full_grid' and x['stride']==64 and x['bits']==4][0] for f in frames]
    fig,axs=plt.subplots(1,2,figsize=(11,4))
    for r in defaults:
        axs[0].plot(np.arange(16),np.array(r['histogram'])/r['n'],marker='.',label=r['id'])
        axs[1].plot(range(4),r['bit_one_fractions'],marker='.',label=r['id'])
    axs[0].axhline(1/16,color='gray',ls='--');axs[0].set(xlabel='4-bit symbol',ylabel='Frequency',title='Production pool histogram')
    axs[1].axhline(.5,color='gray',ls='--');axs[1].set(xlabel='Bit index (0=lowest)',ylabel='Fraction one',title='Production pool bit frequencies');axs[1].legend(fontsize=6,bbox_to_anchor=(1,1));finish(fig,'default_histograms_and_bias')
    fig,axs=plt.subplots(1,2,figsize=(11,4))
    heat=np.array([[np.nan if r[k] is None else r[k] for k in ['horizontal_corr','vertical_corr']] for r in defaults]); im=axs[0].imshow(heat,aspect='auto',cmap='coolwarm',vmin=-1,vmax=1)
    axs[0].set(xticks=[0,1],xticklabels=['Horizontal','Vertical'],yticks=range(len(defaults)),yticklabels=[r['id'] for r in defaults],title='Default grid Pearson correlations');fig.colorbar(im,ax=axs[0])
    for r in defaults:axs[1].plot([int(k) for k in r['serial_correlations']],[np.nan if v is None else v for v in r['serial_correlations'].values()],marker='.',label=r['id'])
    axs[1].set(xscale='log',xlabel='Row-major symbol lag',ylabel='Pearson correlation',title='Serial correlation (up to262144 symbols)');axs[1].legend(fontsize=6,bbox_to_anchor=(1,1));finish(fig,'correlation_diagnostics')
    count=min(4,len(frames));fig,axs=plt.subplots(2,count,figsize=(3*count,6),squeeze=False)
    for i,f in enumerate(frames[:count]):
        p=np.load(ROOT/f'data/{f["metadata"]["id"]}_patch.npy')
        axs[0,i].imshow(p,cmap='gray');axs[0,i].set_title(f['metadata']['id']+' sensor values')
        axs[1,i].imshow(p&15,cmap='viridis',vmin=0,vmax=15);axs[1,i].set_title('Lowest4 bits; signal + noise')
        for ax in axs[:,i]:ax.axis('off')
    fig.suptitle('Center256×256 RAW patches; these maps do not isolate stochastic noise',y=1.03);finish(fig,'raw_and_lsb_maps')
    tp=ROOT/'data/temporal_patches.npz'
    if tp.exists():
        d=np.load(tp);fig,axs=plt.subplots(1,3,figsize=(11,3.8))
        axs[0].imshow(d['a'],cmap='gray');axs[0].set_title('Frame3088 center RAW patch')
        im=axs[1].imshow(d['d'],cmap='coolwarm');axs[1].set_title('Frame3089 −3088, sensor units');fig.colorbar(im,ax=axs[1])
        im=axs[2].imshow(d['article_delta'],cmap='magma');axs[2].set_title('Article method: abs delta after\nindependent min-max normalization');fig.colorbar(im,ax=axs[2])
        for ax in axs:ax.axis('off')
        finish(fig,'temporal_difference')
    syn=ROOT/'results/synthetic_failures.json'
    if syn.exists():
        rs=json.loads(syn.read_text());fig,axs=plt.subplots(1,2,figsize=(11,4));labels=[r['name'] for r in rs]
        axs[0].bar(labels,[r['source_metrics']['plugin_min_entropy'] for r in rs]);axs[0].set(ylabel='Marginal min-entropy estimate',title='Predictable synthetic sources, actual sampler')
        axs[1].bar(labels,[r['digest_one_fraction'] for r in rs]);axs[1].axhline(.5,c='gray',ls='--');axs[1].set(ylabel='Fraction ones in512-bit digest',title='Deterministic hashes can look balanced')
        for ax in axs:ax.tick_params(axis='x',rotation=70)
        finish(fig,'synthetic_failures')
    fig,ax=plt.subplots(figsize=(9,4))
    for f in frames:
        rows=[r for r in f['metrics'] if r['kind']=='full_grid' and r['bits']==4]
        ax.plot([r['stride'] for r in rows],[r['analysis_seconds'] for r in rows],marker='.',label=f['metadata']['id'])
    ax.set(xscale='log',yscale='log',xlabel='Grid stride',ylabel='Analysis wall seconds (not extraction latency)',title='Diagnostic analysis cost; hardware and cache dependent');ax.legend(fontsize=6,bbox_to_anchor=(1,1));finish(fig,'analysis_performance')
    # Metadata comparisons are observational and confounded by scene/exposure/model.
    inventory={r['path']:r for r in csv.DictReader((ROOT/'results/inventory.csv').open())}
    fig,axs=plt.subplots(1,2,figsize=(11,4))
    models=sorted({inventory[r['path']]['Model'] for r in defaults})
    for model in models:
        rs=[r for r in defaults if inventory[r['path']]['Model']==model]
        axs[0].scatter([float(inventory[r['path']]['ISO']) for r in rs],[r['plugin_min_entropy'] for r in rs],label=model)
    axs[0].set(xscale='log',xlabel='Reported ISO',ylabel='Marginal min-entropy (bits/symbol)',title='Convenience sample: ISO is confounded');axs[0].legend(fontsize=6)
    for i,model in enumerate(models):
        rs=[r for r in defaults if inventory[r['path']]['Model']==model]
        axs[1].scatter([i]*len(rs),[r['plugin_min_entropy'] for r in rs])
    axs[1].set(xticks=range(len(models)),xticklabels=models,ylabel='Marginal min-entropy (bits/symbol)',title='Production grid across camera models');axs[1].tick_params(axis='x',rotation=65);finish(fig,'camera_and_iso_comparison')
    linear=next((f for f in frames if len(f['metadata']['shape'])==3),None)
    if linear:
        p=np.load(ROOT/f'data/{linear["metadata"]["id"]}_patch.npy');fig,axs=plt.subplots(1,p.shape[2],figsize=(12,3))
        for component,ax in enumerate(axs):
            ax.imshow(p[:,:,component]&15,cmap='viridis',vmin=0,vmax=15);ax.set_title(f'Component {component} low 4 bits');ax.axis('off')
        fig.suptitle('Linear iPhone RAW component layout; production includes the zero component',y=1.03);finish(fig,'linear_raw_components')
    print('plots written',len(list((ROOT/'figures').glob('*.png'))))
if __name__=='__main__':main()
