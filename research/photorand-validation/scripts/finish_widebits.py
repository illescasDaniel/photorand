#!/usr/bin/env python3
"""Verify and plot the saved-data width experiment and security replay."""
import csv
import hashlib
import json
from datetime import datetime,timezone
from pathlib import Path

import numpy as np

from predict_widebits import OUT,ROOT,DATA,WIDTHS,MODELS,control_arrays
from predict_samples import sha,save


def main():
    s=json.loads((OUT/'summary.json').read_text());run=s['run']
    assert sha(Path(__file__).with_name('predict_widebits.py'))==run['script_sha256']
    assert sha(Path(__file__).with_name('predict_samples.py'))==run['shared_script_sha256']
    assert sha(OUT/'protocol.json')==run['protocol_sha256']
    assert sum(g['frames'] for g in s['groups'])==237 and len(s['groups'])==19
    score_rows=list(csv.DictReader((OUT/'scores.csv').open()));assert len(score_rows)==3458
    for g in s['groups']:
        assert g['train_frames']+g['validation_frames']+g['test_frames']==list(range(g['frames']))
        assert g['targets']['low1']==g['targets']['bit0']
        for t in g['targets'].values():
            assert t['validation_selected_model']==min(MODELS,key=lambda m:t['models'][m]['validation']['log_loss_bits'])
            for model in t['models'].values():
                for part in ['validation','test']:
                    x=model[part]
                    assert np.isclose(x['accuracy'],np.mean(x['per_frame_accuracy']))
                    assert np.isclose(x['log_loss_bits'],np.mean(x['per_frame_log_loss_bits']))
        for width,c in g['conditional_chain']['widths'].items():
            assert np.isclose(c['sum_selected_binary_test_losses'],c['test']['log_loss_bits'])
    controls=json.loads((OUT/'synthetic-controls.json').read_text())
    for name,a in control_arrays().items():assert hashlib.sha256(a.tobytes()).hexdigest()==controls[name]['array_sha256']
    security=json.loads((OUT/'security-assessment.json').read_text())
    assert sha(Path(__file__).with_name('check_camera_security.py'))==security['script_sha256']
    assert len(security['known_raw_digest_replays'])==237 and all(r['exact_production_digest_reproduced'] for r in security['known_raw_digest_replays'])
    assert len(security['independent_high_level_replays'])==19 and all(r['deterministic_stream_1024_bytes_replayed'] for r in security['independent_high_level_replays'])
    matrix=json.loads((ROOT/'results/v2_python_matrix.json').read_text())['source_configuration_sha256']
    assert all(sha(ROOT.parents[1]/p)==h for p,h in matrix.items())
    assert len(list((DATA/'raw').glob('*.ARW')))+int((DATA/'pilot_001.ARW').exists())==244
    targets=[]
    for security_margin in [64,128,256]:
        k=256+2*security_margin
        # log2(delta) = -1 + (m-k)/2; tighter than requested margin.
        assert -1+(256-k)/2<=-security_margin
        targets.append({'output_bits':256,'requested_statistical_distance':f'2^-{security_margin}',
                        'assumed_block_conditional_min_entropy_bits_at_least':k,'bound_log2_distance':-1+(256-k)/2})
    save(OUT/'illustrative-extraction-targets.json',{'cases':targets,'assumptions':'Hypothetical established block conditional min-entropy bound and independently uniform public seed for a two-universal hash family. Not implemented SHA3 output guarantees or measured camera budgets. Statistical distance is not the same as output length or claimed key strength.'})
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    dest=OUT/'figures';dest.mkdir(exist_ok=True)
    fig,ax=plt.subplots(figsize=(10,5),layout='constrained')
    for module,iso in [('essential_dark','100'),('temporal_24','800'),('essential_dark','3200'),('iso_extension','12800'),('iso_extension','51200')]:
        g=next(g for g in s['groups'] if g['module']==module and g['iso']==iso)
        loss=[g['targets'][f'low{w}']['models'][g['targets'][f'low{w}']['validation_selected_model']]['test']['log_loss_bits'] for w in WIDTHS]
        ax.plot(WIDTHS,loss,'o-',label=f'ISO{iso}')
    ax.plot([1,8],[1,8],'k--',linewidth=.8,label='Uniform-symbol reference')
    ax.set(xticks=WIDTHS,xlabel='Number of low bits retained',ylabel='Held-out predictive log loss (bits/sample)',title='More retained bits: useful variation depends strongly on ISO')
    ax.legend(ncol=2);ax.grid(alpha=.2)
    fig.text(.5,-.01,'NR off, Uncompressed, 1/60s. Model loss is not a physical or cryptographic entropy lower bound.',ha='center',fontsize=9)
    fig.savefig(dest/'width-predictive-loss.png',dpi=150,bbox_inches='tight');plt.close(fig)
    groups=[next(g for g in s['groups'] if g['module']==m and g['iso']==iso) for m,iso in [('essential_dark','100'),('temporal_24','800'),('essential_dark','3200'),('iso_extension','12800'),('iso_extension','51200')]]
    values=np.array([[g['conditional_chain']['bits'][str(b)]['models'][g['conditional_chain']['bits'][str(b)]['validation_selected_model']]['test']['accuracy'] for b in range(8)] for g in groups])
    fig,ax=plt.subplots(figsize=(11,4),layout='constrained');im=ax.imshow(values,cmap='viridis',vmin=.5,vmax=1)
    ax.set(xticks=range(8),yticks=range(5),yticklabels=[f"ISO{g['iso']}" for g in groups],xlabel='Bit position (0 = lowest)',title='Conditional bit prediction after lower-bit disclosure; previous byte allowed')
    for i,j in np.ndindex(values.shape):ax.text(j,i,f'{100*values[i,j]:.1f}%',ha='center',va='center',fontsize=9,color='black' if values[i,j]>.8 else 'white')
    fig.colorbar(im,ax=ax,label='Held-out exact-bit accuracy');fig.savefig(dest/'conditional-eight-bits.png',dpi=150);plt.close(fig)
    scripts=['predict_widebits.py','check_camera_security.py','finish_widebits.py','predict_samples.py']
    save(OUT/'verification.json',{'utc':datetime.now(timezone.utc).isoformat(),'groups':19,'frames':237,'score_rows':len(score_rows),
         'source_file_count_unchanged':244,'known_raw_digest_replays':237,'independent_stream_replays':19,'synthetic_replays':3,
         'unchanged_production_source_config_hashes':len(matrix),'code_sha256':{f'scripts/{name}':sha(ROOT/'scripts'/name) for name in scripts},
         'test_sha256':sha(ROOT/'tests/test_widebits.py'),'issues':[]})
    print('VERIFIED 19 groups, 237 RAWs, 3458 score rows, 237 digest/19 stream replays, 55 production hashes; 2 figures')


if __name__=='__main__':main()
