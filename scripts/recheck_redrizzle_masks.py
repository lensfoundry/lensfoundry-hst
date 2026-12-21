#!/usr/bin/env python
"""
Re-check, one by one, every contaminant mask that was REGRIDDED onto a re-drizzled
(native-scale) stamp grid -- the 2026-12-15 WFPC2 native production and the 2026-12-18
WFC3/IR native production. The regrid (scripts/regrid_stamp_extras.py) is a conservative
overlap: a native pixel is masked if its footprint touches ANY old masked pixel, so every
mask grew by up to half a native pixel (~0.05") around its drawn boundary. Each such mask
opens in the make_masks GUI as the proposal on its own band (--force redraw semantics):
erase (black brush) where it over-covers, add (white) where needed, then apply / reject /
skip as usual; accepting re-renders the lens's dataset subplot.

    python scripts/recheck_redrizzle_masks.py                 # every regridded band
    python scripts/recheck_redrizzle_masks.py --sample swells # one sample only
    python scripts/recheck_redrizzle_masks.py --lens J0044+0113
    python scripts/recheck_redrizzle_masks.py --list          # just print the list, no GUI

The to-do list is read from the `regridded` provenance key in
info/provenance/lens_masks.json, and a reviewed band's record is rewritten without that
key, so a re-run resumes where the last one stopped (a skipped band keeps its key and is
re-offered). Arc masks were regridded too but are reviewed separately
(lensfoundry.make_arc_masks). Run with the repo venv on PATH and the core checkout on
PYTHONPATH.
"""
import argparse
import json
import os
import subprocess
import sys

from lensfoundry import profile as mast_target_names

MASKS_JSON = os.path.join(mast_target_names.ws_path, 'info', 'provenance',
                          'lens_masks.json')


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--sample', type=mast_target_names.sample_arg, default=None,
                   help='default: every sample')
    p.add_argument('--lens', default=None, help='one lens only')
    p.add_argument('--list', action='store_true',
                   help='print the bands and exit without opening the GUI')
    a = p.parse_args()
    with open(MASKS_JSON) as f:
        records = json.load(f)
    todo = []
    for sample in sorted(records):
        if a.sample and sample != a.sample:
            continue
        for lens in sorted(records[sample]):
            if a.lens and lens != a.lens:
                continue
            for band, rec in sorted(records[sample][lens].items()):
                if isinstance(rec, dict) and 'regridded' in rec:
                    todo.append((sample, lens, band, rec['regridded']))
    print(f'{len(todo)} regridded mask(s) pending review:')
    for sample, lens, band, note in todo:
        print(f'  {lens} ({sample}) {band}: {note}')
    if a.list or not todo:
        return
    for k, (sample, lens, band, note) in enumerate(todo, 1):
        print(f'\n[{k}/{len(todo)}] {lens} ({sample}) {band}')
        # one GUI run per band: the band's own regridded mask is the proposal
        subprocess.run([sys.executable, '-m', 'lensfoundry.make_masks',
                        '--sample', sample, '--lens', lens, '--filt', band, '--force'],
                       check=False)


if __name__ == '__main__':
    sys.exit(main())
