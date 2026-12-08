"""Conservative preflight bounds and decimal formatting without global guard changes."""

import argparse

from .._validation import float_bounds, integer_range, nonnegative_int, positive_int
from ..contracts import MAX_BYTES, MAX_DIGITS, MAX_ITEMS, MAX_OUTPUT, MAX_STRING


def decimal_bound(value: int) -> int:
	# 30103/100000 is a strict upper approximation to log10(2).
	return (abs(value).bit_length() * 30103) // 100000 + 1 + (value < 0)


def decimal_text(value: int) -> str:
	"""Format at most MAX_DIGITS digits using small, interpreter-safe chunks."""
	if decimal_bound(value) > MAX_DIGITS + 1:
		raise ValueError(f"decimal output cannot exceed {MAX_DIGITS} digits")
	negative = value < 0
	value = abs(value)
	parts: list[int] = []
	while value >= 1_000_000_000:
		value, remainder = divmod(value, 1_000_000_000)
		parts.append(remainder)
	result = str(value) + "".join(f"{part:09d}" for part in reversed(parts))
	if len(result) > MAX_DIGITS:
		raise ValueError(f"decimal output cannot exceed {MAX_DIGITS} digits")
	return ("-" if negative else "") + result


def validate_generate(args: argparse.Namespace) -> None:
	nonnegative_int(args.count, "count")
	if args.count > MAX_ITEMS:
		raise ValueError(f"count cannot exceed {MAX_ITEMS}")
	length = getattr(args, "length", None)
	if length is not None:
		nonnegative_int(length, "length")
		if length > MAX_BYTES:
			raise ValueError(f"length cannot exceed {MAX_BYTES}")
	digits = getattr(args, "digits", None)
	if digits is not None:
		positive_int(digits, "digits")
		if digits > MAX_DIGITS:
			raise ValueError(f"digits cannot exceed {MAX_DIGITS}")
	if args.type == "bytes":
		item_bound = (length if length is not None else 32) * 2
	elif args.type == "int":
		item_bound = digits if digits is not None else ((length if length is not None else 8) * 8 * 30103) // 100000 + 1
		if item_bound > MAX_DIGITS:
			raise ValueError(f"decimal output cannot exceed {MAX_DIGITS} digits")
	elif args.type == "int-range":
		integer_range(args.min, args.max)
		item_bound = max(decimal_bound(args.min), decimal_bound(args.max))
		if item_bound > MAX_DIGITS:
			raise ValueError(f"decimal output cannot exceed {MAX_DIGITS} digits")
	elif args.type == "string":
		item_bound = length if length is not None else 16
		if item_bound > MAX_STRING:
			raise ValueError(f"string length cannot exceed {MAX_STRING}")
	elif args.type == "float-range":
		float_bounds(args.min, args.max)
		item_bound = 32
	else:
		item_bound = 32
	if max(1, args.count * (item_bound + 1)) > MAX_OUTPUT:
		raise ValueError(f"serialized output cannot exceed {MAX_OUTPUT} bytes")


def encode_output(text: str) -> bytes:
	data = text.encode("utf-8")
	if len(data) > MAX_OUTPUT:
		raise ValueError(f"serialized output cannot exceed {MAX_OUTPUT} bytes")
	return data
