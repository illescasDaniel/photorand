from .._validation import float_bounds, integer_range, scale_unit_float
from ..logger import logger
from ..low_level.assess import read_assessed_source


class PhotoRandSeed:
	"""
	Deterministic 64-byte SHA3-512 digest of the whole RAW frame.

	It is as unpredictable as the frame is private and noisy; pass health_reference
	to measure that against a second shot. The same source gives the same digest;
	conversions do not gather new randomness. Do not use a public source as a secret.
	"""

	def __init__(self, image_path: str, health_reference: str | None = None):
		"""
		Initialize the camera digest from a decoded RAW image.

		Args:
			image_path (str): Path to the RAW image file. The whole frame is hashed.
			health_reference (str | None): Optional second shot taken at the same
				settings. When given, the source is refused unless enough pixels
				differ between the two; the result is kept in assessment.health.
		"""
		logger.info(f"[PhotoRandSeed] Computing camera digest from: {image_path}")

		# Reuse existing lower-level functions
		self._raw_seed, self.assessment = read_assessed_source(image_path, health_reference)

		logger.info("[PhotoRandSeed] Successfully generated 64-byte seed.")

	def to_bytes(self) -> bytes:
		"""
		Return the fixed 64-byte camera digest.

		Returns:
			bytes: The 64-byte camera digest.
		"""
		return self._raw_seed

	def to_hex_string(self) -> str:
		"""
		Returns the seed as a hex string.

		Returns:
			str: 128-character hex representation of the seed.
		"""
		return self._raw_seed.hex()

	def to_int(self) -> int:
		"""
		Converts the 64 bytes into a massive integer.

		Returns:
			int: The seed as a large integer.
		"""
		return int.from_bytes(self._raw_seed, byteorder="big")

	def to_int_range(self, min_val: int, max_val: int) -> int:
		"""
		Map the fixed digest using rejection before modulo reduction.

		Uniformity is conditional on a uniform 512-bit digest and acceptance;
		neither premise is a physical-source guarantee. The digest cannot redraw.
		Rejection can approach one half for very large representable ranges.

		Args:
			min_val (int): The lower bound (inclusive).
			max_val (int): The upper bound (inclusive).

		Returns:
			int: A uniformly distributed random integer within [min_val, max_val].

		Raises:
			ValueError: If max_val is less than min_val.
			RuntimeError: If the fixed digest falls into the rejection zone.
		"""
		range_size = integer_range(min_val, max_val)
		if range_size > 1 << 512:
			raise ValueError("range cannot exceed the 512-bit digest representation")

		large_int = self.to_int()

		# Calculate the mathematical boundary for a perfectly uniform distribution
		limit = (1 << 512) - ((1 << 512) % range_size)

		if large_int < limit:
			return min_val + (large_int % range_size)
		raise RuntimeError(
			f"The fixed camera digest is in the rejection zone (value >= {limit}). "
			f"Repeating this conversion cannot redraw a value."
		)

	def to_bool(self) -> bool:
		"""
		Convert one bit of the fixed digest into a boolean.

		Returns:
			bool: True or False.
		"""
		return (self._raw_seed[0] & 1) == 1

	def to_float(self) -> float:
		"""
		Converts the fixed digest into a floating point number between 0.0 (inclusive) and 1.0 (exclusive).

		Returns:
			float: Random float in [0.0, 1.0).
		"""
		# Pull the first 7 bytes, shift right by 3 to get exactly 53 bits
		val = int.from_bytes(self._raw_seed[:7], byteorder="big") >> 3

		# Divide by 2^53 for exact, zero-rounding-error floating point math
		return val * (2.0**-53)

	def to_float_range(self, min_val: float, max_val: float) -> float:
		"""
		Converts the fixed digest into a floating point number within [min_val, max_val) (half-open).

		Args:
			min_val (float): Lower bound (inclusive).
			max_val (float): Upper bound (exclusive).

		Returns:
			float: Random float in [min_val, max_val).

		Raises:
			ValueError: If max_val is less than min_val.
		"""
		lower, upper = float_bounds(min_val, max_val)
		if lower == upper:
			return lower
		return scale_unit_float(self.to_float(), lower, upper)
