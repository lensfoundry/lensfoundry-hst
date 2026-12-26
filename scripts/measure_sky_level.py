#!/usr/bin/env python
"""
Measure the blank-sky level around each lens on its drizzled mosaic, clear of the lens's halo, and
record it in the stamp header. Nothing is subtracted: the pixels never change.

    uv run python scripts/measure_sky_level.py --dry-run          # measure and summarise
    uv run python scripts/measure_sky_level.py [--sample S] [--lens L]
    uv run python scripts/measure_sky_level.py --validate         # blank spots and injected halos

AstroDrizzle subtracts one sky value per exposure, which leaves a small constant. A 12" stamp cannot
show it: galaxy light still falls at the edge of more than half of them. The mosaics can.

1. Mosaic pixels within ROUT of the lens, with weights like the lens's own (same exposures), are binned
   to ~0.2". Sources are found on a smoothed image above the local background, and each mask is grown by
   0.5" plus the source's own radius.
2. Rings 5" wide are cut into 12 sectors. Each cell gives a clipped median; the level is the clipped mean
   of the cells beyond the inner radius RIN, which is wide enough for the halo to have faded.
3. SKYLEVER is the scatter of the cells, not its standard error: an uneven background, not photon noise,
   limits how well the level is known AT the lens. The halo still expected beyond RIN (an r^1/4 profile
   with Re = 6", scaled to the light seen at 10-20") is added in quadrature.
4. SKYFLAG: 0 usable; 1 the level still changes between the inner and outer half of the region (halo,
   group light or a sloping background); 2 too little clear sky. A flagged level must not be used.

Units are the image's (BUNIT). Re-run after make_stamps, which writes a new header.
"""
import argparse
import collections
import csv
import glob
import os
import warnings
from datetime import date
from math import gamma
from multiprocessing import Pool

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy import ndimage
from scipy.special import gammaincinv

import stamp_paths                                                      # noqa: F401  (repo layout)
from lensfoundry import info_json

ws_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORD = os.path.join(ws_path, 'info', 'provenance', 'lens_sky_level.json')
RIN, RIN_IR = 20.0, 30.0        # arcsec: halo of a deflector-like galaxy < 0.03 (IR 0.05) sigma beyond
ROUT = 65.0
DR, NSEC = 5.0, 12
MIN_CELLS = 20
MIN_CELL_AREA = 4.0             # arcsec^2 of clear sky in a cell
WHT_RANGE = (0.6, 1.6)          # of the weight at the lens
FLAT_TOL = 0.1                  # sigma per pixel
HALO_RE = 6.0


def clipped_median(a):
    for _ in range(4):
        m = np.median(a)
        s = 1.4826 * np.median(np.abs(a - m))
        if s == 0:
            break
        a = a[np.abs(a - m) < 3 * s]
    return np.median(a)


def sersic(r, flux, re, n):
    b = gammaincinv(2 * n, 0.5)
    ie = flux / (2 * np.pi * n * re ** 2 * np.exp(b) * b ** (-2 * n) * gamma(2 * n))
    return ie * np.exp(-b * ((np.maximum(r, 0.1) / re) ** (1 / n) - 1))


def load(row):
    """The mosaic around the stamp centre, binned: (image, valid, arcsec per bin, sigma per pixel, stamp)."""
    band_dir = os.path.join(ws_path, row['path'])
    stamp, = glob.glob(os.path.join(band_dir, 'stamp??_sci.fits'))
    drizzled = band_dir.replace(os.path.join('data', 'stamps'), os.path.join('data', 'drizzled'))
    mosaic, = [f for f in glob.glob(os.path.join(drizzled, '*_sci.fits'))
               if fits.getheader(f).get('WHTMODEL') == 'SKY']
    with fits.open(stamp) as h:
        sci, sh = h[0].data.copy(), h[0].header
    nh = fits.getheader(stamp.replace('_sci', '_noise'))
    with fits.open(mosaic, memmap=True) as hs, fits.open(mosaic.replace('_sci', '_wht'), memmap=True) as hw:
        w = WCS(hs[0].header).celestial
        ny, nx = sci.shape
        cx, cy = (float(v) for v in w.world_to_pixel(WCS(sh).celestial.pixel_to_world((nx - 1) / 2, (ny - 1) / 2)))
        x0, y0 = int(round(cx - (nx - 1) / 2)), int(round(cy - (ny - 1) / 2))
        patch = np.asarray(hs[0].data[y0:y0 + ny, x0:x0 + nx], float)
        if patch.shape != sci.shape or not np.allclose(np.nan_to_num(patch), sci, rtol=1e-5, atol=1e-7):
            raise RuntimeError('the stamp is not a cut of this mosaic; re-cut it first')
        scale = float(np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix))) * 3600)
        n = max(1, int(round(0.2 / scale)))
        k = int(ROUT / scale / n) * n
        X0, Y0 = int(round(cx)) - k, int(round(cy)) - k
        img, wht = np.full((2 * k, 2 * k), np.nan), np.zeros((2 * k, 2 * k))
        H, W = hs[0].shape
        a, b, c, d = max(0, Y0), min(H, Y0 + 2 * k), max(0, X0), min(W, X0 + 2 * k)
        cut = np.s_[a - Y0:b - Y0, c - X0:d - X0]
        img[cut], wht[cut] = hs[0].data[a:b, c:d], hw[0].data[a:b, c:d]
    r3 = int(3 / scale)
    core = wht[k - r3:k + r3, k - r3:k + r3]
    w0 = np.median(core[core > 0])
    sigma = float(nh.get('NOISEK', 1.0)) * float(nh['NOISECOR']) / np.sqrt(w0)
    good = np.isfinite(img) & (wht > WHT_RANGE[0] * w0) & (wht < WHT_RANGE[1] * w0)
    m = 2 * k // n

    def rebin(v):
        return v.reshape(m, n, m, n).sum((1, 3))

    count = rebin(good.astype(float))
    valid = count >= 0.75 * n * n
    binned = np.where(valid, rebin(np.where(good, img, 0.0)) / np.maximum(count, 1), 0.0)
    return binned, valid, scale * n, sigma, stamp


def source_mask(v, ok, q, nsig=2.5, min_area=0.12):
    box = max(3, int(8 / q))
    src = np.zeros_like(ok)
    for _ in range(3):
        u = ok & ~src
        med = np.median(v[u])
        sd = 1.4826 * np.median(np.abs(v[u] - med))
        num = ndimage.uniform_filter(np.where(u, np.clip(v, med - 4 * sd, med + 4 * sd), 0.0), box)
        den = ndimage.uniform_filter(u.astype(float), box)
        local = np.where(den > 0.05, num / np.maximum(den, 1e-9), med)
        s = ndimage.gaussian_filter(np.where(ok, v - local, 0.0), 0.3 / q)
        e = 1.4826 * np.median(np.abs(s[u] - np.median(s[u])))
        lab, k = ndimage.label(s > nsig * e)
        area = np.bincount(lab.ravel(), minlength=k + 1) * q * q
        keep = area >= min_area
        keep[0] = False
        lab = np.where(keep[lab], lab, 0)
        if not lab.any():
            return np.zeros_like(ok)
        grow = 0.5 + np.sqrt(area / np.pi)
        dist, near = ndimage.distance_transform_edt(lab == 0, return_indices=True)
        src = dist * q <= grow[lab[tuple(near)]]
    return src


def measure(v, ok, q, sigma, rin, x=None, y=None, extra=None):
    """The level around (x, y) (default: the centre), in units of `sigma`."""
    m = v.shape[0]
    x, y = ((m - 1) / 2 if c is None else c for c in (x, y))
    yy, xx = np.indices((m, m))
    r = np.hypot(xx - x, yy - y) * q
    if extra is not None:
        v = v + extra(r)
    use = ok & ~source_mask(v, ok, q)
    sector = ((np.arctan2(yy - y, xx - x) + np.pi) / (2 * np.pi) * NSEC).astype(int) % NSEC
    ring = (r // DR).astype(int)
    cells = []
    for i in range(2, int(ROUT // DR)):
        for s in range(NSEC):
            c = use & (ring == i) & (sector == s)
            if c.sum() * q * q >= MIN_CELL_AREA:
                cells.append(((i + 0.5) * DR, clipped_median(v[c]) / sigma))
    cells = np.array(cells).reshape(-1, 2)
    sel = cells[cells[:, 0] > rin]
    out = dict(rin=rin, n_cells=len(sel), flag=2, level=None, err=None, halo=None, slope=None)
    if len(sel) < MIN_CELLS:
        return out
    for _ in range(3):
        med = np.median(sel[:, 1])
        s = max(1.4826 * np.median(np.abs(sel[:, 1] - med)), 1e-9)
        sel = sel[np.abs(sel[:, 1] - med) < 3.5 * s]
    level, scatter = sel[:, 1].mean(), sel[:, 1].std(ddof=1)
    near = cells[cells[:, 0] < 20]
    drop = max(np.median(near[:, 1]) - level, 0.0) if len(near) >= 5 else 0.0
    prof = sersic(sel[:, 0], 1.0, HALO_RE, 4).mean() / sersic(np.array([12.5, 17.5]), 1.0, HALO_RE, 4).mean()
    halo = drop * prof / (1 - prof)
    mid = np.median(sel[:, 0])
    a, b = sel[sel[:, 0] <= mid, 1], sel[sel[:, 0] > mid, 1]
    slope, flat = 0.0, True
    if min(len(a), len(b)) >= 5:
        slope = a.mean() - b.mean()
        flat = abs(slope) < max(FLAT_TOL, 3 * np.hypot(a.std() / len(a) ** 0.5, b.std() / len(b) ** 0.5))
        flat = flat and abs(slope) < 2 * FLAT_TOL
    out.update(n_cells=len(sel), level=level, scatter=scatter, err=float(np.hypot(scatter, halo)), halo=halo,
               slope=slope, flag=0 if flat else 1)
    return out


def run(row):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try:
            v, ok, q, sigma, stamp = load(row)
        except Exception as e:
            return row, None, None, f'{type(e).__name__}: {e}'
        return row, measure(v, ok, q, sigma, RIN_IR if row['filter'] == 'f160W' else RIN), (sigma, stamp), None


def write_cards(stamp, sigma, o):
    """Header only; the file is rewritten whole and swapped in, and the pixels are compared."""
    used = o['flag'] != 2
    cards = [('SKYLEV', float(o['level'] * sigma) if used else 0.0, 'blank-sky level, NOT subtracted (BUNIT)'),
             ('SKYLEVER', float(o['err'] * sigma) if used else 0.0, '1 sigma error of SKYLEV at the lens'),
             ('SKYFLAG', o['flag'], '0 usable, 1 level not flat, 2 too little sky'),
             ('SKYRIN', o['rin'], 'inner radius of the sky region (arcsec)'),
             ('SKYROUT', ROUT, 'outer radius of the sky region (arcsec)'),
             ('SKYNCELL', o['n_cells'], 'sky cells averaged')]
    with fits.open(stamp, memmap=False) as h:
        before = h[0].data.tobytes()
        for k, val, c in cards:
            h[0].header[k] = (val, c)
        h.writeto(stamp + '.tmp', overwrite=True)
    with fits.open(stamp + '.tmp', memmap=False) as h:
        if h[0].data.tobytes() != before:
            raise RuntimeError(f'{stamp}: pixels changed')
    st = os.stat(stamp)
    os.replace(stamp + '.tmp', stamp)
    os.utime(stamp, ns=(st.st_atime_ns, st.st_mtime_ns))      # the pixels are as old as they were


def camera(row):
    return 'WFC3/IR' if row['filter'] == 'f160W' else row['instrument']


def validate(row, spots=6):
    """Blank spots 22-45" from the lens: the level seen inside 6" against the one predicted from the rings
    around it, without and with an injected galaxy as bright at 5" as the lens itself."""
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try:
            v, ok, q, sigma, _ = load(row)
        except Exception:
            return row, []
        rin = RIN_IR if row['filter'] == 'f160W' else RIN
        m = v.shape[0]
        src = source_mask(v, ok, q)
        yy, xx = np.indices((m, m)) - (m - 1) / 2
        r = np.hypot(xx, yy) * q
        sb5 = max(np.median(v[ok & (r > 4) & (r < 6)]), 0.05 * sigma)
        free = ndimage.uniform_filter((ok & ~src).astype(float), int(10 / q))
        cover = ndimage.uniform_filter(ok.astype(float), int(40 / q))
        pts = np.argwhere((free > 0.45) & (cover > 0.55) & (r > 22) & (r < 45))
        np.random.default_rng(3).shuffle(pts)
        got, out = [], []
        for y, x in pts:
            if len(got) == spots:
                break
            if all(np.hypot(y - b, x - a) * q > 14 for b, a in got):
                got.append((y, x))
        for y, x in got:
            near = np.hypot(np.indices((m, m))[0] - y, np.indices((m, m))[1] - x) * q < 6
            truth = clipped_median(v[near & ok & ~src]) / sigma
            o = measure(v, ok, q, sigma, rin, x, y)
            if o['level'] is None:
                continue
            res = [truth - o['level'], o['err'], o['flag']]
            for re, n in ((2.5, 4), (6, 4), (4, 6)):
                flux = sb5 / sersic(np.array(5.0), 1.0, re, n)
                g = measure(v, ok, q, sigma, rin, x, y, lambda d: sersic(d, flux, re, n))
                res += [np.nan if g['level'] is None else g['level'] - o['level'], g['err'] or np.nan, g['flag']]
            out.append(res)
        return row, out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--sample')
    p.add_argument('--lens')
    p.add_argument('--dry-run', action='store_true', help='measure and summarise; write nothing')
    p.add_argument('--validate', action='store_true', help='test on blank spots and injected halos; write nothing')
    p.add_argument('--workers', type=int, default=8)
    a = p.parse_args()
    with open(os.path.join(ws_path, 'info', 'manifest.csv')) as f:
        rows = [r for r in csv.DictReader(f) if a.sample in (None, r['sample']) and a.lens in (None, r['lens'])]
    if a.validate:
        groups = collections.defaultdict(list)
        with Pool(a.workers) as pool:
            for row, out in pool.imap(validate, rows):
                groups[camera(row)] += out
        for cam, g in sorted(groups.items()):
            g = np.array(g, float)
            u = g[g[:, 2] == 0]
            print(f'{cam}: {len(g)} spots, {len(u)} unflagged; truth - level: median {np.median(u[:, 0]):+.3f}, '
                  f'rms/error {np.sqrt(np.mean((u[:, 0] / u[:, 1]) ** 2)):.2f}, within 1 (2) errors '
                  f'{np.mean(abs(u[:, 0]) < u[:, 1]):.0%} ({np.mean(abs(u[:, 0]) < 2 * u[:, 1]):.0%})')
            for i, name in ((3, 'r^1/4, Re 2.5"'), (6, 'r^1/4, Re 6"'), (9, 'n = 6, Re 4"')):
                k = np.isfinite(g[:, i]) & (g[:, i + 2] == 0)
                print(f'    halo {name}: shift median {np.median(g[k, i]):+.3f}, max {np.max(g[k, i]):+.3f}; '
                      f'largest shift/error {np.max(g[k, i] / g[k, i + 1]):.2f}')
        return
    groups, n = collections.defaultdict(list), 0
    with Pool(a.workers) as pool:
        for row, o, extra, error in pool.imap(run, rows):
            band = os.path.basename(row['path'].rstrip('/'))
            if error:
                print(f'FAILED {row["lens"]} {band}: {error}')
                continue
            groups[camera(row)].append((row['lens'], band, o))
            if not a.dry_run:
                sigma, stamp = extra
                write_cards(stamp, sigma, o)
                rec = {k: (round(float(x), 4) if isinstance(x, (float, np.floating)) else x) for k, x in o.items()}
                info_json.update(RECORD, row['sample'], row['lens'], band,
                                 dict(rec, unit='noise per pixel', sigma=float(f'{sigma:.5g}'), date=str(date.today())))
                n += 1
    for cam, g in sorted(groups.items()):
        lv = np.array([o['level'] for _, _, o in g if o['flag'] == 0])
        er = np.array([o['err'] for _, _, o in g if o['flag'] == 0])
        print(f'{cam}: {len(g)} bands, usable {len(lv)}, not flat {sum(o["flag"] == 1 for *_, o in g)}, '
              f'too little sky {sum(o["flag"] == 2 for *_, o in g)}; level median {np.median(lv):+.3f}, '
              f'10-90% {np.percentile(lv, 10):+.3f} to {np.percentile(lv, 90):+.3f}, error median {np.median(er):.3f}')
    print('flagged:', ', '.join(f'{lens} {b} ({o["flag"]})' for g in groups.values() for lens, b, o in g if o['flag']))
    print(f'{n} headers written')


if __name__ == '__main__':
    main()
