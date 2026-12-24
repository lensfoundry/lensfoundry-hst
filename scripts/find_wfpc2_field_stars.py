#!/usr/bin/env python
"""List the certain stars in the WFPC2/WF3 lens exposures: info/overrides/wfpc2_field_stars.json.

About half of the "stars" picked on the WFPC2 mosaics are compact galaxies, so the core model and its
error map use only Gaia DR3 sources with a proper motion or parallax above 6 sigma (RUWE < 1.4) that
are unsaturated in every exposure they are used from. Each band's exposures are matched to Gaia by one
shift per frame. scripts/build_wfpc2_epsf.py and lensfoundry.psf_star_check read the list.

    uv run python scripts/find_wfpc2_field_stars.py [--workers 6]
"""
import argparse
import csv
import glob
import json
import os
import sys
import warnings
from multiprocessing import Pool

import numpy as np
import requests
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
from scipy.ndimage import uniform_filter

ws_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ws_path, 'scripts'))
from lensfoundry.profile import stamp_paths                                # noqa: E402

OUT = os.path.join(ws_path, 'info', 'overrides', 'wfpc2_field_stars.json')
URL = 'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv'        # a VizieR mirror
COLS = 'Source,RA_ICRS,DE_ICRS,pmRA,pmDE,e_pmRA,e_pmDE,Plx,e_Plx,Gmag,RUWE'
PEAK = (150, 3300)                    # DN: bright enough, and below WF3 saturation
SEARCH, AGREE = 12, 1.8               # px: match radius, scatter about a frame's shift
LOW, HIGH = 98, 762                   # px: WF3's first ~60 rows and columns are vignetted
MIN_EXPTIME = 10.0          # s


def wf3(path):
    """(data, WCS, date) of the WF3 chip of a c0m, or None."""
    with fits.open(path) as h:
        for x in h:
            if x.name == 'SCI' and x.data is not None and x.header.get('DETECTOR') == 3:
                return np.asarray(x.data, float), WCS(x.header, h), h[0].header['DATE-OBS']


def gaia(ra, dec):
    r = requests.get(f'{URL}?-source=I/355/gaiadr3&-c={ra:.6f}{dec:+.6f}&-c.rs=70&-out={COLS}&-out.max=500',
                     timeout=30)
    r.raise_for_status()
    rows = [line.split('\t') for line in r.text.splitlines() if line and not line.startswith('#')]
    num = lambda v: float(v) if v.strip() else np.nan
    return [dict({k: num(v) for k, v in zip(rows[0][1:], row[1:])}, Source=row[0].strip())
            for row in rows[3:]] if rows else []


def certain(q):
    return q['RUWE'] < 1.4 and (np.hypot(q['pmRA'] / q['e_pmRA'], q['pmDE'] / q['e_pmDE']) > 6
                                or q['Plx'] / q['e_Plx'] > 6)


def find(row):
    """(row, {star: record}) of one band."""
    warnings.filterwarnings('ignore')
    sample, lens, band = row
    files = sorted(glob.glob(os.path.join(ws_path, 'data', 'calibrated', stamp_paths.lens_rel(sample, lens),
                                          band, '*_c0m.fits')))
    # an aborted 0.5 s exposure shows no star, only cosmic rays (the drizzle drops these frames too)
    files = [f for f in files if fits.getheader(f)['EXPTIME'] >= MIN_EXPTIME]
    frames = [(f, wf3(f)) for f in files]
    frames = [(f, v) for f, v in frames if v]
    if not frames:
        return row, {}
    sources, stars, saturated = gaia(*map(float, frames[0][1][1].all_pix2world(400, 400, 0))), {}, set()
    for f, (data, wcs, date) in frames:
        years, smooth, seen = Time(date).jyear - 2016, uniform_filter(data, 3), []
        for q in sources:
            move = np.nan_to_num([q['pmRA'], q['pmDE']]) * years / 3.6e6
            dec = q['DE_ICRS'] + move[1]
            ra = q['RA_ICRS'] + move[0] / np.cos(np.radians(dec))
            try:
                x, y = (float(v) for v in wcs.all_world2pix(ra, dec, 0, quiet=True))
            except Exception:                     # far off the chip: the SIP inverse diverges
                continue
            if not (LOW < x < HIGH and LOW < y < HIGH):
                continue
            i, j = int(round(x)), int(round(y))
            k = smooth[j - SEARCH:j + SEARCH + 1, i - SEARCH:i + SEARCH + 1]
            v, u = np.unravel_index(k.argmax(), k.shape)
            seen.append((q, ra, dec, i + u - SEARCH, j + v - SEARCH, i + u - SEARCH - x, j + v - SEARCH - y))
        if not seen:
            continue
        shift = np.array([s[5:] for s in seen])
        near = [np.hypot(*(shift - s).T) < AGREE for s in shift]
        keep = max(near, key=np.sum)
        keep = np.hypot(*(shift - np.median(shift[keep], axis=0)).T) < AGREE
        for (q, ra, dec, i, j, _, _), ok in zip(seen, keep):
            if not ok or not certain(q):
                continue
            peak = data[j - 1:j + 2, i - 1:i + 2]
            if peak.max() > PEAK[1]:
                saturated.add(q['Source'])
            elif peak.max() > PEAK[0]:
                v, u = np.unravel_index(peak.argmax(), peak.shape)
                s = stars.setdefault(q['Source'], dict(ra=round(ra, 7), dec=round(dec, 7), g_mag=round(q['Gmag'], 2),
                                                       frames={}))
                s['frames'][os.path.basename(f)] = [int(i + u - 1), int(j + v - 1)]
    for s in stars:
        stars[s]['saturated_in_some_frames'] = s in saturated
    return row, stars


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--workers', type=int, default=6)
    a = p.parse_args()
    with open(os.path.join(ws_path, 'info', 'manifest.csv')) as f:
        rows = [(r['sample'], r['lens'], r['band']) for r in csv.DictReader(f)
                if r['instrument'].startswith('WFPC2')]
    with Pool(a.workers) as pool:
        found = pool.map(find, rows, chunksize=1)
    out = {'_note': 'scripts/find_wfpc2_field_stars.py: Gaia DR3 stars certain from proper motion or parallax; '
                    'ra/dec at the epoch of the exposures (Gaia frame), frames: WF3 pixel (0-based) of the peak'}
    for (s, l, b), stars in found:
        if stars:
            out.setdefault(s, {}).setdefault(l, {})[b] = stars
    with open(OUT, 'w') as f:
        json.dump(out, f, indent=1)
    for filt in ('f450W', 'f606W', 'f814W'):
        v = [(l, k, s) for (_, l, b), stars in found if b.startswith(filt) for k, s in stars.items()]
        print(f'{filt}: {len({(l, k) for l, k, _ in v})} stars in {len({l for l, _, _ in v})} fields, '
              f'{sum(len(s["frames"]) for *_, s in v)} images')


if __name__ == '__main__':
    main()
