import argparse
from typing import Tuple


def create_parser() -> Tuple[argparse.ArgumentParser, argparse.ArgumentParser, argparse.ArgumentParser]:
	"""Create and return the ArgumentParser for the photorand CLI."""
	parser = argparse.ArgumentParser(
		description="photorand: OS-backed random values with a camera supplement; explicit deterministic research mode.",
	)
	subparsers = parser.add_subparsers(dest="command", required=True)

	# ------------------------------------------------------------------
	# Common Arguments
	# ------------------------------------------------------------------
	extract_common = argparse.ArgumentParser(add_help=False)
	extract_common.add_argument(
		"--from",
		"--file",
		"-f",
		"--input",
		dest="image_path",
		required=True,
		help="Path to the RAW image file (e.g., .ARW, .CR2).",
	)
	extract_common.add_argument(
		"--health-reference",
		"--reference",
		dest="health_reference",
		help="Second RAW shot at the same settings. Refuse the source unless enough pixels differ between the two.",
	)
	extract_common.add_argument(
		"-o",
		"--out",
		"--to",
		dest="out",
		help="New output path (existing files are refused). Omit to print to stdout.",
	)
	extract_common.add_argument(
		"--binary",
		action="store_true",
		help="Save the full 64-byte camera digest as binary (requires --out).",
	)
	extract_common.add_argument(
		"-v",
		"--verbose",
		action="store_true",
		help="Enable verbose logging.",
	)

	generate_common = argparse.ArgumentParser(add_help=False)
	generate_common.add_argument(
		"--from",
		"--file",
		"-f",
		"--input",
		dest="image_path",
		required=True,
		help="Path to the RAW image file (e.g., .ARW, .CR2).",
	)
	generate_common.add_argument(
		"--health-reference",
		"--reference",
		dest="health_reference",
		help="Second RAW shot at the same settings. Refuse the source unless enough pixels differ between the two.",
	)
	generate_common.add_argument(
		"-n",
		"--count",
		type=int,
		default=1,
		help="Number of items to generate (default: 1).",
	)
	generate_common.add_argument(
		"-o",
		"--out",
		"--to",
		dest="out",
		help="New output path (existing files are refused). Omit to print to stdout.",
	)
	generate_common.add_argument(
		"--deterministic",
		action="store_true",
		help="Reproducible research stream. UNSAFE for secrets; repeats with the same camera input.",
	)
	generate_common.add_argument(
		"-v",
		"--verbose",
		action="store_true",
		help="Enable verbose logging.",
	)

	# ------------------------------------------------------------------
	# 'extract' subcommand
	# ------------------------------------------------------------------
	extract_parser = subparsers.add_parser(
		"extract",
		help="Extract a deterministic 64-byte camera digest (entropy unvalidated).",
	)
	extract_subparsers = extract_parser.add_subparsers(dest="format", required=True)

	extract_subparsers.add_parser("hex", parents=[extract_common], help="Output as hex string")
	extract_subparsers.add_parser("int", parents=[extract_common], help="Output as large integer")
	extract_subparsers.add_parser("bool", parents=[extract_common], help="Output as boolean")
	extract_subparsers.add_parser("float", parents=[extract_common], help="Output as float between 0 and 1")

	extract_int_range = extract_subparsers.add_parser(
		"int-range", parents=[extract_common], help="Output integer in range"
	)
	extract_int_range.add_argument("--min", type=int, required=True, help="Lower bound (inclusive)")
	extract_int_range.add_argument("--max", type=int, required=True, help="Upper bound (inclusive)")

	extract_float_range = extract_subparsers.add_parser(
		"float-range", parents=[extract_common], help="Output float in range"
	)
	extract_float_range.add_argument("--min", type=float, required=True, help="Lower bound (inclusive)")
	extract_float_range.add_argument("--max", type=float, required=True, help="Upper bound (exclusive)")

	# ------------------------------------------------------------------
	# 'generate' subcommand
	# ------------------------------------------------------------------
	generate_parser = subparsers.add_parser(
		"generate",
		help="Generate OS-backed values, or explicitly select deterministic research mode.",
	)
	gen_subparsers = generate_parser.add_subparsers(dest="type", required=True)

	gen_bytes = gen_subparsers.add_parser("bytes", parents=[generate_common], help="Generate random bytes")
	gen_bytes.add_argument("-l", "--length", type=int, help="Size of each item in bytes")

	gen_int = gen_subparsers.add_parser("int", parents=[generate_common], help="Generate random integers")
	gen_int.add_argument("-l", "--length", type=int, help="Size of each item in bytes. Does not set digits for int.")
	gen_int.add_argument("--digits", type=int, help="Number of decimal digits")

	gen_string = gen_subparsers.add_parser("string", parents=[generate_common], help="Generate random strings")
	gen_string.add_argument("-l", "--length", type=int, help="Size of each item in characters")
	gen_string.add_argument(
		"--charset",
		choices=["ascii", "hex", "alpha", "all", "alphanumeric", "numeric"],
		default="all",
		help="alpha: ASCII letters; ascii/all: 94 visible ASCII characters; hex: lowercase hexadecimal",
	)
	gen_string.add_argument("--numeric-only", action="store_true", help="Only use numbers when generating strings")

	gen_int_range = gen_subparsers.add_parser(
		"int-range", parents=[generate_common], help="Generate random integers in range"
	)
	gen_int_range.add_argument("--min", type=int, required=True, help="Lower bound (inclusive)")
	gen_int_range.add_argument("--max", type=int, required=True, help="Upper bound (inclusive)")

	gen_float_range = gen_subparsers.add_parser(
		"float-range", parents=[generate_common], help="Generate random floats in range"
	)
	gen_float_range.add_argument("--min", type=float, required=True, help="Lower bound (inclusive)")
	gen_float_range.add_argument("--max", type=float, required=True, help="Upper bound (exclusive)")

	gen_subparsers.add_parser("bool", parents=[generate_common], help="Generate random booleans")
	gen_subparsers.add_parser("float", parents=[generate_common], help="Generate random floats between 0 and 1")

	return parser, extract_parser, generate_parser
