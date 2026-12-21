# What's new — the lensfoundry-hst data record

Newest first. This history is mirrored in the description of every version of the
[Zenodo record](https://doi.org/10.5281/zenodo.24052764) (that version's own entry on
top), so the whole story is in one place whichever version you land on.

## Version 3 (2026-12-22)

**The WFPC2 and WFC3/IR products are re-reduced at the detectors' native pixel scales.**
A post-release review of v1/v2 found pixel-scale moiré (aliasing) in the WFPC2 stamps,
produced by resampling the undersampled WFPC2 detectors onto a 0.05″ output grid; the
patterns were strongest near bright centres and could bias lens models — particularly
for images lying close to the deflector. WFPC2 is now drizzled at its native 0.0996″
pixel scale and WFC3/IR (F160W) at its native 0.1283″ (square kernel, pixfrac 1.0),
which removes the moiré; masks and positions were carried onto the new grids and
re-reviewed by hand, and the noise maps were re-measured on the native products. The
ACS/WFC and WFC3/UVIS products are unchanged (0.05″/px).

New products: `stamp<S>_noise_acf.fits` — the blank-sky noise-correlation kernel per
stamp (the shape companion to the scalar `NOISECOR`, for fits that model the correlated
drizzle noise) — and the colour-index maps now ship in the archives. Category moves
(10 lenses): J1636+4707, J1436-0000, J1621+3931, J1106+5228, J1313+4615, J1719+2939 and
J1153+4612 prime → complex; J0819+4534 and J1330-0148 → limited; J2347-0005 limited →
complex. J0841+3824 moves to a per-lens 30″ stamp (its disk envelope overflows 20″).

## Version 2 (2026-12-01)

The PSFs were re-vetted and partly re-made: a uniform noise backstop in the kernel
wings, every analytic/empirical hybrid kernel replaced by its pure injected-model
kernel, the median-stack kernels rebuilt from one final healthy donor pool, the PSF
error maps completed, and a closing audit of all 303 products passed. Science images,
noise maps, masks and positions are unchanged from v1, with one exception: SLACS
J1432+6317 moves from a 12″ to a 20″ modelling stamp (its late-type spiral deflector's
disk overflows the old frame), so its stamps, masks and positions are the new 20″ set,
centred identically to v1's.

## Version 1 (2026-11-26)

The initial release: 163 lenses (303 bands) from SLACS, SWELLS, BELLS GALLERY, BELLS
and the SL2S samples, reduced from HST archive imaging to ready-to-model stamps with
per-pixel noise maps, PSFs and hand-drawn contaminant masks, and hand-marked image
positions wherever they are secure.
