#!/usr/bin/env python3
"""Compare research pools byte-for-byte against actual unmodified public APIs."""
import hashlib,json,time,resource
import numpy as np
from photorand import ingest_raw_image,sample_entropy_grid,hash_entropy_pool,generate_true_random_number,PhotoRandSeed,PhotoRandEngine
from analyze import ROOT,REPO,save_json

def main():
    details=json.loads((ROOT/'results/analyzed_inventory.json').read_text()); rows=[]
    output=ROOT/'results/production_api_proof.json'
    cached={r['id']:r for r in json.loads(output.read_text())} if output.exists() else {}
    for d in details:
        prior=cached.get(d['id'])
        if prior and prior['path']==d['path'] and prior['pool_sha256']==d.get('production_pool_sha256') and all(prior.get(k) for k in ['pool_matches_research_exactly','digest_matches_master_pipeline','digest_matches_high_level_seed','repeat_photo_replays_stream','first_and_next_blocks_differ']):
            rows.append(prior);save_json(output,rows);print(d['id'],'cached verified',flush=True);continue
        path=d['path']; path=path if path.startswith('/') else str(REPO/path)
        t=time.perf_counter();a=ingest_raw_image(path);ingest_s=time.perf_counter()-t
        t=time.perf_counter();pool=sample_entropy_grid(a);sample_s=time.perf_counter()-t
        expected=(a[::64,::64]&15).astype(np.uint8).flatten().tobytes()
        t=time.perf_counter();digest=hash_entropy_pool(pool);hash_s=time.perf_counter()-t
        actual=generate_true_random_number(path);seed=PhotoRandSeed(path)
        e=PhotoRandEngine(seed,salt=False);first=e.next_bytes(1000);next_bytes=e.next_bytes(1000)
        e2=PhotoRandEngine(PhotoRandSeed(path),salt=False);whole=e2.next_bytes(2000)
        row={'id':d['id'],'path':d['path'],'pool_bytes':len(pool),'pool_matches_research_exactly':pool==expected,'digest_matches_master_pipeline':digest==actual,
             'digest_matches_high_level_seed':digest==seed.to_bytes(),'repeat_photo_replays_stream':first+next_bytes==whole,
             'first_and_next_blocks_differ':first!=next_bytes,'pool_sha256':hashlib.sha256(pool).hexdigest(),'seed_sha256':hashlib.sha256(digest).hexdigest(),
             'ingest_seconds':ingest_s,'sampling_seconds':sample_s,'hash_seconds':hash_s,'sensor_array_bytes':a.nbytes,
             'peak_process_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        assert all(row[k] for k in ['pool_matches_research_exactly','digest_matches_master_pipeline','digest_matches_high_level_seed','repeat_photo_replays_stream','first_and_next_blocks_differ'])
        rows.append(row);save_json(output,rows)
        print(d['id'],'verified',flush=True)
if __name__=='__main__':main()
