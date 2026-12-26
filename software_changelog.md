# Software changelog — lensfoundry-hst

The philosophical changes per release, newest first — the design decisions and what they
mean for the products, not every line that changed. The git history and the GitHub
releases carry the detail; the per-lens and per-instrument decisions live in
`DECISIONS.md`, and the data record's own history is `WHATSNEW.md`.

## v4.0.0 (2026-12-25)

**The products are re-made; the major version follows the data record (v4).** Images, noise maps and PSFs all change, so
results from v3 files do not carry over. `WHATSNEW.md` has the changes per product.

**Drizzle weights hold only sky, read noise and dark.** Weights that include a pixel's own source noise favour exposures
that fluctuated low, and make bright regions too faint. The source noise is now added back when the noise map is made.

**One PSF route for every band.** Each kernel is a library model injected into the exposures and drizzled like the data,
plus an outer wing measured once per camera and filter. Star stacks of single fields are no longer shipped: their wings
were mostly noise. UVIS models follow each exposure's focus, and WFPC2 models are fitted to stars confirmed by Gaia.
Error maps are always remade with the kernel they describe.

**Alignment is measured, not assumed.** The delivered pointing is checked between the exposures of a band
(`frame_registration.json`) and between the bands of a lens (`lens_field_ties.json`), with field sources and the lens's own
light. A re-drizzle drops the ties between bands, so `align_field_sources.py` must run again after one.

**Stamps are centred on the lens to about 0.1″ in every band**, with a measured `stamp_center` in the
roster where the brightest-pixel rule is not good enough on the coarse grids.

**The sky left in each image is measured and recorded, not subtracted** (`measure_sky_level.py`). It is taken from the mosaic
beyond the lens's halo, with an error that reflects how uneven the background is.

Needs core v1.3.0. With an older core the noise maps would lack source noise.

## v3.0.1 (2026-12-23)

**Repin to core v1.2.1 — PSF kernels centred to their sub-pixel phase.** The core fixed
two centring defects (see the core changelog): sub-pixel ePSF sampling in
`make_psf.oversampled_to_kernel`, and the FK5→ICRS raw-pixel render in
`make_psf_inject.inject_frame`. Four kernels were affected and rebuilt in place:
J1213+6708 f814W (0.39 → 0.14 px), J1143-0144 f814W (0.40 → 0.08 px), J0217-0513
f606W/f814W (0.19/0.18 → 0.11 px); all 303 kernels now centred ≤0.16 px. Products on
disk carry the rebuilds; the records landed in PR #20.

## v3.0.0 (2026-12-22)

**The WFPC2 and WFC3/IR production re-drizzles move to the detectors' native pixel
scales** (WFPC2 0.0996″, F160W 0.1283″/px, square kernel, pixfrac 1.0) — a MAJOR bump:
the new grids are a breaking change for consumers of the products, and it keeps the
software and data record major versions aligned (both v3). The matched-model
fits on the moiré pilot showed that every oversampled grid carries a resampling
checkerboard in bright cores that can steer a pixelized source fit — on a lens with an
image near the core it can choose the wrong mass model. Masks and positions were carried
onto the new grids and re-reviewed; the noise maps were re-measured; the noise-ACF
kernels ship as products; the GUI stack is de-pyauto'd via the core. Ten lenses changed
category in the wake of the re-review; J0841+3824 moved to a per-lens 30″ stamp.

(v2.0.2 exists only as a CITATION.cff bump — a repin of core v1.1.0; it was never
tagged, satellite repins ride the data-version train.)

## v2.0.1 (2026-12-06)

Repin of core v1.0.1 — the lazy-import fixes (two crashes, two silently degraded PSF
routes).

## v2.0.0 (2026-12-02)

**The core split.** The 19 shared modules left `scripts/` for the `lensfoundry` core
package — the GUI stack, the PSF machinery, the stamp and noise tools — imported as
`lensfoundry.*`; the repo keeps the HST-specific scripts and the data layers.

## v1.0.0 (2026-11-27)

The first public release of the pipeline: the reduction of the six samples from MAST
imaging to ready-to-model stamps, with the products living in the Zenodo data record
and the repo carrying the code, the hand-made products and the documentation.
