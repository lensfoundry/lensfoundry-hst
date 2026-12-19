#!/usr/bin/env python
"""Backfill the ACFWSG usage headers on every existing stamp noise product.

For each data/stamps/**/stamp*_noise_acf.fits kernel:
  - the ACFWSG card (sqrt(ACFC0) / NOISECOR; already written by lensfoundry.make_noise_acf
    itself since 2026-12-17, backfilled here for older kernels), and
  - the COMMENT block spelling out the double-counting trap (the kernel with the
    NOISECOR-carrying noise map as shipped counts the correlation twice);
and for the sibling stamp*_noise.fits map:
  - the ACFWSG card and COMMENT block (the map is the effective sigma for extended
    residuals in a white likelihood; the per-pixel sigma is map x ACFWSG).

Header-only: the kernel and map arrays are unchanged. Idempotent (recomputes and
rewrites the same values; comment blocks are added once). The comment text lives in
lensfoundry.make_noise_acf -- this script imports it, never copies it.
"""
import glob
import os

from astropy.io import fits

from lensfoundry.make_noise_acf import (KERNEL_USAGE_COMMENT, KERNEL_WSG_CARD,
                                        NOISE_MAP_USAGE_COMMENT, NOISEMAP_WSG_CARD,
                                        add_comment_block)

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    files = sorted(glob.glob(os.path.join(WS, 'data', 'stamps', '**',
                                          'stamp*_noise_acf.fits'), recursive=True))
    n_done = n_skip = n_bad = n_map = n_map_missing = 0
    for path in files:
        with fits.open(path, mode='update') as hd:
            h = hd[0].header
            try:
                wsg = round(h['ACFC0'] ** 0.5 / float(h.get('NOISECOR', 1.0)), 6)
            except KeyError:
                print(f'BAD (no ACFC0): {os.path.relpath(path, WS)}')
                n_bad += 1
                continue
            changed = abs(float(h.get('ACFWSG', 0.0)) - wsg) >= 5e-7
            if changed:
                h['ACFWSG'] = (wsg, KERNEL_WSG_CARD)
            changed |= add_comment_block(h, KERNEL_USAGE_COMMENT,
                                         'white-noise stand-in')
            if changed:
                hd.flush()
                n_done += 1
            else:
                n_skip += 1
        noise_path = path.replace('_noise_acf.fits', '_noise.fits')
        if not os.path.exists(noise_path):
            print(f'no noise map beside kernel: {os.path.relpath(path, WS)}')
            n_map_missing += 1
            continue
        with fits.open(noise_path, mode='update') as hd:
            h = hd[0].header
            changed = abs(float(h.get('ACFWSG', 0.0)) - wsg) >= 5e-7
            if changed:
                h['ACFWSG'] = (wsg, NOISEMAP_WSG_CARD)
            changed |= add_comment_block(h, NOISE_MAP_USAGE_COMMENT,
                                         'effective sigma for extended residuals')
            if changed:
                hd.flush()
                n_map += 1
    print(f'{len(files)} kernels: {n_done} updated, {n_skip} already current, '
          f'{n_bad} bad; noise maps: {n_map} updated, {n_map_missing} missing')


if __name__ == '__main__':
    main()
