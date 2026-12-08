import argparse
import sys

from ..high_level.engine import DeterministicPhotoRandEngine, PhotoRandEngine
from ..high_level.seed import PhotoRandSeed
from ..logger import logger
from ._limits import decimal_text, encode_output, validate_generate
from ._output import validate_output_path, write_new_output


def handle_generate(args: argparse.Namespace, parser: argparse.ArgumentParser):
	"""Format values from the current experimental camera-seeded engine."""
	validate_output_path(args.image_path, args.out, args.health_reference)
	validate_generate(args)
	try:
		source: PhotoRandSeed | str = args.image_path
		if args.health_reference is not None:
			source = PhotoRandSeed(args.image_path, args.health_reference)
		if args.deterministic:
			logger.warning(
				"DETERMINISTIC RESEARCH MODE: known camera input reproduces every byte; do not use for secrets."
			)
			engine = DeterministicPhotoRandEngine(source)
		else:
			engine = PhotoRandEngine(source)
	except (FileNotFoundError, IsADirectoryError) as e:
		logger.error(str(e))
		sys.exit(1)
	except Exception as e:
		logger.error(f"Error during CSPRNG generation: {e}")
		sys.exit(1)

	# --- Real output formatting logic ---
	length = getattr(args, "length", None)
	digits = getattr(args, "digits", None)

	logger.info(f"[generate] type={args.type}, count={args.count}, length={length}")

	results: list[str] = []

	if args.type == "bytes":
		results = [engine.next_bytes(length if length is not None else 32).hex() for _ in range(args.count)]

	elif args.type == "int":
		if digits is not None:
			results = [decimal_text(engine.next_int_digits(digits)) for _ in range(args.count)]
		else:
			results = [decimal_text(engine.next_int(length if length is not None else 8)) for _ in range(args.count)]

	elif args.type == "string":
		numeric_only = getattr(args, "numeric_only", False)
		charset = getattr(args, "charset", "all")
		actual_charset = "numeric" if numeric_only else charset
		results = [engine.next_string(length if length is not None else 16, actual_charset) for _ in range(args.count)]

	elif args.type == "int-range":
		results = [decimal_text(engine.next_int_range(args.min, args.max)) for _ in range(args.count)]

	elif args.type == "float-range":
		results = [str(engine.next_float_range(args.min, args.max)) for _ in range(args.count)]

	elif args.type == "bool":
		results = [str(engine.next_bool()) for _ in range(args.count)]

	elif args.type == "float":
		results = [str(engine.next_float()) for _ in range(args.count)]

	output = "\n".join(results)

	encoded = encode_output(output + "\n")
	if args.out:
		write_new_output(args.out, encoded)
		logger.info(f"[generate] Output written to {args.out}")
	else:
		print(output)
