#!/usr/bin/env python
"""Build the shared WFPC2/WF3 F606W and F450W ePSFs with a regularised fit.

photutils' EPSFBuilder amplifies noise on these small, undersampled samples: its F450W model
needed a 0.80 width correction and F606W 0.945. Here the ePSF is a cubic-spline surface on a
4x grid, solved by least squares with a curvature penalty that grows outward, iterated with each
star's position, flux and background, with robust weights. No width correction is needed.

The stars are the MAST PSF-database cutouts already cached by psf_models. F814W is not rebuilt:
the regularised model was no better there.

Validated 2026-12-23 by injecting each model at bright stars and drizzling as the science
(genuine point sources only; star over model, 1 = perfect):
  F606W, 12 stars: light within 1.5 px 0.99, FWHM 0.98 (old model 0.97, 0.99); chi^2 x0.84
  F450W,  5 stars: light within 1.5 px 1.05, FWHM 0.97 (old model 1.08, 0.80); chi^2 x0.36
Do NOT build from this repo's own field stars, or score a model on them without a concentration
cut: about half the WFPC2 "stars" are compact galaxies, and a model built from them was 15% too
broad while scoring well against the same contaminated sample.

    uv run python scripts/build_wfpc2_epsf.py      # both filters, with bootstrap error ensembles

Writes data/reference_files/wfpc2_<filt>_psfdb/wf3_<filt>_epsf{,_ensemble}.fits (the files
psf_models reads); an EPSFBuilder product already there is kept as *_epsfbuilder.fits.
"""
import argparse
import glob
import os
import sys
from multiprocessing import Pool

import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.sparse import csr_matrix, diags, eye, identity, kron, vstack
from scipy.sparse.linalg import spsolve

ws_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ws_path, 'scripts'))
import psf_models                                                          # noqa: E402

OV, REACH, HALF = 4, 9.0, 8           # samples per WF3 px; ePSF radius and stamp half-size, px
LAM, R_STIFF = 1e-4, 2.0              # curvature penalty and the radius beyond which it stiffens
GAIN, MODEL_ERR = 7.0, 0.02
N_BOOT = 40
NG = 2 * int(REACH * OV) + 9
C0 = NG // 2
yy, xx = np.mgrid[-HALF:HALF + 1, -HALF:HALF + 1]
rr = np.hypot(xx, yy)


def design(dx, dy):
    """Sparse rows giving the spline surface at offsets (dx, dy) WF3 px."""
    u, v = C0 + OV * np.ravel(dx), C0 + OV * np.ravel(dy)
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)

    def basis(t):
        return np.array([(1 - t) ** 3, 3 * t ** 3 - 6 * t ** 2 + 4,
                         -3 * t ** 3 + 3 * t ** 2 + 3 * t + 1, t ** 3]) / 6

    bu, bv, n = basis(u - iu), basis(v - iv), np.arange(len(u))
    I, J, V = [], [], []
    for a in range(4):
        for b in range(4):
            ii, jj = iu + a - 1, iv + b - 1
            ok = (ii >= 0) & (ii < NG) & (jj >= 0) & (jj < NG)
            I.append(n[ok]); J.append((jj * NG + ii)[ok]); V.append((bu[a] * bv[b])[ok])
    return csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))),
                      shape=(len(u), NG * NG))


def penalty():
    D = diags([1., -2., 1.], [0, 1, 2], shape=(NG - 2, NG))
    gy, gx = np.mgrid[:NG, :NG]
    w = 1 + (np.hypot(gx - C0, gy - C0) / OV / R_STIFF) ** 2
    Rx = diags(w[:, 1:-1].ravel()) @ kron(eye(NG), D)
    Ry = diags(w[1:-1, :].ravel()) @ kron(D, eye(NG))
    return Rx.T @ Rx + Ry.T @ Ry


def linear_fit(P, x, y, d, w):
    m = design(xx - x, yy - y) @ P
    G = np.c_[m, np.ones(m.size)] * w[:, None]
    c = np.linalg.lstsq(G, d * w, rcond=None)[0]
    return G @ c - d * w, c, m


def build(stamps, n_iter=8):
    """Unit-sum 101x101 ePSF at OV samples per px from [(data, sigma), ...] sky-subtracted stamps."""
    pars, rob = [], [np.ones(rr.size) for _ in stamps]
    for d, _ in stamps:
        j, i = np.unravel_index(np.argmax(np.where(rr < 3, d, -np.inf)), d.shape)
        s = np.s_[j - 2:j + 3, i - 2:i + 3]
        q = np.clip(d[s], 0, None)
        pars.append([(q * xx[s]).sum() / q.sum(), (q * yy[s]).sum() / q.sum(), d[rr <= 5].sum(), 0.])
    R = penalty()
    for _ in range(n_iter):
        A, b = [], []
        for (d, e), (x, y, f, bg), w in zip(stamps, pars, rob):
            s = w / e.ravel()
            A.append(diags(s * f) @ design(xx - x, yy - y))
            b.append(s * (d.ravel() - bg))
        A, b = vstack(A).tocsr(), np.concatenate(b)
        N = A.T @ A
        sc = N.diagonal().max()
        P = spsolve((N + LAM * sc * R + 1e-9 * sc * identity(NG * NG)).tocsc(), A.T @ b)
        for m, ((d, e), p) in enumerate(zip(stamps, pars)):
            d1, w = d.ravel(), rob[m] / e.ravel()
            fit = least_squares(lambda q: linear_fit(P, q[0], q[1], d1, w)[0], p[:2],
                                x_scale=.1, diff_step=1e-2, max_nfev=8)
            _, c, mod = linear_fit(P, *fit.x, d1, w)
            pars[m] = [*fit.x, *c]
            z = (mod * c[0] + c[1] - d1) / np.hypot(e.ravel(), .03 * np.clip(d1, 0, None))
            rob[m] = 1 / np.sqrt(1 + (z / 3) ** 2)
        o = np.arange(-2, 2.01, .25)                  # keep the ePSF centred on its core
        X, Y = np.meshgrid(o, o)
        v = np.clip((design(X, Y) @ P).reshape(X.shape), 0, None) * (np.hypot(X, Y) <= 2)
        x0, y0 = (v * X).sum() / v.sum(), (v * Y).sum() / v.sum()
        pars = [[a + x0, b_ + y0, c, g] for a, b_, c, g in pars]
    o = (np.arange(101) - 50) / OV
    X, Y = np.meshgrid(o, o)
    v = (design(X + x0, Y + y0) @ P).reshape(101, 101)
    v[np.hypot(X, Y) > REACH - .3] = 0
    v = np.clip(v, 0, None)
    return v / v.sum()


def database_stars(filt):
    """The MAST PSF-database cutouts, through psf_models' cleaning and concentration gates."""
    from photutils.centroids import centroid_com
    cfg, out = psf_models._F606W_DB, []
    for f in sorted(glob.glob(os.path.join(psf_models._wfpc2_db_cache(filt), 'cutouts', '*'))):
        try:
            d = np.nan_to_num(np.asarray(fits.getdata(f), float))
        except Exception:
            continue
        cy, cx = (np.array(d.shape) - 1) // 2
        s = d[cy - 13:cy + 14, cx - 13:cx + 14]
        if s.shape != (27, 27):
            continue
        sky = np.median(d)
        s, rms = s - sky, 1.48 * np.median(np.abs(d - sky))
        c = centroid_com(np.clip(s, 0, None))
        if not np.all(np.isfinite(c)) or np.hypot(*(c - 13)) > cfg['max_center_off'] or s.max() <= 0:
            continue
        r = np.hypot(*np.indices(s.shape)[::-1] - np.asarray(c)[:, None, None])
        if s[r <= 3].sum() / s.sum() < cfg['min_core_frac']:
            continue
        s = psf_models._clean_db_stamp(s, c, cfg)[0][5:22, 5:22]
        p = np.clip(s, 0, None)
        out.append((os.path.basename(f), s, np.sqrt(rms ** 2 + p / GAIN + (MODEL_ERR * p) ** 2)))
    return out


def _build(stamps):
    return build([s[1:] for s in stamps])


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--workers', type=int, default=10)
    a = p.parse_args()
    with Pool(a.workers) as pool:
        for filt in ('F606W', 'F450W'):
            stars = database_stars(filt)
            rng = np.random.default_rng(0)
            draws = [stars] + [[stars[i] for i in rng.integers(0, len(stars), len(stars))]
                               for _ in range(N_BOOT)]
            out = pool.map(_build, draws, chunksize=1)
            base = os.path.join(psf_models._wfpc2_db_cache(filt), f'wf3_{filt.lower()}_epsf')
            for suffix, data in (('', out[0]), ('_ensemble', np.stack(out[1:]))):
                path = f'{base}{suffix}.fits'
                if os.path.exists(path) and fits.getheader(path).get('PSFBUILD') != 'regularised':
                    os.replace(path, f'{base}{suffix}_epsfbuilder.fits')
                h = fits.Header()
                h['PSFBUILD'] = ('regularised', 'scripts/build_wfpc2_epsf.py')
                h['PSFSRC'] = ('MAST PSF DB', 'where the stars come from')
                h['NSTARS'] = (len(stars), 'star cutouts used')
                h['PIXSCALE'] = (round(0.0996 / OV, 5), 'ePSF arcsec/pixel')
                if suffix:
                    h['ENSMETH'], h['NMEMBER'] = 'bootstrap', len(out) - 1
                fits.writeto(path, data, h, overwrite=True)
            print(f'{filt}: {len(stars)} star cutouts, peak scatter over the bootstrap '
                  f'{np.std([o.max() for o in out[1:]]) / out[0].max():.1%} -> {base}.fits')


if __name__ == '__main__':
    main()
