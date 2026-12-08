"""Shared argument validation and binary64 range conversion."""

import math


def nonnegative_int(value: int, name: str) -> int:
	if isinstance(value, bool) or not isinstance(value, int):
		raise TypeError(f"{name} must be an integer")
	if value < 0:
		raise ValueError(f"{name} must be nonnegative")
	return value


def positive_int(value: int, name: str) -> int:
	nonnegative_int(value, name)
	if value == 0:
		raise ValueError(f"{name} must be greater than zero")
	return value


def integer_range(min_val: int, max_val: int) -> int:
	for value, name in [(min_val, "min_val"), (max_val, "max_val")]:
		if isinstance(value, bool) or not isinstance(value, int):
			raise TypeError(f"{name} must be an integer")
	if max_val < min_val:
		raise ValueError("max_val must be greater than or equal to min_val")
	return max_val - min_val + 1


def float_bounds(min_val: float, max_val: float) -> tuple[float, float]:
	try:
		lower, upper = float(min_val), float(max_val)
	except (ValueError, OverflowError) as error:
		raise ValueError("float bounds must be finite numbers") from error
	if not math.isfinite(lower) or not math.isfinite(upper):
		raise ValueError("float bounds must be finite numbers")
	if upper < lower:
		raise ValueError("max_val must be greater than or equal to min_val")
	return lower, upper


def scale_unit_float(factor: float, lower: float, upper: float) -> float:
	"""Interpolate finite bounds and enforce the representable half-open interval.

	Equal bounds retain the historical constant-result behavior. Scaled draws
	are rounded binary64 values, not a uniform draw from all real numbers.
	"""
	if lower == upper:
		return lower
	span = upper - lower
	if math.isfinite(span):
		result = lower + factor * span
	else:
		# Opposite-sign finite endpoints can have an overflowing difference.
		result = (1.0 - factor) * lower + factor * upper
	if result >= upper:
		return math.nextafter(upper, lower)
	return max(lower, result)
