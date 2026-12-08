#!/usr/bin/env python3
"""Exercise production sampling/hash/expansion with explicitly predictable fixtures."""
import hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
import rawpy
from scipy.stats import chisquare
from scipy.special import erfc
from photorand import sample_entropy_grid,hash_entropy_pool,expand_entropy_chacha20,ingest_raw_image
from analyze import ROOT,CFG,diagnostics,save_json,correlation

def output_stats(data):
    x=np.frombuffer(data,dtype=np.uint8); hist=np.bincount(x,minlength=256)
    if not len(x): raise ValueError('empty output sequence')
    ones=int(sum(int(v)*int(i).bit_count() for i,v in enumerate(hist))); nbits=len(x)*8
    chisq=chisquare(hist)
    bits=np.unpackbits(x[:1024*1024]); pi=float(bits.mean()); n=len(bits)
    runs=1+int(np.count_nonzero(bits[1:]!=bits[:-1]))
    runs_p=float(erfc(abs(runs-2*n*pi*(1-pi))/(2*math.sqrt(2*n)*pi*(1-pi)))) if pi not in [0,1] and abs(pi-.5)<2/math.sqrt(n) else None
    prefix=x[:1024*1024]
    return {'bytes':len(x),'sha256':hashlib.sha256(data).hexdigest(),'bit_one_fraction':ones/nbits,
            'monobit_p':float(erfc(abs(2*ones-nbits)/math.sqrt(2*nbits))),
            'byte_chisquare':float(chisq.statistic),'byte_chisquare_p':float(chisq.pvalue),
            'runs_prefix_bytes':len(bits)//8,'runs':runs,'runs_p':runs_p,
            'byte_lag1_corr_prefix':correlation(prefix[:-1],prefix[1:]),
            'note':'Exploratory Python tests; three p-values, no statistical battery or security certification; runs uses first1MiB.'}

def main():
    results=[]; seeds={}; shape=(4096,4096)
    for name in ['zero','constant_512','repeating_0_15','gradient','row_correlated','biased_lsb','deterministic_noise']:
        if name=='zero': a=np.zeros(shape,dtype=np.uint16)
        elif name=='constant_512': a=np.full(shape,512,dtype=np.uint16)
        elif name in ['repeating_0_15','gradient']:
            a=np.broadcast_to(np.arange(shape[1],dtype=np.uint16)%(16 if name=='repeating_0_15' else 16384),shape).copy()
        elif name=='row_correlated': a=np.broadcast_to(np.arange(shape[0],dtype=np.uint16)[:,None],shape).copy()
        elif name=='biased_lsb':
            a=np.zeros(shape,dtype=np.uint16); a[::128,::128]=1
        else: a=np.random.default_rng(20261205).integers(0,16384,size=shape,dtype=np.uint16)
        pool=sample_entropy_grid(a); seed=hash_entropy_pool(pool); seeds[name]=seed
        row={'name':name,'synthetic':True,'physical_entropy_evidence':False,'sampler':'production default64/4bit',
             'source_shape':list(shape),'sampler_accepted':True,'seed_repeated_exactly':seed==hash_entropy_pool(sample_entropy_grid(a)),
             'pool_sha256':hashlib.sha256(pool).hexdigest(),'digest_sha256':hashlib.sha256(seed).hexdigest(),
             'digest_one_fraction':np.unpackbits(np.frombuffer(seed,dtype=np.uint8)).mean().item(),
             'source_metrics':diagnostics(np.frombuffer(pool,dtype=np.uint8).reshape(64,64),4)}
        results.append(row); del a
    # Hashes of completely known values create a large known digest ensemble with plausible marginal statistics.
    ensemble=b''.join(hash_entropy_pool(i.to_bytes(8,'big')) for i in range(16384))
    ensemble_result=output_stats(ensemble); ensemble_result['note']='Known sequential counter input, concatenation of 16384 deterministic64-byte hashes. Zero secrecy relative to adversary knowing construction. '+ensemble_result['note']
    save_json(ROOT/'results/synthetic_failures.json',results)
    save_json(ROOT/'results/predictable_hash_ensemble.json',ensemble_result)
    output=[]
    for name,seed in [('synthetic_zero',seeds['zero']),('synthetic_deterministic_noise',seeds['deterministic_noise']),('repository_DSC02111',hash_entropy_pool(sample_entropy_grid(ingest_raw_image(str(ROOT.parents[1]/'tests/data/DSC02111.ARW')))))]:
        t=time.perf_counter(); data=expand_entropy_chacha20(seed,CFG['stream_bytes'],salt=False)
        row={'name':name,'salt':False,'generation_seconds':time.perf_counter()-t,'repeat_first4096_equal':data[:4096]==expand_entropy_chacha20(seed,4096,salt=False),**output_stats(data)}
        output.append(row)
        # Save only one local stream for optional external battery; ignored.
        if name=='synthetic_zero': (ROOT/'data/synthetic_zero_stream.bin').write_bytes(data)
    save_json(ROOT/'results/output_statistics.json',output)
    malformed=[]
    for name,payload in [('empty',b''),('truncated_arw',(ROOT.parents[1]/'tests/data/DSC02111.ARW').read_bytes()[:4096]),('fake_raw',b'predictable fake data'*100)]:
        path=ROOT/f'data/{name}.arw'; path.write_bytes(payload)
        try: ingest_raw_image(str(path)); result='accepted'
        except Exception as e: result=type(e).__name__
        malformed.append({'name':name,'bytes':len(payload),'result':result})
    save_json(ROOT/'results/malformed_inputs.json',malformed)
    print('synthetic and output completed')
if __name__=='__main__':main()
