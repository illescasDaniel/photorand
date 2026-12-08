import numpy as np
import pytest

from photorand.low_level.sample import sample_entropy_grid, whole_frame_pool


def test_sample_entropy_grid_type(mock_image_data: np.ndarray):
	result = sample_entropy_grid(mock_image_data, grid_spacing=10)
	assert isinstance(result, bytes)


def test_sample_entropy_grid_length(mock_image_data: np.ndarray):
	# A 100x100 grid sampled every 10 pixels is a 10x10 grid (100 pixels).
	# LSBs are masked to 4 bits and cast to uint8, so each pixel becomes 1 byte -> 100 bytes.
	result = sample_entropy_grid(mock_image_data, grid_spacing=10)
	assert len(result) == 100


def test_sample_entropy_grid_deterministic(mock_image_data: np.ndarray):
	result1 = sample_entropy_grid(mock_image_data, grid_spacing=5)
	result2 = sample_entropy_grid(mock_image_data, grid_spacing=5)
	assert result1 == result2


def test_whole_frame_pool_keeps_every_value_at_full_depth(mock_image_data: np.ndarray):
	pool = whole_frame_pool(mock_image_data)
	header = b"photorand/raw-full-frame-v2\0u" + bytes([2, 2]) + (100).to_bytes(8, "big") * 2
	assert pool == header + mock_image_data.astype("<u2").tobytes()


def test_whole_frame_pool_changes_with_any_pixel_or_high_bit(mock_image_data: np.ndarray):
	changed = mock_image_data.copy()
	changed[37, 53] ^= 0x2000  # off the old stride-64 grid and above the old four-bit mask
	assert whole_frame_pool(changed) != whole_frame_pool(mock_image_data)
	assert sample_entropy_grid(changed) == sample_entropy_grid(mock_image_data)


def test_whole_frame_pool_binds_shape_and_byte_order(mock_image_data: np.ndarray):
	assert whole_frame_pool(mock_image_data.reshape(50, 200)) != whole_frame_pool(mock_image_data)
	assert whole_frame_pool(mock_image_data.astype(">u2")) == whole_frame_pool(mock_image_data)
	assert whole_frame_pool(mock_image_data[:, ::2]) == whole_frame_pool(mock_image_data[:, ::2].copy())


@pytest.mark.parametrize("bad", [np.zeros((0, 4), dtype=np.uint16), np.zeros((4, 4), dtype=np.float32), [1, 2, 3]])
def test_whole_frame_pool_rejects_empty_or_non_integer_input(bad: object):
	with pytest.raises(ValueError):
		whole_frame_pool(bad)  # pyright: ignore[reportArgumentType]
