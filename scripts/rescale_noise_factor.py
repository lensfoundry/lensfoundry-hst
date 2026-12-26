#!/usr/bin/env python
"""Bring stamp noise maps in line with info/overrides/noise_corr_factors.json without re-cutting.

lensfoundry.make_stamps writes noise = NOISEK * NOISECOR / sqrt(WHT) and records NOISECOR/NOISECRS in
the noise header. When the JSON's factor for a stamp changes, multiplying the noise map by
new/old is exact, and the science pixels, pixel grid, masks and positions are untouched. A
re-cut, by contrast, would re-read the mosaic. A stamp with the PSF error folded in (PSFERRAP)
is NOT linear in the factor and is skipped with a message; re-cut it with lensfoundry.make_stamps
--center-from instead. A rescaled stamp also gets its ACFWSG recomputed from the sibling
noise-ACF kernel (ACFWSG = sqrt(ACFC0) / NOISECOR moves with the factor), in both the
kernel and the noise-map header, so the two files cannot drift apart.

    uv run python scripts/rescale_noise_factor.py --sample slacs bells    # dry run
    uv run python scripts/rescale_noise_factor.py --sample slacs bells --apply
"""
import argparse
import glob
import os
import re
import sys

import numpy as np
from astropy.io import fits

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(WS, 'info', 'coords'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stamp_paths                                   # noqa: E402
import mast_target_names                              # noqa: E402
from lensfoundry.make_stamps import resolve_corr_factor          # noqa: E402
from lensfoundry.make_noise_acf import (KERNEL_WSG_CARD,         # noqa: E402
                                       propagate_wsg_to_noise_map)


def _refresh_acfwsg(noise_path, new):
    """ACFWSG = sqrt(ACFC0) / NOISECOR: a factor change moves it. Recompute from the
    sibling kernel's ACFC0 and update BOTH headers (kernel and noise map), so the two
    files cannot drift apart (the 2026-12-19 noise-model note's drift risk)."""
    acf_path = noise_path.replace('_noise.fits', '_noise_acf.fits')
    if not os.path.exists(acf_path):
        return
    try:
        c0 = float(fits.getval(acf_path, 'ACFC0'))
    except KeyError:
        return
    wsg = round(c0 ** 0.5 / new, 6)
    with fits.open(acf_path, mode='update') as h:
        h[0].header['ACFWSG'] = (wsg, KERNEL_WSG_CARD)
        h.flush()
    propagate_wsg_to_noise_map(noise_path, wsg)


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--sample', nargs='+', default=mast_target_names.samples())
    p.add_argument('--apply', action='store_true', help='write (default: dry run)')
    a = p.parse_args()
    root = stamp_paths.stamps_root(WS)
    # Canonical products only. Scale/kernel TEST arms carry their own measured
    # --corr-factor (NOISECRS=cli); resolving them through the JSON would reset them to
    # the instrument default (2026-12-15: the WFPC2 native campaign's rescale did exactly
    # that to the f160W_s08/f160W_native test stacks). Split-visit _visit2 bands are
    # canonical and still processed via their base filter's factor.
    test_suffix = re.compile(r'_(g08|g09|s08|s09|native)$')
    n_change = n_skip = 0
    for sample in a.sample:
        for nf in sorted(glob.glob(os.path.join(stamp_paths.lens_glob(root, sample), '*', 'stamp*_noise.fits'))):
            lens, filt = nf.split(os.sep)[-3:-1]
            if test_suffix.search(filt):
                continue
            sci_hdr = fits.getheader(nf.replace('_noise.fits', '_sci.fits'))
            with fits.open(nf, mode='update' if a.apply else 'readonly') as h:
                hdr = h[0].header
                old = float(hdr.get('NOISECOR', 1.0))
                new, src = resolve_corr_factor(None, sci_hdr, sample, lens, filt, WS)
                if abs(new - old) < 1e-9:
                    continue
                tag = f'{sample} {lens} {filt} {os.path.basename(nf)}: {old:g} -> {new:g} ({src})'
                if hdr.get('PSFERRAP'):
                    print(f'SKIP (PSF error folded; re-cut instead) {tag}')
                    n_skip += 1
                    continue
                print(('rescaled ' if a.apply else 'would rescale ') + tag)
                n_change += 1
                if a.apply:
                    noise = np.asarray(h[0].data, dtype=np.float64)
                    # 1e8 marks a pixel without data and stays 1e8
                    h[0].data = np.where(noise < 1e7, noise * (new / old), noise
                                         ).astype(h[0].data.dtype)
                    hdr['NOISECOR'] = (new, 'noise-map inflation applied (see NOISECRS)')
                    hdr['NOISECRS'] = (src, 'NOISECOR source: json/lens/cli/none')
                    hdr['NOISERSC'] = (f'{old:g}->{new:g}', 'rescaled in place by rescale_noise_factor.py')
            # after the file is closed: closing it writes its own copy of the header back
            if a.apply:
                _refresh_acfwsg(nf, new)
    print(f'{n_change} {"rescaled" if a.apply else "to rescale"}, {n_skip} skipped (PSF error folded)')


if __name__ == '__main__':
    main()
