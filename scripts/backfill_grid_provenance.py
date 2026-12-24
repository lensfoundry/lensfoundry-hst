#!/usr/bin/env python
"""Backfill grid provenance onto the existing hand-made products (2026-12-12 gate fix).

The analysis-side staging gate checks only a mask's SHAPE against the science stamp, so it
cannot see a grid shift of the 2026-12-08 re-tie class (re-cut stamps whose content moved
whole pixels under pixel-pinned masks/positions). The reduction-side fix, in the core, is:
new masks carry the science stamp's WCS in their header (make_masks.stamp_grid_cards), and
new positions records carry a 'grid' record (make_masks.grid_record) in
info/provenance/lens_positions.json. This script backfills both onto the existing products:

- every data/stamps/**/stamp*_mask.fits and stamp*_mask_arcs.fits gets the celestial WCS of
  the science stamp beside it (shape-checked; a mismatch is REFUSED, not stamped);
- every record in info/provenance/lens_positions.json gets 'grid' from the marked band's
  science stamp, and every broadcast_to entry gets the grid of ITS OWN band's stamp.
  Existing grids are verified against the current stamp and refreshed when they disagree
  (a re-cut can move the grid under an already-backfilled record).

Idempotent: files/records already carrying the CURRENT grid are verified and skipped.

    python scripts/backfill_grid_provenance.py            # apply
    python scripts/backfill_grid_provenance.py --dry-run  # report only
"""
import argparse
import json
import os
import sys

import numpy as np
from astropy.io import fits

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lensfoundry import profile as mast_target_names  # noqa: E402
from lensfoundry.profile import stamp_paths  # noqa: E402
from lensfoundry import info_json  # noqa: E402
from lensfoundry.make_masks import grid_record, stamp_grid_cards  # noqa: E402

WS = mast_target_names.ws_path


def backfill_masks(root, dry_run):
    n_stamped = n_ok = n_refused = 0
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if not (name.endswith('_mask.fits') or name.endswith('_mask_arcs.fits')):
                continue
            if not name.startswith('stamp'):
                continue
            path = os.path.join(dirpath, name)
            prefix = name.split('_mask')[0]
            sci = stamp_paths.find_stamp(dirpath, prefix, 'sci')
            if sci is None:
                print(f'  REFUSED {os.path.relpath(path, WS)}: no {prefix} sci stamp beside it')
                n_refused += 1
                continue
            sci_hdr = fits.getheader(sci)
            with fits.open(path) as hl:
                hdr = hl[0].header
                shape = hl[0].data.shape
                has_wcs = 'CRVAL1' in hdr
            want = (int(sci_hdr['NAXIS2']), int(sci_hdr['NAXIS1']))
            if tuple(shape) != want:
                print(f'  REFUSED {os.path.relpath(path, WS)}: mask shape {tuple(shape)} '
                      f'!= sci shape {want} -- wrong grid, needs regrid_stamp_extras.py, '
                      f'not a WCS stamp')
                n_refused += 1
                continue
            if has_wcs:
                got = (hdr['CRVAL1'], hdr['CRVAL2'], hdr['CRPIX1'], hdr['CRPIX2'])
                exp = (sci_hdr['CRVAL1'], sci_hdr['CRVAL2'],
                       sci_hdr['CRPIX1'], sci_hdr['CRPIX2'])
                if not np.allclose(got, exp, atol=1e-8):
                    print(f'  MISMATCH {os.path.relpath(path, WS)}: mask WCS '
                          f'{got} != sci {exp}')
                    n_refused += 1
                else:
                    n_ok += 1
                continue
            if not dry_run:
                stamp_grid_cards(path, sci_hdr)
            n_stamped += 1
    return n_stamped, n_ok, n_refused


def backfill_positions(dry_run):
    prov_path = info_json.path(WS, 'lens_positions.json')
    data = info_json.load(prov_path)
    n_added = n_ok = n_missing = 0

    def band_grid(sample, lens, filt):
        try:
            band_dir = stamp_paths.band_dir(WS, 'stamps', sample, lens, filt)
            prefix = stamp_paths.find_prefix(band_dir)
            sci = stamp_paths.find_stamp(band_dir, prefix, 'sci')
        except Exception:
            return None
        if sci is None or not os.path.exists(sci):
            return None
        return grid_record(fits.getheader(sci))

    for sample, lenses in data.items():
        for lens, records in lenses.items():
            for marked_filt, rec in records.items():
                grid = band_grid(sample, lens, marked_filt)
                if grid is None:
                    if 'grid' not in rec:
                        print(f'  NOTE {sample}/{lens}/{marked_filt}: no sci stamp -- '
                              f'grid not backfilled')
                        n_missing += 1
                    else:
                        n_ok += 1
                elif rec.get('grid') == grid:
                    n_ok += 1
                else:
                    rec['grid'] = grid
                    n_added += 1
                # The bands this record was broadcast to have no grid of their own
                # otherwise (the 2026-12-12 gate gap: 76 bands).
                for b in rec.get('broadcast_to', []):
                    grid = band_grid(sample, lens, b['filt'])
                    if grid is None:
                        if 'grid' not in b:
                            print(f'  NOTE {sample}/{lens}/{marked_filt} broadcast '
                                  f'{b["filt"]}: no sci stamp -- grid not backfilled')
                            n_missing += 1
                        continue
                    if b.get('grid') != grid:
                        b['grid'] = grid
                        n_added += 1
    if n_added and not dry_run:
        tmp = f'{prov_path}.{os.getpid()}.tmp'
        with open(tmp, 'w') as f:
            json.dump(data, f, indent=4, sort_keys=True)
            f.write('\n')
        os.replace(tmp, prov_path)
    return n_added, n_ok, n_missing


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()

    root = stamp_paths.stamps_root(WS)
    stamped, ok, refused = backfill_masks(root, a.dry_run)
    print(f'masks: {stamped} {"would be " if a.dry_run else ""}WCS-stamped, '
          f'{ok} already carried the grid, {refused} refused')
    added, okp, missing = backfill_positions(a.dry_run)
    print(f'positions provenance: {added} record(s) {"would get" if a.dry_run else "got"} '
          f'"grid", {okp} already had it, {missing} unresolvable')


if __name__ == '__main__':
    main()
