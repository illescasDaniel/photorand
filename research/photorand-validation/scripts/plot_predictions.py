#!/usr/bin/env python3
"""Scientific plots of held-out empirical predictions, not entropy bounds."""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from predict_samples import OUT, TARGETS, MODELS


def main():
    summary = json.loads((OUT / 'summary.json').read_text())
    chain = json.loads((OUT / 'bit-chain.json').read_text())
    controls = json.loads((OUT / 'synthetic-controls.json').read_text())
    dest = OUT / 'figures'
    dest.mkdir(exist_ok=True)
    primary = next(g for g in summary['groups'] if g['module'] == 'temporal_24')
    primary_chain = next(g for g in chain['groups'] if g['module'] == 'temporal_24')
    fig, ax = plt.subplots(figsize=(10, 5), layout='constrained')
    for offset, conditional, label in [(-.18, False, 'Global bit frequency'), (.18, True, 'Lower bits disclosed; validation-selected context')]:
        metrics = []
        for bit in range(4):
            row = primary_chain['bits'][str(bit)]
            name = row['validation_selected_model'] if conditional else 'global'
            metrics.append(row['models'][name]['test'])
        mean = np.array([m['accuracy'] for m in metrics])
        lo = np.array([min(m['per_frame_accuracy']) for m in metrics])
        hi = np.array([max(m['per_frame_accuracy']) for m in metrics])
        ax.bar(np.arange(4) + offset, mean, width=.35, label=label, yerr=[mean-lo, hi-mean], capsize=3)
    ax.axhline(.5, color='black', linestyle='--', linewidth=.8)
    ax.set(xticks=range(4), ylim=(0, 1.04), xlabel='Bit position (0 = lowest)', ylabel='Held-out exact-bit prediction accuracy',
           title='ISO800 temporal24: six test frames, observed frame ranges')
    ax.legend(loc='lower left')
    fig.text(.5, -.01, 'Conditional context may include the previous nibble; current higher bits stay hidden. No entropy bound.', ha='center', fontsize=9)
    fig.savefig(dest/'conditional-bit-prediction.png', dpi=150, bbox_inches='tight'); plt.close(fig)

    selected = sorted([g for g in summary['groups'] if g['module'] in ['essential_dark', 'iso_extension']], key=lambda g: int(g['iso']))
    fig, ax = plt.subplots(1, 2, figsize=(12, 4), layout='constrained')
    for bit in range(4):
        acc = []
        for g in selected:
            t = g['targets'][f'bit{bit}']; acc.append(t['models'][t['validation_selected_model']]['test']['accuracy'])
        ax[0].plot([int(g['iso']) for g in selected], acc, 'o-', label=f'Bit{bit}')
    ax[0].axhline(.5, color='black', linestyle='--', linewidth=.8)
    ax[0].set(ylim=(.45, .8), ylabel='Exact-bit prediction accuracy', title='Separate bits, before within-nibble disclosure')
    for model, label in [('selected', 'Validation-selected model'), ('global', 'Global nibble frequency')]:
        acc = []
        for g in selected:
            t = g['targets']['low4']; name = t['validation_selected_model'] if model == 'selected' else model
            acc.append(t['models'][name]['test']['accuracy'])
        ax[1].plot([int(g['iso']) for g in selected], acc, 'o-', label=label)
    ax[1].axhline(1/16, color='black', linestyle='--', linewidth=.8, label='Uniform nibble reference')
    ax[1].set(ylim=(0, .42), ylabel='Whole-nibble prediction accuracy', title='Undisclosed four-bit nibble')
    for a in ax:
        a.set_xscale('log', base=2); a.set_xlabel('ISO'); a.grid(alpha=.2); a.legend(fontsize=8)
    fig.suptitle('Uncompressed, NR off, 1/60s: four test frames per ISO; no confidence intervals')
    fig.savefig(dest/'held-out-iso-prediction.png', dpi=150); plt.close(fig)

    delta = np.array([[primary['targets'][target]['models'][model]['test']['log_loss_bits'] - primary['targets'][target]['models']['global']['test']['log_loss_bits'] for target in TARGETS] for model in MODELS])
    fig, ax = plt.subplots(figsize=(10, 5), layout='constrained')
    limit = max(abs(delta.min()), abs(delta.max()))
    im = ax.imshow(delta, cmap='RdBu_r', vmin=-limit, vmax=limit)
    ax.set(xticks=range(len(TARGETS)), xticklabels=TARGETS, yticks=range(len(MODELS)), yticklabels=MODELS,
           title='Temporal24: test log-loss change relative to global-frequency baseline')
    for i, j in np.ndindex(delta.shape):
        ax.text(j, i, f'{delta[i,j]:+.4f}', ha='center', va='center', fontsize=8,
                color='white' if abs(delta[i,j]) > .6*limit else 'black')
    fig.colorbar(im, ax=ax, label='Bits/target; negative is better prediction, not a lower entropy bound')
    fig.savefig(dest/'model-log-loss.png', dpi=150); plt.close(fig)

    names = ['constant', 'cycling', 'seeded_uniform']
    values = []
    for name in names:
        target = controls[name]['targets']['low4']
        values.append(target['models'][target['validation_selected_model']]['test']['accuracy'])
    fig, ax = plt.subplots(figsize=(9, 4), layout='constrained')
    ax.bar(np.arange(3)-.18, values, width=.35, label='Validation-selected fitted predictor')
    ax.bar(np.arange(3)+.18, [1,1,1], width=.35, label='Known-process replay')
    ax.axhline(1/16, color='black', linestyle='--', linewidth=.8)
    ax.set(xticks=range(3), xticklabels=['Constant', 'Deterministic cycle', 'Seeded uniform codes'], ylim=(0,1.05),
           ylabel='Exact-nibble test accuracy', title='Fully reproducible synthetic inputs can defeat these fitted predictors')
    ax.legend(loc='lower left'); fig.savefig(dest/'synthetic-predictor-limits.png', dpi=150); plt.close(fig)
    print('PLOTS', len(list(dest.glob('*.png'))))


if __name__ == '__main__':
    main()
