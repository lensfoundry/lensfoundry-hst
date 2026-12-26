"""Correct the exposure-to-exposure registration of a band before it is drizzled.

MAST's delivered WCSs are trusted by default (`--align mast`), and for most bands they agree to a
few mas. In some they do not: a guide-star re-acquisition, or two visits with different guide
stars, leaves exposures up to 0.6" apart. The drizzled image is then blurred, while the injected
PSF, which renders its stars through the same WCSs, cannot see the error and comes out too sharp.

`info/overrides/frame_registration.json` holds the measured correction of every such exposure:

    {sample: {lens: {band: {"method": ..., "frames": {rootname: {
        "west_mas", "north_mas",      where the delivered WCS puts the lens, minus the truth
        "rot_mrad", "scale_mrad",     field rotation / scale error about the lens
        "crval": [ra, dec]}}}}}}      CRVAL the correction was measured against (degrees)

The zero point is the exposure-weighted mean of the band, so the mosaic's absolute position does
not move. A correction is refused if the frame's WCS is no longer the one it was measured against
(MAST can refit a dataset), if a drizzled frame has no entry, or if it was already applied.
Bands without an entry are untouched. The products carry FRAMEREG=T in the input frames' headers.
"""
import json
import os

import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u
from astropy.io import fits

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    'info', 'overrides', 'frame_registration.json')
CRVAL_TOL_MAS = 2.0


def entry(sample, lens, band, path=PATH):
    if not os.path.isfile(path):
        return None
    with open(path) as f:
        return json.load(f).get(sample, {}).get(lens, {}).get(band)


def _rootname(fname):
    return os.path.basename(fname).split('_')[0]


def correct_header(h, lens_coord, c):
    """Apply one frame's correction to one SCI header, in place."""
    r, k = c['rot_mrad'] / 1e3, c['scale_mrad'] / 1e3
    J = np.array([[1 - k, -r], [r, 1 - k]])          # acts on (East, North)
    cosd = np.cos(lens_coord.dec.rad)
    v = np.array([(h['CRVAL1'] - lens_coord.ra.deg) * cosd, h['CRVAL2'] - lens_coord.dec.deg])
    v = J @ v + np.array([c['west_mas'], -c['north_mas']]) / 3.6e6
    h['CRVAL1'] = float(lens_coord.ra.deg + v[0] / cosd)
    h['CRVAL2'] = float(lens_coord.dec.deg + v[1])
    cd = J @ np.array([[h['CD1_1'], h['CD1_2']], [h['CD2_1'], h['CD2_2']]])
    h['CD1_1'], h['CD1_2'], h['CD2_1'], h['CD2_2'] = (float(x) for x in cd.ravel())
    h['FRAMEREG'] = (True, 'frame registration corrected before drizzle')


def apply(files, sample, lens, band, ref_extver=1, align='mast', path=PATH):
    """Correct `files` (working copies) in place. Returns the number of frames corrected.
    `ref_extver` is the SCI extension whose CRVAL the table records (3 = WFPC2's WF3 chip)."""
    e = entry(sample, lens, band, path)
    if e is None:
        return 0
    if align != 'mast':
        raise SystemExit(f'{lens} {band}: frame_registration.json corrects the delivered WCS; '
                         f'it cannot be combined with --align {align}.')
    from lens_coords import lens_coords
    L = SkyCoord(*lens_coords[lens], unit=(u.hourangle, u.deg))
    missing = sorted({_rootname(f) for f in files} - set(e['frames']))
    if missing:
        raise SystemExit(f'{lens} {band}: no registration entry for {", ".join(missing)}; '
                         f're-measure the band.')
    # check every frame before changing any
    for f in files:
        h = fits.getheader(f, ext=('SCI', ref_extver))
        if h.get('FRAMEREG'):
            raise SystemExit(f'{f}: registration correction already applied.')
        ra, dec = e['frames'][_rootname(f)]['crval']
        d = np.hypot((h['CRVAL1'] - ra) * np.cos(np.radians(dec)), h['CRVAL2'] - dec) * 3.6e6
        if d > CRVAL_TOL_MAS:
            raise SystemExit(f'{f}: delivered WCS moved {d:.1f} mas since the registration was '
                             f'measured; re-measure the band.')
    print(f'\n=== Frame registration: correcting {len(files)} frames ({e["method"]}) ===')
    for f in files:
        c = e['frames'][_rootname(f)]
        with fits.open(f, mode='update') as hdul:
            for ext in hdul:
                if ext.name == 'SCI':
                    correct_header(ext.header, L, c)
        print(f'  {_rootname(f)}: {c["west_mas"]:+.1f} W {c["north_mas"]:+.1f} N mas, '
              f'rot {c["rot_mrad"]:+.2f} mrad')
    return len(files)
