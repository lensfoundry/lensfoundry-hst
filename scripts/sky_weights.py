"""Drizzle weights from the sky, read noise and dark current only, without the source's own noise.

A pipeline ERR array holds the Poisson noise of the counts each pixel happened to collect. Used as
drizzle weights, it makes a frame that caught less light in a pixel count for more, so images come
out low: 2-9% in lens cores, 0-4% in arcs, 0.1-0.3 sigma in blank sky (DECISIONS.md, *Sky-only
drizzle weights*). `apply` therefore rewrites the ERR arrays of the working copies (never of
data/calibrated/) before the drizzle:

    var = base + sky      in electrons^2, base = ERR^2 - counts = read noise, dark, CTE correction

`base` is a 64-px block median, so it carries no pixel's own counts. A pixel far noisier than that
(a warm pixel) keeps its own value.

The source noise returns after the drizzle. A frame of exposure t and sky variance V (e^2) has
weight w = t^2/V, and a source of S e-/s adds the fraction S t/V to its variance. So the mosaic's

    sigma^2 = sigma_sky^2 (1 + POISSK max(S, 0)),    POISSK = sum(w t/V) / sum(w)

`stamp` writes POISSK (V at the lens) into the products; lensfoundry.make_stamps applies it. WFPC2
has no usable ERR array: drizzle_wfpc2_wf3.py puts the same variance in its IVM files.
"""
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates, median_filter

BLOCK = 64

# LACosmic misses the faint edges of cosmic rays, 100-400 per 40" ACS field. ERR weights hid them (a
# bright pixel got a small weight); sky-only weights show them at 10-40 sigma. So the CR pass also
# compares each frame with the median of the others, with thresholds looser than AstroDrizzle's
# defaults (3.5 3.0, 1.2 0.7), which can clip the core of a galaxy. Do not loosen the scale further:
# at 5.0 3.0 real hits stay in five lens cores (up to 70% extra light in one exposure). The one core it
# clips wrongly has its own `second_cr_scale` in info/overrides/lens_cr_params.json.
SECOND_CR_PASS = dict(median=True, blot=True, driz_cr=True,
                      driz_cr_snr='8.0 5.0', driz_cr_scale='2.0 1.2')
NO_SECOND_PASS = dict(median=False, blot=False, driz_cr=False)

WARM = 0.3           # a pixel's base noise counts as its own above V + WARM V ...
SOURCE_LEAK = 0.2    # ... + this fraction of its source counts (flat field, CTE: up to 0.1 measured)
FLAT_ERROR = 0.01    # ... + (this x counts)^2: ERR's own flat-field term, 0.003 measured. Without it the
                     # core of every star above ~20,000 e-/pixel counts as warm and loses its weight


def clipped_sky(x):
    """Median of `x` after 3-sigma clipping about it."""
    x = x[np.isfinite(x)]
    for _ in range(8):
        m = np.median(x)
        x = x[np.abs(x - m) <= 3 * 1.4826 * np.median(np.abs(x - m))]
    return float(np.median(x))


def block_median(a, ok, n=BLOCK):
    """Smooth map of `a`: medians of n x n blocks over the `ok` pixels, interpolated."""
    ny, nx = a.shape[0] // n, a.shape[1] // n
    grid = np.full((ny, nx), np.nan)
    for j in range(ny):
        for i in range(nx):
            s = np.s_[j * n:(j + 1) * n, i * n:(i + 1) * n]
            v = a[s][ok[s]]
            if v.size > 200:
                grid[j, i] = np.median(v)
    grid = np.where(np.isfinite(grid), grid, np.nanmedian(grid))
    grid = median_filter(grid, 3)
    y, x = np.indices(a.shape)
    return map_coordinates(grid, [(y + 0.5) / n - 0.5, (x + 0.5) / n - 0.5], order=1,
                           mode='nearest').astype(float)


def sky_variance(sci, err, dq):
    """(variance map, sky level), in the units of the inputs, which must be electrons."""
    ok = ((dq == 0) | (dq == 1024)) & np.isfinite(sci) & np.isfinite(err) & (err > 0)
    sky = clipped_sky(sci[ok])
    own = err ** 2 - np.clip(sci, 0, None)
    base = np.clip(block_median(own, ok), 0, None)
    var = base + max(sky, 0.0)
    excess = own - base
    source = np.clip(sci - sky, 0, None)
    warm = excess > WARM * var + SOURCE_LEAK * source + (FLAT_ERROR * source) ** 2
    return np.where(warm, var + excess, var), sky


def apply(files, lens_coord):
    """Rewrite ERR in the working copies `files` (ACS/WFC, WFC3/UVIS, WFC3/IR), in place."""
    print('\n=== Sky-only weights: ERR without source noise ===')
    for f in files:
        with fits.open(f, mode='update') as h:
            t = float(h[0].header['EXPTIME'])
            for s in [x for x in h if x.name == 'SCI']:
                e = h['ERR', s.ver]
                if e.header.get('SKYERR'):
                    raise SystemExit(f'{f}: sky-only weights already applied.')
                rate = str(s.header['BUNIT']).strip().upper().endswith('/S')      # WFC3/IR
                c = t if rate else 1.0
                sci, err = s.data.astype(float) * c, e.data.astype(float) * c
                var, sky = sky_variance(sci, err, h['DQ', s.ver].data)
                good = np.isfinite(err) & (err > 0)
                e.data = np.where(good, np.sqrt(var) / c, e.data).astype(np.float32)
                e.header['SKYERR'] = (True, 'sky, read and dark noise only (sky_weights.py)')
                x, y = (float(v) for v in WCS(s.header, h).world_to_pixel_values(
                    lens_coord.ra.deg, lens_coord.dec.deg))
                ny, nx = var.shape
                if 0 <= x < nx and 0 <= y < ny:
                    j, i = int(y), int(x)
                    v = float(np.median(var[max(0, j - 32):j + 32, max(0, i - 32):i + 32]))
                    h[0].header['SKYVAR'] = (v, 'e^2, ERR^2 at the lens without source noise')
                    print(f'  {f}: sky {sky:.1f} e, variance at the lens {v:.1f} e^2')


def poisson_factor(t, var, gain=1.0):
    """POISSK from the frames' exposures (s) and sky variances at the lens. `gain` (e-/unit)
    converts when both are in data units instead of electrons (WFPC2, DN)."""
    t, var = np.asarray(t, float), np.asarray(var, float)
    w = t ** 2 / var
    return float(np.sum(w * t / (np.asarray(gain, float) * var)) / np.sum(w))


def second_cr_pass(wht_type, n_frames, scale=None):
    """AstroDrizzle's median/blot/driz_cr settings for the LACosmic-masked CR pass."""
    if wht_type != 'SKY' or n_frames < 2:
        return NO_SECOND_PASS
    return dict(SECOND_CR_PASS, driz_cr_scale=scale or SECOND_CR_PASS['driz_cr_scale'])


def frames_poisson_factor(files):
    """POISSK of the frames `apply` prepared; frames that miss the lens do not count."""
    h = [fits.getheader(f) for f in files]
    h = [x for x in h if 'SKYVAR' in x]
    if not h:
        raise SystemExit('sky-only weights: no frame covers the lens.')
    return poisson_factor([x['EXPTIME'] for x in h], [x['SKYVAR'] for x in h])


def stamp(products, poissk):
    for f in products:
        with fits.open(f, mode='update') as h:
            h[0].header['WHTMODEL'] = ('SKY', 'weights hold no source noise (sky_weights.py)')
            h[0].header['POISSK'] = (poissk, 'var = K^2/WHT (1 + POISSK max(SCI, 0))')
