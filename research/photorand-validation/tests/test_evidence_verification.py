"""Bounded independent arithmetic/provenance checks; no physical entropy claim."""
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.stats import chi2

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from analyze import diagnostics, mutual_info
from photorand import hash_entropy_pool, ingest_raw_image, sample_entropy_grid


def reference_entropy(counts):
	total = sum(counts)
	return -sum((v / total) * math.log2(v / total) for v in counts if v)


def test_saved_histogram_arithmetic():
	for path in sorted((ROOT / "results").glob("frame_*.json")):
		for row in json.loads(path.read_text())["metrics"]:
			h = row["histogram"]
			n, k = row["n"], 1 << row["bits"]
			assert len(h) == k and sum(h) == n and min(h) >= 0
			assert row["shannon"] == pytest.approx(reference_entropy(h), abs=3e-14)
			assert row["plugin_min_entropy"] == pytest.approx(-math.log2(max(h) / n))
			assert row["symbol_max_probability"] == max(h) / n
			assert row["symbol_total_variation_uniform"] == pytest.approx(sum(abs(v / n - 1 / k) for v in h) / 2)
			for bit, fraction in enumerate(row["bit_one_fractions"]):
				assert fraction == pytest.approx(sum(v for i, v in enumerate(h) if (i >> bit) & 1) / n)
			assert row["diagnostic_n"] == min(n, 262144)
			assert math.prod(row["spatial_crop_shape"]) <= 262144


def test_pair_information_and_spatial_serial_distinction():
	# Direct probability definition independently checks the entropy-sum formula.
	a = np.array([0, 0, 0, 1, 1, 2, 2, 2])
	b = np.array([1, 0, 2, 1, 0, 2, 2, 1])
	pa, pb = np.bincount(a) / len(a), np.bincount(b) / len(b)
	joint = np.zeros((3, 3))
	for x, y in zip(a, b):
		joint[x, y] += 1 / len(a)
	expected = sum(q * math.log2(q / (pa[x] * pb[y])) for (x, y), q in np.ndenumerate(joint) if q)
	assert mutual_info(a, b, 3) == pytest.approx(expected)
	mat = np.tile(np.array([[0, 0, 1], [1, 1, 0]], dtype=np.uint8), (9, 1))
	r = diagnostics(mat, 1)
	assert r["horizontal_mi"] != pytest.approx(r["serial_mi_1"])
	# Completely predictable enumeration has maximal marginal entropy.
	r = diagnostics(np.tile(np.arange(16, dtype=np.uint8), (8, 1)), 4)
	assert r["shannon"] == r["plugin_min_entropy"] == 4
	assert r["plugin_conditional_shannon_1"] == pytest.approx(0, abs=1e-12)


def test_repository_sources_and_nist_input_provenance():
	proof = {r["id"]: r for r in json.loads((ROOT / "results/production_api_proof.json").read_text())}
	for index in range(4):
		saved = json.loads((ROOT / f"results/frame_{index:02}.json").read_text())
		m = saved["metadata"]
		path = REPO / m["path"]
		assert hashlib.sha256(path.read_bytes()).hexdigest() == m["sha256"]
		a = ingest_raw_image(str(path))
		# Explicit coordinates independently verify flatten order and integer mask.
		pool = bytes(int(a[y, x]) % 16 for y in range(0, a.shape[0], 64) for x in range(0, a.shape[1], 64))
		assert pool == sample_entropy_grid(a)
		assert hashlib.sha256(pool).hexdigest() == proof[m["id"]]["pool_sha256"]
		assert hashlib.sha256(hashlib.sha3_512(pool).digest()).hexdigest() == proof[m["id"]]["seed_sha256"]
		assert hash_entropy_pool(pool) == hashlib.sha3_512(pool).digest()
		r = next(r for r in saved["metrics"] if r["kind"] == "full_grid" and r["stride"] == 64 and r["bits"] == 4)
		assert np.bincount(np.frombuffer(pool, dtype=np.uint8), minlength=16).tolist() == r["histogram"]
		if index == 0:
			assert pool == (ROOT / "data/production_default_nibbles.bin").read_bytes()
			assert bytes(int(v) % 16 for v in a.ravel()[:1000000]) == (ROOT / "data/dense_first_million_nibbles.bin").read_bytes()
	for case in json.loads((ROOT / "results/nist_runs.json").read_text())["cases"]:
		data = Path(case["command"][-2]).read_bytes()
		assert len(data) == case["input_symbols"]
		assert hashlib.sha256(data).hexdigest() == case["input_sha256"]
		assert max(data) < 16


def independently_check_output(data, saved):
	x = np.frombuffer(data, dtype=np.uint8)
	h = np.bincount(x, minlength=256)
	ones = sum(int(v) * i.bit_count() for i, v in enumerate(h))
	nbits = 8 * len(data)
	assert saved["sha256"] == hashlib.sha256(data).hexdigest()
	assert saved["bit_one_fraction"] == ones / nbits
	assert saved["monobit_p"] == pytest.approx(math.erfc(abs(2 * ones - nbits) / math.sqrt(2 * nbits)))
	stat = sum((int(v) - len(data) / 256) ** 2 / (len(data) / 256) for v in h)
	assert saved["byte_chisquare"] == pytest.approx(stat)
	assert saved["byte_chisquare_p"] == pytest.approx(chi2.sf(stat, 255))
	bits = np.unpackbits(x[:1048576])
	n = len(bits)
	pi = sum(int(v) for v in bits) / n
	runs = 1 + sum(int(a) != int(b) for a, b in zip(bits[:-1], bits[1:]))
	assert saved["runs"] == runs
	assert saved["runs_p"] == pytest.approx(math.erfc(abs(runs - 2 * n * pi * (1 - pi)) / (2 * math.sqrt(2 * n) * pi * (1 - pi))))
	assert saved["byte_lag1_corr_prefix"] == pytest.approx(np.corrcoef(x[:1048575], x[1:1048576])[0, 1])


def test_saved_zero_source_stream_and_known_hash_ensemble_statistics():
	zero = next(r for r in json.loads((ROOT / "results/output_statistics.json").read_text()) if r["name"] == "synthetic_zero")
	independently_check_output((ROOT / "data/synthetic_zero_stream.bin").read_bytes(), zero)
	ensemble = b"".join(hashlib.sha3_512(i.to_bytes(8, "big")).digest() for i in range(16384))
	independently_check_output(ensemble, json.loads((ROOT / "results/predictable_hash_ensemble.json").read_text()))


def test_saved_temporal_patches_are_signed_differences():
	with np.load(ROOT / "data/temporal_patches.npz") as p:
		assert np.array_equal(p["d"], p["b"].astype(np.int32) - p["a"].astype(np.int32))
		def normalize(a):
			return ((a.astype(float) - a.min()) / (a.max() - a.min()) * 255).astype(np.uint8)
		assert np.array_equal(p["article_delta"], np.abs(normalize(p["a"]).astype(np.int16) - normalize(p["b"]).astype(np.int16)))
