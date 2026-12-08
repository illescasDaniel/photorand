#!/usr/bin/env python3
"""Independently re-decode complete default grids, including predictor high bits."""
import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import rawpy

from predict_samples import ROOT, DATA, OUT, save, sha


def main():
    summary = json.loads((OUT / 'summary.json').read_text())
    checked = []
    for group in summary['groups']:
        for source in group['sources']:
            cached = json.loads((DATA / 'analysis' / f"{source['id']}.json").read_text())
            raw_path = ROOT / cached['file']
            if sha(raw_path) != source['raw_sha256']:
                raise ValueError('source changed')
            p = DATA / 'analysis' / f"{source['id']}.npz"
            if sha(p) != source['grid_cache_sha256']:
                raise ValueError('cache changed')
            with np.load(p) as z:
                grid = z['values'].copy()
            with rawpy.imread(str(raw_path)) as raw:
                # Coordinates written independently of the cache producer.
                expected = raw.raw_image[np.ix_(np.arange(0, raw.raw_image.shape[0], 64), np.arange(0, raw.raw_image.shape[1], 64))].copy()
            if not np.array_equal(grid, expected):
                raise ValueError(f'full RAW grid mismatch: {source["id"]}')
            checked.append(source)
            if len(checked) % 50 == 0:
                print('REDECODED', len(checked), flush=True)
    save(OUT / 'source-verification.json', {'utc': datetime.now(timezone.utc).isoformat(),
         'script_sha256': sha(Path(__file__)), 'frames': len(checked), 'all_complete_uint16_grids_match_fresh_decode': True,
         'rawpy': rawpy.__version__, 'libraw': list(rawpy.libraw_version), 'sources': checked})
    print('VERIFIED', len(checked), flush=True)


if __name__ == '__main__':
    main()
