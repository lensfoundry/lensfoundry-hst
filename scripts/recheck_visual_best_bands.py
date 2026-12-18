#!/usr/bin/env python
"""
Re-check, one by one, every lens whose primary band is a VISUAL choice
(``best_band_visual`` in info/samples/lens_samples.json, made with the
lensfoundry.choose_best_band GUI). Each lens opens in that same GUI -- the 4-row
band overview since the core change of 2026-12-18 (the own-stretch zoom row) --
and Enter / n / q work as usual; a changed choice re-renders the lens's overview.

    python scripts/recheck_visual_best_bands.py                 # every visual lens, every sample
    python scripts/recheck_visual_best_bands.py --sample swells # one sample only
    python scripts/recheck_visual_best_bands.py --list          # just print the list, no GUI

Single-band lenses are skipped (nothing to choose), as in the GUI itself. Run with
the repo venv on PATH and the core checkout on PYTHONPATH -- the 4-row overview
predates the pinned core release, so the pinned package alone would show 3 rows.
"""
import argparse
import subprocess
import sys

from lensfoundry import choose_best_band
from lensfoundry import profile as mast_target_names


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--sample', type=mast_target_names.sample_arg, default=None,
                   help='default: every sample')
    p.add_argument('--list', action='store_true',
                   help='print the lenses and exit without opening the GUI')
    a = p.parse_args()
    todo = []
    for sample in ([a.sample] if a.sample else mast_target_names.samples()):
        for lens in mast_target_names.lenses(sample):
            band, source = mast_target_names.primary_band(lens, sample)
            if source != 'visual':
                continue
            if choose_best_band.n_bands(sample, lens) < 2:
                continue
            todo.append((sample, lens, band))
    print(f'{len(todo)} lens(es) with a visual primary-band choice:')
    for sample, lens, band in todo:
        print(f'  {lens} ({sample}): {band}')
    if a.list or not todo:
        return
    for k, (sample, lens, band) in enumerate(todo, 1):
        print(f'\n[{k}/{len(todo)}] {lens} ({sample}): current visual choice {band}')
        # one GUI run per lens: the run re-renders the overview only if the choice changed
        subprocess.run([sys.executable, '-m', 'lensfoundry.choose_best_band', '--lens', lens],
                       check=False)


if __name__ == '__main__':
    sys.exit(main())
