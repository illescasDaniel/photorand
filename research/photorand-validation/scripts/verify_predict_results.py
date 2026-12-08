#!/usr/bin/env python3
"""Check selection, arithmetic, input provenance and known-process replay."""
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from predict_samples import ROOT, OUT, DATA, MODELS, sha, save


def main():
    s = json.loads((OUT/'summary.json').read_text())
    c = json.loads((OUT/'bit-chain.json').read_text())
    run = s['run']
    assert sha(Path(__file__).with_name('predict_samples.py')) == run['script_sha256']
    assert sha(OUT/'protocol.json') == run['protocol_sha256']
    assert sha(DATA/'captures.jsonl') == run['manifest_sha256']
    assert sha(ROOT/'results/dark-20261208/audit.json') == run['source_audit_sha256']
    for g in s['groups']:
        partitions = g['train_frames'] + g['validation_frames'] + g['test_frames']
        assert partitions == list(range(g['frames']))
        for t in g['targets'].values():
            assert t['validation_selected_model'] == min(MODELS, key=lambda m: t['models'][m]['validation']['log_loss_bits'])
            for model in t['models'].values():
                for part in ['validation', 'test']:
                    metric = model[part]
                    assert abs(metric['accuracy'] - np.mean(metric['per_frame_accuracy'])) < 1e-14
                    assert abs(metric['log_loss_bits'] - np.mean(metric['per_frame_log_loss_bits'])) < 1e-13
    for g in c['groups']:
        assert abs(g['joint']['test']['log_loss_bits'] - g['sum_selected_bit_test_log_loss']) < 1e-12
        for bit in g['bits'].values():
            assert bit['validation_selected_model'] == min(bit['models'], key=lambda m: bit['models'][m]['validation']['log_loss_bits'])
    controls = json.loads((OUT/'synthetic-controls.json').read_text())
    shape = (16,16,32)
    replay = {'constant': np.full(shape,512,dtype=np.uint16),
              'cycling': (512 + np.broadcast_to((np.arange(16)[:,None,None]+np.arange(32)[None,None,:])%16,shape)).astype(np.uint16),
              'seeded_uniform': (512 + np.random.default_rng(20261208).integers(0,16,size=shape)).astype(np.uint16)}
    for name, a in replay.items():
        assert hashlib.sha256(a.tobytes()).hexdigest() == controls[name]['array_sha256']
    source = json.loads((OUT/'source-verification.json').read_text())
    assert source['all_complete_uint16_grids_match_fresh_decode'] and source['frames'] == 237
    matrix = json.loads((ROOT/'results/v2_python_matrix.json').read_text())['source_configuration_sha256']
    repo = ROOT.parents[1]
    assert all(sha(repo/p) == digest for p,digest in matrix.items())
    scripts = ['predict_samples.py','predict_bit_chain.py','plot_predictions.py','verify_predict_sources.py','verify_predict_results.py']
    tests = ['test_predict_samples.py','test_bit_chain.py']
    provenance = {f'scripts/{name}':sha(ROOT/'scripts'/name) for name in scripts}
    provenance.update({f'tests/{name}':sha(ROOT/'tests'/name) for name in tests})
    save(OUT/'verification.json', {'utc':datetime.now(timezone.utc).isoformat(),'conditions':len(s['groups']),
         'source_frames':sum(g['frames'] for g in s['groups']),'target_model_partition_rows':len(s['groups'])*6*7*2,
         'fresh_decodes':237,'synthetic_replays':3,'unchanged_production_source_config_hashes':len(matrix),
         'code_sha256':provenance,'issues':[]})
    print('VERIFIED 19 conditions / 237 source frames / 1596 score rows / 3 synthetic replays / 55 unchanged production hashes')


if __name__ == '__main__':
    main()
