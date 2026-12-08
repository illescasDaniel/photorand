#!/usr/bin/env python3
import hashlib,json,os,subprocess,time
import numpy as np
from photorand import ingest_raw_image,sample_entropy_grid
from analyze import ROOT,save_json

def main():
    tool=ROOT/'cache/SP800-90B_EntropyAssessment'; binary=tool/'cpp'; out=ROOT/'results'; data=ROOT/'data'
    a=ingest_raw_image(str(ROOT.parents[1]/'tests/data/DSC02111.ARW'))
    (data/'production_default_nibbles.bin').write_bytes(sample_entropy_grid(a))
    (data/'dense_first_million_nibbles.bin').write_bytes((a.ravel()[:1000000]&15).astype(np.uint8).tobytes())
    results=[]
    cases=[('default_non_iid','ea_non_iid','production_default_nibbles.bin'),('dense_non_iid','ea_non_iid','dense_first_million_nibbles.bin'),('dense_iid','ea_iid','dense_first_million_nibbles.bin')]
    for name,exe,file in cases:
        command=[str(binary/exe),'-i','-a',str(data/file),'4']; t=time.perf_counter()
        with (out/f'nist_{name}.txt').open('w') as f:
            try:
                p=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'OMP_NUM_THREADS':'2'},timeout=600)
                status=p.returncode
            except subprocess.TimeoutExpired:status='timeout600seconds'
        results.append({'name':name,'command':command,'returncode':status,'seconds':time.perf_counter()-t,'input_sha256':hashlib.sha256((data/file).read_bytes()).hexdigest(),'input_symbols':(data/file).stat().st_size})
        save_json(out/'nist_runs.json',{'revision':subprocess.check_output(['git','-C',str(tool),'rev-parse','HEAD'],text=True).strip(),'cases':results,'note':'Dense data changes sampling and is only diagnostic; cannot validate default sampler. Dataset and source model not 90B validated. Default fewer than1million symbols is under-sized.'})
        print(name,status,flush=True)
if __name__=='__main__':main()
