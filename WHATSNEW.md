# What's new — the lensfoundry-hst data record

Newest first. This history is mirrored in the description of every version of the
[Zenodo record](https://doi.org/10.5281/zenodo.24052764) (that version's own entry on
top), so the whole story is in one place whichever version you land on.

## Version 4 (2026-12-26)

**Every image and noise map is re-drizzled with better weights, every PSF is rebuilt, and the alignment of 65 bands is
corrected.** The lenses, bands and pixel scales are the same as in v3. Use the v4 files together: do not combine v4
images with v3 PSFs, noise maps, masks or positions, or carry over offsets between bands fitted on earlier versions.

*Images and noise maps.* Until v3 the weights used to combine exposures included each pixel's own source noise, which
made images slightly too faint wherever there is light. The weights now hold only sky, read noise and dark. Median
change of the flux within 0.3" of the lens centre: ACS +1 to +4%, WFC3/UVIS +2 to +4%, WFPC2 +2 to +5%, F160W +7 to +8%.
Blank sky rises by 0.1 to 0.3 of the noise per pixel, which matters most where the lens is faint, as in F438W. The noise
maps still include the source noise. Their correction factors (`NOISECOR`, now 1.05 to 1.35) are measured again in every
band, all with one method. Median change of the noise: ACS +1 to -2%, F160W +1 to +2%, WFPC2 0 to -4%, WFC3/UVIS -1 to
-5%, UVIS F814W -6 to -8%. Cosmic rays are removed more completely.

*PSFs.* Each `psf.fits` is now a model of the camera's PSF plus the faint outer light that real stars show and
the model lacks, measured once per camera and filter on field stars and archive standard stars. No kernel has
negative pixels (in v3, 103 full and 52 trimmed ones did). The WFPC2 models are rebuilt on stars confirmed by
Gaia; the old ones were too broad, most of all in F450W. Median change of the kernel's peak from v3:

| camera | filter: change in peak |
|---|---|
| ACS/WFC | F435W -0.3%, F555W -2.0%, F606W +8% (J0217-0513 only), F814W -2.1% |
| WFC3/IR | F160W -4.0% |
| WFC3/UVIS | F438W -7%, F475X -5%, F600LP -11%, F606W +1%, F814W -0.6% |
| WFPC2 | F450W +53%, F606W +9%, F814W -1.3% |

Kernels are now 15 to 21 pixels on a side, so read the size from the file. All error maps (`psf_err.fits`,
`psf_analytic_err.fits`) are remade for the kernels beside them; the v3 WFPC2 and F160W maps were unreliable.
J1213+6708 f814W had a kernel that was off-centre and about 35% too peaked; it is replaced.

*Alignment of the exposures.* The exposures of 29 bands did not line up, which blurred their images; they are re-aligned
before the re-drizzle. J0728+3835 f606W now uses both visits, and J0912+0029 f555W four exposures instead of five.

*Alignment between bands.* 43 bands are moved to match their lens's other bands. The largest offsets were J1306+0600
f606W_visit2 (0.44″), J0755+3445 f438W (0.33″), J1406+5226 f606W (0.30″), J0029+2544 f438W
(0.27″) and J0904-0059 f606W (0.24″). J2141-0001 f450W is now placed by its
star and galaxy light. The typical offset is now 0.006″. All moves are in
`info/provenance/lens_field_ties.json`, with the reasons in `DECISIONS.md`, both in the software repository.

*Centring.* All bands of J1719+2939, J1306+0600, J1636+4707, J1614+4522, J1436-0000, J0157-0056 and J2302-0840 are cut
again so that the lens sits at the stamp centre. It was up to 0.22″ off.

*Masks and positions.* Masks follow the image wherever it moved, and positions copied from another band are corrected.
Mask pixels differ from v3 in the seven re-centred lenses and in f438W of J0029+2544, J0755+3445, J0918+5104, J1110+2808
and J2342-0120, f606W of J0904-0059, J1359+5535 and J1406+5226, J1037+3517 f450W and J0029-0055 f160W. The J1451-0239 masks are
redrawn to cover flux left by bad columns, and the marks of J0216-0813 are adjusted. Elsewhere the mask pixels are unchanged.

*Sky level (new).* Each `stamp<S>_sci.fits` header now gives the blank-sky level around the lens (`SKYLEV`), its error
(`SKYLEVER`) and a flag (`SKYFLAG`), measured on the full mosaic beyond the lens's halo, 20" to 65" from it (30" to 65" in
F160W). **It is not subtracted from the image.** A 12" stamp cannot show it, because galaxy light reaches the edge of more
than half of them. In units of the noise per pixel the typical level is -0.2 in F160W, -0.1 in WFPC2 and within 0.03 of zero in
ACS and WFC3/UVIS, with errors of 0.04 to 0.08. Use it as a prior on a sky term in a fit, not as an exact value. In 35 bands
the background is not flat around the lens (`SKYFLAG = 1`): do not use the level there.

*F160W pixels without data.* In 22 F160W bands, 2 to 38 pixels near the stamp edge had no data and were `NaN`,
which could break a fit. They now hold 0 in the image and 1e8 in the noise map.

*Least certain.* The alignment of J0820+4847 f450W (possibly 0.035″ off) and J1358+5459 f606W, and the PSF of
J1143-0144 f814W, whose field stars are about 5% wider than the kernel.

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
