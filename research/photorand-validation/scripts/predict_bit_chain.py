#!/usr/bin/env python3
"""Explicit conditional-bit follow-up; do not confuse disclosure with entropy."""
import hashlib
import json
from pathlib import Path

import numpy as np

from predict_samples import DATA, OUT, scores, sha, split_frames, save

MODELS = ['global', 'lower_bits', 'lower_bits_and_previous_nibble']


def analyze_chain(values):
    n = len(values)
    v = (values.reshape(n, -1) & 15).astype(np.int64)
    train_end, validation_end = split_frames(n)
    previous = np.zeros_like(v)
    previous[1:] = v[:-1]
    result = {'bits': {}}
    joint = np.ones((*v.shape, 16))
    for bit in range(4):
        truth = (v >> bit) & 1
        size = 1 << bit
        lower = v & (size - 1)
        tables = {}
        model_contexts = {'global': (np.zeros_like(v), 1, 0),
                          'lower_bits': (lower, size, 0),
                          'lower_bits_and_previous_nibble': (previous * size + lower, 16 * size, 1)}
        measured = {}
        for name, (ctx, count, start) in model_contexts.items():
            train = slice(start, train_end)
            hist = np.bincount((ctx[train] * 2 + truth[train]).ravel(), minlength=count * 2).reshape(count, 2)
            table = (hist + .5) / (hist.sum(axis=1, keepdims=True) + 1)
            tables[name] = table
            probability = table[ctx]
            measured[name] = {'validation': scores(probability[train_end:validation_end], truth[train_end:validation_end]),
                              'test': scores(probability[validation_end:], truth[validation_end:])}
        chosen = min(MODELS, key=lambda name: measured[name]['validation']['log_loss_bits'])
        result['bits'][str(bit)] = {'validation_selected_model': chosen, 'models': measured}
        # Candidate lower bits, not actual target bits, define the joint model.
        for candidate in range(16):
            low = candidate & (size - 1)
            if chosen == 'global':
                context = np.zeros_like(v)
            elif chosen == 'lower_bits':
                context = np.full_like(v, low)
            else:
                context = previous * size + low
            joint[:, :, candidate] *= tables[chosen][context, (candidate >> bit) & 1]
    if not np.allclose(joint.sum(axis=-1), 1, atol=1e-12):
        raise ValueError('conditional product is not a normalized joint distribution')
    result['joint'] = {'validation': scores(joint[train_end:validation_end], v[train_end:validation_end]),
                       'test': scores(joint[validation_end:], v[validation_end:])}
    result['sum_selected_bit_test_log_loss'] = sum(b['models'][b['validation_selected_model']]['test']['log_loss_bits'] for b in result['bits'].values())
    if not np.isclose(result['sum_selected_bit_test_log_loss'], result['joint']['test']['log_loss_bits'], atol=1e-12):
        raise ValueError('binary loss sum does not equal joint log loss')
    return result


def main():
    original = json.loads((OUT / 'summary.json').read_text())
    provenance = {'script_sha256': sha(Path(__file__)), 'shared_code_sha256': sha(Path(__file__).with_name('predict_samples.py')),
                  'protocol_sha256': sha(OUT / 'bit-chain-protocol.json'), 'original_run_sha256': sha(OUT / 'run.json')}
    dest = OUT / 'bit-chain.json'
    if dest.exists():
        if json.loads(dest.read_text())['provenance'] != provenance:
            raise ValueError('preserve existing results; use a new run path after a code change')
        print('REUSED bit-chain results')
        return
    rows = []
    for group in original['groups']:
        arrays = []
        for source in group['sources']:
            p = DATA / 'analysis' / f"{source['id']}.npz"
            if sha(p) != source['grid_cache_sha256']:
                raise ValueError('changed input cache')
            with np.load(p) as z:
                arrays.append(z['values'].copy())
        row = {k: group[k] for k in ['module', 'iso', 'shutterspeed', 'frames', 'train_frames', 'validation_frames', 'test_frames']}
        row.update(analyze_chain(np.stack(arrays)))
        rows.append(row)
    save(dest, {'provenance': provenance, 'note': 'Exploratory conditional predictions after disclosing lower bits. No positive entropy lower bound. Joint predictions separately enumerate whole nibbles without disclosing their bits.', 'groups': rows})
    print('BIT CHAINS', len(rows))


if __name__ == '__main__':
    main()
