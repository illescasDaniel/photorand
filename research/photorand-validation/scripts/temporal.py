#!/usr/bin/env python3
import numpy as np
from photorand import ingest_raw_image,sample_entropy_grid,hash_entropy_pool
from analyze import ROOT,diagnostics,correlation,save_json

def main():
    a=ingest_raw_image(str(ROOT.parents[1]/'tests/data/DSC03088.ARW'))
    b=ingest_raw_image(str(ROOT.parents[1]/'tests/data/DSC03089.ARW'))
    assert a.shape==b.shape
    d=b.astype(np.int32)-a.astype(np.int32)
    center=(a.shape[0]//2,a.shape[1]//2)
    patch_a=a[center[0]:center[0]+256,center[1]:center[1]+256]
    patch_b=b[center[0]:center[0]+256,center[1]:center[1]+256]
    def normalize(x):
        x=x.astype(float); return ((x-x.min())/(x.max()-x.min())*255).astype(np.uint8) if x.max()>x.min() else np.zeros(x.shape,dtype=np.uint8)
    aa,bb=normalize(patch_a),normalize(patch_b)
    np.savez(ROOT/'data/temporal_patches.npz',a=patch_a,b=patch_b,d=patch_b.astype(np.int32)-patch_a.astype(np.int32),article_delta=np.abs(aa.astype(np.int16)-bb.astype(np.int16)))
    result={'paths':['tests/data/DSC03088.ARW','tests/data/DSC03089.ARW'],'shape':list(a.shape),
            'note':'Same timestamp second and camera settings; no documented scene control or independence. Changes include scene/camera motion and illumination as well as sensor noise. Two frames cannot identify noise components or temporal independence.',
            'corresponding_equal_fraction':float(np.mean(d==0)), 'difference_mean':float(np.mean(d)), 'difference_std':float(np.std(d)),
            'difference_percentiles':np.percentile(d,[0,1,25,50,75,99,100]).tolist(),
            'raw_temporal_correlation_every8':correlation(a[::8,::8],b[::8,::8]),
            'lsb4_temporal_correlation_default_grid':correlation(a[::64,::64]&15,b[::64,::64]&15),
            'default_symbol_equal_fraction':float(np.mean((a[::64,::64]&15)==(b[::64,::64]&15))),
            'default_diff_lsb4':diagnostics((d[::64,::64]&15).astype(np.uint8),4),
            'dense_diff_lsb4':diagnostics((d&15).astype(np.uint8),4)}
    save_json(ROOT/'results/temporal_comparison.json',result)
    print('temporal completed')
if __name__=='__main__':main()
