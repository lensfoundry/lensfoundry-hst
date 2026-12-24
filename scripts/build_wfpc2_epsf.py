#!/usr/bin/env python
"""Build the shared WFPC2/WF3 F450W, F606W and F814W ePSFs with a regularised fit.

The ePSF is a cubic-spline surface on a 4x grid, solved by least squares with a curvature penalty
that grows outward, iterated with each star's position, flux and background, with robust weights
(photutils' EPSFBuilder amplifies noise on these small, undersampled samples). One fit per filter
takes several kinds of star, down-weighted by how far each stands from a lens exposure:

  1    certain (Gaia) stars in the lens exposures themselves, at most 4 frames per star
       (info/overrides/wfpc2_field_stars.json, scripts/find_wfpc2_field_stars.py)
  1    F450W only, whose lens exposures hold just 4 such stars: certain stars in other archive
       exposures of 400-1400 s (info/overrides/wfpc2_archive_stars.json, scripts/fetch_standard_stars.py)
  0.5  archive flux standards (data/reference_files/standard_stars/, scripts/fetch_standard_stars.py):
       seconds-long exposures, 2-7% more concentrated than the lens exposures
  0.3  the MAST PSF-database cutouts, 2-8% less concentrated (not used where there are archive stars)

Validated 2026-12-24 on the certain stars with their fields held out, previous model to this one
(star over model, 1 = perfect; residual = rms over the light within 5 px):
             light < 1.5 px     brightest pixel    residual         stars
  F606W      1.081 to 1.003     1.37 to 1.06       0.090 to 0.050   41
  F814W      1.039 to 1.003     1.21 to 1.14       0.065 to 0.043    5
F450W, on 94 archive stars in 23 fields held out by field, before and after adding them: light
< 1.5 px 1.026 to 1.003 (+-0.007), brightest pixel 1.16 to 1.02.
No width correction is applied to any of them.
Never build from, or score on, "stars" picked on the mosaics: about half are compact galaxies.

    uv run python scripts/build_wfpc2_epsf.py               # all three filters, with bootstrap ensembles
    uv run python scripts/build_wfpc2_epsf.py --error-maps  # after lensfoundry.psf_wing --measure

Writes data/reference_files/wfpc2_<filt>_psfdb/wf3_<filt>_epsf{,_ensemble}.fits (the files
psf_models reads); an EPSFBuilder product already there is kept as *_epsfbuilder.fits.
--error-maps writes data/psf/_model_error/WFPC2_<FILT>.fits, which make_psf_err_injected.py ships.
The mosaics cannot give it: their cosmic-ray masks remove the sharp core of a bright star.
"""
import argparse
import glob
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
from astropy.io import fits
from scipy.ndimage import map_coordinates, uniform_filter
from scipy.optimize import least_squares
from scipy.sparse import csr_matrix, diags, eye, identity, kron, vstack
from scipy.sparse.linalg import spsolve

ws_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ws_path, 'scripts'))
import psf_models                                                          # noqa: E402

OV, REACH, HALF = 4, 9.0, 8           # samples per WF3 px; ePSF radius and stamp half-size, px
LAM, R_STIFF = 3e-5, 2.0              # curvature penalty and the radius beyond which it stiffens
GAIN, MODEL_ERR = 7.0, 0.02
ARCHIVE = os.path.join(ws_path, 'info', 'overrides', 'wfpc2_archive_stars.json')
R_PROTECT, PROTECT = 1.5, 0.1          # px: robust weights ten times softer inside this radius
W_STANDARD, W_DATABASE, MAX_FRAMES = 0.5, 0.3, 4
PEAK = 3300                           # DN: WF3 saturates above this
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
            # near the peak a misfit is the model's error, not a cosmic ray: down-weighting it there
            # keeps the peak too low for good
            core = np.hypot(xx - pars[m][0], yy - pars[m][1]).ravel() < R_PROTECT
            rob[m][core] = 1 / np.sqrt(1 + (z[core] * PROTECT / 3) ** 2)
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


def _cut(data, x, y, gain, weight):
    """(sky-subtracted stamp, sigma, concentration) of the star peaking at pixel (x, y)."""
    n = 24
    c = np.array(data[y - n:y + n + 1, x - n:x + n + 1], float)
    r = np.hypot(*np.indices(c.shape) - n)
    sky = c[r > 18]                       # whole DN with a sky near zero: a clipped mean, not a median
    med = np.median(sky)
    sky = sky[abs(sky - med) < 3 * max(1.48 * np.median(abs(sky - med)), 1)]
    c = (c - sky.mean())[n - HALF:n + HALF + 1, n - HALF:n + HALF + 1]
    p = np.clip(c, 0, None)
    sig = np.sqrt(max(sky.std(), .7) ** 2 + p / gain + (MODEL_ERR * p) ** 2) / weight
    w = p * (rr < 3)
    q = np.hypot(xx - (w * xx).sum() / w.sum(), yy - (w * yy).sum() / w.sum())
    return c, sig, c[q < 1.5].sum() / c[q < 5].sum()


def field_stars(filt):
    """[(star, stamp, sigma)] of the certain stars in the lens exposures."""
    from find_wfpc2_field_stars import OUT, stamp_paths, wf3
    with open(OUT) as f:
        listed = json.load(f)
    out = []
    for sample, lenses in listed.items():
        for lens, bands in lenses.items() if sample != '_note' else ():
            for band, stars in bands.items():
                if band.split('_')[0].upper() != filt:
                    continue
                folder = os.path.join(ws_path, 'data', 'calibrated', stamp_paths.lens_rel(sample, lens), band)
                for star, s in stars.items():
                    for name, (x, y) in list(s['frames'].items())[:MAX_FRAMES]:
                        path = os.path.join(folder, name)
                        d, e, _ = _cut(wf3(path)[0], x, y, float(fits.getval(path, 'ATODGAIN')), 1)
                        out.append((f'{lens} {star}', d, e))
    return out


def archive_stars(filt):
    """[(star, stamp, sigma)] of the certain stars in archive exposures of other targets."""
    from find_wfpc2_field_stars import wf3
    with open(ARCHIVE) as f:
        listed = json.load(f).get(filt, {})
    out = []
    for name, stars in listed.items():
        path = os.path.join(ws_path, 'data', 'reference_files', 'archive_stars', f'WFPC2_{filt}', name)
        data, gain = wf3(path)[0], float(fits.getval(path, 'ATODGAIN'))
        for star, s in stars.items():                  # one visit = one field
            d, e, _ = _cut(data, *s['xy'], gain, 1)
            out.append((f'{name[:6]} {star}', d, e))
    return out


def star_groups(filt):
    """(stars of real fields, the rest): the first are what a held-out test can use."""
    archive = archive_stars(filt)
    database = [] if archive else [(n, d, e / W_DATABASE) for n, d, e in database_stars(filt)]
    return [field_stars(filt), archive], [standard_stars(filt), database]


def standard_stars(filt):
    """[(exposure, stamp, sigma)] of the archive standards near the lens position on WF3."""
    from find_wfpc2_field_stars import wf3
    out = []
    for path in sorted(glob.glob(os.path.join(ws_path, 'data', 'reference_files', 'standard_stars',
                                              f'WFPC2_{filt}', '*.fits'))):
        got = wf3(path)
        if got is None:
            continue
        s = uniform_filter(got[0], 5)
        s[:75] = s[-75:] = s[:, :75] = s[:, -75:] = -np.inf
        y, x = np.unravel_index(s.argmax(), s.shape)
        v, u = np.unravel_index(got[0][y - 3:y + 4, x - 3:x + 4].argmax(), (7, 7))
        y, x = y + v - 3, x + u - 3
        if not (200 < x < 650 and 200 < y < 650):
            continue
        d, e, conc = _cut(got[0], x, y, float(fits.getval(path, 'ATODGAIN')), W_STANDARD)
        # a saturated star, a cosmic ray or a trailed star fails the peak or concentration cut
        if d.max() < PEAK and .55 < conc < .86 and d[rr < 5].sum() > 2500:
            out.append((os.path.basename(path), d, e))
    return out


def _build(stamps):
    return build([s[1:] for s in stamps])


def star_residual(epsf, wing, frames):
    """(residual, variance) of one star about its model on the drizzled grid, in units of the star's
    flux, from its frames. For equal pixels the square drizzle drop (pixfrac 1) is bilinear
    interpolation, so each frame's residual is interpolated to the star's centre and averaged."""
    from lensfoundry import psf_wing
    offs = np.arange(-HALF + 1, HALF)
    U, V = np.meshgrid(offs, offs)
    res, var = [], []
    for d, e in frames:
        def model(q):
            r = np.hypot(xx - q[0], yy - q[1])
            k = map_coordinates(epsf, [50 + OV * (yy - q[1]), 50 + OV * (xx - q[0])], order=3)
            return k / k[r < 5].sum() + psf_wing.light(wing, r), r

        w = np.ones(d.shape)
        p = np.clip(d, 0, None) * (rr < 3)
        q = [(p * xx).sum() / p.sum(), (p * yy).sum() / p.sum()]
        for _ in range(4):
            def misfit(q, full=False):
                k, r = model(q)
                g = (w / e).ravel()
                c = np.linalg.lstsq(np.c_[k.ravel(), np.ones(k.size)] * g[:, None], d.ravel() * g, rcond=None)[0]
                z = c[0] * k + c[1] - d
                return (z, c, k, r) if full else z.ravel() * g
            q = least_squares(misfit, q, x_scale=.1, diff_step=1e-2, max_nfev=8).x
            z, c, k, r = misfit(q, True)
            soft = np.where(r < R_PROTECT, PROTECT, 1)
            w = 1 / np.sqrt(1 + (z / e * soft / 4) ** 2)
        z[(abs(z / e) > 12) & (r > R_PROTECT)] = 0            # cosmic rays, which the drizzle rejects
        noise = e ** 2 - (MODEL_ERR * np.clip(d, 0, None)) ** 2
        total = c[0] * k.sum()
        i, j = np.floor(q[0]), np.floor(q[1])
        a, b = q[0] - i, q[1] - j
        A, N = 0, 0
        for di, wi in ((0, 1 - a), (1, a)):
            for dj, wj in ((0, 1 - b), (1, b)):
                y = np.clip(V + int(j) + dj + HALF, 0, 2 * HALF)
                x = np.clip(U + int(i) + di + HALF, 0, 2 * HALF)
                A, N = A + wi * wj * z[y, x], N + (wi * wj) ** 2 * noise[y, x]
        res.append(A / total)
        var.append(N / total ** 2)
    return np.mean(res, 0), np.mean(var, 0) / len(var)


def error_map(pool, filt, size=71, folds=4):
    """Rms residual of the certain stars about a model built without their field, by radius."""
    from astropy.stats import sigma_clip
    from lensfoundry import psf_wing
    wing = psf_wing.entry('WFPC2', filt)
    field, rest = (sum(g, []) for g in star_groups(filt))
    lenses = sorted({n.split()[0] for n, *_ in field})
    fold = {n: lenses.index(n.split()[0]) % folds for n, *_ in field}
    models = pool.map(_build, [[s for s in field if fold[s[0]] != k] + rest for k in range(folds)], chunksize=1)
    names = sorted(fold)
    got = pool.starmap(star_residual, [(models[fold[n]], wing, [s[1:] for s in field if s[0] == n])
                                       for n in names])
    sq = np.array([r ** 2 - v for r, v in got])
    r = np.hypot(*(np.indices(sq.shape[1:]) - HALF + 1))
    edges = np.array([0, .5, 1.2, 1.7, 2.5, 3.5, 4.5, 6, 7.5])
    level = [np.sqrt(max(np.ma.mean(sigma_clip(sq[:, (r >= a) & (r < b)], sigma=4)), 0))
             for a, b in zip(edges[:-1], edges[1:])]
    c = size // 2
    R = np.hypot(*(np.indices((size, size)) - c))
    out = np.interp(R, [r[(r >= a) & (r < b)].mean() for a, b in zip(edges[:-1], edges[1:])], level)
    # farther out: the field stars and the standards disagree by about 0.3 of the wing
    far = .3 * np.abs(psf_wing.light(wing, R))
    out = np.where(R > edges[-1], far / (1 + wing['flux']), out)
    each = [np.sqrt(max((v).sum(), 0)) for v in sq]
    return out, len(names), np.array(each)


def write_error_maps(pool):
    path = os.path.join(ws_path, 'info', 'overrides', 'psf_model_calibration.json')
    with open(path) as f:
        cal = json.load(f)
    keys = []
    for filt in ('F606W', 'F450W', 'F814W'):
        em, n, each = error_map(pool, filt)
        key = f'WFPC2_{filt}'
        h = fits.Header()
        h['PSFEKEY'] = (key, 'camera_filter')
        h['PSFERR'] = ('model_vs_stars', 'rms star residual, held-out model')
        h['PSFESRC'] = ('calibrated frames', 'build_wfpc2_epsf.py --error-maps')
        h['PSFPXSCL'] = (0.0996, 'pixel scale of the map (arcsec)')
        h['PSFNSTAR'] = (n, 'Gaia stars, lens and archive exposures')
        fits.writeto(os.path.join(ws_path, 'data', 'psf', '_model_error', f'{key}.fits'), em.astype(np.float32),
                     h, overwrite=True)
        frac = float(np.sqrt((em ** 2).sum()))
        cal['model_error'][key] = dict(n_stars=n, err_frac=round(frac, 5))
        keys.append(key)
        print(f'{key}: {n} stars, model error fraction {frac:.4f}; per star median {np.median(each):.4f}, '
              f'16-84% {np.percentile(each, 16):.4f}-{np.percentile(each, 84):.4f}; centre px {em.max():.4f}')
    cal['error_maps_from_frames'] = dict(_note='written by the satellite (build_wfpc2_epsf.py --error-maps); '
                                               'psf_star_check --error-maps leaves these alone', keys=sorted(keys))
    with open(path, 'w') as f:
        json.dump(cal, f, indent=4)


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--workers', type=int, default=10)
    p.add_argument('--error-maps', action='store_true')
    p.add_argument('--filt', choices=['F606W', 'F450W', 'F814W'], help='rebuild one ePSF only')
    a = p.parse_args()
    with Pool(a.workers) as pool:
        if a.error_maps:
            return write_error_maps(pool)
        for filt in (a.filt,) if a.filt else ('F606W', 'F450W', 'F814W'):
            groups = sum(star_groups(filt), [])
            stars = sum(groups, [])
            rng = np.random.default_rng(0)
            draws = [stars]
            for _ in range(N_BOOT):               # whole stars, within each kind
                draw = []
                for g in filter(None, groups):
                    names = sorted({s[0] for s in g})
                    for k in rng.integers(0, len(names), len(names)):
                        draw += [s for s in g if s[0] == names[k]]
                draws.append(draw)
            out = pool.map(_build, draws, chunksize=1)
            base = os.path.join(psf_models._wfpc2_db_cache(filt), f'wf3_{filt.lower()}_epsf')
            for suffix, data in (('', out[0]), ('_ensemble', np.stack(out[1:]))):
                path = f'{base}{suffix}.fits'
                if os.path.exists(path) and fits.getheader(path).get('PSFBUILD') != 'regularised':
                    os.replace(path, f'{base}{suffix}_epsfbuilder.fits')
                h = fits.Header()
                h['PSFBUILD'] = ('regularised', 'scripts/build_wfpc2_epsf.py')
                h['PSFSRC'] = ('field+archive+standards+MAST PSF DB', 'where the stars come from')
                h['NSTARS'] = (len(stars), 'star cutouts used')
                for k, g, c in zip(('NFIELD', 'NARCH', 'NSTAND', 'NDB'), groups,
                                   ('field-star', 'archive-star', 'standard-star', 'database')):
                    h[k] = (len(g), f'{c} cutouts')
                h['PIXSCALE'] = (round(0.0996 / OV, 5), 'ePSF arcsec/pixel')
                if suffix:
                    h['ENSMETH'], h['NMEMBER'] = 'bootstrap', len(out) - 1
                fits.writeto(path, data, h, overwrite=True)
            print(f'{filt}: {" + ".join(str(len(g)) for g in groups)} field, archive, standard and database cutouts, peak scatter over the bootstrap '
                  f'{np.std([o.max() for o in out[1:]]) / out[0].max():.1%} -> {base}.fits')


if __name__ == '__main__':
    main()
