# What's new — the lensfoundry-hst data record

Newest first. This history is mirrored in the description of every version of the
[Zenodo record](https://doi.org/10.5281/zenodo.24052764) (that version's own entry on
top), so the whole story is in one place whichever version you land on.

## Version 4 (in preparation)

**Every PSF is rebuilt, and 36 bands are re-aligned.**

*PSFs.* Each `psf.fits` is now a model of the camera's PSF plus the faint outer light that real stars show and
the model lacks, measured once per camera and filter on field stars and archive standard stars. No kernel has
negative pixels (in v3, 103 full and 51 trimmed ones did). The WFPC2 models are rebuilt on stars confirmed by
Gaia; the old ones were too broad, most of all in F450W. Median change of the kernel's peak from v3:

| camera | filter: change in peak |
|---|---|
| ACS/WFC | F435W -0.5%, F555W -1.9%, F606W +8% (J0217-0513 only), F814W -2.1% |
| WFC3/IR | F160W -3.9% |
| WFC3/UVIS | F438W -8%, F475X -5%, F600LP -11%, F606W +1%, F814W -0.6% |
| WFPC2 | F450W +53%, F606W +9%, F814W -1.3% |

Kernels are now 15 to 21 pixels on a side, so read the size from the file. All error maps (`psf_err.fits`,
`psf_analytic_err.fits`) are remade for the kernels beside them; the v3 WFPC2 and F160W maps were unreliable.

*Alignment.* The exposures of 29 bands did not line up, which blurred their images; they are re-aligned and
re-drizzled. J0728+3835 f606W now uses both visits. Seven more bands were moved to match their lens's other
bands. Images and noise maps of these 36 bands change, except J0232-0408 f606W, where only the coordinates do.
Mask pixels change in six: f438W of J0029+2544, J0755+3445, J0918+5104, J1110+2808 and J2342-0120, and
f450W of J1037+3517.

*F160W pixels without data.* In 22 F160W bands, 2 to 38 pixels near the stamp edge had no data and were `NaN`,
which could break a fit. They now hold 0 in the image and 1e8 in the noise map. All other pixels are unchanged.

J1213+6708 f814W had a kernel that was off-centre and about 35% too peaked; it is replaced.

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
