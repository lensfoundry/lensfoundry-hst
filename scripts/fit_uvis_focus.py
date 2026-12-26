#!/usr/bin/env python
"""Measure the telescope focus of every WFC3/UVIS exposure from its own field stars.

HST's focus drifts through each orbit, which changes the UVIS PSF by several per cent between
exposures. For each exposure this fits the band's PSF stars in the FLC frame with STScI's
focus-resolved library at each focus level (position, flux and background free per star) and
keeps the focus with the lowest summed log chi^2. lensfoundry.make_psf_inject then renders each
exposure at that focus.

An exposure with no usable star takes the mean of the band's other exposures; a band with none
uses the filter's typical focus (psf_models.UVIS_FOCUS).

    uv run python scripts/fit_uvis_focus.py                       # every UVIS band
    uv run python scripts/fit_uvis_focus.py --lens J0029+2544 --filt f606W

Writes info/overrides/uvis_focus.json. Re-run after a re-drizzle that changes the frames.
"""
import argparse
import contextlib
import csv
import glob
import io
import json
import os
import sys
import warnings
from multiprocessing import Pool

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates, spline_filter
from scipy.optimize import least_squares

ws_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ws_path, 'scripts'))
import psf_models                                                          # noqa: E402

HALF, FIT_R, MIN_SNR, MAX_STARS, STEP = 6, 5.0, 40.0, 14, 0.5
BAD_FRAC = 0.2       # core residual above which an object is not a star under any focus
DQ_OK = 64 | 16 | 8192 | 32768
yy, xx = np.mgrid[-HALF:HALF + 1, -HALF:HALF + 1]
rr = np.hypot(xx, yy)


def psf_at(lib, focus, chip, x, y):
    """The 4x-supersampled PSF at a focus and chip position."""
    X, Y = psf_models._UVIS_X, psf_models._UVIS_Y
    k = min(int(focus), lib.shape[0] - 2)
    t = focus - k
    i = int(np.clip(np.searchsorted(X, x) - 1, 0, 5))
    j = int(np.clip(np.searchsorted(Y, y) - 1, 0, 2))
    u = np.clip((x - X[i]) / (X[i + 1] - X[i]), 0, 1)
    v = np.clip((y - Y[j]) / (Y[j + 1] - Y[j]), 0, 1)
    d = (1 - t) * lib[k, chip] + t * lib[k + 1, chip]
    return ((1 - v) * ((1 - u) * d[j, i] + u * d[j, i + 1])
            + v * ((1 - u) * d[j + 1, i] + u * d[j + 1, i + 1]))


def fit_star(P, d, e, ok):
    """(chi^2, core residual fraction) of one star under one PSF."""
    C = spline_filter(P, order=3)
    j, i = np.unravel_index(np.argmax(np.where(rr < 3, d, -np.inf)), d.shape)
    p0 = [i - HALF, j - HALF]
    use = ok & (np.hypot(xx - p0[0], yy - p0[1]) <= FIT_R)

    def linear(p):
        m = map_coordinates(C, [50 + 4 * (yy - p[1]), 50 + 4 * (xx - p[0])], order=3, prefilter=False)
        A = np.c_[m[use], np.ones(use.sum())]
        w = 1 / e[use]
        return m, np.linalg.lstsq(A * w[:, None], d[use] * w, rcond=None)[0]

    def resid(p):
        m, q = linear(p)
        return (d[use] - q[0] * m[use] - q[1]) / e[use]

    s = least_squares(resid, p0, x_scale=.1, diff_step=.01, max_nfev=25)
    m, q = linear(s.x)
    core = use & (np.hypot(xx - s.x[0], yy - s.x[1]) < 3)
    return float((s.fun ** 2).sum()), float(np.abs((d - q[0] * m - q[1])[core]).sum() / q[0])


def star_cuts(sample, lens, filt, rel):
    """{exposure: [(chip, x, y, data, err, ok), ...]} for the band's PSF stars."""
    from lensfoundry import make_psf, make_psf_inject
    with contextlib.redirect_stdout(io.StringIO()):
        fld = make_psf.prepare_field(sample, lens, filt, quiet=True)
    tbl, c0 = fld['stars_tbl'], make_psf_inject.catalogue_coord(lens, sample)
    w = fld['wcs'].deepcopy()                  # the lattice before any band tie, as drizzled
    w.wcs.crval = [float(c0.ra.deg), float(c0.dec.deg)]
    order = np.argsort(-np.asarray(tbl['flux'], float))[:MAX_STARS] if 'flux' in tbl.colnames else slice(MAX_STARS)
    x, y = np.asarray(tbl['x'], float)[order], np.asarray(tbl['y'], float)[order]
    sky = np.transpose(w.wcs_pix2world(x, y, 0)) if len(x) else np.zeros((0, 2))
    # stars found in the no-CR mosaic: ignore the frames' cosmic-ray flags, which sit on star cores
    dq_ok = DQ_OK | 4096 if fld['star_pass'] == 'nocrrej' else DQ_OK
    out = {}
    for f in sorted(glob.glob(os.path.join(ws_path, 'data', 'drizzle_files', rel, filt, '*_flc.fits'))):
        root = os.path.basename(f).split('_flc')[0]
        out[root] = []
        with fits.open(f) as h:
            if h[0].header.get('EXPTIME', 0) <= 0:
                continue
            for q in h:
                if q.name != 'SCI' or not len(sky):
                    continue
                chip = int(int(q.header['CCDCHIP']) == 1)
                ny, nx = q.data.shape
                for a, b in WCS(q.header, h).all_world2pix(sky, 0, quiet=True):
                    if not (HALF + 2 < a < nx - HALF - 3 and HALF + 2 < b < ny - HALF - 3):
                        continue
                    i, j = int(round(a)), int(round(b))
                    dj, di = np.unravel_index(np.nanargmax(q.data[j - 2:j + 3, i - 2:i + 3]), (5, 5))
                    i, j = i + di - 2, j + dj - 2
                    s = np.s_[j - HALF:j + HALF + 1, i - HALF:i + HALF + 1]
                    if q.data[s].shape != rr.shape:
                        continue
                    d, e = q.data[s].astype(float), h['ERR', q.ver].data[s].astype(float)
                    if h['ERR', q.ver].header.get('SKYERR'):      # sky-only drizzle weights
                        e = np.sqrt(e ** 2 + np.clip(d, 0, None))
                    ok = (e > 0) & ((h['DQ', q.ver].data[s].astype(int) & ~dq_ok) == 0)
                    snr = (d[rr <= 3] - np.median(d[rr > 5])).sum() / np.sqrt((e[rr <= 3] ** 2).sum())
                    if snr >= MIN_SNR and ok[rr <= 1.5].all() and ok[rr <= 4].mean() >= .9:
                        out[root].append((chip, float(i), float(j), d, e, ok))
    return out


def fit_band(a):
    sample, lens, filt, rel = a
    warnings.filterwarnings('ignore')
    lib = psf_models.uvis_focus_library(filt)
    grid = np.arange(0, lib.shape[0] - 1 + 1e-6, STEP)
    exps = {}
    for root, cuts in star_cuts(sample, lens, filt, rel).items():
        rows = []
        for chip, x, y, d, e, ok in cuts:
            try:
                r = np.array([fit_star(psf_at(lib, f, chip, x, y), d, e, ok) for f in grid])
            except Exception:
                continue
            if r[:, 1].min() < BAD_FRAC:
                rows.append(np.log(r[:, 0]))
        exps[root] = (float(grid[np.argmin(np.mean(rows, 0))]) if rows else None, len(rows))
    known = [f for f, n in exps.values() if n]
    fill = round(float(np.mean(known)), 2) if known else psf_models.UVIS_FOCUS[psf_models._base_filter(filt).upper()][1]
    rec = {k: dict(focus=f if n else fill, n_stars=n) for k, (f, n) in exps.items()}
    return sample, lens, filt, dict(exposures=rec, fallback=None if all(n for _, n in exps.values())
                                    else ('band mean' if known else 'typical focus'))


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--lens')
    p.add_argument('--filt')
    p.add_argument('--workers', type=int, default=10)
    a = p.parse_args()
    with open(os.path.join(ws_path, 'info', 'manifest.csv')) as f:
        jobs = [(r['sample'], r['lens'], r['band'], os.path.dirname(os.path.relpath(r['path'], 'data/stamps')))
                for r in csv.DictReader(f) if 'UVIS' in r['instrument']
                and a.lens in (None, r['lens']) and a.filt in (None, r['band'])]
    for f in {j[2] for j in jobs}:
        psf_models.uvis_focus_library(f)
    out = {}
    if os.path.exists(psf_models.UVIS_FOCUS_JSON):
        with open(psf_models.UVIS_FOCUS_JSON) as f:
            out = json.load(f)
    with Pool(a.workers) as pool:
        for s, l, b, rec in pool.imap_unordered(fit_band, jobs, chunksize=1):
            out.setdefault(s, {}).setdefault(l, {})[b] = rec
            e = rec['exposures']
            print(f'{l} {b}: ' + '  '.join(f'{v["focus"]:g}({v["n_stars"]})' for v in e.values())
                  + (f'  [{rec["fallback"]}]' if rec['fallback'] else ''), flush=True)
    with open(psf_models.UVIS_FOCUS_JSON, 'w') as f:
        json.dump(out, f, indent=2, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
