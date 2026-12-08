"""Boundary and bias regressions identified by the baseline investigation."""

import math
import string
import sys
from collections.abc import Callable

import numpy as np
import pytest

from photorand.high_level.engine import PhotoRandEngine
from photorand.high_level.seed import PhotoRandSeed
from photorand.low_level.csprng import expand_entropy_chacha20
from photorand.low_level.sample import sample_entropy_grid


class FixedSeed(PhotoRandSeed):
	def __init__(self, value: bytes = bytes(range(64))) -> None:
		self._raw_seed = value


def engine() -> PhotoRandEngine:
	return PhotoRandEngine(FixedSeed())


def seed() -> PhotoRandSeed:
	return FixedSeed(b"\xff" * 64)


@pytest.mark.parametrize("factory, method", [(engine, "next_float_range"), (seed, "to_float_range")])
def test_scaled_float_excludes_upper_endpoint(
	factory: Callable[[], PhotoRandEngine | PhotoRandSeed], method: str, monkeypatch: pytest.MonkeyPatch
):
	value = factory()
	monkeypatch.setattr(value, "next_float" if method.startswith("next") else "to_float", lambda: 1 - 2**-53)
	assert 1.0 <= getattr(value, method)(1.0, 2.0) < 2.0


@pytest.mark.parametrize("factory, method", [(engine, "next_float_range"), (seed, "to_float_range")])
def test_scaled_float_does_not_overflow_finite_bounds(
	factory: Callable[[], PhotoRandEngine | PhotoRandSeed], method: str, monkeypatch: pytest.MonkeyPatch
):
	value = factory()
	monkeypatch.setattr(value, "next_float" if method.startswith("next") else "to_float", lambda: 0.5)
	assert getattr(value, method)(-sys.float_info.max, sys.float_info.max) == 0.0


@pytest.mark.parametrize("bounds", [(math.nan, 1.0), (0.0, math.nan), (-math.inf, 1.0), (0.0, math.inf)])
@pytest.mark.parametrize("factory, method", [(engine, "next_float_range"), (seed, "to_float_range")])
def test_nonfinite_float_bounds_are_rejected(
	factory: Callable[[], PhotoRandEngine | PhotoRandSeed], method: str, bounds: tuple[float, float]
):
	with pytest.raises(ValueError, match="finite"):
		getattr(factory(), method)(*bounds)


@pytest.mark.parametrize(
	"bounds", [(0.0, math.nextafter(0.0, 1.0)), (-2.0, -1.0), (1e300, math.nextafter(1e300, math.inf))]
)
def test_float_range_adjacent_and_extreme_bounds(bounds: tuple[float, float], monkeypatch: pytest.MonkeyPatch):
	value = engine()
	for factor in [0.0, 0.5, 1 - 2**-53]:
		monkeypatch.setattr(value, "next_float", lambda factor=factor: factor)
		result = value.next_float_range(*bounds)
		assert math.isfinite(result) and bounds[0] <= result < bounds[1]


@pytest.mark.parametrize(
	"call",
	[
		lambda e: e.next_bytes(-1),
		lambda e: e.next_int(-1),
		lambda e: e.next_string(-1),
		lambda e: e.generate_batch(e.next_bool, -1),
	],
)
def test_negative_sizes_are_rejected(call: Callable[[PhotoRandEngine], object]):
	with pytest.raises(ValueError):
		call(engine())


def test_negative_low_level_expansion_is_rejected():
	with pytest.raises(ValueError):
		expand_entropy_chacha20(bytes(64), -1)


@pytest.mark.parametrize("stride", [0, -1])
def test_nonpositive_grid_spacing_is_rejected(stride: int):
	with pytest.raises(ValueError, match="grid_spacing"):
		sample_entropy_grid(np.zeros((4, 4), dtype=np.uint16), stride)


@pytest.mark.parametrize(
	"charset, expected",
	[("alpha", string.ascii_letters), ("ascii", string.ascii_letters + string.digits + string.punctuation)],
)
def test_named_alphabets_have_one_index_per_character(charset: str, expected: str, monkeypatch: pytest.MonkeyPatch):
	value = engine()
	indices = iter(range(len(expected)))
	monkeypatch.setattr(value, "next_int_range", lambda low, high: next(indices))
	assert "".join(value.next_string(1, charset) for _ in expected) == expected


def test_duplicate_custom_alphabet_is_rejected():
	with pytest.raises(ValueError, match="unique"):
		engine().next_string(10, "abca")


def test_impossible_seed_integer_range_is_a_validation_error():
	with pytest.raises(ValueError, match="512"):
		seed().to_int_range(0, 1 << 512)
