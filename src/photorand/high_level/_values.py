"""Shared, bounded value conversion for secure and deterministic byte sources."""

import string
from typing import Any, Callable, TypeVar

from .._validation import float_bounds, integer_range, nonnegative_int, positive_int, scale_unit_float
from ..contracts import MAX_ALPHABET, MAX_BYTES, MAX_DIGITS, MAX_ITEMS, MAX_STRING


T = TypeVar("T")


class RandomValueMethods:
	def _get_bytes(self, n: int) -> bytes:
		raise NotImplementedError

	def next_bytes(self, length: int) -> bytes:
		"""
		Generates a sequence of n random bytes.

		Args:
			length (int): Number of bytes to generate.

		Returns:
			bytes: Random bytes.
		"""
		return self._get_bytes(length)

	def next_int(self, length: int = 8) -> int:
		"""
		Generates an integer with the specified number of bytes length.

		Args:
			length (int): Number of bytes (not digits) to use for the integer. Defaults to 8 (64 bits).

		Returns:
			int: A random integer.
		"""
		raw_bytes = self._get_bytes(length)
		return int.from_bytes(raw_bytes, byteorder="big")

	def next_int_digits(self, digits: int) -> int:
		"""
		Generates a random integer with exactly the specified number of decimal digits.

		Args:
			digits (int): The number of decimal digits for the generated integer.

		Returns:
			int: A random integer with the specified number of digits.
		"""
		positive_int(digits, "digits")
		if digits > MAX_DIGITS:
			raise ValueError(f"digits cannot exceed {MAX_DIGITS}")
		min_val = 10 ** (digits - 1) if digits > 1 else 0
		max_val = (10**digits) - 1
		return self.next_int_range(min_val, max_val)

	def next_int_range(self, min_val: int, max_val: int) -> int:
		"""
		Generates a random integer within the range [min_val, max_val] (inclusive).

		Args:
			min_val (int): The lower bound of the range.
			max_val (int): The upper bound of the range.

		Returns:
			int: A random integer.
		"""
		range_size = integer_range(min_val, max_val)

		# The exact number of bits needed to represent the range
		num_bits = (range_size - 1).bit_length()
		if num_bits == 0:
			return min_val
		if num_bits > MAX_BYTES * 8:
			raise ValueError("integer range exceeds byte request limit")
		num_bytes = (num_bits + 7) // 8

		for _attempt in range(128):
			raw_bytes = self._get_bytes(num_bytes)
			val = int.from_bytes(raw_bytes, byteorder="big")

			# Mask the value to the exact bit length needed
			# e.g., if we need 5 bits, mask with 0b11111 (31)
			val &= (1 << num_bits) - 1

			if val < range_size:
				return min_val + val

		raise RuntimeError("rejection sampling exceeded 128 attempts; no value emitted")

	def next_string(self, length: int = 16, charset: str = "all") -> str:
		"""
		Generates a random string using the specified character set via base conversion.

		Args:
			length (int): Length of the string.
			charset (str): A named alphabet ('all', 'ascii', 'alpha', 'alphanumeric',
				'numeric', 'hex') or a custom string of unique characters.

		Returns:
			str: Random string.
		"""
		nonnegative_int(length, "length")
		if length > MAX_STRING:
			raise ValueError(f"string length cannot exceed {MAX_STRING}")
		if not isinstance(charset, str):
			raise TypeError("charset must be a string")

		if charset == "all":
			chars = string.ascii_letters + string.digits + string.punctuation
		elif charset == "alphanumeric":
			chars = string.ascii_letters + string.digits
		elif charset == "numeric":
			chars = string.digits
		elif charset == "hex":
			chars = "0123456789abcdef"
		elif charset == "alpha":
			chars = string.ascii_letters
		elif charset == "ascii":
			chars = string.ascii_letters + string.digits + string.punctuation
		else:
			if not charset:
				raise ValueError("charset cannot be empty")
			chars = charset

		if len(chars) > MAX_ALPHABET:
			raise ValueError(f"alphabet cannot exceed {MAX_ALPHABET} characters")
		if len(set(chars)) != len(chars):
			raise ValueError("charset characters must be unique")
		if length == 0:
			return ""

		base = len(chars)

		# Calculate the exact number of possible string permutations
		max_val = (base**length) - 1

		# Pull ONE massive integer that perfectly represents our string
		val = self.next_int_range(0, max_val)

		# Convert the integer into base-N to extract the characters
		result = []
		for _ in range(length):
			result.append(chars[val % base])
			val //= base

		return "".join(result)

	def next_bool(self) -> bool:
		"""
		Generates a random boolean value.

		Returns:
			bool: True or False.
		"""
		# We can extract 1 bit, or just check if one byte is odd
		return (self._get_bytes(1)[0] & 1) == 1

	def next_float(self) -> float:
		"""
		Generates a random float between 0.0 (inclusive) and 1.0 (exclusive).

		Returns:
			float: A random float in [0.0, 1.0).
		"""
		# Pull 7 bytes (56 bits), shift right by 3 to get exactly 53 bits
		raw_bytes = self._get_bytes(7)
		val = int.from_bytes(raw_bytes, byteorder="big") >> 3

		# Divide by 2^53. This is exact and introduces zero rounding error.
		return val * (2.0**-53)

	def next_float_range(self, min_val: float, max_val: float) -> float:
		"""
		Generates a random float within the range [min_val, max_val) (half-open).

		Args:
			min_val (float): The lower bound of the range (inclusive).
			max_val (float): The upper bound of the range (exclusive).

		Returns:
			float: A random float in [min_val, max_val).
		"""
		lower, upper = float_bounds(min_val, max_val)
		if lower == upper:
			return lower
		return scale_unit_float(self.next_float(), lower, upper)

	def generate_batch(self, type_func: Callable[..., T], n: int, **kwargs: Any) -> list[T]:
		"""
		Generates a list of n items using one of the generation methods.

		Args:
			type_func (Callable): The method to call (e.g., self.next_int_range).
			n (int): Number of items to generate.
			**kwargs: Arguments for the type_func.

		Returns:
			List: A list of generated items.
		"""
		nonnegative_int(n, "n")
		if n > MAX_ITEMS:
			raise ValueError(f"batch count cannot exceed {MAX_ITEMS}")
		if not callable(type_func):
			raise TypeError("type_func must be callable")
		return [type_func(**kwargs) for _ in range(n)]
