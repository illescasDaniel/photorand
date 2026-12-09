#!/usr/bin/env python3
"""Plot credited bits per frame for every dark condition, by both methods.

Usage: plot_whole_frame_bits.py [OUT_PNG]

Reads committed results only (no RAW frames needed):
  * results/whole-frame-20261208/summary.json: collision bound, already
    divided by 10,000 (whole_frame_bits.discount_10000x).
  * results/whole-frame-90b-all-20261209/<condition>_ea_non_iid.txt: the
    NIST SP 800-90B non-IID min-entropy per pixel, multiplied by the
    24,337,152 pixels of a frame and divided by 10,000.

Default output: docs/figures/whole-frame-bits.png
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent.parent
SUMMARY = HERE / 'results/whole-frame-20261208/summary.json'
NIST_DIR = HERE / 'results/whole-frame-90b-all-20261209'
PIXELS = 24_337_152
DISCOUNT = 10_000
NEEDED = 576  # 512-bit output + 64-bit margin (NIST SP 800-90C)

# Reference palette, slots 1 and 2 (validated: CVD dE 26.6, normal dE 35.2).
BLUE, ORANGE = '#257de0', '#f47230'
TEXT, TEXT_2, GRID = '#191919', '#666666', '#e6e6e6'


def _find(pattern: str, text: str) -> str:
	match = re.search(pattern, text)
	if match is None:
		raise ValueError(f'{pattern!r} not found')
	return match.group(1)


def label(key: str) -> str:
	iso = _find(r'ISO(\d+)', key)
	t = _find(r'_T([\d-]+)$', key).replace('-', '/')
	base = f'ISO {iso}, {t} s'
	if key.startswith('compressed'):
		return f'Compressed RAW, {base}'
	if key.startswith('nr_on'):
		return f'Long-exposure NR, {base}'
	if key.startswith('early_session'):
		return f'{base} (early session)'
	if key.startswith('temporal_24'):
		return f'{base} (24-frame series)'
	return base


def nist_bits(key: str) -> float:
	text = (NIST_DIR / f'{key}_ea_non_iid.txt').read_text()
	h = float(_find(r'min\(H_original, \d+ X H_bitstring\): ([\d.]+)', text))
	return h * PIXELS / DISCOUNT


def main() -> None:
	out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / 'docs/figures/whole-frame-bits.png'
	summary = json.loads(SUMMARY.read_text())
	rows = [(label(k), nist_bits(k), v['whole_frame_bits']['discount_10000x']) for k, v in summary.items()]
	rows.sort(key=lambda r: min(r[1], r[2]), reverse=True)  # weakest at the bottom

	fig, ax = plt.subplots(figsize=(8.6, 7.2), dpi=150)
	ys = range(len(rows))
	for y, (_, nist, coll) in zip(ys, rows):
		ax.plot([nist, coll], [y, y], color=GRID, lw=2, zorder=1, solid_capstyle='round')
	ax.scatter([r[1] for r in rows], ys, s=48, color=BLUE, marker='o', zorder=3,
		edgecolors='white', linewidths=1.5, label='NIST SP 800-90B non-IID estimate')
	ax.scatter([r[2] for r in rows], ys, s=52, color=ORANGE, marker='D', zorder=3,
		edgecolors='white', linewidths=1.5, label='Collision bound (two shots)')

	ax.axvline(NEEDED, color=TEXT, lw=1.2, ls=(0, (4, 3)), zorder=2)
	ax.text(NEEDED * 1.04, -0.6, '576 bits needed (512 + 64 margin)', color=TEXT, fontsize=8.5, va='center')

	# Direct labels on the weakest point of each method only.
	worst_nist = min(range(len(rows)), key=lambda i: rows[i][1])
	worst_coll = min(range(len(rows)), key=lambda i: rows[i][2])
	ax.annotate(f'{rows[worst_nist][1]:,.0f}', (rows[worst_nist][1], worst_nist), xytext=(0, 8),
		textcoords='offset points', ha='center', fontsize=8.5, color=TEXT)
	ax.annotate(f'{rows[worst_coll][2]:,.0f}', (rows[worst_coll][2], worst_coll), xytext=(0, 8),
		textcoords='offset points', ha='center', fontsize=8.5, color=TEXT)

	ax.set_xscale('log')
	ax.set_xlim(400, 20_000)
	ticks = [500, 1000, 2000, 5000, 10_000, 20_000]
	ax.xaxis.set_major_locator(FixedLocator(ticks))
	ax.xaxis.set_minor_locator(NullLocator())
	ax.set_xticklabels([f'{t:,}' for t in ticks])
	ax.set_yticks(list(ys))
	ax.set_yticklabels([r[0] for r in rows])
	ax.set_ylim(len(rows) - 0.4, -0.8)
	ax.grid(axis='x', color=GRID, lw=0.8, zorder=0)
	for side in ('top', 'right', 'left'):
		ax.spines[side].set_visible(False)
	ax.spines['bottom'].set_color(GRID)
	ax.tick_params(colors=TEXT_2, labelsize=8.5, length=0)
	for t in ax.get_yticklabels():
		t.set_color(TEXT)
	ax.set_xlabel('Credited bits per RAW frame after a 10,000× discount (log scale)', color=TEXT_2, fontsize=9)
	fig.suptitle('Every measured dark mode clears the 576 bits a SHA3-512 digest needs', x=0.02, ha='left',
		fontsize=11.5, color=TEXT, weight='bold')
	ax.set_title('Sony a7C, lens cap on, 19 capture conditions, 24.3 million pixels per frame', loc='left',
		fontsize=9, color=TEXT_2, pad=26)
	ax.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=8.5,
		handletextpad=0.3, columnspacing=1.4, borderaxespad=0.2)
	fig.tight_layout()
	out.parent.mkdir(parents=True, exist_ok=True)
	fig.savefig(out, facecolor='white')
	for name, nist, coll in rows:
		print(f'{name:36s} {nist:8.0f} {coll:8.0f}')
	print(f'wrote {out}')


if __name__ == '__main__':
	main()
