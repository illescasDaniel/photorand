#!/usr/bin/env python3
"""Post-hoc one-to-eight-bit prediction and explicit conditional-bit chains.

No camera interface or production changes. Scores are not entropy lower bounds.
"""
import csv
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from predict_samples import ROOT, DATA, HistogramTree, features, scores, sha, save, split_frames

OUT = ROOT / 'results/widebits-20261208'
WIDTHS = [1, 2, 4, 6, 8]
MODELS = ['global', 'pixel', 'previous_byte', 'previous_two_bytes', 'left_above_bytes', 'tree_depth3', 'tree_depth6']


def target_labels(values, target):
    if target.startswith('bit'):
        return ((values >> int(target[3:])) & 1).astype(np.int64), 2
    bits = int(target[3:])
    return (values & ((1 << bits) - 1)).astype(np.int64), 1 << bits


def wide_features(values, train_end):
    x, names = features(values, train_end)
    a = values.astype(np.uint16)
    mean = a[:train_end].mean(axis=0).astype(np.uint16)
    previous = np.broadcast_to(mean, a.shape).copy()
    previous[1:] = a[:-1]
    left = np.broadcast_to(mean, a.shape).copy()
    above = left.copy()
    left[:, :, 1:] = a[:, :, :-1]
    above[:, 1:, :] = a[:, :-1, :]
    extra = []
    for name, context in [('previous', previous), ('left', left), ('above', above)]:
        for bit in range(4, 8):
            extra.append(((context >> bit) & 1).reshape(len(a), -1))
            names.append(f'{name}_bit{bit}')
    return np.concatenate([x, np.stack(extra, axis=-1)], axis=-1), names


def wide_contexts(values):
    a = (values & 255).astype(np.int64)
    previous = np.zeros_like(a); previous2 = previous.copy()
    previous[1:] = a[:-1]; previous2[2:] = a[:-2]
    left = np.full(a.shape, 256, dtype=np.int64); above = left.copy()
    left[:, :, 1:] = a[:, :, :-1]; above[:, 1:, :] = a[:, :-1, :]
    return {'previous_byte': previous, 'previous_two_bytes': previous * 256 + previous2,
            'left_above_bytes': left * 257 + above}


class SparseConditional:
    """Observed contexts only; unseen contexts return the training prior."""
    def fit(self, context, labels, classes, prior, strength):
        self.keys, inverse = np.unique(context.ravel(), return_inverse=True)
        hist = np.bincount(inverse * classes + labels.ravel(), minlength=len(self.keys) * classes).reshape(-1, classes)
        self.prior = np.asarray(prior)
        self.table = (hist + strength * self.prior) / (hist.sum(axis=1, keepdims=True) + strength)
        return self

    def predict_proba(self, context):
        query = context.ravel()
        indices = np.searchsorted(self.keys, query)
        safe = np.minimum(indices, len(self.keys) - 1)
        valid = (indices < len(self.keys)) & (self.keys[safe] == query)
        out = np.broadcast_to(self.prior, (len(query), len(self.prior))).copy()
        out[valid] = self.table[indices[valid]]
        return out


def evaluate(values, config, targets=None):
    train_end, validation_end = split_frames(len(values))
    n, h, w = values.shape; positions = h * w
    x, names = wide_features(values, train_end)
    context = {k:v.reshape(n, positions) for k,v in wide_contexts(values).items()}
    fit = slice(2, train_end)
    result = {'frames': n, 'positions_per_frame': positions, 'train_frames': list(range(train_end)),
              'validation_frames': list(range(train_end, validation_end)), 'test_frames': list(range(validation_end, n)),
              'feature_names': names, 'targets': {}}
    targets = targets or [f'bit{i}' for i in range(8)] + [f'low{i}' for i in WIDTHS]
    for target in targets:
        if target == 'low1' and 'bit0' in result['targets']:
            result['targets'][target] = result['targets']['bit0']
            continue
        y, classes = target_labels(values.reshape(n, positions), target)
        counts = np.bincount(y[:train_end].ravel(), minlength=classes).astype(float)
        alpha = config['global_dirichlet_per_class']
        prior = (counts + alpha) / (counts.sum() + classes * alpha)
        pixel_counts = np.stack([(y[:train_end] == j).sum(axis=0) for j in range(classes)], axis=-1)
        pixel = (pixel_counts + config['pixel_prior_strength'] * prior) / (train_end + config['pixel_prior_strength'])
        measured = {}
        for name in MODELS:
            model = None
            if name in context:
                model = SparseConditional().fit(context[name][fit], y[fit], classes, prior, config['context_prior_strength'])
            elif name.startswith('tree_depth'):
                model = HistogramTree(int(name[-1]), config['tree_min_leaf'], config['tree_bins'], config['tree_prior_strength'])
                model.fit(x[fit].reshape(-1, x.shape[-1]), y[fit].ravel(), classes, prior)
            measured[name] = {}
            for partition, part in [('validation', slice(train_end, validation_end)), ('test', slice(validation_end, n))]:
                shape = (len(y[part]), positions, classes)
                if name == 'global': probability = np.broadcast_to(prior, shape)
                elif name == 'pixel': probability = np.broadcast_to(pixel, shape)
                elif name in context: probability = model.predict_proba(context[name][part]).reshape(shape)
                else: probability = model.predict_proba(x[part].reshape(-1, x.shape[-1])).reshape(shape)
                measured[name][partition] = scores(probability, y[part])
                del probability
        chosen = min(MODELS, key=lambda m: measured[m]['validation']['log_loss_bits'])
        result['targets'][target] = {'classes': classes, 'uniform_guess_accuracy': 1/classes,
                                    'validation_selected_model': chosen, 'models': measured}
    return result


def conditional_chain(values):
    n = len(values); v = (values.reshape(n, -1) & 255).astype(np.int64)
    train_end, validation_end = split_frames(n); vcount = validation_end - train_end
    previous = np.zeros_like(v); previous[1:] = v[:-1]
    result = {'bits': {}, 'widths': {}}
    # Evaluate whole symbols without disclosing their actual lower bits.
    joint = np.ones((n-train_end, v.shape[1], 256))
    for bit in range(8):
        size = 1 << bit; lower = v & (size-1); truth = (v >> bit) & 1
        ctxs = {'global': (np.zeros_like(v),1,0), 'lower_bits': (lower,size,0),
                'lower_bits_and_previous_byte': (previous*size+lower,256*size,1)}
        tables = {}; measured = {}
        for name,(ctx,k,start) in ctxs.items():
            hist = np.bincount((ctx[start:train_end]*2+truth[start:train_end]).ravel(),minlength=k*2).reshape(k,2)
            table = (hist+.5)/(hist.sum(axis=1,keepdims=True)+1); tables[name]=table
            p=table[ctx[train_end:]]
            measured[name]={'validation':scores(p[:vcount],truth[train_end:validation_end]),
                            'test':scores(p[vcount:],truth[validation_end:])}
        chosen=min(ctxs,key=lambda m:measured[m]['validation']['log_loss_bits'])
        result['bits'][str(bit)]={'validation_selected_model':chosen,'models':measured}
        for candidate in range(256):
            low=candidate&(size-1)
            if chosen=='global': ctx=np.zeros_like(previous[train_end:])
            elif chosen=='lower_bits': ctx=np.full_like(previous[train_end:],low)
            else: ctx=previous[train_end:]*size+low
            joint[:,:,candidate]*=tables[chosen][ctx,(candidate>>bit)&1]
    if not np.allclose(joint.sum(axis=-1),1,atol=1e-12):raise ValueError('joint distribution not normalized')
    for width in WIDTHS:
        k=1<<width
        marginal=joint.reshape(n-train_end,v.shape[1],256//k,k).sum(axis=2)
        truth=v&(k-1)
        metric={'validation':scores(marginal[:vcount],truth[train_end:validation_end]),
                'test':scores(marginal[vcount:],truth[validation_end:])}
        total=sum(result['bits'][str(i)]['models'][result['bits'][str(i)]['validation_selected_model']]['test']['log_loss_bits'] for i in range(width))
        if not np.isclose(total,metric['test']['log_loss_bits'],atol=1e-10):raise ValueError('chain and joint loss disagree')
        metric['sum_selected_binary_test_losses']=total
        result['widths'][str(width)]=metric
    return result


def control_arrays():
    shape=(16,16,32)
    constant=np.full(shape,512,dtype=np.uint16)
    cycle=(512+(np.arange(np.prod(shape)).reshape(shape)+17*np.arange(16)[:,None,None])%256).astype(np.uint16)
    seeded=(512+np.random.default_rng(20261208).integers(0,256,size=shape)).astype(np.uint16)
    return {'constant':constant,'cycling':cycle,'seeded_uniform':seeded}


def main():
    config=json.loads((OUT/'protocol.json').read_text())
    assert config['widths']==WIDTHS and config['models']==MODELS
    old=ROOT/'results/predictability-20261208'
    prior=json.loads((old/'summary.json').read_text())
    provenance={'script_sha256':sha(Path(__file__)),'shared_script_sha256':sha(Path(__file__).with_name('predict_samples.py')),
                'protocol_sha256':sha(OUT/'protocol.json'),'previous_run_sha256':sha(old/'run.json'),
                'verified_decodes_sha256':sha(old/'source-verification.json'),'python':platform.python_version(),'numpy':np.__version__}
    run=OUT/'run.json'
    if run.exists() and json.loads(run.read_text())!=provenance:raise ValueError('preserve existing run; changed provenance')
    if not run.exists():save(run,provenance)
    decoded={s['id']:s for s in json.loads((old/'source-verification.json').read_text())['sources']}
    reports=[]
    for group in prior['groups']:
        name=f"{group['module']}_ISO{group['iso']}_T{group['shutterspeed'].replace('/','-')}"
        dest=OUT/f'{name}.json';arrays=[]
        for source in group['sources']:
            if source!=decoded[source['id']]:raise ValueError('source not in previous fresh decode verification')
            p=DATA/'analysis'/f"{source['id']}.npz"
            cached=json.loads((DATA/'analysis'/f"{source['id']}.json").read_text())
            if sha(p)!=source['grid_cache_sha256'] or sha(ROOT/cached['file'])!=source['raw_sha256']:raise ValueError('changed source/cache')
            with np.load(p) as z:arrays.append(z['values'].copy())
        if dest.exists():
            row=json.loads(dest.read_text())
            if row['run']!=provenance or row['sources']!=group['sources']:raise ValueError('changed condition provenance')
        else:
            start=time.monotonic();values=np.stack(arrays)
            row={k:group[k] for k in ['module','iso','shutterspeed','sources']}
            row.update(run=provenance,**evaluate(values,config));row['conditional_chain']=conditional_chain(values)
            row['seconds']=time.monotonic()-start;save(dest,row)
            print('WIDEBITS',name,f"{row['seconds']:.1f}s",flush=True)
        reports.append(row)
    control=OUT/'synthetic-controls.json'
    if not control.exists():
        result={}
        for name,a in control_arrays().items():
            import hashlib
            result[name]={'array_sha256':hashlib.sha256(a.tobytes()).hexdigest(),'known_process':'Fully reproducible from public script/seed; no physical randomness claim.',
                          **evaluate(a,config), 'conditional_chain':conditional_chain(a)}
        save(control,result)
    save(OUT/'summary.json',{'completed_utc':datetime.now(timezone.utc).isoformat(),'run':provenance,'frames':sum(g['frames'] for g in reports),
                           'note':'Post-hoc predictive scores, not positive conditional min-entropy bounds. low1 aliases bit0; no independent replication implied.', 'groups':reports})
    rows=[]
    for g in reports:
        for target,t in g['targets'].items():
            for model,m in t['models'].items():
                for part in ['validation','test']:
                    rows.append({'module':g['module'],'iso':g['iso'],'shutterspeed':g['shutterspeed'],'target':target,'model':model,'partition':part,
                                 'selected':model==t['validation_selected_model'],**{k:m[part][k] for k in ['accuracy','log_loss_bits','brier']}})
    with (OUT/'scores.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print('COMPLETE',len(reports),len(rows),flush=True)


if __name__=='__main__':main()
