#!/usr/bin/env python
"""Repair the pre-2026-12-09 sci/noise grid misalignment in the stamp tree.

AstroDrizzle's WFPC2 _wht header carries RADESYS=FK5 while the _sci header is
ICRS, and make_stamps used to cut the weight map with WCS(wht_hdr). The ~tens
of mas FK5/ICRS frame bias shifted the Cutout2D position and could flip the
noise slice by a whole pixel relative to the science cutout. The make_stamps
fix of 2026-12-09 (cut the wht with the SCIENCE WCS) stops new cases; this
script repairs the stamps cut before it, classified in

  diagnostics/moire_2026-12-08/noise_wcs_offset_audit_2026-12-12.json

Two classes, both repaired against the stamp's own sci file:

- 'flips' (noise window sliced 1 px off): the noise array is rolled back onto
  the science grid (roll = -flip), the wrapped edge row/column exposed by the
  roll is set to the 1e8 sentinel (excluded), and the WCS is replaced with the
  science stamp's WCS. The stamp PNG is regenerated. A clean re-cut from the
  parent wht mosaic (which would refill the edge row) needs the drizzle
  products and is NOT required for correctness elsewhere.
- 'wcs_only' (same slice, FK5-biased noise WCS): the array already aligns with
  the science; only the WCS block is replaced.

Every repaired file gets a NOISFIX provenance card (and NOISROLL for flips).
Re-running the audit after the repair must show all offsets < 0.01 px.
"""

import json
import os
import warnings

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

warnings.filterwarnings('ignore')

AUDIT = 'diagnostics/moire_2026-12-08/noise_wcs_offset_audit_2026-12-12.json'
SENTINEL = 1.0e8
DATE = '2026-12-12'

WCS_CARDS = ['WCSAXES', 'CRPIX1', 'CRPIX2', 'CRVAL1', 'CRVAL2',
             'CDELT1', 'CDELT2', 'CTYPE1', 'CTYPE2', 'CUNIT1', 'CUNIT2',
             'PC1_1', 'PC1_2', 'PC2_1', 'PC2_2',
             'CD1_1', 'CD1_2', 'CD2_1', 'CD2_2', 'CROTA1', 'CROTA2',
             'RADESYS', 'EQUINOX', 'LONPOLE', 'LATPOLE', 'MJDREF']


def restamp_wcs(noise_hdr, sci_hdr):
    for card in WCS_CARDS:
        if card in noise_hdr:
            del noise_hdr[card]
    noise_hdr.extend(WCS(sci_hdr).celestial.to_header(), update=True)


def main():
    audit = json.load(open(AUDIT))
    n_flip = n_wcs = 0
    for sci_path, fx, fy in audit['flips']:
        noise_path = sci_path.replace('_sci.fits', '_noise.fits')
        with fits.open(noise_path, mode='update') as hdul:
            hdr = hdul[0].header
            data = hdul[0].data.astype(np.float64)
            rolled = np.roll(np.roll(data, -fy, axis=0), -fx, axis=1)
            # the roll wraps: the row/column the source window did not cover
            # takes wrapped content -- exclude it
            if fy > 0:
                rolled[-fy:, :] = SENTINEL
            elif fy < 0:
                rolled[:-fy, :] = SENTINEL
            if fx > 0:
                rolled[:, -fx:] = SENTINEL
            elif fx < 0:
                rolled[:, :-fx] = SENTINEL
            hdul[0].data = rolled
            restamp_wcs(hdr, fits.getheader(sci_path))
            hdr['NOISFIX'] = (DATE, 'noise array rolled onto sci grid; WCS restamped')
            hdr['NOISROLL'] = (f'{fx:+d},{fy:+d}', 'original noise-window offset x,y px')
            hdul.flush()
        # regenerate the QC png (its S/N panel used the displaced noise)
        from lensfoundry.make_stamps import plot_stamps
        parts = sci_path.split(os.sep)
        lens, band = parts[5], parts[6]
        size = os.path.basename(sci_path).split('_')[0].replace('stamp', '')
        png = sci_path.replace('_sci.fits', '.png')
        plot_stamps(fits.getdata(sci_path), rolled, png,
                    f'{lens} {band} ({size}", noise re-gridded {DATE})')
        n_flip += 1
    for sci_path in audit['wcs_only']:
        noise_path = sci_path.replace('_sci.fits', '_noise.fits')
        with fits.open(noise_path, mode='update') as hdul:
            hdr = hdul[0].header
            restamp_wcs(hdr, fits.getheader(sci_path))
            hdr['NOISFIX'] = (DATE, 'noise WCS restamped to sci WCS; data unchanged')
            hdul.flush()
        n_wcs += 1
    print(f'repaired {n_flip} flipped + {n_wcs} WCS-only noise stamps')


if __name__ == '__main__':
    main()
