"""Check held-out prediction on known processes, not source-security claims."""
import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_dark import predict


def test_too_few_frames_do_not_produce_predictor_estimate():
    assert predict(np.zeros((3,4,4),dtype=np.uint16)) is None


def test_constant_source_is_predicted_perfectly():
    result=predict(np.full((32,8,8),7,dtype=np.uint16))
    assert result['training_frames']==16
    assert result['test_frames']==16
    assert all(v['mean_accuracy']==1 for v in result['predictors'].values())


def test_uniform_marginals_do_not_hide_predictable_cycle():
    # Every training and held-out symbol occurs equally often, but the next
    # symbol is deterministic from the previous symbol.
    frames=np.broadcast_to((np.arange(64,dtype=np.uint16)%16)[:,None,None],(64,8,8))
    result=predict(frames)
    assert result['predictors']['global_symbol_mode']['mean_accuracy']==pytest.approx(1/16)
    assert result['predictors']['previous_frame_copy']['mean_accuracy']==0
    assert result['predictors']['global_markov1']['mean_accuracy']==1


def test_per_pixel_predictor_exposes_fixed_pattern():
    pattern=np.arange(64,dtype=np.uint16).reshape(8,8)%16
    result=predict(np.broadcast_to(pattern,(32,8,8)))
    assert result['predictors']['global_symbol_mode']['mean_accuracy']==pytest.approx(1/16)
    assert result['predictors']['per_pixel_mode']['mean_accuracy']==1
