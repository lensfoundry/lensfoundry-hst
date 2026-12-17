#!/usr/bin/env python
"""Add the ACFWSG card to every existing stamp*_noise_acf.fits kernel header.

ACFWSG = sqrt(ACFC0) / NOISECOR is now written by lensfoundry.make_noise_acf itself;
this backfills the kernels built before the card existed. Header-only: the kernel
arrays are unchanged. Idempotent (recomputes and rewrites the same value).
"""
import glob
import os

from astropy.io import fits

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    files = sorted(glob.glob(os.path.join(WS, 'data', 'stamps', '**',
                                          'stamp*_noise_acf.fits'), recursive=True))
    n_done = n_skip = n_bad = 0
    for path in files:
        with fits.open(path, mode='update') as hd:
            h = hd[0].header
            try:
                wsg = round(h['ACFC0'] ** 0.5 / float(h.get('NOISECOR', 1.0)), 6)
            except KeyError:
                print(f'BAD (no ACFC0): {os.path.relpath(path, WS)}')
                n_bad += 1
                continue
            if abs(float(h.get('ACFWSG', 0.0)) - wsg) < 5e-7:
                n_skip += 1
                continue
            h['ACFWSG'] = (wsg, 'whitened sigma = noise map x ACFWSG')
            n_done += 1
    print(f'{len(files)} kernels: {n_done} updated, {n_skip} already current, {n_bad} bad')


if __name__ == '__main__':
    main()
