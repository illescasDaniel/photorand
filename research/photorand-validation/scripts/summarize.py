#!/usr/bin/env python3
"""Validate complete coverage and write compact, reproducible result/provenance tables."""
import collections
import csv
import json
from analyze import ROOT, REPO, CFG, save_json, sha256_file


def main():
    result=ROOT/'results'
    paths=json.loads((result/'selection.json').read_text())['paths']
    inventory={r['path']:r for r in csv.DictReader((result/'inventory.csv').open())}
    frames=[json.loads((result/f'frame_{i:02d}.json').read_text()) for i in range(len(paths))]
    combined=list(csv.DictReader((result/'source_metrics.csv').open()))
    proof={r['id']:r for r in json.loads((result/'production_api_proof.json').read_text())}
    rows=[]
    for path,frame in zip(paths,frames):
        m=frame['metadata']; assert m['path']==path
        sum_timing=sum(r.get('analysis_seconds',0) for r in frame['metrics'])
        m['total_analysis_seconds_valid']=m['total_analysis_seconds']>=sum_timing
        m['timing_quality_note']='Legacy total is smaller than the sum of per-configuration timings; retained verbatim but invalid for elapsed-time comparisons.' if not m['total_analysis_seconds_valid'] else 'Total is consistent with the sum of recorded per-configuration timings; single-run measurement, not a benchmark.'
        save_json(result/f"{m['id']}.json",frame)
        grid=[r for r in frame['metrics'] if r['kind']=='full_grid']
        assert len(grid)==72 and {(r['stride'],r['bits']) for r in grid}=={(s,b) for s in CFG['strides'] for b in CFG['lsb_counts']}
        assert all(sum(r['histogram'])==r['n'] for r in frame['metrics'])
        p=proof[m['id']]; assert p['path']==path
        assert all(p[k] for k in ['pool_matches_research_exactly','digest_matches_master_pipeline','digest_matches_high_level_seed','repeat_photo_replays_stream','first_and_next_blocks_differ'])
        x=next(r for r in grid if r['stride']==64 and r['bits']==4)
        assert x['n']==p['pool_bytes']
        rows.append({'id':m['id'],'path':path,'model':inventory[path]['Model'],'iso':inventory[path]['ISO'],
                     'shape':m['shape'],'n':x['n'],'shannon':x['shannon'],'min_entropy':x['plugin_min_entropy'],
                     'hcor':x['horizontal_corr'],'vcor':x['vertical_corr'],'tv':x['symbol_total_variation_uniform'],
                     'bit_freq':x['bit_one_fractions'],'sha256':m['sha256'],'analysis_seconds':m['total_analysis_seconds'],
                     'total_analysis_seconds_valid':m['total_analysis_seconds_valid'],'timing_quality_note':m['timing_quality_note'],
                     'source_array_bytes':m['allocated_array_bytes'],
                     'components':[{k:q[k] for k in ['kind','n','shannon','plugin_min_entropy','histogram']} for q in frame['metrics'] if q['kind'].startswith('component_')]})
    expected=[(r['id'],r['kind'],str(r['stride']),str(r['bits']),json.dumps(r['offset'])) for f in frames for r in f['metrics']]
    assert expected==[(r['id'],r['kind'],r['stride'],r['bits'],r['offset']) for r in combined]
    assert json.loads((result/'analysis_failures.json').read_text())==[]
    save_json(result/'default_summary.json',rows)
    save_json(result/'analyzed_inventory.json',[f['metadata'] for f in frames])
    byhash=collections.defaultdict(list)
    for r in rows: byhash[r['sha256']].append(r['id'])
    save_json(result/'coverage.json',{'selected_paths':len(paths),'unique_source_sha256':len(byhash),
              'camera_models':sorted({r['model'] for r in rows}),'metric_rows':len(combined),'full_grid_rows':72*len(paths),
              'production_api_proof_rows':len(proof),'duplicate_source_groups':[ids for ids in byhash.values() if len(ids)>1],
              'failures':[],'note':'Counts are path-level; duplicate copies are not independent captures.'})
    files=[*sorted((REPO/'src/photorand').rglob('*.py')),*sorted((ROOT/'scripts').glob('*.py')),
           *sorted((ROOT/'scripts').glob('*.sh')),*sorted((ROOT/'tests').rglob('*.py')),
           *sorted((ROOT/'config').glob('*.json')),ROOT/'requirements.txt']
    save_json(result/'code_provenance.json',{'baseline_revision':'896043ca8bcd2204582c4fae673ba9e030f00e02',
              'sha256':{str(p.relative_to(REPO)):sha256_file(p) for p in files},
              'note':'Source RAW file SHA256 values are in analyzed_inventory.json and default_summary.json. Do not treat hashes as new entropy; source files/seed-derived fingerprints remain local.'})
    print(f'Validated {len(paths)} paths, {len(byhash)} unique files, {len(combined)} metric rows, {len(proof)} API proofs')


if __name__=='__main__': main()
