import argparse
import sys

from .._validation import float_bounds, integer_range
from ..contracts import MAX_DIGITS
from ..high_level.seed import PhotoRandSeed
from ..logger import logger
from ._limits import decimal_bound, decimal_text
from ._output import validate_output_path, write_new_output


def handle_extract(args: argparse.Namespace, parser: argparse.ArgumentParser):
	"""Extract and format a deterministic camera digest."""
	validate_output_path(args.image_path, args.out, args.health_reference)
	if args.binary and not args.out:
		raise ValueError("--binary requires --out")
	if args.format == "int-range":
		if max(decimal_bound(args.min), decimal_bound(args.max)) > MAX_DIGITS:
			raise ValueError("decimal output bound exceeds supported digits")
		if integer_range(args.min, args.max) > 1 << 512:
			raise ValueError("range cannot exceed the 512-bit digest representation")
	elif args.format == "float-range":
		float_bounds(args.min, args.max)

	try:
		seed = PhotoRandSeed(args.image_path, args.health_reference)
	except (FileNotFoundError, IsADirectoryError) as e:
		logger.error(str(e))
		sys.exit(1)
	except Exception as e:
		logger.error(f"Error extracting entropy: {e}")
		sys.exit(1)

	# Format the result using high-level methods
	if args.format == "hex":
		result = seed.to_hex_string()
	elif args.format == "int":
		result = seed.to_int()
	elif args.format == "int-range":
		result = seed.to_int_range(args.min, args.max)
	elif args.format == "float-range":
		result = seed.to_float_range(args.min, args.max)
	elif args.format == "bool":
		result = seed.to_bool()
	elif args.format == "float":
		result = seed.to_float()
	else:
		raise ValueError(f"Unknown format: {args.format}")

	text = decimal_text(result) if isinstance(result, int) and not isinstance(result, bool) else str(result)

	# Write to file or stdout
	if args.out:
		if args.binary:
			write_new_output(args.out, seed.to_bytes())
		else:
			write_new_output(args.out, text + "\n")
	else:
		print(text)
