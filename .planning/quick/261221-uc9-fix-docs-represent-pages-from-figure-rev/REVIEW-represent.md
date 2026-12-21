# Docs graphics review: docs/represent/*

Scope: 13 pages (everything except index.md), fdars 0.15.0 / fdars-core 0.49.1 (.venv). Every fence ran OK in the background job. I looked at every figure PNG and every embedded diagram PNG, and re-checked numeric claims and API signatures with `.venv/bin/python`.
Severity: **ERROR** = wrong or misleading content, or a broken figure. **IMPRECISE** = overstated, partly wrong or inconsistent. **COSMETIC** = visual or wording polish only.

## Cross-cutting

- **ERROR, dark mode for all 11 concept diagrams.** No represent SVG has a `prefers-color-scheme` rule or `currentColor`, and none has a full-canvas background rect. Titles (`#1a1a2e`), subtitles and labels outside the panels are drawn straight onto the transparent canvas. `docs/stylesheets/extra.css:2-8` (`.fdars-diagram`) has no slate rule, unlike `.fdars-figure` at line 21. In dark mode the titles and subtitles are near-invisible. **Fix:** add `[data-md-color-scheme="slate"] .fdars-diagram { background:#fff; border-radius:8px; padding:.5rem; }` to extra.css. This one rule fixes every diagram on the site.
- **IMPRECISE, PVE normalised over retained components only.** Several pages compute PVE as `ev / ev.sum()` over `n_comp` components. `vert_fpca` / `joint_fpca` `cumulative_variance` are normalised the same way and always reach 1.0 at `n_comp`. This inflates the reported percentages; affected lines are listed per page below. **Fix:** compute the denominator from `fpca(..., n_comp=n-1)` or from the total variance `(w * X.var(0, ddof=1)).sum()`. Document that `cumulative_variance` is relative to the retained components.

## andrews-transformation.md

- **ERROR, :6-7 and API table :308-316.** The page says "the Python fdars has **no** Andrews-curve function". That is false: `fdars.explain.andrews_transform(data, n_grid=100)` exists. It returns `{curves, argvals, n_vars}` on [-π, π] and matches the page's numpy formula to 4e-16. `fdars.explain.andrews_loadings` also exists. **Fix:** rewrite the warning and use `andrews_transform` in the fences (keep the numpy version as an explanation). Add it to the API summary.
- **ERROR, :268-269, fig 5.** The PC axis labels read PC1 54% / PC2 29%. These are normalised over 3 components; the true values are 36.2% / 19.2%, the well-known Wine PCA numbers. **Fix:** use `n_comp=X.shape[0]-1` for the denominator.
- **ERROR, :86 (non-exec block).** `fd.n_obs()` / `fd.n_points()` are properties, so this raises `TypeError: 'int' object is not callable`. **Fix:** `fd.n_obs`, `fd.n_points`.
- **IMPRECISE, :193 and :238.** "holds to machine precision". The measured ratio has std 1.6e-5 and range 1.77235–1.77254, a quadrature-level match rather than machine precision. **Fix:** "to about 1e-5 (quadrature error)". On fig 4 the red line also hides the scatter; draw the line first or use `zorder`.
- **IMPRECISE, :288.** "numerically identical answers to `prcomp`/`kmeans`". These are R names, and k-means depends on initialisation. **Fix:** "PCA on the standardized table (e.g. sklearn PCA); k-means up to initialisation".
- **COSMETIC, figs 1 vs 3.** The cluster colours are permuted relative to the group colours in fig 1, and neither figure has a legend. **Fix:** match clusters to groups (Hungarian matching or majority vote) before colouring, and add legends.
- **COSMETIC, :298 vs :63.** The page recommends m ≥ 200 but the first examples use 120 points.
- **COSMETIC, diagram `andrews-transformation.svg:30,33,77`.**
  - `font="..."` is not a valid SVG attribute, so the table cells render in a serif fallback. Use `style="font:..."` or `font-family` / `font-size`.
  - The tick text `"−π      0      π"` collapses its whitespace, so the three labels sit bunched at the centre. Use three `<text>` elements at x = 0, 82, 164.

## basis-representation.md

- **ERROR, :267-268 and :61.** The page says even Fourier `n_basis` is "adjusted to the next odd number" / "must be odd". In fact `fourier_basis(t, 10)` returns 10 columns, `fdata_to_basis_1d(..., n_basis=10, basis_type="fourier")` returns actual = 10, and fig 2 even shows "Fourier (K=18)". **Fix:** state that even values are accepted as-is (the last sine has no cosine pair), or recommend odd values without claiming an adjustment.
- **ERROR, :391-399.** The CV example passes `lambda_=1.0`. The note at :119-126 says a positive `lambda_` flattens the curve toward the largest `n_basis`, and indeed this call returns `optimal_nbasis=29` of max 30. Separately, the `basis_nbasis_cv` docstring says "default 1.0" but the signature default is 0.0; fix that in `src/`. **Fix:** drop `lambda_=1.0` from the example.
- **IMPRECISE, :51 vs fig 1.** The prose says "With only 4 basis functions…", but the legend shows `n_basis = 6`: a B-spline request of 4 returns actual 6. **Fix:** loop over values whose actual count equals the request (6, 8, 20), or say "the smallest basis (6 functions)".
- **IMPRECISE, :342 vs fig 4.** "λ≈1e-2 strikes the balance". The λ=1e-2 fit (edf 20.1) is nearly as wiggly as λ=1e-4 (edf 22.9). λ=1 (edf 10.7) is the panel that tracks the sinusoid, and λ=1e2 is not "almost a straight line" (edf 4.4). **Fix:** say the λ=1 panel balances, and describe 1e2 as oversmoothed.
- **COSMETIC, :411.** The `plt` snippet has no `import matplotlib.pyplot as plt`.
- **COSMETIC, diagram `basis-representation.svg`.**
  - The caption says "15 coefficients" but 6 bars are drawn.
  - The "reconstruction" label touches or overlaps the bottom border of the panel.

## depth-functions.md

- **ERROR, :554 vs output of :533.** "All methods assign low depth to the planted magnitude outlier (index 0)". The printed `outlier_rank` values are 1, 11, 0, 0, 11, 11, 11, 11, 11, so only `epigraph_index` and `half_region` rank curve 0 lowest. `hypograph_index` puts it 24th of 25, which is expected because it is shifted up, and `l_infinity` ranks it 10th. The printed label `outlier_rank=` is the argmin index, not a rank. **Fix:** print `rank_of_0 = (d < d[0]).sum()` and rewrite the paragraph to say which methods flag it and why hypograph does not.
- **ERROR, :515.** `half_region` is described as "…maximised". It is the minimum of the epigraph and hypograph indices; verified, outlier value 0.04 = min(0.04, 0.40). **Fix:** "the smaller of the epigraph and hypograph indices".
- **ERROR, :432 vs fig 4.** "All three measures pick the same red median curve". MBD and FM pick #30, but Random Tukey picks #13, as the legend in fig 4 shows. **Fix:** say MBD and FM agree and RT picks a different median; also use a seeded RT.
- **ERROR, :436 and :459 vs fig 5.** "small bandwidth → steep; large h flattens". The figure shows the opposite for small h: h=0.25 is the flattest curve (a plateau at 0.84), because each curve only sees its own kernel mass. h=0.5 and 1.0 are the steepest. **Fix:** describe the non-monotone behaviour: too-small h means only self-similarity counts and all depths are equal; too-large h also flattens. Or use h values around the median pairwise L2 distance.
- **IMPRECISE, :357 vs fig 2.**
  - "BD and RT push the shape outlier much lower": in BD and RT the shape bar ties with many normal curves (0.067 and 0.03).
  - "every measure drives the magnitude outlier to near-zero": BD gives it 0.067, the same as many normal curves.
  - MEI is an epigraph index, not a depth. It scores the up-shifted outlier low only because the shift is upward; a downward shift would score near 1.
  - **Fix:** soften the claims and add a note on MEI's direction.
- **IMPRECISE, :393 vs fig 3.** "The plain black mean is visibly lifted off the true signal". With n=40 and a +3 outlier the lift is 0.075, and black and blue overlap in the plot. **Fix:** use n=15 or a larger shift, or plot the difference to the truth.
- **IMPRECISE, :275 and :502.** "All `_1d` variants have `_2d` counterparts". `band_2d`, `modified_band_2d` and `modified_epigraph_index_2d` do not exist, and `functional_spatial_2d` has no `argvals`. `random_projection_deriv_1d` is in the module but not documented. **Fix:** list the actual 2-D set and add RPD.
- **IMPRECISE, :518.** The ERL description ("time inside central band weighted by rank") is wrong. ERL is the lexicographic ordering of pointwise rank vectors (Myllymäki et al. 2017).
- **COSMETIC, diagram `depth-functions.svg`.**
  - The "0.92" value label touches the right border of the panel.
  - "mode" should be "modal".
  - "all 11 methods" does not match the page's 13 method strings plus the individual functions.

## distance-metrics.md

- **ERROR, :76, :83 and API.** `p=float('inf')` is broken: `lp_self_1d(X, t, p=inf)` returns 1.0 for every off-diagonal pair. The true sup-norms are 1.49 and 4.33. The cause is the `x^p` then `^(1/p)` path: `^(1/inf)` is `^0`, which gives 1. The docstring also advertises inf. This is a library bug, in the binding or fdars-core. **Fix:** special-case `p == inf` as a max-abs, or remove inf from the docs until fixed.
- **ERROR, :251 vs fig 3.** "…it decreases as γ grows". The plotted divergence *increases* monotonically, 0.5 → 13.7 for γ 0.01 → 10. **Fix:** rewrite as "it grows with γ, from about the hard-DTW scale".
- **ERROR, :390 vs fig 4.** "no clear diagonal trend… nearly orthogonal". The scatter shows a strong positive correlation, roughly r≈0.8. **Fix:** report `np.corrcoef(amp, phase)` and describe them as correlated in this sample. To demonstrate complementarity, use a design with independent amplitude and phase perturbations.
- **IMPRECISE, :17.** "Self-distance matrices are symmetric with zeros on the diagonal". `soft_dtw_self_1d` has a negative diagonal (about −77 to −84). **Fix:** add "except soft-DTW (use the divergence)".
- **IMPRECISE, :48 vs fig 1.** No "bright block for the shifted half" is visible in the L² or Hausdorff panels; the pattern is row and column stripes. **Fix:** sort or label the shifted rows, add a separator line at 12, or soften the wording.
- **IMPRECISE, :185-191.** The title compares L² = 0.890 (integrated, rooted) with DTW = 0.023 (un-integrated, un-rooted sum over samples). The units differ, so "several times larger" (actually 39×) is not a fair comparison. **Fix:** note the convention, or compare against `dtw / m` with a square root.
- **COSMETIC, diagram `distance-metrics.svg`.** Fine. The caption "symmetric, zero diagonal" should note the soft-DTW exception.

## dtw-toolkit.md

All numbers match the outputs: cost ratio 13.05×, 62/16/12 pruning, mean peak 0.60, GAK values. The paths are monotone.
- **IMPRECISE, fig 2 vs :194.** The DBA barycenter has a jagged staircase and a spike at the peak. The prose says both barycenters "keep the shape". **Fix:** mention that DBA produces non-smooth artefacts (plateaus and spikes), or show more iterations or a `barycenter_size` choice.
- **COSMETIC, diagram `dtw-search.svg`.** The panel says "per candidate, cheapest first" but lists LB_Keogh O(n) before LB_Kim O(1). Per :133, LB_Keogh orders the visits. **Fix:** "1. order by LB_Keogh", or drop "cheapest first".

## elastic-fpca.md

- **ERROR, :220-260, fig 4 (amplitude modes).** The plot uses `mean ± 2√λ · eigenfunctions_f`, but λ (4.66) lives in the SRSF coordinates (unit Euclidean `eigenfunctions_q`), and `eigenfunctions_f` is unnormalised (max about 2.2). The plotted modes reach +5.7 / −3.8, while the aligned peak heights have SD 0.27. The median-subtraction "DC offset" hack at :241-244 is a symptom of the same problem. The prose about mode 2 adjusting sharpness is also not what is shown: mode 2 changes height. **Fix:** compute the modes in function space, either as `mean + 2·sd(score_k)·φ` from an L2-normalised FPCA of `aligned_data`, or by SRSF-inverting `mean_q ± 2√λ q_k`. Rewrite the prose from the corrected plot. Separately, document or fix the scale of `eigenfunctions_f` in the binding.
- **IMPRECISE, :318-361, fig 6.** "Amplitude vs phase share of total variance" sums `vert_fpca` eigenvalues (SRSF space) and `horiz_fpca` eigenvalues (shooting-vector space). These units are not comparable, which the note at :321 itself warns about for `balance_c`. The 44% is therefore arbitrary. **Fix:** relabel it as a unit-dependent ratio, or compare the cross-sectional variance before and after alignment (84% reduction, already printed at :139) instead.
- **IMPRECISE, :401 vs fig 7.** Both curves are truncated to n_comp=5, so ordinary FPCA reaches 1.0 at k=5 and crosses 95% at k=4. With the full denominator it crosses at k=5 (0.937 at k=4). **Fix:** use the full denominator, per the cross-cutting note.
- **IMPRECISE, :217.** `cumulative_variance` is described as a "Cumulative variance fraction" without saying it is relative to the retained components.
- **IMPRECISE, :264.** "tangent space at the identity warp". The shooting vectors are taken at the Karcher mean `mean_psi`.
- **COSMETIC, diagram `elastic-fpca.svg`.**
  - The left-panel bumps and the amplitude-mode glyph have vertical drops (sawtooth), not smooth bumps.
  - The "amplitude modes" label is jammed under the panel title.
  - Large empty area in the right panel.

## elastic-ts-distances.md

OK. The heatmap matches every sentence at :89-93, and the SBD numbers (0.0188, shift −5; 0; 0.5 with shift 30) match :123.
- **COSMETIC.** The heatmap row set (`dtw`, `sbd` included; `wddtw`, `shape_dtw` omitted) differs from the 10-metric table above it. Add a sentence saying so.

## fpca.md

- **ERROR, :178 and :205 vs fig 4.** "girls sit above the axis and boys below… a curve high on PC2 belongs to an early maturer". The figure shows the opposite: boys' mean PC2 is +8.8 (92% above 0) and girls' is −6.4 (80% below). φ₂ is negative at ages 8–13 and positive at 18, so high PC2 means a *late* maturer. **Fix:** swap the wording, or better, fix the eigenfunction sign in code (e.g. flip φ₂ so that it is positive mid-childhood) and write sign-agnostic prose.
- **ERROR, :248 vs fig 5.** "elbow at K=2… long low tail… crosses 95% within the first few components". The data are rank-5 (`n_basis=5`), so the eigenvalues are 1.05/0.46/0.31/0.25/0.19 and then exactly zero. The elbow is at K=5, and 95% is reached only at K=5 (0.918 at K=4). **Fix:** rewrite the text, or simulate with decaying eigenvalues and noise so a real elbow appears.
- **ERROR, :80 vs fig 1.** "The mean (red) traces the average sine-like shape". The mean is flat at about 0 because the simulation is zero-mean. **Fix:** "the mean is close to zero (the simulation is centred)", or add a mean function to the simulation.
- **ERROR (rendering), :333-335.** The paragraph appears twice, and the second copy is indented 4 spaces after a blank line, so it renders as a code block. **Fix:** delete line 335.
- **IMPRECISE, :72, :129, :146, :159.**
  - Fig 1's legend shows 60/26/14%; the full-denominator values are 51/22/12%.
  - The growth bar chart (n_comp=4) shows 82.1 / 95.8%, but the mode panels (n_comp=3) show PC1 83.1%. The two figures disagree, and the validation block prints the true 81.0 / 94.5%.
  - **Fix:** use the full denominator everywhere and update :146 to "about 81% / 94.5%".
- **IMPRECISE, :489.** "FPCA is mathematically equivalent to classical PCA of the data matrix". Not exactly, when the quadrature weights are non-uniform, as for the growth ages. **Fix:** add "…with uniform grid weights".
- **IMPRECISE, :389 vs fig 7.** "distinct regions". Clusters 1 and 3 overlap heavily in the PC1–PC2 plane; only cluster 2 (PC1 > 20) is separate.
- **COSMETIC, diagram `fpca.svg`.**
  - The "μ̂ ± 2√λₖ · φₖ" label is struck through by the orange curve.
  - The combining hat renders as "μˆ". Use `μ̂` set inside a tspan, or "mu-hat" text, and move the label below the curves.

## imputation.md

Figure OK: linear, mean and constant fills behave as described, with flat linear extension at the boundaries.
- **IMPRECISE, :109.** "argvals (must be regular grid)". This is false: the linear method uses argvals spacing (`[0, nan, 10]` on t = [0, 1, 10] gives 1), and the example itself uses the irregular growth ages. **Fix:** "sorted evaluation points (may be irregular)".
- **COSMETIC, diagram `imputation.svg`.**
  - The "boundary gap" and "flat (boundary)" labels touch the right edge of the Linear panel.
  - The footer sentence sits on the panels' bottom border.

## interpolation.md

- **ERROR, figs 1 and 2, the worst issue in this section.** Cubic `spline_interpolate` blows up on the non-uniform growth grid: values reach ±169,000 cm between ages 4 and 7, where the spacing changes from 0.25 to 1. Every figure on this page shows this garbage, and so do `Fdata.upsample` / `downsample` (the downsample panel peaks at 65,000 cm). It is a library bug: with order=2, the linear method, or a uniform grid the maximum is 195, which is correct. **Fix:** fix knot placement for irregular argvals in fdars-core or the binding (e.g. use the data points as knots, i.e. a true interpolating spline). Until then, use a uniform-grid dataset or `order=2` on this page and add a warning. Also check other pages that call `Fdata.resample` or `interpolate` on growth data.
- **ERROR, :21, :183 and :189.** "exact interpolation… passes through all observed values" and "Result depends on noise level: No". `spline_interpolate(X, t, t)` deviates from the data: 7e-5 on a smooth uniform series, 0.45 cm on growth, and 0.96 on noisy data. It is a least-squares B-spline fit, not an interpolant. **Fix:** describe it as a regression B-spline, or fix the binding to interpolate.
- **IMPRECISE, :166.** `fdata_interpolate_with_policy` takes `method="linear"`, not `order`, and its default is linear rather than spline. **Fix:** correct the signature and description.
- **COSMETIC, diagram `interpolation-policy.svg`.** The "t₀+2L" tick touches the right edge; "flat clamp" sits away from the clamped segments.

## optimal-design.md

OK. All numbers match: t = [0.75, 1.0, 0.55]; 2.245 → 0.0186; better than 99% of random designs; hand-picked design 0.0226, about 21% worse; the D design differs.
- **COSMETIC, fig 1.** The step labels "3 1 2" are clipped at the top of the axes. **Fix:** put them in `transform=ax.get_xaxis_transform()` at y = 1.01.

## pace-fpca.md

- **ERROR, :27.** The score formula uses Σᵢ = λ̂ₖ φ̂ₖ φ̂ₖᵀ + σ̂² I, a single component. PACE uses Σᵢ = Φᵢ Λ Φᵢᵀ + σ̂² I, summed over all retained components (Yao et al. 2005). **Fix:** correct the formula.
- **ERROR / IMPRECISE, :72-111, fig 1.** The simulated curves are all `sin(2πt) + noise`, with no between-curve random effect. The "recovered eigenfunctions" therefore model noise plus mean-estimation bias (λ = 0.027 / 0.010). The PACE mean is visibly biased, 0.49 instead of 1.0 at t = 0.25. That is the expected effect of a Gaussian kernel with sd = 0.2 on a full sine period (attenuation exp(−(2π·0.2)²/2) ≈ 0.45), and it is still about 0.25 off with n = 100, bw = 0.05. **Fix:** add random scores (as in :219), use a smaller bandwidth, and revise the bandwidth advice at :47 and :132 ("0.15–0.3 of the domain") because it oversmooths one-period signals.
- **IMPRECISE, :138 vs output.** "PACE recovers a consistent estimate". The PACE eigenvalue is 0.865 against 1.808 for dense FPCA (truth 2.25), and corr = 0.83 with a visibly different shape. **Fix:** soften the claim, or use more curves or a smaller bandwidth so the comparison actually demonstrates recovery.
- **IMPRECISE, :162-163.** The comment says "singular_values are sqrt(n·λ)" and the code uses `sv**2/n`, while fpca.md states and verifies λ = s²/(n−1); I confirmed that score variance equals s²/(n−1). **Fix:** use `/(n - 1)`.
- **COSMETIC, :115, :119, :134.** The `reg.fpca` alias is used in prose without being defined.
- **COSMETIC, diagram `pace-fpca.svg`.**
  - "φ₁(t) — PC 1" overlaps "51 uniform grid pts (common work grid)".
  - The "PACE mean" label floats away from its curve.
  - The orange mean line has the same colour as one curve's dots.

## streaming-depth.md

- **IMPRECISE, :125-133 vs :157.** The validation admonition says it "re-runs the streaming loop", but it uses a 5th-percentile threshold instead of the boxplot rule. **Fix:** use the same rule, or say so.
- **IMPRECISE, :183, :288, :454.** "q1 − 1.5 IQR… the same rule the functional boxplot uses". The Sun & Genton functional boxplot inflates the 50% central-region envelope by 1.5× in curve space. It is not a lower fence on depth values. **Fix:** call it "a boxplot rule on depth values (inspired by the functional boxplot)".
- **IMPRECISE, :50-53 vs depth-functions.md:127.** The FM pointwise depth is given as 1 − |½ − F|, with range [½, 1]. The depth page uses 2·min(F, 1−F), which is what the default `scale=True` computes. **Fix:** use one formula.
- **IMPRECISE, :123 vs fig 1.** There are 8 false alarms (steps 5, 15, 21, 23-25, 27, 49) against 4 true detections, including a run of 4 right before the burst. "A handful… easy to distinguish" is generous. **Fix:** say "about 8 false alarms, several in a run just before the burst".
- **IMPRECISE, :357 and :363 vs fig 4.**
  - "EWMA crosses cleanly and *stays* alarmed": the EWMA recovers above the LCL at steps 38-42 and returns near the limit at 58-59.
  - "raw chart lets through": the raw depth drops to about 0 many times after the creep, so the 2% raw limit would fire repeatedly.
  - **Fix:** count `raw_alarm` and `ewma_alarm` before and after the creep and print both. Retitle the figure if needed.
- **COSMETIC, :292.** "a Shewhart chart's exponentially weighted moving average". EWMA is Roberts' chart; say "the EWMA chart (Roberts 1959)".
- **COSMETIC, diagram `streaming-depth.svg`.**
  - The "alarm" label is crossed by the green depth line.
  - The legend item "new" is grey rather than red, so the key is ambiguous.

## OK pages

- **elastic-ts-distances**: one cosmetic note.
- **optimal-design**: one cosmetic note.
- **dtw-toolkit**: figures and numbers correct; one imprecise note and one diagram cosmetic.

## Counts

ERROR 23 (incl. 1 ERROR/IMPRECISE; dark-mode counted once) · IMPRECISE 29 · COSMETIC 18
