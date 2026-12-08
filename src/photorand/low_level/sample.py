import numpy as np

from .._validation import positive_int
from ..contracts import PROFILE
from ..logger import logger


def whole_frame_pool(raw_sensor_data: np.ndarray) -> bytes:
	"""
	Serialize every decoded sensor value, at full bit depth, for hashing.

	Nothing is discarded: no stride and no bit mask. Sensor noise sits wherever
	it falls in each value, so slicing bits or pixels only loses it. The header
	binds the profile, shape and integer type so differently shaped arrays with
	equal bytes cannot collide. Values are written little-endian in C order.

	Args:
		raw_sensor_data (np.ndarray): Nonempty integer array from ingest_fn.

	Returns:
		bytes: Header followed by the complete array.
	"""
	if not isinstance(raw_sensor_data, np.ndarray) or raw_sensor_data.dtype.kind not in "ui":
		raise ValueError("raw_sensor_data must be an integer NumPy array")
	if raw_sensor_data.size == 0:
		raise ValueError("raw_sensor_data must not be empty")
	dtype = raw_sensor_data.dtype
	header = (
		PROFILE.encode("ascii") + b"\0" + dtype.kind.encode("ascii") + bytes([dtype.itemsize, raw_sensor_data.ndim])
	)
	header += b"".join(int(size).to_bytes(8, "big") for size in raw_sensor_data.shape)
	body = np.ascontiguousarray(raw_sensor_data, dtype=dtype.newbyteorder("<")).tobytes()

	logger.info(f"[sample] Serialized whole frame: {raw_sensor_data.size} values, {len(body)} bytes.")

	return header + body


def sample_entropy_grid(raw_sensor_data: np.ndarray, grid_spacing: int = 64) -> bytes:
	"""
	Legacy v1 sampler: a spatial grid with each low nibble encoded as one byte.

	Superseded by whole_frame_pool, which keeps every pixel and every bit.

	The selected bits are not established to be independent or unpredictable.
	Multi-component arrays retain every component in row-major order.

	Args:
		raw_sensor_data (np.ndarray): The 2D array from ingest_fn.
		grid_spacing (int): The stride/step size. 64 means we grab
							1 pixel out of every 64x64 block.

	Returns:
		bytes: A 1D list of bytes representing the entropy pool.
	"""
	positive_int(grid_spacing, "grid_spacing")
	# 1. Slice the grid. Separation alone does not establish independence.
	sampled_matrix = raw_sensor_data[::grid_spacing, ::grid_spacing]

	# 2. Isolate the bottom 4 bits using a Bitwise AND mask (0x0F is 00001111 in binary)
	# This selects four low bits without establishing how much noise they contain.
	lsb_matrix = sampled_matrix & 0x0F

	# 3. Cast to an 8-bit unsigned integer.
	# Since our max value is now 15, we don't need 16-bit memory slots.
	compact_matrix = lsb_matrix.astype(np.uint8)

	# 4. Flatten and dump straight to bytes
	entropy_bytes = compact_matrix.flatten().tobytes()

	logger.info(f"[sample] Sampled grid at {grid_spacing}px spacing: {len(entropy_bytes)} low-nibble symbols.")

	return entropy_bytes
