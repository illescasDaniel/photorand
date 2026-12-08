"""Conditional disclosures must not masquerade as whole-nibble predictions."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from predict_bit_chain import analyze_chain


def test_redundant_bits_do_not_give_oracle_whole_nibble_prediction():
    rng = np.random.default_rng(42)
    # All four bit planes are identical but marginally balanced.
    a = (512 + 15 * rng.integers(0, 2, size=(24, 16, 32))).astype(np.uint16)
    result = analyze_chain(a)
    for bit in ['1', '2', '3']:
        assert result['bits'][bit]['models']['lower_bits']['test']['accuracy'] == 1
    assert .45 < result['joint']['test']['accuracy'] < .55
    assert result['joint']['test']['log_loss_bits'] == pytest.approx(result['sum_selected_bit_test_log_loss'])


def test_bit_chain_selection_does_not_use_test_targets():
    rng = np.random.default_rng(23)
    a = rng.integers(512, 528, size=(16, 8, 8), dtype=np.uint16)
    b = a.copy()
    b[12:] = 512
    ra, rb = analyze_chain(a), analyze_chain(b)
    for bit in ra['bits']:
        assert ra['bits'][bit]['validation_selected_model'] == rb['bits'][bit]['validation_selected_model']
        for model in ra['bits'][bit]['models']:
            assert ra['bits'][bit]['models'][model]['validation'] == rb['bits'][bit]['models'][model]['validation']


def test_known_constant_bits_have_valid_finite_joint_loss():
    result = analyze_chain(np.full((16, 8, 8), 512, dtype=np.uint16))
    assert result['joint']['test']['accuracy'] == 1
    assert 0 < result['joint']['test']['log_loss_bits'] < .1
