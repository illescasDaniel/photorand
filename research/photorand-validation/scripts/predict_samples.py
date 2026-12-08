#!/usr/bin/env python3
"""Frozen chronological prediction experiment on saved production sample grids.

No camera interface. Predictive errors/log losses are not entropy lower bounds.
Only past frames and earlier row-major current-frame samples form context.
"""
import argparse
import csv
import hashlib
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/dark-20261208'
OUT = ROOT / 'results/predictability-20261208'
TARGETS = ['bit0', 'bit1', 'bit2', 'bit3', 'low2', 'low4']
MODELS = ['global', 'pixel', 'previous_nibble', 'previous_two_nibbles',
          'left_above_nibbles', 'tree_depth3', 'tree_depth6']


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def split_frames(n):
    if n < 8:
        raise ValueError('at least eight frames required')
    return n // 2, n // 2 + n // 4


def labels(values, target):
    if target.startswith('bit'):
        return ((values >> int(target[3:])) & 1).astype(np.int64), 2
    bits = int(target[3:])
    return (values & ((1 << bits) - 1)).astype(np.int64), 1 << bits


def contexts(values):
    n, h, w = values.shape
    nib = (values & 15).astype(np.int64)
    previous = np.zeros_like(nib)
    previous2 = np.zeros_like(nib)
    previous[1:] = nib[:-1]
    previous2[2:] = nib[:-2]
    left = np.full((n, h, w), 16, dtype=np.int64)
    above = left.copy()
    left[:, :, 1:] = nib[:, :, :-1]
    above[:, 1:, :] = nib[:, :-1, :]
    return {
        'previous_nibble': (previous, 16),
        'previous_two_nibbles': (previous * 16 + previous2, 256),
        'left_above_nibbles': (left * 17 + above, 289),
    }


def features(values, train_end):
    """All fitted statistics use training only; current contexts exclude target."""
    a = values.astype(np.float64)
    n, h, w = a.shape
    mean = a[:train_end].mean(axis=0)
    std = a[:train_end].std(axis=0)
    previous = np.broadcast_to(mean, a.shape).copy()
    previous2 = previous.copy()
    previous[1:] = a[:-1]
    previous2[2:] = a[:-2]
    left = np.broadcast_to(mean, a.shape).copy()
    above = left.copy()
    left[:, :, 1:] = a[:, :, :-1]
    above[:, 1:, :] = a[:, :-1, :]
    row_prefix = np.broadcast_to(mean.mean(axis=1)[None, :, None], a.shape).copy()
    # Integer-valued float64 sums are exact for these bounded grids.
    row_prefix[:, :, 1:] = (a.cumsum(axis=2) - a)[:, :, 1:] / np.arange(1, w)
    previous_row = np.broadcast_to(mean.mean(axis=1)[None, :, None], a.shape).copy()
    previous_row[:, 1:, :] = a[:, :-1, :].mean(axis=2, keepdims=True)
    row, col = np.indices((h, w))
    fixed = [mean, std, np.broadcast_to(mean.mean(axis=1)[:, None], (h, w)),
             np.broadcast_to(mean.mean(axis=0)[None, :], (h, w)), row, col]
    columns = [np.broadcast_to(v, a.shape) for v in fixed]
    names = ['pixel_mean', 'pixel_std', 'training_row_mean', 'training_column_mean', 'row', 'column']
    columns += [previous, previous2, left, above, row_prefix, previous_row]
    names += ['previous_raw', 'previous2_raw', 'left_raw', 'above_raw', 'row_prefix_mean', 'previous_row_mean']
    for name, v in [('previous', previous), ('left', left), ('above', above)]:
        for bit in range(4):
            columns.append(((v.astype(np.uint16) >> bit) & 1).astype(float))
            names.append(f'{name}_bit{bit}')
    columns += [np.broadcast_to(col > 0, a.shape), np.broadcast_to(row > 0, a.shape)]
    names += ['has_left', 'has_above']
    return np.stack(columns, axis=-1).reshape(n, h * w, -1), names


class HistogramTree:
    """Small deterministic, quantile-binned Gini tree with smoothed leaves."""
    def __init__(self, depth, min_leaf=256, bins=8, prior_strength=16):
        self.depth, self.min_leaf = depth, min_leaf
        self.bins, self.prior_strength = bins, prior_strength

    def fit(self, x, y, classes, prior):
        self.classes, self.prior = classes, np.asarray(prior)
        self.edges = [np.unique(np.quantile(x[:, j], np.arange(1, self.bins) / self.bins))
                      for j in range(x.shape[1])]
        binned = self.bin(x)
        self.nodes = []

        def grow(indices, depth):
            counts = np.bincount(y[indices], minlength=classes).astype(float)
            probability = (counts + self.prior_strength * self.prior) / (len(indices) + self.prior_strength)
            node_id = len(self.nodes)
            self.nodes.append({'probability': probability})
            if depth == self.depth or len(indices) < 2 * self.min_leaf or np.count_nonzero(counts) < 2:
                return node_id
            parent = (counts @ counts) / len(indices)
            best = None
            for j, edge in enumerate(self.edges):
                if not len(edge):
                    continue
                hist = np.bincount(binned[indices, j].astype(np.int64) * classes + y[indices],
                                   minlength=(len(edge) + 1) * classes).reshape(-1, classes)
                left = hist.cumsum(axis=0)[:-1].astype(float)
                right = counts - left
                nl, nr = left.sum(axis=1), right.sum(axis=1)
                valid = (nl >= self.min_leaf) & (nr >= self.min_leaf)
                gains = np.full(len(edge), -np.inf)
                gains[valid] = ((left[valid] ** 2).sum(axis=1) / nl[valid]
                                + (right[valid] ** 2).sum(axis=1) / nr[valid] - parent)
                k = int(gains.argmax())
                if gains[k] > 1e-12 and (best is None or gains[k] > best[0]):
                    best = (float(gains[k]), j, k)
            if best is not None:
                _, j, k = best
                mask = binned[indices, j] <= k
                self.nodes[node_id].update(feature=j, threshold=k,
                                          left=grow(indices[mask], depth + 1),
                                          right=grow(indices[~mask], depth + 1))
            return node_id

        grow(np.arange(len(y)), 0)
        return self

    def bin(self, x):
        return np.column_stack([np.searchsorted(edge, x[:, j], side='left') for j, edge in enumerate(self.edges)]).astype(np.uint8)

    def predict_proba(self, x):
        binned = self.bin(x)
        out = np.empty((len(x), self.classes))

        def visit(node_id, indices):
            node = self.nodes[node_id]
            if 'feature' not in node:
                out[indices] = node['probability']
                return
            mask = binned[indices, node['feature']] <= node['threshold']
            visit(node['left'], indices[mask])
            visit(node['right'], indices[~mask])

        visit(0, np.arange(len(x)))
        return out


def scores(probabilities, truth):
    """Score complete frames separately; never claim independent pixels."""
    if probabilities.ndim != 3 or probabilities.shape[:2] != truth.shape:
        raise ValueError('expected frame,position,class probabilities')
    if not np.all(probabilities > 0) or not np.allclose(probabilities.sum(axis=-1), 1):
        raise ValueError('invalid probability distribution')
    selected = np.take_along_axis(probabilities, truth[..., None], axis=-1)[..., 0]
    correct = probabilities.argmax(axis=-1) == truth
    loss = -np.log2(selected)
    brier = (probabilities ** 2).sum(axis=-1) - 2 * selected + 1
    return {
        'accuracy': float(correct.mean()), 'log_loss_bits': float(loss.mean()),
        'brier': float(brier.mean()),
        'per_frame_accuracy': correct.mean(axis=1).tolist(),
        'per_frame_log_loss_bits': loss.mean(axis=1).tolist(),
    }


def evaluate(values, config):
    train_end, validation_end = split_frames(len(values))
    x, feature_names = features(values, train_end)
    n, positions, _ = x.shape
    context = contexts(values)
    fit = slice(2, train_end)
    validation = slice(train_end, validation_end)
    test = slice(validation_end, n)
    output = {'frames': n, 'positions_per_frame': positions, 'train_frames': list(range(train_end)),
              'validation_frames': list(range(train_end, validation_end)),
              'test_frames': list(range(validation_end, n)), 'context_fit_frames': list(range(2, train_end)),
              'feature_names': feature_names, 'targets': {}}
    for target in TARGETS:
        y, classes = labels(values.reshape(n, positions), target)
        counts = np.bincount(y[:train_end].ravel(), minlength=classes).astype(float)
        prior = (counts + config['global_dirichlet_per_class']) / (counts.sum() + classes * config['global_dirichlet_per_class'])
        predictions = {'global': np.broadcast_to(prior, (n, positions, classes))}
        pixel_counts = np.stack([(y[:train_end] == i).sum(axis=0) for i in range(classes)], axis=-1)
        strength = config['pixel_prior_strength']
        pixel = (pixel_counts + strength * prior) / (train_end + strength)
        predictions['pixel'] = np.broadcast_to(pixel, (n, positions, classes))
        for name, (ctx, k) in context.items():
            c = ctx.reshape(n, positions)
            hist = np.bincount((c[fit] * classes + y[fit]).ravel(), minlength=k * classes).reshape(k, classes)
            strength = config['context_prior_strength']
            table = (hist + strength * prior) / (hist.sum(axis=1, keepdims=True) + strength)
            predictions[name] = table[c]
        for depth in config['tree_depths']:
            tree = HistogramTree(depth, config['tree_min_leaf'], config['tree_bins'], config['tree_prior_strength'])
            tree.fit(x[fit].reshape(-1, x.shape[-1]), y[fit].ravel(), classes, prior)
            predictions[f'tree_depth{depth}'] = tree.predict_proba(x.reshape(-1, x.shape[-1])).reshape(n, positions, classes)
        measured = {name: {'validation': scores(predictions[name][validation], y[validation]),
                           'test': scores(predictions[name][test], y[test])} for name in MODELS}
        chosen = min(MODELS, key=lambda name: measured[name]['validation']['log_loss_bits'])
        selected, baseline = measured[chosen]['test'], measured['global']['test']
        output['targets'][target] = {
            'classes': classes, 'uniform_guess_accuracy': 1 / classes,
            'validation_selected_model': chosen, 'models': measured,
            'selected_minus_global_test_accuracy': selected['accuracy'] - baseline['accuracy'],
            'selected_minus_global_test_log_loss_bits': selected['log_loss_bits'] - baseline['log_loss_bits'],
            'paired_per_frame_accuracy_gain': (np.array(selected['per_frame_accuracy']) - baseline['per_frame_accuracy']).tolist(),
            'paired_per_frame_log_loss_change_bits': (np.array(selected['per_frame_log_loss_bits']) - baseline['per_frame_log_loss_bits']).tolist(),
        }
    return output


def synthetic(config):
    rng = np.random.default_rng(20261208)
    shape = (16, 16, 32)
    examples = {
        'constant': np.full(shape, 512, dtype=np.uint16),
        'cycling': (512 + np.broadcast_to((np.arange(shape[0])[:, None, None] + np.arange(shape[2])[None, None, :]) % 16, shape)).astype(np.uint16),
        'seeded_uniform': (512 + rng.integers(0, 16, size=shape)).astype(np.uint16),
    }
    return {name: {'known_process': 'Entire output reproducible from the script; no physical entropy evidence.',
                   'array_sha256': hashlib.sha256(values.tobytes()).hexdigest(),
                   'known_process_oracle_accuracy': 1.0, **evaluate(values, config)} for name, values in examples.items()}


def experiment():
    config = json.loads((OUT / 'protocol.json').read_text())
    assert config['targets'] == TARGETS and config['models'] == MODELS
    manifest = [json.loads(line) for line in (DATA / 'captures.jsonl').read_text().splitlines()]
    manifest = [r for r in manifest if not r['item']['module'].startswith('pilot')]
    provenance = {'script_sha256': sha(Path(__file__)), 'protocol_sha256': sha(OUT / 'protocol.json'),
                  'manifest_sha256': sha(DATA / 'captures.jsonl'), 'python': platform.python_version(),
                  'numpy': np.__version__, 'source_audit_sha256': sha(ROOT / 'results/dark-20261208/audit.json')}
    run_path = OUT / 'run.json'
    if run_path.exists() and json.loads(run_path.read_text()) != provenance:
        raise ValueError('run provenance changed; preserve evidence and choose a new run directory')
    if not run_path.exists():
        save(run_path, provenance)
    groups = {}
    for rec in manifest:
        i = rec['item']
        groups.setdefault((i['module'], i['iso'], i['shutterspeed']), []).append(rec)
    reports = []
    for (module, iso, shutter), records in groups.items():
        name = f'{module}_ISO{iso}_T{shutter.replace("/", "-")}'
        path = OUT / f'{name}.json'
        arrays, sources = [], []
        for rec in records:
            stem = rec['item']['id']
            cached = json.loads((DATA / 'analysis' / f'{stem}.json').read_text())
            grid_path = DATA / 'analysis' / f'{stem}.npz'
            with np.load(grid_path) as z:
                a = z['values'].copy()
            if a.dtype != np.uint16 or a.shape != (63, 95):
                raise ValueError(f'wrong grid representation: {stem}')
            if sha(ROOT / rec['file']) != rec['sha256'] or rec['sha256'] != cached['sha256']:
                raise ValueError(f'changed source: {stem}')
            if hashlib.sha256((a & 15).astype(np.uint8).tobytes()).hexdigest() != cached['production_pool_sha256']:
                raise ValueError(f'cache is not the verified production pool: {stem}')
            arrays.append(a)
            sources.append({'id': stem, 'raw_sha256': rec['sha256'], 'grid_cache_sha256': sha(grid_path),
                            'production_pool_sha256': cached['production_pool_sha256']})
        if path.exists():
            row = json.loads(path.read_text())
            if row['sources'] != sources or row['run'] != provenance:
                raise ValueError('existing condition result disagrees with inputs')
        else:
            start = time.monotonic()
            row = {'module': module, 'iso': iso, 'shutterspeed': shutter, 'run': provenance,
                   'sources': sources, **evaluate(np.stack(arrays), config)}
            row['seconds'] = time.monotonic() - start
            save(path, row)
            print('PREDICTED', name, f'{row["seconds"]:.1f}s', flush=True)
        reports.append(row)
    control_path = OUT / 'synthetic-controls.json'
    if not control_path.exists():
        save(control_path, synthetic(config))
    summary = {'completed_utc': datetime.now(timezone.utc).isoformat(), 'run': provenance,
               'note': 'Prediction results are descriptive. No positive conditional min-entropy bound, independent-pixel confidence interval or physical certification.',
               'conditions': len(reports), 'frames': sum(r['frames'] for r in reports),
               'groups': reports}
    save(OUT / 'summary.json', summary)
    rows = []
    for group in reports:
        for target, result in group['targets'].items():
            chosen = result['validation_selected_model']
            for model, result_model in result['models'].items():
                for partition in ['validation', 'test']:
                    metric = result_model[partition]
                    rows.append({'module': group['module'], 'iso': group['iso'], 'shutterspeed': group['shutterspeed'],
                                 'target': target, 'model': model, 'partition': partition,
                                 'selected_by_validation': model == chosen,
                                 **{k: metric[k] for k in ['accuracy', 'log_loss_bits', 'brier']},
                                 'frames': len(metric['per_frame_accuracy'])})
    with (OUT / 'scores.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('COMPLETE', len(reports), summary['frames'], len(rows), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    experiment()
