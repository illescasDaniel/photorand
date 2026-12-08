import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze import diagnostics, entropy, mutual_info, correlation

def test_constant_zero_entropy_undefined_correlation():
    row=diagnostics(np.zeros((64,64),dtype=np.uint8),4)
    assert row['shannon']==0 and row['plugin_min_entropy']==0
    assert row['horizontal_corr'] is None
    assert row['longest_run']==4096 and row['exploratory_rct_fail']

def test_predictable_uniform_sequence_has_high_marginal_zero_conditional_entropy():
    row=diagnostics(np.tile(np.arange(16,dtype=np.uint8),(128,1)),4)
    assert row['shannon']==4 and row['plugin_min_entropy']==4
    assert row['plugin_conditional_shannon_1']==pytest.approx(0,abs=1e-12)
    assert row['bit_one_fractions']==[0.5]*4
    assert row['repeated_aligned_16_symbol_blocks']==127

def test_independent_exhaustive_pair_mi():
    a,b=np.meshgrid(np.arange(4),np.arange(4))
    assert mutual_info(a,b,4)==pytest.approx(0)
    assert mutual_info(a,a,4)==pytest.approx(2)

def test_hist_and_sample_count():
    row=diagnostics(np.array([[0,1],[2,3]],dtype=np.uint8),2)
    assert row['histogram']==[1]*4 and row['n']==4
    assert entropy([1,1,1,1])==2

def test_empty_rejected():
    with pytest.raises(ValueError): diagnostics(np.zeros((0,0),dtype=np.uint8),4)

def test_linear_raw_preserves_component_order_and_spatial_axes():
    from photorand import sample_entropy_grid, hash_entropy_pool
    import hashlib
    a=np.arange(130*131*3,dtype=np.uint16).reshape(130,131,3)
    expected=(a[::64,::64]&15).astype(np.uint8)
    pool=sample_entropy_grid(a)
    assert pool==expected.tobytes() and len(pool)==27
    assert hash_entropy_pool(pool)==hashlib.sha3_512(expected.tobytes()).digest()
    row=diagnostics(expected,4)
    assert row['n']==27 and sum(row['histogram'])==27
    assert row['spatial_crop_shape']==[3,3,3]
    assert row['horizontal_corr']==pytest.approx(correlation(expected[:,:-1],expected[:,1:]))
    assert row['vertical_corr']==pytest.approx(correlation(expected[:-1,:],expected[1:,:]))

def test_diagnostic_crop_respects_component_sample_cap():
    row=diagnostics(np.zeros((600,600,3),dtype=np.uint8),4)
    assert np.prod(row['spatial_crop_shape'])<=262144
    assert row['n']==600*600*3

def test_output_statistics_short_sequence_pairs_corresponding_lags():
    from failures_and_output import output_stats
    data=bytes([0,5,1,7,2])
    row=output_stats(data)
    assert row['byte_lag1_corr_prefix']==pytest.approx(correlation([0,5,1,7],[5,1,7,2]))
    assert row['runs_prefix_bytes']==5
    assert output_stats(bytes([3]))['byte_lag1_corr_prefix'] is None

def test_output_statistics_rejects_empty_sequence():
    from failures_and_output import output_stats
    with pytest.raises(ValueError,match='empty'): output_stats(b'')
