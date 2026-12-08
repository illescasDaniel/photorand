"""Prediction, partition and disclosure checks on known synthetic processes."""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from predict_samples import HistogramTree, contexts, evaluate, features, scores, split_frames


def config():
    return json.loads((Path(__file__).resolve().parents[1] / 'results/predictability-20261208/protocol.json').read_text())


def test_splits_are_chronological_disjoint_and_cover_all_frames():
    assert split_frames(8) == (4, 6)
    assert split_frames(13) == (6, 9)
    assert split_frames(24) == (12, 18)
    with pytest.raises(ValueError):
        split_frames(7)


def test_histogram_tree_learns_rule_and_returns_smoothed_probabilities():
    x = np.arange(2048, dtype=float)[:, None]
    y = (x[:, 0] >= 1024).astype(int)
    model = HistogramTree(3).fit(x, y, 2, [.5, .5])
    p = model.predict_proba(x)
    assert (p.argmax(axis=1) == y).all()
    assert (p > 0).all() and np.allclose(p.sum(axis=1), 1)


def test_constant_tree_is_valid_leaf():
    x = np.zeros((1024, 3))
    tree = HistogramTree(6).fit(x, np.zeros(1024, dtype=int), 2, [.999, .001])
    assert len(tree.nodes) == 1
    assert (tree.predict_proba(x).argmax(axis=1) == 0).all()


def test_held_out_values_do_not_change_fitted_feature_statistics():
    rng = np.random.default_rng(3)
    a = rng.integers(500, 530, size=(12, 8, 8), dtype=np.uint16)
    b = a.copy()
    b[6:] = 999
    xa, _ = features(a, 6)
    xb, _ = features(b, 6)
    assert np.array_equal(xa[:6], xb[:6])
    assert np.array_equal(xa[:, :, :6], xb[:, :, :6])


def test_current_target_and_future_prefix_do_not_leak_into_features():
    rng = np.random.default_rng(4)
    a = rng.integers(500, 530, size=(12, 8, 8), dtype=np.uint16)
    b = a.copy()
    frame, position = 8, 27
    b[frame].reshape(-1)[position:] = 777
    b[frame + 1:] = 888
    xa, _ = features(a, 6)
    xb, _ = features(b, 6)
    assert np.array_equal(xa[frame, :position + 1], xb[frame, :position + 1])
    ca, cb = contexts(a), contexts(b)
    for name in ca:
        assert np.array_equal(ca[name][0][frame].ravel()[:position + 1], cb[name][0][frame].ravel()[:position + 1])


def test_scores_match_independent_arithmetic():
    p = np.array([[[.75, .25], [.25, .75]]])
    result = scores(p, np.array([[0, 0]]))
    assert result['accuracy'] == .5
    assert result['log_loss_bits'] == pytest.approx((-np.log2(.75) - np.log2(.25)) / 2)
    assert result['brier'] == pytest.approx((.125 + 1.125) / 2)


def test_constant_source_and_cycling_source_are_predicted():
    c = config()
    shape = (16, 16, 32)
    constant = evaluate(np.full(shape, 512, dtype=np.uint16), c)
    assert all(r['models'][r['validation_selected_model']]['test']['accuracy'] == 1 for r in constant['targets'].values())
    cycling = (512 + np.broadcast_to((np.arange(16)[:, None, None] + np.arange(32)[None, None, :]) % 16, shape)).astype(np.uint16)
    result = evaluate(cycling, c)['targets']['low4']
    assert result['models']['global']['test']['accuracy'] == 1 / 16
    assert result['models']['previous_nibble']['test']['accuracy'] == 1


def test_selection_uses_validation_loss_only():
    rng = np.random.default_rng(5)
    a = rng.integers(512, 528, size=(16, 8, 16), dtype=np.uint16)
    b = a.copy()
    b[12:] = 512
    ra, rb = evaluate(a, config()), evaluate(b, config())
    for target in ra['targets']:
        assert ra['targets'][target]['validation_selected_model'] == rb['targets'][target]['validation_selected_model']
        for model in ra['targets'][target]['models']:
            assert ra['targets'][target]['models'][model]['validation'] == rb['targets'][target]['models'][model]['validation']
