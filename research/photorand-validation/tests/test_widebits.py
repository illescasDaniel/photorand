"""Check eight-bit representation, sparse probabilities and target disclosure."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from predict_widebits import OUT,SparseConditional,conditional_chain,control_arrays,evaluate,target_labels,wide_contexts,wide_features


def config():return json.loads((OUT/'protocol.json').read_text())


def test_eight_bit_targets_preserve_full_byte_and_bits():
    values=np.array([[511,512,767]],dtype=np.uint16)
    y,k=target_labels(values,'low8')
    assert k==256 and y.tolist()==[[255,0,255]]
    assert target_labels(values,'bit7')[0].tolist()==[[1,0,1]]


def test_sparse_context_matches_direct_counts_and_backs_off():
    context=np.array([0,0,65535,65535]);truth=np.array([0,1,1,1]);prior=np.array([.5,.5])
    model=SparseConditional().fit(context,truth,2,prior,2)
    assert model.table.shape==(2,2)
    p=model.predict_proba(np.array([0,65535,123]))
    assert np.allclose(p,[[.5,.5],[.25,.75],[.5,.5]])


def test_wide_contexts_do_not_truncate_to_nibbles():
    a=np.full((8,2,2),255,dtype=np.uint16)
    ctx=wide_contexts(a)
    assert ctx['previous_byte'][2,0,0]==255
    assert ctx['previous_two_bytes'][2,0,0]==65535
    assert ctx['left_above_bytes'][2,0,0]==256*257+256


def test_wide_features_and_contexts_exclude_current_and_future_targets():
    rng=np.random.default_rng(3);a=rng.integers(400,800,size=(12,8,8),dtype=np.uint16);b=a.copy()
    b[8].reshape(-1)[27:]=999;b[9:]=777
    xa,_=wide_features(a,6);xb,_=wide_features(b,6)
    assert np.array_equal(xa[8,:28],xb[8,:28])
    for name,v in wide_contexts(a).items():assert np.array_equal(v[8].ravel()[:28],wide_contexts(b)[name][8].ravel()[:28])


def test_wide_selection_does_not_use_test_targets():
    a=control_arrays()['seeded_uniform'][:,:4,:8];b=a.copy();b[12:]=512
    ra=evaluate(a,config(),targets=['low8']);rb=evaluate(b,config(),targets=['low8'])
    assert ra['targets']['low8']['validation_selected_model']==rb['targets']['low8']['validation_selected_model']
    for m in ra['targets']['low8']['models']:assert ra['targets']['low8']['models'][m]['validation']==rb['targets']['low8']['models'][m]['validation']


def test_uniform_cycle_is_predictable_at_eight_bits():
    a=control_arrays()['cycling'];r=evaluate(a,config(),targets=['low8'])['targets']['low8']
    assert r['models']['global']['test']['accuracy']==1/256
    assert r['models']['previous_byte']['test']['accuracy']==1


def test_conditional_chain_does_not_turn_redundant_bits_into_secret_bytes():
    rng=np.random.default_rng(4);a=(512+255*rng.integers(0,2,size=(16,8,16))).astype(np.uint16)
    r=conditional_chain(a)
    for width in ['1','2','4','6','8']:
        x=r['widths'][width]
        assert .4<x['test']['accuracy']<.6
        assert x['sum_selected_binary_test_losses']==pytest.approx(x['test']['log_loss_bits'])
    assert r['bits']['7']['models']['lower_bits']['test']['accuracy']==1
