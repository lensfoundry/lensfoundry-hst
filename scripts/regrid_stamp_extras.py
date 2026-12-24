"""Regrid a band's masks and re-reference its positions onto a RE-CUT stamp grid.

Built for the 0.08" WFPC2/WFC3-IR rebuild (2026-12-09): make_stamps re-cuts the sci/noise
stamps at the new scale, but the hand-drawn masks (`<prefix>_mask.fits`,
`<prefix>_mask_arcs.fits`) and the marked positions (`<prefix>_positions.json`) belong to
the OLD grid. This script carries them over:

- Masks: each new pixel's footprint (4 corners through the two stamps' WCS) is mapped back
  to the old grid; the new pixel takes the mask's ACTIVE value if its footprint touches any
  active old pixel (conservative: the masked region can only grow). For the contaminant
  mask the active value is True (masked); for the arc mask (MASKTYPE='ARCS',
  MASKPOL='True=excluded') the active value is False (the arc region -- a new pixel joins
  the arc region if it touches any old arc pixel). PIXSCAX/PIXSCAY are updated to the new
  scale; NARCPX recomputed.
- Positions: reprojected old-stamp -> new-stamp THROUGH SKY COORDINATES
  (make_positions.reproject_positions), which absorbs the stamp-centre shift exactly; the
  per-band file and the lens_positions.json provenance are rewritten.

Run AFTER the stamp re-cut. The pre-regrid masks/positions are not kept in place (the
old tree is in the release zips / the gaussian_backup_2026-12-09 disk copy).

Example:
    python scripts/regrid_stamp_extras.py --sample slacs --lens J0044+0113 --filt f606W \
        --old-stamp <path-to-old-grid stamp sci.fits>
"""
import argparse
import fcntl
import json
import os
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lensfoundry import profile as mast_target_names  # noqa: E402
from lensfoundry.profile import stamp_paths  # noqa: E402
from lensfoundry import info_json, positions_io  # noqa: E402
from lensfoundry.make_masks import grid_record  # noqa: E402
from lensfoundry.make_positions import reproject_positions  # noqa: E402

WS = mast_target_names.ws_path


def regrid_mask(old_mask, old_hdr, new_hdr, active):
    """Conservative overlap regrid: a new pixel is `active` if its footprint touches any
    active old pixel. Pixel (r, c) of a mask IS pixel (r, c) of its stamp, so the stamp
    WCSes carry the whole transform."""
    wo, wn = WCS(old_hdr), WCS(new_hdr)
    ny1, nx1 = new_hdr['NAXIS2'], new_hdr['NAXIS1']
    out = np.full((ny1, nx1), 1.0 - active)
    ii, jj = np.mgrid[0:ny1, 0:nx1]
    # corners of every new pixel, mapped to old-pixel coords
    cs, rs = [], []
    for di, dj in ((-0.5, -0.5), (-0.5, 0.5), (0.5, -0.5), (0.5, 0.5)):
        sky = wn.pixel_to_world(jj + dj, ii + di)
        oc, orr = wo.world_to_pixel(sky)
        cs.append(oc); rs.append(orr)
    c_lo = np.floor(np.min(cs, axis=0)).astype(int)
    c_hi = np.floor(np.max(cs, axis=0)).astype(int)
    r_lo = np.floor(np.min(rs, axis=0)).astype(int)
    r_hi = np.floor(np.max(rs, axis=0)).astype(int)
    act = np.asarray(old_mask) == active
    for i, j in zip(ii.ravel(), jj.ravel()):
        r0, r1 = max(r_lo[i, j], 0), min(r_hi[i, j], old_mask.shape[0] - 1)
        c0, c1 = max(c_lo[i, j], 0), min(c_hi[i, j], old_mask.shape[1] - 1)
        if r0 <= r1 and c0 <= c1 and act[r0:r1 + 1, c0:c1 + 1].any():
            out[i, j] = active
    return out


def stamp_centre(hdr):
    w = WCS(hdr)
    return w.pixel_to_world((hdr['NAXIS1'] - 1) / 2.0, (hdr['NAXIS2'] - 1) / 2.0)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--sample', required=True)
    p.add_argument('--lens', required=True)
    p.add_argument('--filt', required=True)
    p.add_argument('--old-stamp', required=True,
                   help='sci stamp on the OLD grid (the grid the masks/positions belong to)')
    p.add_argument('--note', default='2026-12-09 0.08" rebuild',
                   help='provenance note recorded in the regridded string')
    p.add_argument('--keep-masks', action='store_true',
                   help='same pixel scale and shape, stamp moved by under a pixel: keep the '
                        'mask pixels exactly as drawn (the overlap regrid would grow them)')
    a = p.parse_args()

    band_dir = stamp_paths.band_dir(WS, 'stamps', a.sample, a.lens, a.filt)
    prefix = stamp_paths.find_prefix(band_dir)
    new_sci = stamp_paths.find_stamp(band_dir, prefix, 'sci')
    new_hdr = fits.getheader(new_sci)
    old_hdr = fits.getheader(a.old_stamp)
    new_scale = abs(new_hdr['CD1_1']) * 3600.0

    shift_mas = stamp_centre(old_hdr).separation(stamp_centre(new_hdr)).arcsec * 1000
    print(f'{a.lens} {a.filt}: new grid {new_hdr["NAXIS1"]}x{new_hdr["NAXIS2"]} at '
          f'{new_scale:.4f}"/px; centre shift old->new {shift_mas:.1f} mas')

    # ---- masks ----
    for mask_file, prov_json in ((f'{prefix}_mask.fits', 'lens_masks.json'),
                                 (f'{prefix}_mask_arcs.fits', 'lens_arc_masks.json')):
        path = os.path.join(band_dir, mask_file)
        if not os.path.exists(path):
            continue
        with fits.open(path) as hl:
            old_mask = np.asarray(hl[0].data, dtype=float)
            old_cards = hl[0].header.copy()
        if old_mask.shape != (old_hdr['NAXIS2'], old_hdr['NAXIS1']):
            print(f'  REFUSED {mask_file}: mask shape {old_mask.shape} != old stamp '
                  f'shape {(old_hdr["NAXIS2"], old_hdr["NAXIS1"])} -- is --old-stamp the '
                  f'grid this mask was drawn on?')
            continue
        if a.keep_masks:
            x, y = WCS(new_hdr).world_to_pixel(stamp_centre(old_hdr))
            off = max(abs(x - (new_hdr['NAXIS1'] - 1) / 2), abs(y - (new_hdr['NAXIS2'] - 1) / 2))
            if old_mask.shape != (new_hdr['NAXIS2'], new_hdr['NAXIS1']) or off > 0.75:
                sys.exit(f'--keep-masks: {mask_file} is {old_mask.shape}, stamp moved {off:.2f} px; '
                         f'use the overlap regrid.')
            with fits.open(path, mode='update') as hl:
                hl[0].header.update(WCS(new_hdr).celestial.to_header())
            print(f'  {mask_file}: pixels kept as drawn (stamp moved {off:.2f} px)')
            continue
        arcs = old_cards.get('MASKTYPE') == 'ARCS'
        active = 0.0 if arcs else 1.0
        new_mask = regrid_mask(old_mask, old_hdr, new_hdr, active)
        n_old = int((old_mask == active).sum())
        n_new = int((new_mask == active).sum())
        hdr = fits.Header()
        hdr['PIXSCAY'] = new_scale
        hdr['PIXSCAX'] = new_scale
        hdr['ORIGINY'] = 0.0
        hdr['ORIGINX'] = 0.0
        hdr['EXTNAME'] = 'MASK'
        hdr.update(WCS(new_hdr).celestial.to_header())
        hdr['MASKGRID'] = ('SCI', 'science-stamp WCS (grid regridded onto)')
        if arcs:
            hdr['MASKTYPE'] = 'ARCS'
            hdr['MASKPOL'] = old_cards.get('MASKPOL', 'True=excluded')
            hdr['NARCPX'] = (int((new_mask != 1.0).sum()),
                             'pixels inside the arc region')
        fits.PrimaryHDU(data=new_mask.astype('>f8'), header=hdr).writeto(path,
                                                                         overwrite=True)
        print(f'  {mask_file}: {old_mask.shape} -> {new_mask.shape}, '
              f'{"arc-region" if arcs else "masked"} px {n_old} -> {n_new} '
              f'(conservative overlap)')
        # provenance
        prov_path = os.path.join(WS, 'info', 'provenance', prov_json)
        update = {'pixel_scale_arcsec': round(new_scale, 6),
                  'regridded': f'{old_hdr["NAXIS1"]}px @{abs(old_hdr["CD1_1"])*3600:.4f}" '
                               f'-> {new_hdr["NAXIS1"]}px @{new_scale:.4f}", conservative '
                               f'overlap ({a.note})'}
        if arcs:
            update['n_arc_px'] = int((new_mask != 1.0).sum())
        else:
            update['n_excluded_px'] = n_new
        info_json.update(prov_path, a.sample, a.lens, a.filt, update)

    # ---- positions ----
    pos_path = os.path.join(band_dir, f'{prefix}_positions.json')
    prov_path = os.path.join(WS, 'info', 'provenance', 'lens_positions.json')
    # one lock for the whole read-change-write: two bands regridded at once corrupted this file on 2026-12-24
    lock = open(prov_path + '.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    data = info_json.load(prov_path)
    lens_recs = data.setdefault(a.sample, {}).setdefault(a.lens, {})
    grid = grid_record(new_hdr)
    if os.path.exists(pos_path):
        sets = positions_io.read_sets(pos_path)
        if any(len(s) for s in sets):
            new_sets = [reproject_positions(s, old_hdr, new_hdr) if len(s) else s
                        for s in sets]
            positions_io.write_sets(new_sets, pos_path)
            flat = [tuple(p) for s in new_sets for p in s]
            print(f'  {prefix}_positions.json: {len(flat)} positions in {len(sets)} set(s) '
                  f're-referenced through the WCS (centre moved {shift_mas:.1f} mas)')
            existing = lens_recs.get(a.filt, {})
            existing.update({
                'positions_arcsec': [[round(y, 6), round(x, 6)] for (y, x) in flat],
                'positions_arcsec_by_set': [[[round(y, 6), round(x, 6)] for (y, x) in s]
                                            for s in new_sets]})
            lens_recs[a.filt] = existing
        else:
            print(f'  {prefix}_positions.json: deliberately empty; grid provenance refreshed')
            lens_recs.setdefault(a.filt, {})
    # Always refresh the grid of the band's own record AND of every broadcast_to entry
    # pointing at this band -- including deliberately empty files, whose coordinates need
    # no reprojection but whose grid the staging gate checks (2026-12-15 native campaign).
    lens_recs.setdefault(a.filt, {}).update({
        'pixel_scale_arcsec': round(new_scale, 6),
        'grid': grid,
        'reprojection_shift_mas': round(shift_mas, 2),
        'rereferenced': f'{a.note}: old stamp -> new stamp through sky coords'})
    for rec in lens_recs.values():
        for b in rec.get('broadcast_to', []):
            if b.get('filt') == a.filt:
                b['grid'] = grid
    tmp = f'{prov_path}.{os.getpid()}.tmp'
    with open(tmp, 'w') as f:
        json.dump(data, f, indent=4, sort_keys=True)
    os.replace(tmp, prov_path)
    lock.close()
    print('=== done ===')


if __name__ == '__main__':
    sys.exit(main())
