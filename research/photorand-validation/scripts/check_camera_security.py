#!/usr/bin/env python3
"""Known-RAW replay and evidence status for camera-only secret generation.

No secret outputs are written: only comparison flags and fingerprints.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from predict_samples import ROOT, DATA, sha, save

OUT=ROOT/'results/widebits-20261208'


def main():
    from photorand import PhotoRandSeed,DeterministicPhotoRandEngine,sample_entropy_grid,hash_entropy_pool
    original=json.loads((ROOT/'results/predictability-20261208/summary.json').read_text())
    known=[];representatives=[]
    for group in original['groups']:
        for index,source in enumerate(group['sources']):
            path=DATA/'analysis'/f"{source['id']}.npz"
            cached=json.loads((DATA/'analysis'/f"{source['id']}.json").read_text())
            if sha(path)!=source['grid_cache_sha256'] or sha(ROOT/cached['file'])!=source['raw_sha256']:raise ValueError('changed evidence')
            with np.load(path) as z:values=z['values'].copy()
            pool=(values&15).astype(np.uint8).tobytes()
            # Calling the actual sampler on its sampled grid with spacing1
            # verifies byte packing/hash without changing the source profile.
            if sample_entropy_grid(values,grid_spacing=1)!=pool:raise ValueError('actual production encoding mismatch')
            digest=hash_entropy_pool(pool)
            if hashlib.sha256(digest).hexdigest()!=cached['seed_sha256']:raise ValueError('actual digest replay mismatch')
            known.append({'id':source['id'],'raw_sha256':source['raw_sha256'],'exact_production_digest_reproduced':True})
            if index==0:
                # Two independently decoded objects, then two fresh real engines.
                a=PhotoRandSeed(str(ROOT/cached['file']));b=PhotoRandSeed(str(ROOT/cached['file']))
                one=DeterministicPhotoRandEngine(a).next_bytes(1024)
                two=DeterministicPhotoRandEngine(b).next_bytes(1024)
                if a.to_bytes()!=digest or b.to_bytes()!=digest or one!=two:raise ValueError('known-source deterministic stream did not replay')
                representatives.append({'id':source['id'],'separate_ingestions_match':True,'deterministic_stream_1024_bytes_replayed':True,
                                        'stream_sha256':hashlib.sha256(one).hexdigest()})
    result={'utc':datetime.now(timezone.utc).isoformat(),'script_sha256':sha(Path(__file__)),
            'known_raw_digest_replays':known,'independent_high_level_replays':representatives,
            'security_target':{'output_bits':256,'illustrative_statistical_distance_at_most':'2^-64',
                               'conservative_required_block_conditional_min_entropy_bits':384,
                               'mechanism_assumed':'Independently uniformly chosen public seed for a two-universal hash family; bound delta <= 0.5 * 2^((m-k)/2). This is an illustrative extraction theorem, not the existing fixed SHA3 mechanism.',
                               'actual_camera_block_lower_bound':'unestablished','actual_camera_only_output_allowance':'no positive allowance justified'},
            'decisions':[
                {'scenario':'Exact RAW or sampled pool known to adversary','decision':'reject camera-only secrecy','reason':'Deterministic samples/digest/stream are reproducible; conditional source entropy given the exact input is zero.'},
                {'scenario':'Attacker supplies or chooses RAW','decision':'reject camera-only guarantee','reason':'Can choose a known accepted source; source acceptance and uniqueness do not authenticate fresh physical entropy.'},
                {'scenario':'Private RAW from honest camera; scene/settings/history known','decision':'unresolved; no standalone security claim supported','reason':'No validated conservative block conditional min-entropy bound, independent physical validation, measured thermal history or full restart evidence.'},
                {'scenario':'Fresh OS-backed PhotoRandEngine','decision':'separate conditional computational argument','reason':'Security remains dependent on trustworthy fresh OS randomness and the reviewed implementation; no camera entropy credit or improvement over a healthy OS claimed.'}],
            'requirements_for_positive_camera_only_case':[
                'Fix honest-device, secrecy, side-information and acquisition assumptions; define the emitted source and physical restart.',
                'Characterize gain, quantization, clipping, drift, noise contributions and dependence; establish a conservative block conditional min-entropy bound.',
                'Independently validate that model across lit/dark data, sessions and supported modes; use adequate sequential/restart data where claiming90B conformance.',
                'Use a justified conditioner/extractor output length, independent extractor seed assumptions where applicable, source health checks and explicit failure behavior.',
                'Have the source model, implementation and extraction argument independently reviewed.'],
            'limits':['No claim of zero physical camera entropy: the positive lower bound is unestablished.','More extracted bits and statistical testing cannot resolve unrestricted adversarial side information.','No camera, NAS writes, photos, deletions, production changes, publishing or commits in this phase.']}
    save(OUT/'security-assessment.json',result)
    print('KNOWN-RAW REPLAY',len(known),'digests;',len(representatives),'independent high-level stream comparisons',flush=True)


if __name__=='__main__':main()
