# DECISIONS.md

The product-level decisions and investigation records for this repo: per-lens verdicts,
dated audits and their measurements, roster and reduction choices. `AGENTS.md` is the
operational reference (commands, layout, mechanisms, traps); look here when a question is
about a specific lens or about *why* a product looks the way it does. The same rule holds
as in `AGENTS.md`: verdicts and their numbers are recorded here so they are not
re-litigated without new evidence. Section references of the form *Section name* point at
`AGENTS.md` unless they name a section of this file (§ *…*).

## Cosmic-ray relax-radius fixes (`info/overrides/lens_cr_params.json`)

The first three entries (J1420+6019 f814W, J1538+5817 f606W, J2302-0840 f606W) predate the
mechanism's name. The next five were **added 2026-11-16 onwards after arc knots were found
eaten into zero-weight holes**: **swells J0841+3824 f606W** (within 3.0″) and **dinos
J0959+0206 f606W** (within 2.5″);
both re-drizzled and verified clean (see § *Mask verdicts* → J0841+3824 for the full story and the
tied-stamp/frame-WCS measurement trap), **slacs J0808+4706 f606W** (within 2.5″, added
2026-12-18): the bright southern arc knot was DQ-4096-flagged at its core in all 4 frames,
eating the knot in both the superseded 0.05″ product (noise 7.3× sky at the knot) and the
native re-drizzle (4.6×, S/N 12 with a central dimple). Re-drizzled with the relax, re-tied
(0.036″) and re-cut on the identical grid: knot restored to a clean compact peak (S/N 34,
noise 2.0× sky = its Poisson level), no residual >8σ pixels in the relax zone, patch-median
corr factor 1.19 within 0.10 of the band value so no override. Figure:
`diagnostics/cr_defects/J0808+4706_f606W_relax_fix_2026-12-18.png`. And **slacs
J1330-0148 f606W** (within 2.0″, added 2026-12-19): LACosmic flagged the same sky position
~1″ south of the old position-0 mark in all 4 WF3 frames (8/12/13/14 px, coincident to
0.02–0.3″) over a consistent ~100-DN bump, down-weighting it in both the 0.05″ and native
drizzles (weight 61k vs ~700k nearby; a high-noise blob in the stamp noise map). Re-drizzled
with the relax and re-cut on the identical grid: weight restored (224k), blob noise back to
its Poisson level (2.1× sky), pos0's genuine CR in ua1l0303m still properly rejected.
Figures: `diagnostics/J1330-0148_f606W_relax_fix_2026-12-19.png`,
`diagnostics/J1330-0148_blob_frames_CR_2026-12-19.png`. And **slacs J1204+0358 f606W**
(within 2.5″, added 2026-12-22): the southern arc knot (r ≈ 1.5″ ≈ 1.15 θ_E) sits under
genuine CRs — a 718/438-DN spike in u9qc8801m and an 846/1196-DN track in u9qc8804m — and
LACosmic at the defaults flagged the spikes AND the surrounding real knot (17 px in
u9qc8801m, 18 in u9qc8804m, and 9 px of completely clean arc in u9qc8802m, which has no CR
there at all), leaving ~1 of 4 frames' weight at the knot (WHT 72k vs ~400k; a high-noise
blob and S/N dimple in the stamp). The relaxed pass flags only the true spikes and releases
every real knot pixel in all three frames (verified before running). Re-drizzled and
re-cut on the identical grid: knot restored to a clean compact peak (S/N 37.5 vs 27.3),
core noise back to its Poisson level (2.2×10⁻³ vs 4.1×10⁻³; the remaining elevation over
the 1.7×10⁻³ surroundings is the knot's own flux), no |S/N|>5 residuals in the relax zone,
fresh patch-median corr factor 1.12 within 0.10 of the applied band factor 1.1 — the old
native stamp had also been carrying a stale corr factor 1.01. PSF (injection), err map and
noise-ACF kernel rebuilt. Figure: `diagnostics/J1204+0358_crrelax_fix_2026-12-22.png`.

## Output pixel scale decisions

- **WFPC2 drizzles at NATIVE scale, square kernel, pixfrac 1.0 (production decision
  2026-12-15).** The 2026-12-08 gaussian-kernel rebuild and the 2026-12-09 0.08″ option
  were superseded by the matched-model fits: every oversampled grid (0.05″/0.08″/0.09″,
  square or gaussian) leaves a non-integer-period resampling checkerboard in steep cores
  that a pixelized source-plane fit can buy χ² against (J0044+0113 turned to a high-shear
  mode on every resampled stack; J0157-0056 moved off its ACS reference). On the native
  grid the same undersampling sits at the input-pixel period, where the forward model —
  evaluated on the same pixels and convolved with a PSF on the same grid — represents it
  as ordinary sampling. Native was never worse in the five-lens tests and was the only
  stack that kept J0044 out of the wrong mode. The raw pattern metric ranks native worst
  because it does not credit that a 1-px-period alias is absorbable by the model; the
  fits are the verdict. ACS and WFC3/UVIS stay `square` at native scale. **WFC3/IR
  followed on 2026-12-18: F160W drizzles at NATIVE 0.1283″, square kernel, pixfrac
  1.0.** Its own variant fits (canonical 0.06″/gaussian vs 0.08″ vs native, square and
  gaussian; J0728+3835, J0819+4534, J0903+4116, J1023+4230) found no oversampled grid
  beating native — the 0.06″ oversampled F160W had the same moiré class as WFPC2 had —
  and native matched the ACS references at least as well as every resampled stack. All
  24 F160W bands were re-drizzled from the calibrated frames (the one WFC3/IR tie,
  J0217-0513 f160W→f475X, re-derived and re-applied), stamps re-cut, masks/positions
  regridded, injected PSFs + err maps + noise-ACF kernels rebuilt at the native grid
  (kernel FWHM ~1.90 px), and the noise-correction factor re-measured: WFC3/IR f160W
  1.10 (n=24, range 1.035–1.295; was the instrument-wide default 1.0). The
  pre-campaign 0.06″ products are backed up on the external disk. Stamps are re-cut
  pinned to the previous centre (`--center-from` the saved pre-native stamp) and
  masks/positions are regridded through the WCS (`scripts/regrid_stamp_extras.py`),

## Stamp grid incidents

### The 2026-12-12 noise-stamp grid repair (FK5/ICRS)

AstroDrizzle's WFPC2 `_wht` header carries `RADESYS=FK5` while the `_sci` header is ICRS,
and `make_stamps` used to cut the weight map with `WCS(wht_hdr)`: the tens-of-mas FK5/ICRS
frame bias shifted the `Cutout2D` position enough to flip the noise slice by a whole pixel
on about half the pre-2026-12-09 cuts (found via the J0044 0.08″ pilot, 2026-12-09; the
code fix is to cut the wht with the SCIENCE WCS). A full-tree audit
(`diagnostics/moire_2026-12-08/noise_wcs_offset_audit_2026-12-12.json`) classified every
one of the 108 affected stamps — **all WFPC2/WF3, no ACS/UVIS/IR product is affected** —
as bias + integer flip: 58 with a real 1-px noise-array misalignment (the noise slice
rolled), 50 WCS-only (arrays aligned, FK5-biased noise header). All 108 (+ 8 with <0.1 px
bias) were repaired in place by `scripts/fix_noise_stamp_grid.py`: the 58 rolled onto the
science grid (the exposed edge row/column set to the 1e8 sentinel; a clean re-cut from the
parent wht mosaic would refill it but is not required for correctness), all 108+8 restamped
with the science WCS, NOISFIX/NOISROLL provenance cards added, and the 58 QC PNGs
regenerated. Post-repair audit: worst sci/noise WCS offset over all 318 stamp pairs is
0.00000 px, and the σ²↔SCI lag correlation peaks at (0,0) on the data-checked cases. The
alignment claim now has a regression test: any sci/noise pair must agree to <0.01 px.

### The 2026-12-08 re-tie grid shift (masks/positions regridded 2026-12-12)

The 2026-12-08 batch re-cut (`--center-from` copies saved in
`diagnostics/moire_2026-12-08/old_stamps/`, after re-tying) preserved the stamp CENTRE on
the sky but — as `--center-from`'s own help warns — not the GRID: where the re-tie moved
the mosaic CRVAL, the cut window landed whole pixels away on the mosaic, so the sci/noise
content shifted while the masks (no WCS of their own, pixel-indexed) and positions stayed
pinned to the old grid. A shift scan of all 45 saved old stamps against the current
products found 21 bands with integer grid shifts of 1–8 px (J1719+2939 f606W the reported
case, +3 in x; the f160W re-cuts differ beyond a roll, so a roll is never used).
`scripts/regrid_stamp_extras.py --old-stamp <saved stamp> --note '2026-12-08 re-tie grid
shift'` repaired all 21 in place: masks regridded by conservative WCS footprint overlap
(active region only grows), positions re-referenced through sky coordinates (centre moves
0–35 mas), arc masks likewise (J1636+4707 f606W), deliberately empty positions untouched,
provenance JSONs updated, positions overlays and dataset subplots rebuilt. Verified on
J1719: the f606W and f814W marks project to the same sky features (≲0.5 px). Lesson: after
any `--center-from` re-cut, check CRPIX/CRVAL (not only the centre) before trusting the
masks beside it — the analysis-side staging gate checks mask SHAPE only, which cannot
catch a grid shift.

**Follow-up (2026-12-12): the gate blind spot is closed on the reduction side.** New
contaminant and arc masks carry the science stamp's celestial WCS in their own header
(`MASKGRID='SCI'`; core `make_masks.stamp_grid_cards` / `write_mask_fits`, and
`make_arc_masks.write_arc_mask`), and new positions records in
`info/provenance/lens_positions.json` carry a `grid` record (shape, pixel scale, CRPIX,
CRVAL, stamp-centre RA/Dec; core `make_masks.grid_record`). All 385 existing mask FITS were
backfilled with their stamp's WCS and all 194 positions records with `grid` by
`scripts/backfill_grid_provenance.py` (idempotent; refuses a mask whose shape does not
match its stamp — that is the regrid case, not a WCS-stamp case). Verified: every mask's
WCS reproduces its science stamp's to 0.000000 px at the corners. A staging gate can now
compare the mask's WCS against the science stamp's, and the positions' `grid` against the
current stamp, instead of trusting shape alone. **Same day, second gap closed:** the bands
that only ever received the positions BROADCAST had no grid of their own (76 such bands);
`broadcast_to` entries now carry `grid` too (`make_positions.process_lens` for new marks;
backfilled for all 292 existing entries), so every positions file on disk resolves to a
verified grid. The backfill surfaced a provenance bug in `regrid_stamp_extras.py`:
`info_json.update` replaces the whole record under a key, so regridding a lens's MARKED
band had destroyed that record's `n_positions`/`broadcast_to`/display metadata (4 lenses:
J0819+4534, J1251-0208, J1306+0600, J1636+4707) — the script now merges, and the four
records were restored from git with their re-referenced positions kept. J2141-0001's f450W

## Mask verdicts

**Per-lens verdicts.** The detail is in each band's `note` / `edited` / `CORRECTION` keys in
`info/provenance/lens_masks.json`; what a modeller needs to know:

*SLACS*
- **J1451-0239**: the f814W mask was pulled back off lensed image A (masked pixels within
  2.0″ of the deflector and 0.5″ of image A cleared, 2026-09-04). **The f555W mask is
  provisional**: where its boundary belongs is a judgement call, so refit with the mask varied
  before quoting anything sensitive to it, and check it against image A's centroid.
- **J1020+1122**: the large masks (~47% of the f814W stamp) are the right SIZE — two large
  galaxies contaminate the right side of the frame. The BOUNDARY is uncertain in every band,
  f160W most: each band was drawn fresh and they exclude 67.9 / 53.4 / 66.1 arcsec²
  (f814W / f606W / f160W). Treat as provisional; refit with the mask varied.
- **J1016+3859** (`slacs`): the compact red object at 3.68″ (A) and the object at 3.94″
  (B, sky NW) are **weakly sheared background galaxies, not lensed images** — no
  counter-images, and A is redder than the deflector while B is bluer, so they cannot be two
  images of one source. Both are masked (B in f606W only; add it to f814W if that mask is
  redrawn). The real lensed features are faint f606W knots at r = 1.4–1.8″ (θ_E 1.09″).
- **J1538+5817** (`slacs`, f606W only): a ring at θ_E ≈ 1.0″, cleared by the mask. Two
  marginal features outside it, C1 (col 136, row 143; r = 1.44″) and C2 (col 117, row 161;
  r = 2.08″), are unresolved (deflector spiral arm vs lensed emission) and left unmasked.
- **J1416+5136** (`slacs`): θ_E 1.37″. Whether the two bright objects at 2.2″ and 2.6″
  (1.6–1.9 θ_E, no counter-images) and the faint bridge between them are extended source
  emission is **open** — fit with them included and excluded. Keep any mask outside ~1.6″.
- **J1213+6708 f814W**: the faint arc at r = 1.85″ (1.30 θ_E, peak 13σ, tangential, not
  mirror-symmetric) is real; a counter-image candidate sits at 0.68 θ_E on the opposite side.
- **J1134+6027** (`slacs`), **J1251-0208** (`swells`) f606W: both masks are clear of the ring. J1251's
  deflector is a **spiral**; the two-armed structure at r = 3.3–4.3″ is left unmasked, so its
  light model has to cope with spiral structure.
- **J0841+3824** (`swells`): two eastern features checked, both reading as **deflector
  light, not the lensed source** (measured 2026-11-16; colours are background-subtracted,
  PSF-matched F606W/F814W in F_λ, with the known NW arc knots ~1.5″ NW at 0.33–0.48 as the
  source's colour): (a) the inner E lane along the disk major axis (dE ≈ 0.5–1.3″,
  |dN| ≲ 0.2″, fading at ~θ_E) reads 0.81–0.85 ≈ the bulge (0.90) — the bar/inner disk;
  (b) the NNE–SSW **ridge at dE ≈ 3.2–4.3″ (r = 3.4–4.5″ = 2.4–3.2 θ_E)** reads 0.965 with
  strong F160W (F160W/F814W 0.37, vs the arc knot's 0.08) — an inner edge of the eastern
  spiral arm, far outside the Einstein radius. **The ridge was masked anyway (2026-11-16, in
  both bands) — he does not trust it as arm light.** (a) and the spiral arms stay unmasked,
  the lens-light model has to cope. The **SW compact object at dE −1.2″, dN −4.8″
  (r = 4.9″ = 3.5 θ_E) is NOT lensed either**: round and unsheared, solidly detected in
  F160W (S/N 10.7, F160W/F814W ≈ 0.38 vs the source's 0.08) — an ordinary compact galaxy;
  no SDSS redshift. Masked in f606W; **its f814W mask should add it** (it is a real
  interloper, not a CR artefact — its f606W core is intact: smooth peaked profile, centre
  noise 1.18× sky; the CR-eaten look nearby is the diagonal removed-CR noise ridges grazing
  its southern tail, and the dark patches at dN ≈ −3.3″ appear in both bands, so they are
  dust lanes, not LACosmic craters). Figures:
  `diagnostics/feature_vetting/J0841+3824_east_sector_2026-11-16.png`,
  `..._east_line2_2026-11-16.png`, `..._SW_feature_2026-11-16.png`,
  `..._SW_f606W_detail_2026-11-16.png`.
- **J0841+3824's NW knot chain IS the lensed arc (2026-11-16).** What looked like a "knot
  pair" NW of the core resolves into a chain of 5 tangential peaks in f814W at
  (dE, dN) ≈ (−1.3, +1.3) → (−2.2, +0.6), r = 1.76–2.26″ = 1.25–1.6 θ_E, S/N 11–15 per
  peak, also detected in f606W (S/N 7–9) and **invisible in f160W** above the disk envelope
  (no peak > 3σ) — blue (F606W/F814W 0.33–0.48 vs bulge 0.90), IR-faint, tangential, at the
  right radius: the SWELLS I "curved lensed feature ~1.5″ NW" that Bolton+2008 modelled.
  The SE mirror region is quiet. **The knot cores WERE eaten by LACosmic
  (settled 2026-11-16 after a long wrong turn):** a ~10-px blob of DQ 4096 flags sits at the
  knot peaks in every frame, and where all frames are flagged at one sky position the
  drizzle writes an exact-zero-weight hole (noise sentinel) — knot1's peak was a 2-px hole
  with knots 1–2 in a 7–9×-sky moat. **My earlier "DQ clean" check was a coordinate trap,
  now documented:** the stamp/mosaics are astrometrically TIED but the frames are not, so
  mapping a stamp position through the frame WCS lands ~the tie offset away (0.76″ = 7.6 WF3
  px here) — off the flags. The frames must be checked through the UNTIED product's WCS.
  pixfrac 0.9 does NOT fix it (the scratch "fix" was the same trap on a different lattice).
  **Fixed with the relax-radius mechanism: `lens_cr_params.json` J0841+3824 f606W = sigclip
  10 / objlim 12 within 3.0″** (the J1420+6019 precedent), re-drizzled 2026-11-16: knots now
  S/N 15–21 with Poisson-normal noise, knot1 flux +18% (0.0205 vs 0.0174), no hole. J0959+0206
  f606W (dinos) had the same thing — 2 px at 1.17 θ_E, LACosmic-flagged in all 3 frames —
  same fix (2.5″ radius): the ring hole is gone (S/N 0.1 → 6.1). **The repo-wide "1e8
  sentinel" pixels are this phenomenon** — LACosmic eating a compact source on a bright
  background in every frame; the other cases are off-arc or inside contaminant masks.
  Figure: `diagnostics/cr_defects/J0841_J0959_lacosmic_fix_2026-11-16.png`. **The two f606W mask circles on the knots (2026-11-16) should be pulled
  back — they mask the lens arc in f606W; f814W correctly leaves them clear.**
  Figure: `diagnostics/feature_vetting/J0841+3824_NW_knots_2026-11-16.png`.
- **J1032+5322 (`swells`) is NOT multi-galaxy (checked 2026-11-16).** The brightest object
  beyond the deflector is a red compact galaxy at (dE +1.62″, dN −1.98″, r = 2.56″ =
  2.5 θ_E) carrying **0.65%** of the deflector's f814W light (F606W/F814W 0.94,
  F160W/F814W 0.63 — bulge-red); everything else detected is ≤0.5% at ≥11″ (~11 θ_E).
  No second deflector — mask the red object as a contaminant (not currently in either
  f814W mask), no category change. **Object B at (dE −1.23″, dN −1.33″, r = 1.8″ = 1.75
  θ_E) is the SOURCE galaxy's main body, not a lens-plane galaxy** (2026-11-16, on closer
  inspection): resolved and extended (σ = 0.17″ = 4× the PSF σ, b/a 0.75, PA 34° ≠ disk's 49°),
  the bluest extended thing in the field (F606W/F814W 1.13, F160W/F814W 0.27 vs disk
  0.92/0.43–0.56), unambiguously blue in Brewer+2012 Fig. 2's colour composite, where it is
  the clumpy blue blob at the disk's SW end — SWELLS I: "the lensed source is blue and has a
  complex morphology, likely a spiral with a redder bulge". Singly imaged (no counter-image
  at its radius; B + the 0.53″ inner knot fail the SIS pair test, radii 1.84 + 0.53 =
  1.13 × 2θ_E). **Keep B unmasked as singly-imaged source light; the marked outer position
  sits on B and should be re-checked** (a singly-imaged blob has no pair to converge with).
  Brewer's single-SIE+shear fit (b = 1.06″, F450W) worked without a second mass — the
  potential is the main deflector's. The C/D peaks at r = 1.06–1.07″ on the disk read
  disk-red (0.95–1.07), probably the disk's bright edges, not images. **The arc is faint in
  our bands by construction**: at z_s = 0.329 the redshifted 4000 Å break sits at ~5300 Å,
  between F450W and F606W, so the source pops only blueward of F606W — Brewer fitted F450W
  (GO-11978 WFPC2 F450W exists for this lens on MAST but is not reduced here; adding it is
  the way to see the arc/counter-image cleanly, as for J1103+5322's F450W).
  **Positions removed 2026-11-16:** the marked pair was B + the inner knot, but B is
  singly imaged so the pair has nothing to converge with; the files and the
  `lens_positions.json` record are deleted and the lens will be re-offered by the positions
  sweep (re-mark the multiply-imaged arc, or decide empty). The lens stays a strong lens
  because the part of the extended source that crosses the caustic is multiply imaged
  (SWELLS I: "images and counter-images are clearly visible"; Brewer's b = 1.06″ model);
  B is the part outside the caustic.
  Figure: `diagnostics/feature_vetting/J1032+5322_objectB_2026-11-16.png` and
  `..._objects_2026-11-16.png` (labelled A/B/C/D).
- **J1037+3517 (`swells`): two nuclei inside the ring — a merger, flagged by the papers
  (2026-11-16).** SWELLS I: "a second peak in red surface brightness indicates either a
  merger in process or a multi-galaxy lens... possible 2nd (compact red) lens galaxy at
  1.1″ to N"; Brewer+2012 **excluded it from lens modelling** as too complex ("involving a
  merger") — hence no θ_E in the catalogue. Measured on the 20″ stamps: the second peak sits
  at (dE +0.48″, dN +1.03″) = 1.14″ NNE, compact, red (F606W/F814W 0.99, F450W/F814W 0.44 —
  as red as the main bulge), 2.05% of the deflector's 2″-aperture light; the blue arc
  (F450W/F814W up to 1.8) wraps at r ≈ 1.6–2.4″ N/NE, **outside** the second nucleus — so the
  arc encloses both masses and the potential needs a second component. No other group member
  in the stamp (only source >20σ is the deflector complex). **Category `multi_galaxy`
  (2026-11-16), keeping the 20″ stamps** (a 30″ group frame buys nothing at 1.1″
  separation; the group light-centroid is ~0.02″ from the main nucleus, so no recentring).
  The 3″ SDSS fibre covers both nuclei, so the z_l = 0.122 spectrum is blended.
- **J1403+0006** (`slacs`, f606W only): **the close neighbour is UNMASKED since 2026-11-01**
  (its whole mask component cleared, 3431 → 1042 px; `MASKEDIT`/`MASKEDDT`/`MASKEDPX` header
  cards). Its Legacy Survey photo-z (0.47–0.55) matches z_s = 0.473, so it may be source-plane
  light; at 1.96 θ_E it is singly imaged, so the fit must treat it as single-image source light or
  model it. The 2026-09-21 mask (inner edge 1.00″ with the neighbour's 1σ isophote added) is in
  git history. Inside 1.2″ the residuals are 3.2× the photon noise (galaxy-model-limited), so
  whether an arc is present cannot be settled from this data.

*SLACS additions (review 2026-11-01)*, measured on an isophote-subtracted stamp (colour as
F606W/F814W relative to the deflector; SIS pair test = radii summing to 2θ_E, ~180° apart).
GUI (col, row) on the 12″ stamp. Sheets: `diagnostics/feature_vetting/review_2026-11-01/`.
- **J1029+6115**: the companion 3.7″ N holds 14% of the light (shear ~0.03), so single. But
  θ_E ≈ 0.5″ on an SIS (σ 228 km/s, z_s only 0.251) and Auger had no model, so the marked
  positions at 1.38″/1.85″ were unlikely to be images: positions deliberately empty (2026-11-01).
- **J1644+2625 is NOT a double source plane.** For z_l = 0.137 a source at any z beyond 0.61
  raises θ_E by ≤ 23%, so the blue tangential features at 2.1–2.5 θ_E are singly imaged,
  weakly sheared background galaxies (no counter-images), and unlike the arc in colour (1.3–1.5
  vs 0.79); no redshift is available for them. The marked pair is consistent. The compact
  object masked at (57, 60) in F606W is in the primary visit only (local S/N 11.7; −2.3 in the
  second visit, 0.9 in F814W), so it is a CR residual or transient, not a galaxy: F814W needs
  nothing there.
- **J1719+2939**: the source is three blue (1.6–2.4) tangential knots on the ring, (92, 122),
  (141, 132), (122, 145), at 0.97–1.09 θ_E.
- **J0819+4534**: the image pair is (125, 95) at 1.5 θ_E + (116, 128) at 0.5 θ_E (189° apart,
  radii sum = 2θ_E). The blue object left of the deflector (85, 103) is at 2.2 θ_E, singly
  imaged, and a different colour from the arc (2.4 vs 3.75): mask it.
- **J0959+4416 / J1330-0148**: the bright pairs at 1.9–3.2 θ_E are satellites/contaminants (radii
  far too large to pair, deflector colour on J0959): mask them.
- **J1318-0313**: four blue tangential images at 0.9–1.3 θ_E (ring/quad): (93, 110), (114, 147),
  (160, 112), (151, 90).
- **J1313+0506**: Brewer+2012 θ_E = 0.53 ± 0.23″ (entered in `lens_einstein_radii.json`), so the object left of the core (1.12″,
  2.1 θ_E) is not multiply imaged; the likelier pair is (127, 116) + (110, 121) at 0.43″/0.46″.
- **J1032+5322**: the top-right object (141, 93) is the lensed image (pairs with the inner one,
  174° apart). **J1313+4615**: the marked arc + counter-image are a consistent SIS pair.
- **J1403+0006**: the neighbour (1.96 θ_E) is not a multiple image, but its photo-z matches z_s,
  and an unmasked feature sits at (116, 142), 1.38 θ_E; its mask was lifted on 2026-11-01.
- **J2321-0939**: the closest masked object, a compact knot at 1.59 θ_E (103, 167), is 0.4″ from
  an unmasked tangential feature at 1.31 θ_E: possibly an arc knot (single band, no colour test).
- **J0808+4706 F160W is usable**: the diffraction spike's mask starts 3.84″ from the lens, and
  the star's halo shows no gradient across the lens.
- **J0157-0056**: the blue object at 2.7 θ_E, (80, 102), is part of the clumpy extended source
  and stays unmasked, as singly imaged source light.
- **J1636+4707**: the two "objects" at 3.84″ flagged in the scan were the edge of the isophote
  model (same radius on opposite sides), not sources: nothing to mask. A real unmarked feature
  sits at (120, 149) on f606W, 1.38 θ_E, detected in both bands (local S/N 18 in f606W, 24 in
  f160W at (99, 125)). With the blue knot at (121, 105), 0.67 θ_E, it forms an SIS double (176°
  apart, radii summing to 1.02 × 2θ_E, both far bluer than the deflector). The two positions
  marked 2026-09 sit on no detected feature (local S/N 3.9 and 3.0). The tangential feature at
  (140, 110) on the ring has a −5σ mirror, so it is probably galaxy-model residual.
  Figure: `diagnostics/feature_vetting/review_2026-11-01/J1636+4707_positions.png`.

*GALLERY* — all 15 F606W masks were audited against Shu+2016's published SIE models
(2026-09-15): no lensed image is masked and every S/N > 4 detection out to 6″ beyond the
predicted image radii is masked.
- **J2342-0120**: the mask was pulled back to 0.5″ from the NE ring knot; the red object at
  r = 1.88″ (col 140, row 198) stays masked.
- **J1116+0915**: the object at r = 1.35″ (col 158, row 184) is a contaminant and is masked;
  the demagnified counter-image at r = 0.50″ (col 150, row 163) is kept clear — its flux is
  the model's magnification-ratio constraint.
- **J0918+5104**: the object at col 185, row 106 (r = 2.25″) is the quad's **fourth image**,
  not a cosmic ray. The diffuse patch at col 163–170, row 92–100 is real but of unknown nature
  and left unmasked: mask it only if the source reconstruction cannot produce it. On this lens
  the galaxy model, not the data, is the limit (a single-PA MGE leaves a ~10σ dipole).

*SL2S* — reviewed against Sonnenfeld+2013 and Sheu+2025 θ_E (2026-10-14). (col, row)
positions here are on the current grids; see *SL2S samples → Re-centred* for lenses whose
stamps moved.
- **J0217-0513 is a DOUBLE SOURCE PLANE lens** (Tu+2009): the masked chain at r = 2.4–2.6″ is
  an image of a second source at z ~ 2.9. The mask is right for a single-plane model and must
  be lifted for a double-plane fit. R2 is masked. Q4 is lensed light kept out of the
  contaminant mask, so a lens-light or isophote fit must exclude it via the arc mask.
- **J0904-0059 f475X**: the edge sits 0.31″ off the arc-end knot; the faint tail running into
  the masked patch belongs to the contaminant.
- **J0226-0420**: the object right of the lens at 1.5 θ_E is a contaminant (2.3× redder than
  the arc/counter-image pair, round, no counter-image).
- **J1406+5226**: the knot just outside the arc (col 183, row 144; r = 1.65″) is a
  **foreground object** (SL2S III Sect. 4.1); its light is masked. Its mass is not (ceiling
  θ_E ≈ 0.15″): test an SIS fixed at that position. The "inner blob" at col 141.5, row 150.6
  is the deflector's core.
- **J2203+0205**: the object at col 216, row 164 is a contaminant (4.3× redder than the arc).
  The unresolved point source at 0.73″ (Sheu+2025's "interloper") is masked as a ~0.3″ disc;
  test any mass it has with an SIS at col 168, row 161. The knot at 0.41″ (col 155, row 162)
  matches the arc's colour and is a counter-image candidate, kept clear.
- **J2221+0115**: arcs at ~1.1″ (south) and ~1.8″ (north), all unmasked (Sheu+2025 needed a
  second source-light component, as for J0232-0408).
- **J1402+5505** (`sl2s`): a double at 0.96″ + 1.47″; the masked string at 1.7–2.1 θ_E
  can only be imaged once by an SIS, so masking it loses no constraint. **J1401+5544**: outer
  arc ~2.6″ (upper-left) and inner counter-arc ~1.3″ (lower-right) around θ_E 2.03″.
- **J0225-0454** (`sl2s`): the object at col 74, row 97 is the arc's **counter-image** and
  is unmasked. **J2213-0009**: the round object at 2.3 θ_E is a contaminant.
- The other `sl2s` masks sit ≥ 1.2–1.5 θ_E from the lens with nothing
  lensed masked.

*BELLS* — θ_E from Brownstein+2012 Table 5; its Table 4 and Fig. 5 identify the images, which
is what settles "source or contaminant?" on these lenses.
- **J1601+2138**: the bright compact object at 1.38″ is the lensed source (counter-image
  ~0.34″ opposite).
- **J0747+4448**: the spike mask is adequate; its two nearby galaxies (2.4 and 3.7 θ_E) are
  masked.
- **DESI fibres sit on lensed images**, which must stay unmasked: J1215 (2.1″, z = 1.297) and
  J1352 (z = 1.036 at E −2.24″, N −1.17″: the unmasked arc near col 165, row 97).
- Only two papers re-model these HST data lens by lens: Tan+2024 (19 of the 24; its Table A2
  lists which lenses got a line-of-sight foreground mask) and Du+2026 (all 24, elliptical
  broken power law; no per-lens parameters). J1159-0007: keep Brownstein's z_L 0.5793 over the
  DR9 redshift (the source's emission lines).

**Removed lenses — the single-deflector rule.** The downstream modelling needs one deflector,
so a lens whose companion needs its own mass, or whose mask reaches θ_E, is removed with all
its data: BELLS J1337+3620 and J1349+3612 (same-z companions at 5.24″ and 3.9″ carrying
35–80% of the deflector's light; 2026-10-14), BELLS J1542+1629 (the mask over its neighbouring
elliptical reaches 1.08″, past θ_E = 1.04″; 2026-10-22), and SL2S J0213-0743 (a z = 0.016
elliptical 10.7″ away that SL2S III models with its own SIE; 2026-10-14). The other SL2S
removals are under *SL2S samples*.

**What the lens model has to handle** (a mask can only remove pixels): a sky-gradient term,
large residual shears on BELLS, candidate extra masses for J2203+0205 and J1406+5226,
J0217-0513's double source plane, second source components (J2221+0115, J0232-0408),
flattened lens light, and lensed light in isophote fits.

**Method lessons from the review, each of which once produced a wrong call:**
- **Check the image before flagging a large mask** — `n_excluded_px` alone is not evidence of
  a bad one (J1020+1122). Conversely, on any lens whose mask reaches inward past ~2 θ_E,
  measure the distance from the mask to each lensed image, not just how the stamp looks.
- **Tangential elongation alone does not make an arc.** Colour as a *ratio against the
  deflector's own* (raw cross-band flux is meaningless here; see *F606W `BUNIT`*) plus a
  counter-image search is the cheap test, and two images of one source must share a colour.
- **`radial_median_subtract` is a finding aid** that manufactures features at a bright
  neighbour's azimuth and a quadrupole on any elliptical; fit an elliptical model before
  believing anything it shows inside ~2 θ_E.
- **A real arc is positive on one side and ~0 opposite, never negative.** A ring of constant
  radius that reads negative across the lens is a centring dipole.
- **The per-exposure test settles cosmic-ray questions outright**: a CR is in exactly one
  input frame, so measure the same aperture in each `flc` against a blank-sky control.
- **Centre on the catalogue position, not the brightest smoothed peak** — a brighter
  neighbour hijacks the peak (gallery J0201+3228, J0742+3341, J0755+3445).
- **SL2S: centre on the reddest band, never on F475X**, where the lensed images can outshine
  the deflector (a peak search locked onto the arc on J0904-0059 and J1406+5226). F475X-only
  lenses carry `stamp_box: 20` in `lens_samples.json` for the same reason. **F606W colour
  tests are weak on SL2S** (WFPC2 blurs ~1″ arcs into the deflector).
- **Read the paper's per-lens notes before inferring image pairs from geometry**, and register
  the bands before measuring colours or centres (J1406+5226's "double" was a coincidence
  measured through a misregistered band).
- **A `lensfoundry.make_masks --force` redraw REPLACES the band's `lens_masks.json` record**, so a
  hand-added `note`/`edited` key is lost. Re-add it after any redraw.
- **An isophote model's outer edge fakes objects.** Beyond the outermost fitted isophote the
  model is zero, so the residual shows the raw envelope as a bright ellipse; features found there
  (J1636+4707 at 3.84″, J1644+2625's edge blobs) were all this. Re-measure any candidate against
  a local background (0.15–0.2″ core minus a 0.4–0.8″ annulus) on the raw image.
- **An object in one visit only is a transient or CR residual, not a missing mask.** Before
  calling a band's mask incomplete, map the other band's mask component through sky coordinates
  and measure every band and visit: J1644+2625's (57, 60) is S/N 11.7 in one F606W visit, −2.3 in
  the other and 0.9 in F814W.
- **A position click that snaps by ~`--search-box-size` px climbed the deflector gradient**;
  check that each marked position sits on a detected feature (J1636+4707's did not).

## θ_E reference values and detection lessons

| J1538+5817 | **1.00″** | ring measured at 1.00″ — exact |
| J1100+5329 | **1.52″** | images at 1.50/1.63″ — 2% |
| J1016+3859 | **1.09″** | 1.35″ inferred from shear — 24% high |
| J1251-0208 | **0.84″** | blue arc knots at 1.22″ — 45% high |
| J1403+0006 | **0.83″** | no arc found; masked companion at 1.77″ = **2.1×θ_E** |
| J1416+5136 | **1.37″** | no arc found; two objects at 2.2/2.6″ = **1.6–1.9×θ_E** |
| J1134+6027 | **1.10″** | no arc found; the N/S pair at 2.00/3.79″ |

**This is the cheapest way to settle "is that bright thing the lensed source?"** — on the last
three it confirmed, independently of colour or counter-image searches, that the eye-catching
objects sit well outside θ_E. Two cautions: an *extended* source arcs outside θ_E (J1251 at
1.45×), so treat θ_E as a floor not an exact locus; and a σ-based SIS estimate is a poor
substitute where the table has no row — **measured over all 89 rows with a θ_E, θ_E/θ_SIS has median
1.11 with a 16–84% range of 0.84–1.40** (worst: J1110+3649 0.25, J1100+5329 2.63), so the SIS runs ~10% low *on average* and is useless per-lens.

**Two ways of looking that have each produced a WRONG mask verdict here — check against them
before recommending anything.**
- **An integrated-aperture S/N invents sources that are not there.** Summing
  `flux/sqrt(sum(noise^2))` over a ~100-pixel aperture turns a faint positive background
  residual into a confident-looking detection: a phantom "counter-image" at J1403+0006 PA300
  (integrated S/N 35.9, actual **peak S/N 1.9**, zero pixels above S/N 4) and another at
  J1251-0208 PA240 (integrated 11.5–12.8, **peak 3.0**). **Judge a detection on per-pixel S/N
  and the count of connected pixels above threshold**, never on an aperture sum alone; quote
  the peak alongside any integrated number.
- **Compact-source detection is structurally blind to a diffuse arc.** A `S/N > 4` per-pixel
  cut with a 3x3 opening finds knots and misses low-surface-brightness lensed emission
  entirely. At J1416+5136 that produced "no ring anywhere" — when smoothing the
  deflector-subtracted image to 0.3″ reveals a coherent ridge over **~220 degrees of
  azimuth**, fitting a circle centred **0.58″ from the deflector** (compare J1100+5329's
  neighbour galaxy at **4.13″**, which really was unlensed), with the diffuse light **9%
  bluer than the deflector** once the bright knots are excluded. **Before concluding a lens
  has no arc, smooth and look for extended structure**, and fit the ridge curvature — an arc
  curves about the deflector, a tidal bridge or neighbour does not. Beware the converse:
  heavy smoothing of an imperfectly subtracted galaxy makes coherent residuals of its own, so
  confirm with colour and with a better galaxy model.

## Positions

**2026-11-25 positions re-pass with the all-bands GUI (outcomes, all verified by measurement):**
J1143-0144 marked (f555W double, 0.46/1.39 θ_E, 180° apart, both blue, same colour);
J1402+6321 marked (quad, all 0.97–1.08 θ_E, all blue); J2321-0939 marked (3 ring knots,
0.93–1.06 θ_E); J1403+0006 marked (double: N knot PA +10° r=1.25 θ_E + SSE knot PA +164°
r=1.41 θ_E; an inner mark at 0.56 θ_E was dropped — inside 1.2″ the data are
galaxy-model-limited); J1614+4522 marked (the 2026-11-01 "undetected counter-image" IS there
in f160W: pair at 0.61/1.48 θ_E, 186° apart, both blue, same colour). **J1319+1504 flipped
completely: the "red satellite" is the SOURCE galaxy** — tangentially sheared (within 2–7° of
perfect in both bands), its near edge's SIS mirror lands on the marked counter-image (m1), and
the counter-image is a real thin tangential arc in f606W (|e| = 0.69, 74° from radial). The
satellite's mask was LIFTED (it's the main image of the source — the J1403+0006 precedent);
positions marked on the counter-arc + the near edge. Still `limited` (no source redshift).
**Staying empty with measured reasons:** J1016+3859 (the one real blue knot at 1.29 θ_E has
its counter-site reading red/envelope; the symmetric bumps at ~1.08″ are deflector-coloured
isophote structure; the f160W "cross" is the diffraction spikes, which psf.fits carries and
the PSF-convolved lens light models — do not mask spikes), J1134+6027 (mask verified clear of
the ring; nothing at θ_E in either band), J1250-0135 (marks sat on spiral-arm knots; single
band, no colour test; the 2026-11-01 verdict stands — its W-SW secondary-galaxy complex at
r ≈ 2.1–2.3″ is now masked), J1029+6115. J1718+6424 stays empty (multi_galaxy).

## Arc detection

**The band astrometry is FINE — a measurement that says otherwise is nearly always the
estimator.** An earlier claim here that WFPC2 f606W sat up to 0.11″ off ACS f814W came from a
flux-weighted centroid that walks onto the blue arc, run on PSF-matched frames. Cross-matched
field sources (the only check the deflector cannot bias) give a median vector offset of
0.002–0.026″. `lensfoundry.detect_arcs` records the band offset (`band_offset_px`) and flags anything
over 0.8 px for `align_wfpc2_to_acs.py` rather than shifting pixels itself; fitting a shift
by minimising the colour residual was tried and is worse than useless. Check any astrometry
claim against field sources, never against a PSF-matched frame.

**What WAS broken was the PSF kernels — an x/y swap, fixed 2026-09-15, all PSF products
regenerated 2026-09-16.** `photutils.centroid_com` returns **(x, y), column first**; four
sites unpacked it `(y, x)` and recentred by the transposed offset (residual `dy ≈ −dx`, up to
1.73 px). **Convolving with an off-centre kernel translates the image**, so any fit that used
the old kernels was shifted by up to 0.085″, differently per band. After the fix the median
kernel offset was 0.26 px, max 0.68 px, none >1 px — recorded then as "the measurement floor
for an undersampled PSF", **which it was not: it was the +0.25 px shift that block-summing an
oversample-2 ePSF puts on every kernel** (a 2×2 block of samples has no centre sample), found
on 2026-11-03 (*The 2026-11-03 PSF audit*). Masks were not affected. **When a recentring step looks right but its product is not
centred, check the coordinate order first** — and test with an asymmetric input; a symmetric
PSF cannot catch a transposition.

**A proposal can flip on a ~1% PSF change (J0029-0055, found 2026-11-02).** The 2026-09-16
run proposed two components on J0029-0055 (536 px, core dipole 0.75); from the 2026-09-30 PSF
rebuild its F814W kernel (6 stars after the saturation gate) proposes nothing (dipole 1.61) —
with the stamps byte-identical — and substituting the median of the 37 other SLACS ACS F814W
empirical kernels brings the old result back (529 px, dipole 0.81). The two kernels differ by
1.3% (L2), about the kernel's own bootstrap error (1.0%): neither is shown wrong. The
components were marginal (mirror −1.8 against the −2σ cut), so the dipole change tipped them.
**Treat a lens's proposal as fragile when its mirror values sit near the cut, and draw the
arcs by hand there.**

## PSF investigations

### The 2026-11-17/18 blob-fix campaign and the F450W width scale

**The 2026-11-17/18 campaign and its three follow-up fixes.** 163 of the 165-product union
(117 WFPC2 PSF-DB + 106 blobbed) was rebuilt overnight; the width scale was re-derived on
the clean ePSF and **moved: WFPC2 F606W 0.8758 → 0.9448** (n=23, 16–84% 0.88–1.00; the
clumps had dragged the old fit ~8% narrow), WFPC2 F814W 0.9993 → 0.9445 (n=2); every other
pool was restored untouched. Verification then caught two things the campaign itself could
not: (a) **blobs tethered to the core by a ≥1e-3 bridge that leaves the trim window** — the
full kernels were clean but the crop cut the bridge, so the backstop now runs **again on the
trimmed crop** (11 kernels); (b) **one super-giant star can set the flux floor** and kill
every other real star — J1411+5651 kept 1 of 111 gate-passing stars because its brightest is
~20× the second; the floor now uses the median of the top 5 when ≥5 candidates pass (J1411
rebuilt with 25 stars). J0232-0408 f475X is genuinely star-poor (2 stars; its bright
candidates all shape-fail as compact galaxies) and got `make_psf_median.py` from 26 clean
donors. **Final state: all 303 kernels carry zero detached blobs ≥4px at 1e-3 of peak.**
**The WFPC2 F450W width scale is 0.80** (2026-11-18, re-derived): the n=1 gate
value 0.7207 was re-derived at S/N≥20 → 2 stars (0.721/0.883 → 0.80), and it is genuinely
larger than F606W/F814W (0.9448/0.9445) because the F450W DB ePSF is built from only **39
stars** — its azimuthal wing is ~2× the F606W ePSF wing relative to peak at r=2–7 native px,
where the 94–131-star builds sit close to physical (few-star builds leave noisy, elevated
wings; a 39-star subsample test on the F606W stars confirmed small builds do not converge to
the physical wing). The bulk of all seven checked stars (S/N 7–164) reads 0.62–0.83,
consistent. All 10 F450W kernels rebuilt with it; re-derive again if more F450W fields with stars ever arrive.

### The 2026-11-03 PSF audit (ported from the JWST repo; scratch tests in `diagnostics/psf_closure/`)

The JWST repo's PSF audit of 2026-10-30/31 (its AGENTS.md *PSF*, findings 1–5; commits
5f17ea7..8c53421) was re-measured here on 2026-11-03 before anything was ported, on ACS/WFC
(J0737+3216, J1451-0239, J1631+1854 F814W), WFC3/UVIS (J0849-0412 F475X, J1405+5243 F600LP)
and WFC3/IR (J0728+3835 F160W), with four tests: a noiseless synthetic closure of the repo's
own `build_epsf` (`closure_synth.py`); **twins**, the model injected at every selected
star's own sky position into the staged science frames and drizzled with the science weights
(`twin_test.py`: real vs twin shape at the same phase and weights, a closure ePSF built from
the twins, the WHT at the star cores, the annulus levels; `WHT_TYPE=EXP` repeats it with
uniform weights); and the **extended-source test** (`galaxy_test.py`, the JWST
`lens_light_test.py`): a Sérsic (n = 4, R_e = 0.5″, q = 0.8) rendered through the model ePSF
on each frame's detector grid, drizzled as the science, then fitted on the output grid as
PyAutoLens would (8× oversampled Sérsic ⊗ kernel; amplitude, R_e, n free; noise at the real
lens core's S/N) with each candidate kernel. Results and verdicts, per finding:

1. **Block-summing an ePSF double-integrates it — AGREES, fixed.** A photutils ePSF's
   samples are already pixel-integrated, so the image-scale kernel is the ePSF point-sampled
   every `oversample`-th sample; summing 2×2 blocks integrates over the pixel again AND, a
   block of two samples having no centre, shifts the kernel by +0.25 px in both axes.
   Synthetic closure with the repo's own build (truth = pixel-integrated Moffat): block-summed
   ACS peak −12.5%, radial FWHM +15%, EE(1 px) −0.029, offset +0.25/+0.25 px (UVIS −12% /
   +13%; IR −5% / +4%; WFPC2 −4% / +4%); point-sampled: every metric within 1%, offset
   < 0.01 px. The 0.25 px is the "0.26 px median kernel offset" the 2026-09-15 note took for
   a measurement floor. `oversampled_to_kernel(integrated=True)` now point-samples (the
   `integrated=False` block sum stays for a raw optical PSF; none is used here).
2. **Compact galaxies pass the star gate — AGREES, fixed** (see *Star selection*: gate at
   the model's FWHM × 1.2).
3. **The model's width needs calibrating against the stars** — JWST-specific in form (STPSF's
   charge-diffusion placeholder). Here the models are themselves ePSFs: real/twin width at
   the same phase and weights is **1.007 (ACS focus-diverse), 0.994 (ACS STDPSF F814W, 25
   stars), 1.03–1.06 (UVIS, through the F467M proxy), 1.067 (F160W STDPSF)**. ACS needs
   nothing; **F160W's STDPSF is 6–7% narrower than its stars** (the "model-vs-truth" the
   calibrated error maps already carry) and a blur calibration like JWST's would close it —
   NOT done; UVIS F475X/F600LP have no model of their own (the nearest-pivot proxies
  F467M/F621M exist since 2026-11-25 but are fallback-grade — the bands stay empirical).
4. **A star-built kernel is not the PSF a faint, extended source sees — AGREES, and it is the
   reason the model is now canonical.** Bright stars' cores carry ERR weights **100–1000×
   below the sky's** (WHT core/annulus 0.001–0.02 at the stars against 0.05 at an ACS lens
   core and 0.6 at a faint UVIS one) that differ frame to frame with sub-pixel phase, so the
   resample takes a star's core from the frames where it is sharpest, and the ePSF registers
   the phases on top. Against the injected grid mean (the model on the lens's own frames and
   sky weights): the closure ePSF, point-sampled, has its **peak +12–16% (ACS), +11% (UVIS),
   +21% (F160W)** too high; drizzled with uniform (EXP) weights instead, F160W agrees to
   1–7% and ACS flips to −13%. The extended-source test settles which kernel to ship: the
   injected grid mean recovers R_e 0.50–0.51″ and n 4.0–4.1 on every band (ACS ×2, UVIS,
   F160W); the shipped block-summed ePSF fits 2–4× worse on ACS (χ²/px 11.8 vs 2.9; 250 vs 72
   on F160W) with R_e 0.42–0.45; a point-sampled ePSF built from the same model (closure)
   is unbiased in R_e (0.49–0.53) but fits 1.5–2.4× worse; the real-star ePSFs give R_e
   0.36–0.58 depending on the field (model-vs-star mismatch adds to it). The old block sum
   and the ERR-weight sharpening partly cancelled, which is why the shipped kernels' widths
   looked right. **The grid mean, not one star:** on F160W single injected stars read 2.9–3.4
   px radial FWHM by phase; the mean is the extended-source PSF, and the scatter is now an
   error term. **What the JWST design cannot tell:** the galaxy truth is rendered through the
   same model, so the test is blind to the model's own errors — HST's model ePSFs are ~0.6″
   wide and carry no wing beyond it (real ACS stars have 7–8% of their flux outside 5 px that
   the model lacks, EE(5 px) 0.85 vs 0.92), and F160W's STDPSF is 7% narrow. Those are what
   the empirical check and the `calibrated_vs_empirical` error maps are for.
5. **The pedestal subtraction removed real wing — AGREES, fixed** (see *Pedestal
   subtraction*: 4% of the flux on ACS F814W, 9% on F160W).

### J1420+6019 f814W's error map checked against its core (2026-12-19)

**J1420+6019 f814W's error map checked against its core (2026-12-19)** — a modelling-side
query: its fit's core residual reads 6–14× below the folded map (`convolve(I², σ_K²)`),
raising "is the map overestimated (few/faint bootstrap stars)?". Verdict: **no, and the
lens is not anomalous**. The map is not a bootstrap; its core peak (4.5% of kernel peak)
is the quadrature of two real measurements — the sub-pixel phase scatter of the injection
grid (3.5%) and the pooled model_vs_stars map (2.9%), wing 0.6% — and J1420's
`psf_err_frac` 0.0146 sits mid-range for ACS F814W (0.011–0.015). The position- and
phase-matched twin star check (10 stars) shows real/twin width ratios 1.003–1.043
(median 1.013) — a true core mismatch of ~2–3% of peak, so the map is only mildly
conservative (~1.7× in sigma). The much larger map-vs-fit gap is the lens-light model
absorbing the smooth (Sérsic-degenerate) component of the PSF mismatch — expected, and
the reason the PSF-error-folded noise (`PSFERRAP`) stays out of the standard products.
The `empirical_check` stack reading ~10% narrower than the kernel (1.95 vs 2.16 px FWHM,
band-wide) is the documented ERR-weight ePSF-core artefact, not a kernel error.

### The 2026-11-04/05 rebuild campaign and 2026-11-09 follow-ups

**The rebuild (run manually; nothing below was run through the agent except the three smoke bands and the
F160W calibration).** In this order, per sample where noted:
1. Mosaics the PSF build needs. ACS F814W/F555W and gallery UVIS want a no-CR pass for the
   ePSF (LACosmic eats star cores; the wing is unaffected, so the no-CR pass improves the
   check and the core comparison, not the shipped wing): for the 40 SLACS F814W bands whose
   `data/drizzled` holds only the CR pass, re-drizzle with the move-aside method
   (`mv` the `*_cr_*` products out, `drizzle_acs_wfc.py --lens L --filt f814W --no-cr
   --nocrrej`, `mv` back — never `--no-cr` in place, the script `rmtree`s its output dir).
   F555W (16 lenses) and gallery (15 lenses) have no mosaics and no calibrated files on
   disk: `drizzle_acs_wfc.py --lens L --filt f555W --nocrrej` per lens, and
   `bash scripts/run_gallery_uvis_all.sh gallery` (idempotent, downloads from MAST).
   **Amended 2026-11-04 (disk constraints) — f555W and gallery go NO-CR-ONLY.** The
   downloads of 2026-11-04 were re-run as `drizzle_acs_wfc.py --lens L --filt f555W --no-cr
   --nocrrej` and `drizzle_wfc3_uvis.py --lens L --filt <F> --no-cr --nocrrej`, so those
   bands' `data/drizzled` holds ONLY the `*_nocrrej_*` products (any CR passes made earlier
   that day were rmtree'd with the output dir; none are preserved). That is sound for a
   PSF-only rebuild — no PSF step reads the CR mosaic — but it means those mosaics can no
   longer re-cut their stamps without a fresh CR-pass drizzle. The 40 SLACS F814W top-ups
   are UNCHANGED: the move-aside method preserves their CR passes, which the tracked
   f814W/f814W stamps' grids still refer to. Also 2026-11-04: `*_single_*` and
   `*_skymatch_mask*` intermediates (~77 GB) were deleted from `data/drizzle_files/`; no
   pipeline or PSF step reads them, and any re-drizzle regenerates them.
2. Star checks and the width calibration, once per camera+filter (the F160W one is done):
   `bash scripts/run_psf_star_check_all.sh <sample>` for every sample, then
   `lensfoundry.psf_star_check --calibrate`, re-run the bands of any camera+filter whose residual is
   not a few mas, `--calibrate` again, then `lensfoundry.psf_star_check --error-maps`.
3. The kernels: `bash scripts/run_psf_all.sh <sample>` for each of the six samples (~250
   bands at 1–5 min each: the injection drizzle dominates). Then
   `uv run python scripts/make_psf_median.py --lens J1358+5459 --filt f600LP --sample sl2s`
   (J0830+5116 f814W no longer uses a donor, § *Frame registration*.)
4. Error maps: `uv run python scripts/make_psf_err_injected.py` (all samples).
5. Downstream: `lensfoundry.make_dataset_subplots --sample S --force` and `make_psf_mosaics.py
   --sample S` per sample, `make_manifest.py`; commit the tracked `psf.fits` / `psf_err.fits`,
   `info/provenance/lens_psf*.json`, the calibration JSON, the mosaics and the manifest.

Two more things the port fixed on the way: the focus-diverse ePSF cache is now integrity-
checked (`psf_models.acs_fd_grid`; two concurrent runs and a dropped connection left four
truncated grids that `psf_retriever` reused, which sent a lens silently to STDPSF), and —
superseded 2026-11-12, see the injection section's `untied_science_wcs` bullet — a tied
band's injection grid was put on the science lattice (`science_lattice_wcs`), which
miscut every tied band's kernel by its tie.

**What the rebuild changed (done 2026-11-04/05, this branch):** every empirical product
moved to the injected model with the ePSF as its check (ACS F814W, F555W, F160W, gallery
UVIS, J0217-0513 ACS F606W) except WFC3/UVIS F475X/F600LP (no model; they stay empirical,
point-sampled with the new pedestal); every model-tier product was rebuilt as a grid mean
with a phase term; `empirical_median`/`_donor` (2) followed their donors. The rebuild needed
the no-CR passes re-drizzled first (124 bands; `data/drizzled/` held no no-CR pass for 40
SLACS ACS bands and no mosaics at all for F555W and gallery — see *Cosmic-ray rejection* for
why those bands are no-CR-only now), and a per-band star check against which the model width
was calibrated (`lensfoundry.psf_star_check`, `info/overrides/psf_model_calibration.json`). Known
outcomes: J1213+6708 f814W shipped the analytic broadened fallback (the
lattice trap; a hybrid since 2026-12-23); J0217-0513 f814W's stars measured 4.05–4.12 px because the 6 CANDELS
visits were misregistered (fixed 2026-12-23, § *Frame registration*); WFPC2 F606W/F814W width calibration is hand-set to 0
(the auto value was vetoed; see the calibration JSON's notes). The smoke-tested bands showed
the direction: J0737+3216 F814W and J0849-0412 F475X (below), J0029-0055 F160W went to the
analytic fallback on the lattice trap before `science_lattice_wcs` and was redone.

**2026-11-09 follow-ups (with the 12-lens SWELLS expansion).** Three, all measured:
- **ACS/WFC F435W is now width-calibrated**: `blur_sigma_det_px = 0.136` (6 stars, three
  secant passes, residual 0.000), and its `model_vs_stars` error map exists (0.0129). WFPC2
  F450W has no calibration-grade stars at all (0–2 per field), so it stays at blur 0 with
  ensemble error maps — the same status as the vetoed WFPC2 filters.
- **The S/N gate is split**: `CAL_MIN_SNR = 100` for the blur calibration, `ERR_MIN_SNR = 50`
  for the error-map pool. A gate scan (30–200) showed lower-S/N stars read systematically
  *wider* (F555W blur 0.075/0.048/0.029/0.000 at snr 50/100/150/200 — noise in the core fits
  as width), while error-map pools at 50 give identical err_frac on well-populated filters
  and better sampling on sparse ones. **Trap: re-running `--calibrate` after a gate change
  corrupts the secant** — it compares residuals measured on different pools and extrapolates
  garbage (F555W jumped 0.104→0.175). Restore the converged values, or reset the filter's
  `iterations` history and re-derive pass by pass.
- **The WFPC2 width problem: the model runs ~17% too WIDE, corrected by a width SCALE
  (`width_scale`, 2026-11-10).** The story has a trap in it: the first scale test "rejected"
  a scale fix because 15 of 26 F606W star-check records had twin crops miscut by 1–12 px
  (stars at the mosaic edge or with a lattice mismatch; their ratios and residuals were
  garbage, and they were also the 2026-11-05 blur veto's "flat χ² landscape" evidence and the
  `err_frac ≈ 4.9` map's outliers). `lensfoundry.psf_star_check` now guards both ends (`band()` skips
  a star whose real/twin crops disagree by >1 px; `load_checks` filters legacy records the
  same way). On the well-centred pairs the per-star scale fits are tight (F606W median
  **0.832**, 16–84% 0.76–0.91) and track the FWHM ratios per star. `--calibrate-scale`
  measures it per camera+filter (twins carry that filter's blur, so blur-calibrated cameras
  read ~1 — verified: ACS F814W 1.003, F555W 1.005, F435W 0.999, F160W 0.998); the value
  lives in `width_scale` in the calibration JSON and is applied by
  `psf_models.model_width_scale` in both the analytic and injection paths (`PSFSCALE` header,
  `width_scale` in the injected record). **Shipped scales: WFPC2 F606W 0.8318, ACS F606W
  0.8748, UVIS F438W 0.9154, UVIS F606W 1.0139** (all ≥1% off unity — two of them NEW
  detections beyond WFPC2), everything else within 0.5% of 1. Every band whose filter moved
  ≥1% was rebuilt (118 + 12 WFPC2 F814W at 1.003 for uniformity); verification residuals
  came back at 0.95–1.00 (WFPC2 F606W 0.967, scatter 0.87–1.04 — the residual is field-to-field
  focus variation, which is what the error map then covers). The blur veto STANDS for WFPC2
  (a blur cannot shrink a too-wide model; that logic never depended on the miscut records).
  The 3 recorded pool outliers (`error_map_pool_outliers`: J0819+4534, J1153+4612,
  J1405+5243) remain excluded from the error-map pool — they were miscut, not deviant.

### The 2026-11-28 PSF wing recheck — the blob verdicts, final (do not redo)

A disconnected diagonal streak was flagged in the browser PSF panel of J1420+6019 f814W
and asked for one final, detailed adjudication of every kernel class. The verdicts below are
**measured, not assumed**, and the rule is settled for both telescopes. Figures and JSON
summaries: `diagnostics/psf_recheck/` (gitignored; `measure_blobs.py` /
`survey_kernels.py` / `backstop_refresh.json` regenerate them).

**HST: detached wing blobs are contaminants and star-stack noise — zeroed once, for good.**
The trigger kernel (J1420+6019 f814W, `hybrid_inject_acs_fdpsf`) had 21 detached blobs at
1.0–3.1e-3 × peak, several aligned into the visible streak. Evidence they are NOT real:
- **Absent from the injected model kernel** (model values at the blob pixels ~1e-10 of peak);
  they sit only in the star-built ePSF wing the hybrid carries beyond 12 px.
- **The bootstrap error at every blob pixel is 0.3–2× the blob amplitude** (median err/|wing|
  1.85 outside 12 px) — no blob is a stable feature of the star stack; a real PSF structure
  common to all stars would have low scatter.
- **Real optical ghosts are ruled out by position**: blobs sit at ~1″ offsets; ACS/WFC and
  UVIS window ghosts lie 10–60″ away, far outside the 51 px kernel.
- **No axis preference and no common structure across lenses**: over all 80 ACS f814W kernels
  (2852 blobs), the on-axis fraction 0.13 ≈ random 0.15 (a diffraction-spike tip population
  would cluster on the axes), and at most 9 lenses share any one offset bin (a common ghost or
  detector structure would concentrate at fixed offsets). The blobs are per-field.
- **Star crops are clean**: all 10 of J1420's PSF stars show no companion or CR within ±15 px.

Method breakdown of the full survey (303 full kernels, 303 trimmed): **all 143 pure injected
kernels are clean** (`inject_acs_fdpsf` 6, `inject_stdpsf` 20, `inject_wfpc2_psfdb` 117);
blobs live exclusively in the star-built component — 96/112 `hybrid_*` (their empirical
wing), 8/36 `empirical` (F475X/F600LP), both `empirical_median`, the `empirical_donor` copy,
and 1 blob in the `broadened_model_acs_fdpsf` fallback (2 px, 1.2e-3).

**Fix applied 2026-11-28 (`scripts/psf_backstop_refresh.py`, dry-run default, `--apply`,
idempotent):** `remove_detached_components` (1e-3) was re-run on all 303 full kernels (108 had
blobs, 22,037 px zeroed, `BKSTOPPX`/`BKSTOPTH` header cards), the same pixels zeroed in
`psf_kernel_err.fits`, and every trimmed `psf.fits`/`psf_err.fits` regenerated from the
cleaned full kernel — the campaign kernels of 2026-11-04/05 predated the backstop, which is
why blobs survived in the shipped products. 7 further trimmed kernels carried *edge blobs*
(a blob tethered to the core by a ≥threshold bridge that leaves the crop window and comes out
detached inside it — the full kernel reads clean); re-trimming ran the crop-level backstop on
them. Final state: **0 detached blobs in all 303 full and all 303 trimmed kernels.** The
`psf_kernel_empirical.fits` / `_model` / `_blend` sidecar evidence files are deliberately
left as built; only shipped kernels are cleaned. A blob refresh is now part of any future
rebuild (`lensfoundry.make_psf` lines ~1310/1502 apply it at build), so this one-time refresh is the
only campaign needed.

**Class A — two catastrophically broken ePSF builds, replaced with donor medians:**
`dinos/J1405+5243 f600LP` and `dinos/J1404+5200 f475X` shipped `empirical` kernels whose
"wing" was neighbour junk stacked from crowded-field star cutouts: a detached halo at
13–15% of peak carrying 1.6–2.0× the kernel flux, ~1300 negative pixels cancelling it, and
the trimmed modelling kernel crushed to 9×9 with ~50% negative pixels by the negative moat.
The pedestal/scatter gates (measured on the OUTER annulus) did not catch it because the junk
sits at intermediate radii. Both were replaced with `empirical_median` donor kernels
(`make_psf_median.py`; 9 F600LP donors, 25 F475X donors), the J1358+5459 precedent; new
trimmed sizes 23 and 21 px. **Known trap for the gates: a wing that is bright at intermediate
radius but dark in the outer annulus passes `pedestal_bad`/`scatter_bad` — check the kernel
image, not just the annulus scalars.**

**Recheck #2 (same day, from scratch, on the post-fix kernels): two further defect classes,
both in the star-built component, both fixed.** The second pass audited the rebuilt kernels
for anything unphysical against literature anchors (unit sum, centring, point symmetry,
single core, drizzle-only broadening, enclosed-energy curves vs the model/empirical
sidecars, error-map ranges, header self-consistency — `diagnostics/psf_recheck/recheck2.py`
regenerates it). Findings:
- **The hybrid builder did not floor `f_wing` at 0, so 7 kernels shipped a broken hybrid**:
  when the ePSF's wing is net-negative beyond the blend radius (a crowded/shallow-field
  ePSF floor), `1 − f_wing > 1` scales the model up and adds a negative wing. Worst is
  J1023+4230 f814W (`PSFWINGF = −0.355`: the full kernel is the model ×1.48 in the core plus
  a −0.355 wing; its trimmed kernel renormalised to ≈ the model, so the modelling impact was
  small). Also J0216-0813 f555W (−0.027), J0936+0913 f160W (−0.025), J0747+5055 f814W
  (−0.017), J0214-0405 f814W (−0.015), J0029+2544 and J0742+3341 f814W (−0.002). **Fix:
  `lensfoundry.make_psf` now vetoes the hybrid whenever `f_wing ≤ 0` — measured AFTER the backstop,
  because zeroing positive speckle over a negative floor can itself tip the wing negative
  (J1023 read +0.051 before, −0.26 after) — and ships the pure injected model instead**
  (stale wing keys are stripped from the record). Widening the scan to every hybrid found
  **46 kernels with a net-negative wing beyond the blend radius** — all vetoed
  (`scripts/psf_hybrid_veto.py`, surgical: ships the model sidecar, no drizzle; 3 of the 46
  had already gone pure-model via rebuilds, and J0747+5055's rebuilt wing came out healthy,
  so 43 kernels were vetoed, all recorded in `diagnostics/psf_recheck/hybrid_veto.json`).
  Impact is archival/display-level for ACS (the trimmed kernel sits inside the blend radius
  and is pure model either way); F160W wings are net-positive (healthy); J1016+3859 f160W's
  veto genuinely cleans its trimmed kernel (its window extends past the blend radius).
- **The F475X/F600LP snapshot ePSFs are noise-dominated in the wing**, with a net-negative
  floor beyond ~0.4″ that reaches −33% beyond 1″ in the worst cases (J0219-0829 f600LP,
  J0220-0949 f475X — measured on kernels with no backstop involvement) and **23 kernels with
  2–14% negative flux inside the trimmed modelling window**: 9 dinos (J0218-0802, J0220-0949,
  J1405+5243, J1406+5226, J0219-0829 f600LP, J0212-0555, J0205-0930, J0214-0405 f475X,
  J1359+5535 f475X) and 14 sl2s (J0223-0651 ×2, J1358+5459 ×2, J1401+5544 ×2, J1402+5505 ×2,
  J1419+5117 f475X, J1411+5651 ×2). All 23 were replaced with donor-median kernels
  (`make_psf_median.py`; J1411+5651 f600LP needed `--min-donors 4`, the pool having been
  consumed by replacements), the same route as the Class-A pair; the rebuilt medians read
  FWHM 2.02–2.21 within donor spread and EE(1″)−1 ≈ +0.005. Three dinos kernels (J0217-0513,
  J0226-0420, J2221+0115 f475X) keep a mild negative floor only beyond the trim window
  (cosmetic, EE(1″) 1.02–1.06) and are left as-built and documented here.
- **What looked like flags and is expected morphology, not defects:** WFPC2 kernels' flat-
  topped plateau core (pixels within 2 px at 0.6–0.95 of peak — the documented flat top) is
  what any "double core" test catches; their asymmetric DB halo + rotation pulls the flux
  centroid ~0.3 px while the peak sits dead centre; bells/ePSF-wing centroids pull ~0.2 px on
  wing asymmetry; pure-model antisym ~0.1 comes from rotation interpolation, and J0217-0513's
  multi-roll CANDELS kernels (~0.35) and J1213+6708's broadened fallback spike (~0.58) are the
  expected multi-roll/aberration structure; J0830+5116's donor kernel is sharper than the
  analytic model by 7% (the ERR-weight effect of finding 4). Per-filter FWHM medians must be
  computed within camera+scale — f606W pools three instruments (WFPC2 ~3.2 px, ACS ~1.9, UVIS
  ~1.8).
- The check otherwise came back clean: all 143 pure injected kernels are unit-sum, centred,
  single-core, drizzle-broadened (never sharper than their own model sidecar), with EE ≈ the
  model's; all remaining hybrids sit between model and empirical EE as designed; JWST kernels
  have no net-negative wings (0/84); the two Class-A median replacements are healthy; and
  after the veto/medians/backstop refresh, all 303 full and 303 trimmed kernels have zero
  detached blobs and zero net-negative wings.
- The J1016+3859 f160W err-map shape mismatch found en route (27 vs 29 px after its veto
  re-trim) is fixed and `psf_hybrid_veto.py` now re-crops the error map on any veto.

**Recheck #3 (same day, from scratch, new tests only — EE monotonicity, structured-vs-
speckled negativity, core positivity, kernel↔stamp pairing, record↔file consistency, and
the twin test; `diagnostics/psf_recheck/recheck3.py` / `recheck3_twins.py` regenerate).**
Findings and verdicts:
- **The twin test is the decisive new result.** For all 233 kernels with drizzled star twins
  (the model injected at each field star's own position and drizzled with the science
  weights), the shipped kernel matches real stars drizzled the same way to ±0.006 median
  EE(2px) deviation (16–84% −0.017..+0.026), with no class deviating by more than ±0.015 —
  hybrids, pure injected ACS/STDPSF/WFPC2-DB all alike. The kernels ARE what stars look
  like drizzled as the science was. (Individual outliers to ±0.10 sit inside the known
  per-twin phase scatter.)
- **Kernel↔stamp pairing is clean:** all PSFPXSCL values match their stamp's WCS scale and
  PSFPASS matches DRZPASS; every trimmed kernel equals its full kernel's central crop to
  L1 ≤ 0.005 (the nonzero ones are the expected edge-blob handling at trim time); every
  `psf_err.fits` matches its kernel's shape; every `lens_psf.json` record matches its file.
- **J0226+0420 f475X's moat reaches deeper than recheck #2's coarse EE showed** — into its
  0.38″ trim window (32% negative at r=9 px) — so it joined the median-replacement class
  (10 donors, FWHM 2.175 within donor spread, EE(1″)−1 = +0.002 after). Its record said
  trimmed 21 vs file 19 (stale from the backstop re-trims); fixed, and one other stale
  record (J0959+0206 f475X, 25→23) with it.
- **What remains is documented, not fixed:** J0830+5116's donor kernel has a small coherent
  negative ring at r=8 px (0.7% of flux, at the trimmed window's edge — cosmetic); J0217-0513,
  J0849-0412 f475X, J1419+5117 f600LP and J1420+5630 ×2 keep the known cosmetic outer-wing
  floor (EE deficits −0.005..−0.019 at r≈0.8–0.9″, all beyond their trim windows).
- **Donor-pool consistency (2026-11-28):** the median kernels had been built
  from a progressively shrinking pool as each bad donor was itself median-replaced (F600LP:
  9→8→7→7→6→5→4 donors per run). **Every median kernel was then rebuilt from the same final
  pool** — the never-rejected healthy empiricals (10 F475X donors, 4 F600LP) — so all medians
  of a band now share one kernel and one donor-scatter error map, the consistent end state.
  The F600LP rebuilds use `--min-donors 4` (the depleted pool).
- **Is 4 donors enough — measured, yes (question raised the same day).** Leave-one-out on the
  healthy 10-donor F475X pool: a 4-donor median sits within ~1% of the 10-donor median in
  enclosed energy (median 0.008–0.012 at r = 2–12 px, worst subset 0.03–0.04), and its
  donor-scatter error map reads the same scatter (err_frac 0.019 vs 0.022 for 10 donors).
  That is at or below the per-twin phase scatter and the calibration residuals, so the
  median location is fine; the error map is a 3-dof lower bound, which is the documented
  stance on these error maps already. The F600LP 4-donor pool is also the *tighter* one
  (donor FWHM spread 0.054 vs 0.121 for F475X). Alternatives all measured worse or
  unavailable: a wrong-filter F625W STDPSF model (uncalibratable — these fields are
  star-poor by construction), including the rejected moaty kernels as donors (a
  majority-moaty pool would put the floor into the median), and median-of-medians (the
  medians are identical — adds no diversity).
- **Estimator lessons for any future audit:** EE monotonicity is monotone only to ±1e-3 in
  real kernels (wing noise), so gate at −0.005; a per-twin FWHM ratio is ±0.25 of pure
  estimator noise on sharp kernels (interpolated half-radius swings on undersampled
  profiles) — judge by encircled energy, not FWHM; a flux centroid in a 15 px window reads
  wing asymmetry, not centring error (the peak-pixel check is the honest one).

**JWST: the wing blobs are REAL — keep them (never backstop NIRCam).** 68/84 JWST kernels
carry detached blobs at 1.5–2.1e-3, all `inject_stpsf`. The adjudicator is the star-built
check kernel: **124/136 blobs (91%) are confirmed present at the same offsets and amplitudes
in `psf_kernel_empirical.fits`** (36/39 lenses have ≥half their blobs star-confirmed), and
the injected sibling reproduces them too — they are the NIRCam hexagonal-pupil diffraction
ring nodes (worked example COSJ095914+021219 F150W, figure in `diagnostics/psf_recheck/`).
Zeroing them would remove real PSF flux. The F444W asymmetry is also settled: there the
empirical CHECK kernel has its own star-stack noise blobs where the shipped injected kernel
has none — HST-like noise in the check product, not in the shipped kernel. **Consequence for
the merged framework: the connectivity backstop is a per-instrument config — ON for HST
(blobs measured to be contaminants), OFF for JWST (blobs measured to be real structure).** The
JWST repo has no backstop code; do not port it.

### The 2026-11-29 final PSF audit — fresh full-kernel sweep, and three small fixes

A from-scratch audit of all 303 products (`diagnostics/psf_final_audit/`, gitignored;
`audit.py` regenerates): finiteness, unit sum, centring, single core, EE monotonicity
(−0.005 gate), detached blobs, negative flux in the trim window, hybrid wing positivity,
error-map presence/shape/positivity, trimmed = renormalised central crop, header↔record↔stamp
consistency, and no injected kernel sharper than its own model sidecar. **Every kernel
passes**; the flags that came up are explained classes, not defects: the trimmed kernel is
the central crop renormalised to unit sum (so its L1 to the raw crop ≈ the wing beyond the
crop — expected, flux is conserved); the 3 F450W argmax "offsets" are the documented flat
plateau cores (inner centroids within 0.26 px); the EE dips (≤0.19) all sit at r ≈ 1.35–1.77″,
far outside every trim window, i.e. the documented cosmetic outer-wing floors of the
star-built kernels; no hybrid keeps a net-negative wing; every kernel is unit-sum, centred,
never sharper than its model sidecar. Literature anchors checked: ACS/WFC EE(0.5″) = 0.914
(Bohlin 2016 / ACS ISR 2020-08, Table 5.1 of the DHB), WFC3/UVIS F606W EE(0.4″) ≈ 0.91
(DHB ch. 9.1.3), WFC3/IR EE(0.38″) ≈ 0.84 (ISR 2009-37), WFPC2 EE(0.5″) ≈ 0.912 (Holtzman
convention) — kernels sit where their class should (pure models a few % low at 0.5″ from the
documented STDPSF/focus-diverse wing deficit; hybrids at the star value; drizzle leaves EE
unchanged beyond 3 px). Three genuine defects found and fixed:
- **The `empirical_median` kernels never got the full-kernel backstop.** `make_psf_median.py`
  relied on `trim_kernel_to_amplitude`'s internal backstop, which cleans only the trimmed
  copy — the archival full kernels carried the star-stack blobs (2 px on F475X, 17 px on
  F600LP) the 2026-11-28 refresh had zeroed everywhere else; the donor-pool rebuild later
  that day reintroduced them. Fixed in the script (it now runs `remove_detached_components`
  on the full kernel too) and all 24 median products rebuilt — FWHM, trim sizes and donor
  pools unchanged.
- **7 products had no error maps at all** (6 vetoed hybrids — J0216-0813 f555W, J0936+0913
  f160W, J1023+4230 f814W, J0214-0405 f814W, J0029+2544 and J0742+3341 f814W — plus the
  rebuilt J0747+5055 hybrid): lensfoundry.make_psf's hybrid path deletes the pure-model err maps and
  `make_psf_err_injected.py` was never re-run for them, which is also why their records
  lacked `instrument`/`filter`/`err_*` keys (that script restores them). Repaired with the
  script's own machinery (`diagnostics/psf_final_audit/fix_err_maps.py`): all 303 products
  now carry `psf_kernel_err.fits` + `psf_err.fits` (`model_vs_stars+phase[+wing]`,
  err_frac 0.012–0.027).
- **J1203+2535 f450W_visit2 still carries the superseded width scale 0.7207** (the n=1
  value): the 2026-11-18 F450W campaign rebuilt 10 kernels before the scale was re-derived
  to 0.80 and missed this 11th. **FIXED 2026-11-29** — its `data/drizzle_files` inputs turned
  out to be on the main disk after all (the disk copy was only a safety backup): rebuilt with
  `lensfoundry.make_psf --lens J1203+2535 --filt f450W_visit2 --sample swells`, which now carries
  PSFSCALE=0.80, FWHM 4.897 px (pool 4.74–4.90), zero blobs, and the err map from the same
  machinery (`ensemble_broadened+phase`, err_frac 0.0839 — pool 0.0799–0.0861).
- **Documented, deliberately not fixed:** 64 F814W kernels carry blur 0.0395 vs the final
  0.0377 (built before the calibration settled; the 0.002 det px difference is ~0.02% in
  FWHM — a rebuild would be over-engineering); PSFSCALE/PSFBLUR cards are absent on kernels
  that predate the cards, whose applied values differ from current by ≲0.3%.
- **Correction (2026-12-12): the "all 303 products now carry psf_kernel_err.fits" claim
  above covered only the ACS/UVIS products.** The audit's error-map check passed the
  analytic ensemble maps, so the 156 injected-route products whose `psf_kernel_err.fits`
  was never written — all 132 WFPC2/WF3 and all 24 WFC3/IR F160W — went unnoticed. Built
  2026-12-12 with `scripts/make_psf_err_injected.py` restricted to the missing products
  (`model_vs_stars+phase` where `data/psf/_model_error/<INST>_<FILT>.fits` exists — WFPC2
  F606W/F814W, F160W — err_frac 0.008–0.027): 130 of 156. The 11 WFPC2 F450W products have
  no model-vs-stars map and fall to the ensemble route, which needs the drizzle products
  on disk. The same maps were built by hand for the 16 moiré-variant test bands of
  J0044+0113, J0037-0942, J0157-0056, J1142+1001 and J0330-0020 (canonical-band
  model_vs_stars map + the variant's own phase_std; the map is measured on the 0.05″
  grid, so the variant maps are approximations good enough for noise-inflation tests,
  flagged in PSFESRC).

### Star-checking a non-canonical variant band

**Star-checking a non-canonical variant band needs the variant's drizzle config**: the
core's `make_psf_inject._DRIZ['WFC3/IR']` knows only the canonical product (native
0.1283″/square since 2026-12-18; 0.06″/gaussian before), so `psf_star_check` on a
suffixed variant like `f160W_s08` would drizzle the twins onto the wrong grid. The
driver `diagnostics/f160w_scale_tests/starcheck_variant.py` reads the variant mosaic's
own `D001KERN/D001PIXF/D001SCAL` cards, patches `_DRIZ` for the process, and runs the
standard check. First verdicts (J0819+4534): real/twin FWHM
median **0.974** at native (6 stars, 5 clean at 0.96–1.00; the sixth's twin fit
failed on a phase-split core — at 1.9 px FWHM the phase scatter is 2× canonical,
already recorded as `PSFPHERR` 0.0187 vs 0.0091) and **0.997** at 0.08″ (14 stars).
The injected-PSF route transfers to both grids unchanged.

## Sample membership

Since 2026-11-02 every SLACS lens is in `slacs` except the SWELLS disks (`swells`). The sample
has been through two earlier layouts (`slacs_gold`/`slacs_other`, then a five-way
prime/complex/sparse/late/multi split); the rules and per-lens rationale that produced the
current roster are in `agents_history.md` (internal, unpublished) § SLACS. Auger+2009 lists 85 grade-A lenses;
the roster holds 84 — J1618+4353 is the one left out, a single 420 s SNAP F814W frame (GO-10174)
below `BLOCK_EXPTIME`). The original roster criteria and why late-type deflectors sat in both
earlier samples are also in the history file; each roster lens carries a `note` in
`lens_samples.json` with its Bolton class and Auger morphology.

**Missed SWELLS-program data on the SLACS-overlap lenses (found 2026-11-16).** The eight
overlap lenses were reduced under SLACS programs, and the 2026-11-09 SWELLS expansion
queried only the new lenses — the SWELLS programs were never re-queried on the overlap ones
(the 2026-10-04 candidate survey did flag F450W "for four of them", but it was never
actioned; J1103's F450W is the one that was). Status after the 2026-11-16 campaign:
- **WFPC2 F450W GO-11978 (4×1100 s)**: **all four REDUCED 2026-11-16** (J0841+3824,
  J1029+0420, J1032+5322, J2141-0001): drizzle, tie (F450W→F814W for the three with ACS,
  0.34–0.43″ corrected; F450W→F606W for J2141, 0.28″), 20″ stamps, PSF-DB injected kernels
  with error maps, positions broadcast (J1029's real marks; the two `limited` lenses' empty
  files; J1032's stay absent pending re-marking). J2141-0001 became `multi_band` (dirs
  moved in every layer). J1032's is the band Brewer+2012 modelled it in and where its blue
  arc separates from the red disk. (J0955 and J1251 have no F450W; J1103's was already
  reduced.)
- **ACS GO-10587 — all four visits measured 420 s usable at drizzle time (one frame each)
  and are BLOCK_EXPTIME-gated, no products** (the same class as the deleted 420 s SNAP
  diagnostics): J0955+0101 F435W+F814W, J1313+0506 F814W, J2141-0001 F814W. J0955's F435W
  was Brewer's "F450W" model band for that lens (there is no WFPC2 F450W on MAST for it),
  so J0955 stays f606W-only.
(J2141-0001's existing f606W, 4×400 s = 1600 s, already IS the GO-11978 visit — the MAST
"3200 s" reading is row double-counting.)

- **Removed from the roster** (each removal deleted the roster entry, tracked stamps,
  tracking-JSON records and θ_E row; the full evidence is in
  `agents_history.md` (internal, unpublished) § SL2S):
  - **J1423+5722** (2026-10-24): no demonstrated multiple imaging — one arc (~2.8″) with no
    counter-image anywhere, and SL2S III's own model (q = 0.32, a 31.7 mag source) singly
    images its knots.
  - **J0848-0351** (2026-10-24): not a real grade-A lens — SL2S III grades it A with HST = N,
    and its first HST image shows one arc with no counter-image, failing SL2S III's own HST
    grade-A test.
  - **J0233-0438** (2026-10-14): no usable data — both GO-17130 F475X visits failed
    (`EXPFLAG='TDF-DOWN AT EXPSTART'`, blank sky). **The flag is not a rejection test on
    its own**: one J0226-0420 frame carries it and is fine.
  - **J0213-0743** (2026-10-14): not a single deflector (see *Masks*).
  - Contrast J1401+5557 and J1419+5117, also arc-only: SL2S III identifies multiple images on
    their arcs, and their predicted counter-images (5–13% of the knot flux) are below the
    noise, so they stay with deliberately empty positions files.

- **Per-lens caveat: J1110+2808 — F275W is noise, but F814W and F438W DO detect the lensed
  images. The 2026-07-29 "F606W only" verdict was wrong and is RETRACTED (re-measured
  2026-09-14).** Its F814W/F438W run ~2× the exposure of every other gallery lens (and F275W
  15768s, the deepest). The system is a double (published theta_E 0.98", images predicted at
  0.73"/1.28"); the observed pair sits at 0.73" (col 142, row 136) and 1.23" (col 172, row 175).
  Measured on the **elliptical-profile-subtracted** stamp, per-pixel S/N peaks and the count of
  pixels above S/N 4 are: F606W 11.3 (23 px) and 13.8 (32 px); **F814W 5.5 (4 px) and 8.6
  (12 px)**; **F438W 6.5 (6 px)** for the inner image, 2.9 (0 px) for the outer; F275W 2.1/2.0
  (nothing). Against control apertures placed at the same radius with all real structure
  excluded, the F814W detections are +6.3 and +7.4 sigma above the local systematic floor and
  the F438W inner image +11.3. **Why the original check missed them:** it was a same-stretch
  *visual* S/N comparison, and both images sit on the deflector envelope, where they are
  invisible until the galaxy is subtracted. **Consequence:** F814W is usable for this lens
  (positions, colours); its F814W/F438W PSFs have since been built (`inject_stdpsf`).

## Gallery audit (2026-09-13) — the inherited ACS reasoning, checked

Read-only; nothing was re-drizzled or rewritten. Full measurement narratives:
`agents_history.md` (internal, unpublished) § Gallery.

**Alignment: no cross-band tie is needed — verified, not assumed.** Field sources
cross-matched between F606W and F814W on all 6 lenses that have both (8–140 matches each)
give median VECTOR offsets of **≤0.04″**. WCSNAME does vary per lens and per filter, but
unlike ACS F555W it does **not** predict a real offset.

- **TRAP: do not point `align_wfpc2_to_acs.py` at gallery.** Its deflector-centroid test —
  the measurement that correctly drove the F555W tie — reports **0.16–0.63″** on these same
  well-aligned lenses. The centroid genuinely moves between bands because gallery's lensed
  arc is blue and bright in F606W while the deflector is red, so the light centroid is not a
  fixed point across filters. Acting on that number would shift CRVAL by up to 0.6″ and
  **break** astrometry that is currently good (the SLACS F555W case was safe only because its
  arcs are faint in both ACS bands). **Cross-band astrometry on gallery must use field
  sources, not the deflector.**

**CR rejection: the LACosmic default stands; no per-lens tuning is warranted.** Core flux
(r<1″) is preserved to a median **0.985** of the no-CR pass across F606W/F814W. The arc
annulus (1–2″) reads 0.932 vs 0.989 for a SLACS Gold F814W control — **fully explained by
the arcs being fainter, not erosion.** The decisive control is a blank-sky annulus (8–10″) in
the same images, where *(CR flux removed at the arc) / (CR flux removed in blank sky)* comes
out at **gallery median 1.01** (range 0.70–2.04, n=15) and **slacs median 1.11** (n=6): the
source region loses exactly what empty sky loses, in both samples. What differs is the
denominator — annulus surface brightness is **6.7× fainter on gallery** (5.8 vs 38.5
e/s/arcsec²) while the CR flux removed is the same (0.38 vs 0.48). Independent confirmation
from frame count: a CR is diluted 1/N, and the two NDRIZIM=24 gallery lenses lose 0.154
e/s/arcsec² against 0.381 for the NDRIZIM=8 majority — 2.5× against the 3.0 predicted.
**Lesson for any future check: a CR/no-CR flux RATIO is not a measure of erosion, because it
divides by source brightness** — compare the absolute flux removed against blank sky in the
same image instead. A threshold sweep (`scripts/lacosmic_erosion_scan.py`, sigclip
4.5–10 / objlim 5–12) agrees: gallery's CR-flags-on-real-signal fraction barely responds
(−13%, −10% on the two worst lenses) where the documented ACS erosion case J1420+6019 halves
(−54%) — read that script's docstring before repeating it; the absolute fraction is not
comparable across instruments, only the response is.
- Two measurement traps this audit walked into: **selecting pixels on the no-CR pass and then
  measuring CR/no-CR biases the ratio low** (F438W read 0.29–0.76 that way, 0.96–1.01 the
  other way — the truth is ~1); and **ratios of background-dominated sums are meaningless**.

**F438W detects the ARC but not the deflector.** Peak S/N within 0.5″ of the lens centre is
**2.2–3.5** on all six lenses, indistinguishable from the unusable UV bands; but over the
inner 3″ it reaches **S/N 5.0–19.7**. The band is doing exactly what a blue filter should on
a red lens with a blue source: the deflector is absent and the lensed arc is not. So F438W is
usable for source/arc work and useless for deflector light or for anything keyed on the
deflector centroid — including the tie check above.

Current state: all 15 lenses have F606W; F814W/F438W on 6 each — the sparse per-lens filter
coverage BELLS GALLERY actually has on MAST, not a pipeline gap. **F225W/F275W across every
lens are not lensing-useful** (see bullets above) — treat F606W (all 15 lenses) and
F814W/F438W (**all 6** of the lenses that have them, J1110+2808 included) as science-ready,
with the F438W qualification: **arc yes, deflector no.**

## PSF error maps recalibrated on the native grids (2026-12-22, for data v4)

Rule: an error map describes the kernel shipped beside it, on that kernel's pixel grid. Data
v3 broke it for the re-drizzled cameras: the WFPC2 and WFC3/IR `psf_err.fits` still used
model-vs-star residuals (or, for F450W, the analytic ensemble) measured at 0.05″/0.06″.

- `psf_star_check` re-run on all 141 native bands, then `--error-maps`. Model term, old to
  new: WFPC2 F606W 0.023 to 0.086 (11 stars; the independent archive-star ensemble gives
  0.092), F160W 0.0066 to 0.0118 (93 stars). The ACS and UVIS maps reproduce exactly.
- A model-vs-star map needs at least 5 stars (`MIN_ERR_STARS`). Native WFPC2 F814W has 1 and
  F450W 2, so both ship the broadened archive-star ensemble.
- 30 maps on kernels vetoed from hybrid to pure model lost a leftover ePSF wing term; the
  4 bands recentred under core v1.2.1 got the maps their rebuild had removed.
- All `psf_analytic.fits` rebuilt (140 of 192 were on the superseded grids) except
  J0849-0412 f475X, which has no analytic kernel. The F450W ones stay lopsided: their source
  ePSF rests on 39 stars. Every one now has an error map (next item).
- `psf_analytic_err.fits` for the STDPSF and ACS focus-diverse kernels is
  sqrt(model_vs_stars² + (analytic − injected)²) (`PSFERR = model_vs_stars+offset`). The
  calibration alone describes the injected kernel; the analytic one lacks the drizzle
  broadening and sits 0.04–0.12 from it. The focus-diverse jackknife (0.002–0.010) missed
  that offset. Star-built kernels, not used in the map, mostly differ from the analytic ones
  by 0.05–0.08; the F160W field stars by 0.13 against a map of 0.11. WFPC2 kept its
  archive-star ensemble until 2026-12-24.
- **J1213+6708 f814W moved from `tweakreg` to `mast`** (2026-12-23), the last TweakReg band.
  The override rested on a stacked width (0.206″ against 0.227″) that was twice a real star.
  TweakReg had erased the dither in the staged frames, so the comparison mosaic was smeared
  and PSF injection failed the lattice guard. The science mosaic was already on the MAST WCS
  and is unchanged. The kernel is now a hybrid of the injected model and a 17-star ePSF wing
  (peak 0.149, the fallback had 0.201); the injected twins match 17 field stars to 0.2% in
  FWHM, and `psf_err` is 0.012.
- Guards: `make_psf_err_injected.py` refuses a calibration from another pixel scale, and
  `make_release_zips.py` warns when `psf_err.fits` is missing.

## PSF kernels rebuilt: pooled wing, UVIS focus, WFPC2 fit (2026-12-23, for data v4)

**Supersedes** the hybrid kernels, the star-built and donor-median F475X/F600LP kernels, the WFPC2
F606W/F450W width scales, and every description of negative or missing wings in the sections above
as "cosmetic" or "documented".

**What was wrong.** A check of the full and trimmed kernels of all 303 bands found:
- negative flux in 103 full kernels (87 above 1%, worst 18% in J1420+5630 F475X) and 51 trimmed ones
  (at most 1.8%), all from noise in the star-stack wings;
- a clip added in core v1.2.1 turned that noise into a false positive halo in at least 10 kernels
  rebuilt that week (worst J1110+2808);
- every library model misses real wing light: 4-7% of the light inside 5 px, by filter.

**What replaced it, and the evidence.** All tests hold out the field or lens being scored.

| change | test | result |
|---|---|---|
| pooled wing | squared residual at 8-12 px on calibrated frames against the bare model, held-out field | 0.00-0.09 in the 12 filters with field stars |
| pooled wing | the same at 5-8 px | 0.02-0.91; UVIS F438W 2.65, where the kernel is 1% of the core flux too bright (3 fields) |
| UVIS focus model | median star/model width by filter | F438W 1.00, F475X 1.01, F600LP 0.99, F606W 1.01, F814W 0.99 |
| WFPC2 fits | superseded the next day | see *WFPC2 core model rebuilt* |

**Wing flux, % of the light inside 5 px**, on calibrated frames:

| filter | wing used | field stars (stars, fields) | standards (exposures) |
|---|---|---|---|
| ACS/WFC F435W | 5.2 ± 0.1 | 5.7 (4, 2) | 5.1 (11) |
| ACS/WFC F555W | 4.7 ± 0.1 | 4.7 (71, 15) | 4.3 (12) |
| ACS/WFC F606W | 3.8 ± 0.2 | 6.2 (4, 1; one beside a bright neighbour) | 3.8 (11) |
| ACS/WFC F814W | 5.5 ± 0.1 | 5.5 (165, 54) | 4.5 (14) |
| WFC3/IR F160W | 7.7 ± 0.2 | 7.7 (15, 9) | 7.3 (25) |
| WFC3/UVIS F438W | 6.4 ± 0.4 | 6.2 (6, 3) | 6.7 (27) |
| WFC3/UVIS F475X | 6.6 ± 0.2 | 6.6 (43, 20) | 6.3 (10) |
| WFC3/UVIS F600LP | 8.1 ± 0.3 | 8.1 (18, 6) | 7.2 (11) |
| WFC3/UVIS F606W | 7.0 ± 0.3 | 7.0 (12, 7) | 7.1 (23) |
| WFC3/UVIS F814W | 6.7 ± 0.2 | 7.3 (1, 1) | 6.7 (33) |
| WFPC2 F450W | 4.5 ± 0.2 | 4.5 (4, 4) | 4.4 (17) |
| WFPC2 F606W | 4.8 ± 0.3 | 5.3 (30, 26) | 4.5 (20) |
| WFPC2 F814W | 4.9 ± 0.1 | 6.5 (4, 3) | 4.8 (25) |

These are the values of the 2026-12-24 audit (see *Audit of the v4 products*), measured on Gaia-certain
stars only. The first values of 2026-12-23 were 0.2-1.6 lower in every filter but ACS F606W and WFPC2 F606W.

**A first version of the same day measured the wing on the mosaics and was wrong**: 6.4-13.4%, a third to
a half too strong, and at 5-8 px usually worse than no wing. Source noise in the drizzle weights dims a
bright star's core there by 20-60%. The same stars on calibrated frames give the values above, F160W's
excess over STScI's encircled energy disappears, and WFPC2 F450W/F814W no longer borrow F606W's wing.

**Median peak change of the trimmed kernel against data v3**, from the published archives:

| camera | filter: change in peak |
|---|---|
| ACS/WFC | F435W -0.5%, F555W -1.9%, F606W +8% (J0217-0513 only), F814W -2.1% |
| WFC3/IR | F160W -3.9% |
| WFC3/UVIS | F438W -8%, F475X -5%, F600LP -11%, F606W +1%, F814W -0.6% |
| WFPC2 | F450W +53%, F606W +9%, F814W -1.3% |

**Rejected on the way:** a WFPC2 F606W model built from this repo's own field stars. It beat the archive
model on the held-out stars, but about half of those are compact galaxies; on genuine point sources drizzled
as the science the stars were 15% more concentrated than it.

**Limits.** See *Audit of the v4 products*.

**Ties made the same day**, each checked by cross-correlation to 13 mas or better: gallery F438W of
J0755+3445, J2342-0120, J1110+2808 and J0918+5104, J0232-0408 F606W, J1037+3517 F450W. J2342-0120 F814W's
frames were re-registered; its offset from F606W, about 33 mas, remains.

## WFPC2 core model rebuilt on certain stars (2026-12-24, for data v4)

**What was wrong.** The WFPC2 core models rested on the MAST PSF-database cutouts, chosen for matching the
database's own template. They were too broad: in the frames the brightest pixel was 21-37% too faint. Earlier
tests missed it because (a) half the "stars" picked on the mosaics are compact galaxies, and (b) the
cosmic-ray masks remove a bright star's core from a WFPC2 mosaic. **A WFPC2 mosaic cannot test a PSF; use
the calibrated frames.**

**Fix.** `scripts/find_wfpc2_field_stars.py` lists the Gaia DR3 stars in the lens exposures that are certain
from proper motion or parallax: 39 in 30 fields (F606W), 5 (F450W), 5 (F814W). `scripts/build_wfpc2_epsf.py`
fits them together with the archive flux standards (weight 0.5) and the database cutouts (0.3). One recipe
serves all three filters and no width scale is applied.

Shipped kernels against the certain stars, drizzle averaging included (star over kernel, 1 = perfect):

| filter (stars) | centre pixel: v3, now | light < 1.5 px: v3, now | light < 2.5 px: v3, now |
|---|---|---|---|
| F450W (5; superseded, see *PSF limits revisited*) | 1.39, 0.94 | 1.12, 0.96 | 1.01, 0.99 |
| F606W (39) | 1.07, 0.97 | 1.06, 0.99 | 1.00, 0.99 |
| F814W (5) | 1.04, 1.00 | 1.02, 1.01 | 0.99, 0.99 |

With each star's field left out of the model, the centre pixel is within about 3% and the residual is
0.028-0.031 of the flux. Lower weights for the standards were tried and raised the residual. At 5-8 px the F606W
model now matches the stars to 0.05% of the core flux per annulus, so its wing matters only beyond 8 px.

**Error maps.** v3 and the first v4 build had them wrong in both directions: F606W 0.055, F814W 0.10, F450W
0.011-0.019 (a scatter between bootstrap models, not an error). They are now the residual of the certain
stars about a model without their field, by radius, measured on the frames (`--error-maps`): F606W 0.025,
F450W 0.033, F814W 0.026, before the sub-pixel term. `psf_analytic_err.fits` of the 117 WFPC2 bands now
includes the analytic-minus-injected term, as for the other cameras (0.07-0.10).

**Limits.** F814W rests on five field stars. Between 5 and 17 px the field stars hold about 0.8%
of the core flux more than the F606W and F814W kernels.

## Frame registration (2026-12-23, for data v4)

(The audit of 2026-12-24 added two more bands; see below.)

The exposures of 27 bands disagreed in their delivered WCS, so their stacks were smeared while
the injected kernels were not. All 27 were re-drizzled with the measured corrections in
`info/overrides/frame_registration.json`, re-tied, re-cut on their old grids and given new PSFs.
"Peak" is the peak the registration errors leave, as a fraction of a perfectly registered stack;
"stars" is the median width of real field stars over their injected twins (number of stars).

| lens | band | peak before | peak after | stars / model |
|---|---|---|---|---|
| J0830+5116 | f814W | 0.71 | 0.998 | 1.012 (24) |
| J1352+3216 | f814W | 0.91 | 1.000 | 0.999 (10) |
| J0212-0555 | f475X | 0.51 | 1.000 | — |
| J0217-0513 | f475X | 0.95 | 0.999 | — |
| J0217-0513 | f606W | 0.59 | 0.996 | 1.007 (23) |
| J0217-0513 | f814W | 0.58 | 0.998 | 0.998 (24) |
| J0232-0408 | f475X | 0.62 | 1.000 | — |
| J1404+5200 | f475X | 0.78 | 0.999 | — |
| J0029+2544 | f606W | 0.61 | 0.999 | 1.055 (9) |
| J0918+5104 | f814W | 0.87 | 0.996 | — |
| J1110+2808 | f606W | 0.72 | 0.996 | 0.976 (8) |
| J1110+2808 | f814W | 0.87 | 0.998 | 0.981 (5) |
| J1201+4743 | f606W | 0.94 | 0.999 | 0.942 (11) |
| J2342-0120 | f606W | 0.82 | 0.996 | 1.088 (1) |
| J1358+5459 | f600LP | 0.84 | 0.999 | — |
| J1411+5651 | f475X | 0.69 | 1.000 | — |
| J0044+0113 | f606W | 0.54 | 1.000 | — |
| J0157-0056 | f606W | 0.62 | 1.000 | — |
| J0330-0020 | f606W | 0.74 | 1.000 | — |
| J0728+3835 | f606W | 0.58 | 1.000 | 1.021 (3) |
| J1313+4615 | f606W | 0.58 | 1.000 | — |
| J1330-0148 | f606W | 0.83 | 1.000 | — |
| J1430+4105 | f606W | 0.89 | 1.000 | 1.069 (2) |
| J1432+6317 | f606W | 0.95 | 1.000 | 1.084 (1) |
| J2302-0840 | f606W | 0.91 | 1.000 | — |
| J1037+3517 | f450W | 0.95 | 1.000 | 0.747 (1) |
| J2141-0001 | f450W | 0.39 | 0.999 | 0.629 (2) |

- **J0728+3835 f606W uses both visits** (6 × 1100 s): 0.64″ apart as delivered, 0.014″ after.
- **Checked and left alone** (stars agree to ≤ 10 mas): J1358+5459 f475X and the f438W bands of
  J0029+2544, J0755+3445, J0918+5104, J1110+2808, J2342-0120.
- **J0029+2544 f438W** was well stacked but 0.27″ off f814W; tied and re-cut, mask moved with it.
- **PSF sources.** J0830+5116 f814W: own hybrid instead of the J0747+4448 donor. J0217-0513 f475X:
  rebuilt from its 21 stars (the old kernel had 25% negative flux); the F475X medians it feeds were
  rebuilt. J0212, J0232, J1404, J1411 f475X keep the median: own-star builds fitted the field stars
  no better on three of the four, and their wings were noisier.
- **Calibration.** ACS/WFC F606W blur 0.4134 / scale 0.8837 had fitted J0217-0513's smeared stars;
  now 0.184 / 1.0. Every other camera+filter re-fitted to within 2% of its existing width and was
  kept (the WFPC2 blur veto stands). The two F450W bands have 1–2 stars each, 25–37% narrower than
  the model: too few to act on, but the F450W kernel may be too broad.
- **`choose_primary_band` reads J0044+0113 as unmeasurable** (arc S/N 22 → 0.8). That is the metric:
  the deflector sits 1 px off the stamp centre it assumes, and a 0.5 px change of centre moves the
  value between −21 and +63. The lens has one band, so nothing depends on it.

**Six bands re-tied, 2026-12-25.** Offsets removed (East, North, mas): J2141-0001 f450W (-88, -408) to f606W;
J1306+0600 f606W_visit2 (232, -368) to f814W; f606W to f475X on J1406+5226 (-303, 32), J0904-0059 (206, 126) and
J1359+5535 (56, -152); J0029-0055 f160W (-71, -49) to f814W. Residuals 0-1 mas on the five measured from field sources.
- The three f606W bands had been tied to f475X on 2026-10-14; the native re-drizzle dropped the tie and only the
  deflector centroid was re-applied, which arcs pull. **Re-run the field-source tie after every re-drizzle.**
- J2141-0001 was mis-tied on 2026-12-23: `align_field_sources.py` had matched the noisy mosaic edges, which line up
  at zero offset in any two bands. It now ignores pixels below 0.3 of the median weight. That band has few stars, so
  its offset comes from one bright star and the galaxy light (they agree to 20 mas).
- A sweep of all multi-band lenses, by field sources and by image content, finds no other pair more than 70 mas apart.

**J1719+2939 and J1306+0600 re-centred, 2026-12-25.** The lens sat up to 0.22″ from the stamp centre because later
re-cuts used `--center-from` an old stamp, which keeps masks valid but also keeps an old centring error. Cut again with
the normal rule (F814W peak): 0.02-0.07″ off now. Masks and marks were carried with the data. In every other lens (the
multi_galaxy stamps are centred on the group on purpose) the offset was 0.15″ or less.

**Five more lenses re-centred and J1306+0600 f606W tied, 2026-12-25.** J1636+4707, J1614+4522, J1436-0000, J0157-0056
and J2302-0840 were 0.12-0.15″ off in one band. The normal rule centres on the brightest whole pixel, which on 0.10-0.13″
grids can be a pixel from the light centre; it fixed J2302-0840 only. The other four carry a measured `stamp_center` in
`lens_samples.json` (windowed centroid of f160W, f606W or f814W, stable to 10 mas against the window size), so every
later re-cut keeps it. `deflector_radec` now treats only multi_galaxy lenses as group-centred. No lens is now more than
0.11″ off in any band.
- J1306+0600 f606W was 56 mas from f814W (21 field sources); removed, residual 0. All three bands now agree.
- **A re-cut must also move `stamp<S>_mask_arcs.fits`** (optional, gitignored): three of these bands have one.
- The arc S/N of `choose_primary_band` moves a lot with centring: J1636+4707 goes from f160W 96 / f606W 31 to 11 / 21. Its
  best band is now f606W, chosen by eye.

**Copied marks corrected and every band pair re-measured, 2026-12-25.** Nine bands had copied marks 1-42 mas from an exact
copy of the marked band (largest J1251-0208, J1032+5322 and J0959+0206); copied again. All 302 files now agree to 1 mas, and
the hand-made marks sit where they did relative to the lens light in v3. Of 142 band pairs, 140 could be measured from field sources:
median offset 10 mas, 90% under 35. The largest confirmed by the image content near the lens is J1251-0208 f160W, 67 mas.

**26 bands tied, 2026-12-25.** Every offset of 25 mas or more that is above 3 sigma and that the image content near the lens
confirms to 25 mas is removed. Median offset now 6 mas, 90% under 18. The amounts are in `lens_field_ties.json`.
- f160W to f814W: J0252+0039, J0808+4706, J0903+4116, J1020+1122, J1023+4230, J1029+0420, J1153+4612, J1430+4105.
- WFPC2 f606W: J0008-0004, J1331+3638, J1430+4105 to f814W; J0226-0420, J0959+0206, J1358+5459 to f475X; J1419+5117 to
  f600LP; J1251-0208 to f160W. WFPC2 f450W to f814W: J0841+3824, J1032+5322, J1117+4704, J1331+3638.
- ACS to f814W: J0216-0813 and J1205+4910 f555W, J1111+2234 f435W. UVIS f814W to f606W: J0755+3445, J0918+5104, J2342-0120
  (f438W is tied to f606W there, so moving f814W keeps all three together).
- The stamps keep exactly the same pixels: their CRVAL was updated, then they were cut again with `--center-from` themselves.
- Left alone, not firm: J0820+4847 f450W (35 +/- 12 mas) and J2141-0001 f450W (10 faint sources say 62, its galaxy light 8).
- J1358+5459 f606W is the weakest tie: f475X and f600LP agree to 2 mas but give f606W offsets 31 mas apart; their mean is used.

## Audit of the v4 products (2026-12-24)

A review of every v4 change against raw frames, Gaia and STScI's published values, before release.

**Stars, not galaxies.** Seen on the raw frames, the light inside 2.5 px relative to the kernel has the same
median (0.985-1.01) for stars certain from Gaia motion or parallax, for other Gaia sources and for sources not in
Gaia. A few single sources are broad, 5 of 187 non-Gaia ones in ACS F814W. The wing now uses only the 444
certain stars (`scripts/find_gaia_field_stars.py`, `info/overrides/gaia_field_stars.json`), which moved
the ACS F814W wing by 0.2% of the core flux.

**Published light profiles.** Light inside the first radius over light inside the second:

| filter | radii | kernel | STScI |
|---|---|---|---|
| ACS F435W / F555W / F606W / F814W | 0.5", 1.0" | 0.965 / 0.970 / 0.969 / 0.964 | 0.964 / 0.967 / 0.967 / 0.963 |
| UVIS F438W / F600LP / F606W / F814W | 0.28", 0.79" | 0.944 / 0.926 / 0.935 / 0.926 | 0.942 / 0.924 / 0.937 / 0.925 |
| UVIS F475X | 0.28", 0.79" | 0.941 | 0.913 (the published table is not monotonic) |
| IR F160W | 0.39", 2.0" | 0.854 | 0.862 |

**Faults found and fixed.**

1. *The wing was too weak.* Stars were averaged with a sector median, models with a mean; stars were not resampled
   as the drizzle does; negative annuli were clipped. This lost 0.4-1.3% of the core flux at 5-17 px and gave
   WFPC2 a dip and a bump at 9-11 px. Stars and models now go through the same steps. In the filters with five
   or more fields, the ACS and WFC3 kernels match their stars at 5-17 px to 0.3% of the core flux.
2. *The sky of the WFPC2 standards was too high* by about 1.5e-5 of the core flux per pixel; it is now levelled at 20-30 px.
3. *Three WFPC2 F606W "star images" were cosmic rays* in aborted 0.5 s exposures (J0822+2652, J1142+1001).
   `find_wfpc2_field_stars.py` now skips exposures under 10 s. The kernels moved by under 1%.
4. *22 F160W stamps held NaN* where no exposure has data (2-38 px, at least 5.2" from the lens), in v3 too, not
   always masked. `lensfoundry.make_stamps` now writes sci 0 and noise 1e8 there.
5. *Two more bands were misregistered* by about 34 mas (4% of the peak): J0903+4116 f606W and J1644+2625
   f606W_visit2. After correction 1-2 mas. Masks stay valid; the grids moved < 0.01 px.
6. *75 ACS kernels (60 F814W, 15 F555W) still carried the November width setting*, 0.4% off at the peak; rebuilt.

**Known limits, left as they are.**

- *UVIS F475X, UVIS F600LP and WFPC2 F450W cores* were listed here as 1-5% too concentrated. That was revisited the
  same day; see *PSF limits revisited*.
- *The drizzle weights bias the mosaics slightly low*, in every data version, because they include each pixel's own
  source noise: a frame that caught less light in a pixel counts for more. Against equal weights (cosmic rays
  excluded), light a little above the sky is low by 0-2%, 4% in UVIS F475X, and bright lens cores by about 6% in
  F160W, 4-5% in WFPC2 and 2-4% in ACS and UVIS. Blank sky comes out low too: in the shipped ACS and UVIS stamps
  with little galaxy light at the edge it sits at -0.1 to -0.25 of the noise map. Removed the same day: see *Sky-only drizzle weights*.
- *Registration left in other WFPC2 bands* costs at most 2.5% of the peak (J0225-0454), 1.5% elsewhere.
- *The ACS and WFC3 error maps* come from stars on the mosaics, whose cores carry the dimming above.

## PSF limits revisited: F450W, F475X, F600LP (2026-12-24, for data v4)

Numbers are star over kernel, light inside 1.5 px (1 = perfect), on Gaia-certain stars in calibrated frames.

| filter | before | now | evidence |
|---|---|---|---|
| WFPC2 F450W | 1.03 | 1.00 | 174 stars in 21 archive fields the model never used; field mean 1.011 +- 0.008 |
| UVIS F475X | 0.986 | 0.999 | 64 stars in lens exposures, 60 in archive exposures, the same in both |
| UVIS F600LP | 0.997 | unchanged | 24 stars in lens exposures, 153 in archive exposures; no other mix does better |

- **F450W** was fitted to 5 stars. It now also uses 94 stars from 23 archive exposures of other targets
  (`info/overrides/wfpc2_archive_stars.json`, fetched by `scripts/fetch_standard_stars.py`), and the MAST database
  cutouts are dropped. The earlier "4.7% too concentrated" was a small-sample effect: the old kernel was slightly too
  broad. The five stars in our own lens exposures still read 0.98, and four more from the same programme 1.03 +- 0.02,
  so 2% is the honest uncertainty. The error map's model term is now 0.024, from 99 stars.
- **F475X** now mixes STScI's F467M and F606W focus grids (0.70, 0.30) instead of F438W and F606W (0.60, 0.40). The
  focus of all its exposures was refitted.
- **Part of the old limit was the test itself.** A star's flux centroid is about 0.1 px off in UVIS, and centring on
  it makes a star look 1-2% broader than its model. Use the fitted position.
- A colour trend remains: about +-0.5% in F475X; in F600LP the reddest stars are 1% broader than the kernel.

## Sky-only drizzle weights (2026-12-24, for data v4)

Every band is drizzled with weights from the sky, read noise and dark only (`scripts/sky_weights.py`).

**The test that led to it.** The earlier weights included each pixel's own source noise, so a frame that caught less light in a pixel counts for
more, and images come out low. Six bands were re-drizzled with weights from sky, read noise and dark only, on real
data and on simulations with a known answer. Error of the flux inside 0.3":

| band | simulation, shipped weights | real data, shipped against sky-only |
|---|---|---|
| ACS F814W (J1023+4230) | -2.3% | -2.6% |
| WFC3/IR F160W (J1023+4230) | -4.5% | -8.7% |
| WFPC2 F606W (J1023+4230) | -3.7% | -5.4% |
| UVIS F475X (J1405+5243) | -3.0% | -3.5% |
| UVIS F600LP (J1405+5243) | -1.8% | -2.0% |
| WFPC2 F450W (J1029+0420) | -2.6% | -3.1% |

- Sky-only weights recover the simulated truth to 0.4%, and remove the offset of 0.1-0.3 of the noise per pixel that
  the shipped weights leave in rings and blank sky.
- The noise map, sky plus the image's own Poisson noise, stays within 4% of the shipped one: no loss of depth.
- The output grids do not change, so masks and positions stay valid.
- The PSFs hardly depend on the choice: in the six bands the kernel, averaged over 25 injected stars, changes by at most
  0.7% at the peak. A single star at the exact lens centre changes by 1-5%, because only there do the shipped weights see the lens core.

"Shipped" above means data v3 and the first v4 products.

**What changed over all 303 bands** (median; same grids, so masks and positions stay valid):

| camera, filter | bands | flux inside 0.3" | noise in the core | noise at the edge |
|---|---|---|---|---|
| ACS F435W, F555W, F606W, F814W | 97 | +2.1%, +1.3%, +3.5%, +2.1% | 0 to +1% | +1 to +2% |
| UVIS F475X, F600LP, F606W, F814W | 59 | +4.1%, +2.1%, +2.5%, +2.6% | 0 to +1% | +1 to +2% |
| WFC3/IR F160W | 24 | +7.0% | -1% | 0 |
| WFPC2 F450W, F606W, F814W | 117 | +4.4%, +4.4%, +4.6% | +2% | +0.4 to +0.9% |

UVIS F438W (6 bands) has no useful core ratio: the deflector is barely detected. Blank sky rises by 0.1-0.3 of the
noise per pixel. In the simulations the flux inside 1" is recovered to 0.1%; what stays is a constant sky offset of about
-0.2 of the noise per pixel, which comes from the sky subtraction, not from the weights.

**Three things the old weights had hidden, and how they are handled.**

1. *Edges of cosmic rays.* LACosmic leaves 100-400 of them per 40" ACS field. A bright pixel used to get a small weight, so
   they did not show; with sky-only weights they stand at 10-40 sigma. AstroDrizzle's comparison with the median of the other
   exposures (`driz_cr`) now runs after LACosmic, with loose thresholds (`8.0 5.0`, scale `2.0 1.2`). Scale `5.0 3.0` was tried
   and is wrong: it leaves real hits in lens cores (J1226+5457, J1110+3649, J0801+4727: 33-72% extra light in one exposure).
   At `2.0 1.2` one core is clipped, J1451-0239 F814W, where the four exposures agree to 0.7% in flux; that band uses `3.0 2.0`
   (`second_cr_scale` in `lens_cr_params.json`). **Judge such a flag by the flux in a 5x5 box, exposure by exposure**: a cosmic
   ray adds light, an undersampled peak only moves it between pixels.
2. *Hits beside the bad column at x = 2148 of ACS chip 1 (EXTVER 2).* LACosmic does not flag them, and in the two-exposure SWELLS
   bands the other exposure can have the same column there. 12 such hits, and one in J1215+0047 F814W, are flagged by
   hand (`extra_cr_boxes` in the same file). The noise map is high or 1e8 there: no clean data exists.
3. *Warm pixels.* They keep their own noise. The test for "warm" allows for ERR's 1% flat-field term; without it the cores of
   stars above about 20,000 electrons per pixel lost their weight.

The no-CR comparison mosaic keeps the ERR weights: with sky-only ones its cosmic rays pass for stars in the PSF check.

**Found on the way.** The mosaics of J0959+0410, J1205+4910, J1402+6321 and J1420+6019 F555W had been re-drizzled without their
tie to F814W (0.5-1.3" off); the shipped stamps were right, and the tie is back. J0912+0029 F555W had used one 2005 exposure
with a GSC240 position besides the four of 2006; the stamp is now cut from the four, so its noise is 11% higher and its grid moved 0.3 px.

**Noise factors.** All were re-measured on the new mosaics with the patch-median statistic (`AGENTS.md`, *Drizzle correlated
noise*): 1-8% lower than in v3, F160W 2% higher. The UVIS F438W, F606W, F814W and ACS F555W values had still come from the region-wide
statistic, which bright neighbours pull up. The noise changes in the table above are for the weights alone.

**The PSF check in F160W.** F160W's science mosaic is named `nocrrej`, like the ERR-weighted comparison mosaics of the other cameras,
so the check first gave its model stars ERR weights and read bands up to 13% off. `psf_star_check.py` now goes by the `WHTMODEL` card, and real stars
are 2% narrower than the model, as before. ERR weights had also cut into bright stars: one in J0822+2652 kept 43% of the light
its exposures hold. The F160W error maps are about 37% larger than with the old weights; the misfit is the same at every star brightness.

## Positions record repaired (2026-12-24)

Two bands regridded at the same moment corrupted `info/provenance/lens_positions.json`: it held a complete document followed by
leftovers, and lost the J1644+2625 f606W_visit2 update. The record is restored, and those of J0232-0408 f606W and J1037+3517 f450W
now match their position files. The position files themselves were right: in the bands tied to their lens's other bands the
marks sit on the lensed images better than in v3. `regrid_stamp_extras.py` now holds a lock and swaps the file in whole.

## Blank-sky level (2026-12-26, for data v4)

**Decision: record the sky level in the science header, do not subtract it.** The drizzle takes one sky value off each exposure
and leaves a small constant. The stamps cannot measure it: galaxy light still falls at the edge of 162 of 303 (17 of
18 in 12" F160W). The mosaics can (`scripts/measure_sky_level.py`). A subtraction would build one estimate into the pixels; a
header value lets a fit use it as a prior with its error.

| camera | bands | usable | median level | 10-90% | median error |
|---|---|---|---|---|---|
| ACS/WFC | 97 | 95 | +0.019 | -0.039 to +0.104 | 0.081 |
| WFC3/UVIS | 65 | 65 | +0.028 | -0.034 to +0.060 | 0.042 |
| WFC3/IR | 24 | 24 | -0.223 | -0.432 to -0.162 | 0.076 |
| WFPC2 | 117 | 84 | -0.113 | -0.239 to -0.023 | 0.076 |

Levels and errors are in units of the noise per pixel. Tests that the halo is left out (`--validate`):
- *Blank spots.* At 1706 unflagged spots 22-45" from the lenses, the level predicted from the rings around a spot is unbiased
  (median error at most 0.009). It is within 2 errors in 98% (ACS, UVIS), 96% (WFPC2) and 93% (F160W). F160W spots inside 30" sit in
  the real lens's halo; beyond it the scatter is 0.9-1.1 of the error.
- *Injected halos.* A galaxy as bright at 5" as the lens, with an r^1/4 or n = 6 profile and Re up to 6", moves the level by 0.05
  (F160W), 0.015 (WFPC2) and under 0.01 (ACS, UVIS) in the median. The largest single shift is 1.5 errors.
- *Inner radius.* Starting at 35" changes the level by at most 0.5 errors (ACS, UVIS, F160W) and 1.4 (WFPC2).
- *Lens brightness.* A leaking halo would raise the level around brighter lenses. In ACS and UVIS there is no significant trend; in
  F160W and WFPC2 the level is LOWER there (rho -0.42 and -0.58): the drizzle's sky subtraction takes some galaxy light with it.

`SKYFLAG = 1` in 35 bands (33 WFPC2, and J1143-0144 f555W and f814W): the level changes by more than about 0.1 between the inner and
outer half of the region, from an extended halo, group light or a sloping background, which this measurement cannot tell apart.
