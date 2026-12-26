#!/usr/bin/env python
"""List the star-check stars that are certainly stars, for lensfoundry.psf_wing (ACS, WFC3).

A compact galaxy can pass every shape cut on a drizzled mosaic, so the pooled PSF wing uses only sources
that Gaia DR3 shows to move: a match within 0.35" after the field's own shift is removed, with a proper
motion or parallax above 6 sigma. WFPC2 has its own list (find_wfpc2_field_stars.py).

    uv run python scripts/find_gaia_field_stars.py     # writes info/overrides/gaia_field_stars.json

Needs the star checks (info/provenance/lens_psf_starcheck.json), the mosaics and VizieR.
"""
import glob
import json
import os
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

import stamp_paths

ws_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ws_path, 'info', 'overrides', 'gaia_field_stars.json')
COLUMNS = 'RA_ICRS,DE_ICRS,pmRA,pmDE,e_pmRA,e_pmDE,Plx,e_Plx'
RADIUS, MATCH, SIGMA = 190, 0.35, 6         # arcsec, arcsec, significance


def gaia(centre):
    url = ('https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=I/355/gaiadr3&-c='
           f'{centre[0]:.5f}{centre[1]:+.5f}&-c.rs={RADIUS}&-out={COLUMNS}&-out.max=3000')
    for attempt in range(3):
        try:
            text = urllib.request.urlopen(url, timeout=40).read().decode()
            break
        except OSError:
            if attempt == 2:
                raise
    rows = [x.split('\t') for x in text.splitlines() if x and not x.startswith('#')][3:]
    return np.array([[float(v) if v.strip() else np.nan for v in r] for r in rows]).reshape(-1, 8)


def mosaic(sample, lens, band):
    found = glob.glob(os.path.join(ws_path, 'data', 'drizzled', stamp_paths.lens_rel(sample, lens), band, '*sci.fits'))
    return sorted(found, key=lambda f: '_cr_' not in os.path.basename(f))[0] if found else None


def certain(stars, wcs, year, cat):
    """The pixel positions of the stars that Gaia shows to move."""
    dt = np.nan_to_num(cat[:, 2:4]) * (year - 2016) / 3.6e6
    dec = cat[:, 1] + dt[:, 1]
    ra = cat[:, 0] + dt[:, 0] / np.cos(np.radians(dec))
    sky = np.array(wcs.all_pix2world([[s['x'], s['y']] for s in stars], 0))
    dx = (ra[None] - sky[:, :1]) * np.cos(np.radians(sky[:, 1:])) * 3600
    dy = (dec[None] - sky[:, 1:]) * 3600
    d = np.hypot(dx, dy)
    k, row = d.argmin(1), np.arange(len(stars))
    near = d[row, k] < 1
    if near.sum() >= 3:                     # the mosaic's own astrometric offset
        d = np.hypot(dx - np.median(dx[row, k][near]), dy - np.median(dy[row, k][near]))
        k = d.argmin(1)
    out = []
    for s, i, dist in zip(stars, k, d[row, k]):
        g = np.nan_to_num(cat[i], nan=0)
        moves = np.hypot(g[2] / (g[4] or np.inf), g[3] / (g[5] or np.inf)) > SIGMA or g[6] / (g[7] or np.inf) > SIGMA
        if dist < MATCH and moves:
            out.append([s['x'], s['y']])
    return out


def main():
    warnings.simplefilter('ignore')
    with open(os.path.join(ws_path, 'info', 'provenance', 'lens_psf_starcheck.json')) as f:
        rec = json.load(f)
    jobs, centres = [], {}
    for sample, lenses in rec.items():
        for lens, bands in lenses.items():
            for band, r in bands.items():
                if not r or r['instrument'] == 'WFPC2':
                    continue
                stars = [s for s in r.get('stars') or [] if not s.get('extended')]
                path = mosaic(sample, lens, band)
                if not stars or not path:
                    continue
                with fits.open(path) as h:
                    x = next(q for q in h if q.data is not None)
                    wcs, shape = WCS(x.header), x.data.shape
                    year = Time(h[0].header.get('EXPSTART', 55000), format='mjd').jyear
                centres.setdefault(lens, [float(v) for v in wcs.all_pix2world(shape[1] / 2, shape[0] / 2, 0)])
                jobs.append((sample, lens, band, stars, wcs, year))
    with ThreadPoolExecutor(6) as ex:
        cats = dict(zip(centres, ex.map(gaia, centres.values())))
    out = {'_note': 'star-check stars that Gaia DR3 shows to move, as mosaic pixels (x, y); '
                    'written by scripts/find_gaia_field_stars.py, read by lensfoundry.psf_wing'}
    n = 0
    for sample, lens, band, stars, wcs, year in jobs:
        good = certain(stars, wcs, year, cats[lens]) if len(cats[lens]) else []
        n += len(good)
        if good:
            out.setdefault(sample, {}).setdefault(lens, {})[band] = good
    with open(OUT, 'w') as f:
        json.dump(out, f, indent=1)
    print(f'{n} certain stars of {sum(len(j[3]) for j in jobs)} in {len(jobs)} bands -> {OUT}')


if __name__ == '__main__':
    main()
