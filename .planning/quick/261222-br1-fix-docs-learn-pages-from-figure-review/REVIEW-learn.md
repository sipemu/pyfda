# Figure/graphics review — docs/index.md + docs/learn/*.md

Reviewed against fdars 0.15.0 / fdars-core 0.49.1 (.venv). Figures from the
figreview runner; concept diagrams rendered with rsvg-convert on white.
Static (non-exec) code claims were checked by running them in .venv.

Severity: ERROR = wrong / broken / misleading; IMPRECISE = inaccurate claim or
stale wording; COSMETIC = visual / wording polish.

---

## Cross-cutting (all six learn concept diagrams)

- **ERROR — dark mode: diagram titles invisible.** `docs/assets/diagrams/{introduction,smoothing,derivatives,irregular-sampling,simulation,custom-plotting}.svg`
  have no background rect and no `prefers-color-scheme` handling; `.ttl` is
  `fill:#1a1a2e`, `.sub` `#6c757d`, and they sit outside the light panels. In the
  slate scheme the `<img class="fdars-diagram">` is transparent on a dark page, so
  the title and subtitle are close to invisible. `docs/stylesheets/extra.css:2-8` gives
  `.fdars-figure` a light backing in slate (l.21-25) but not `.fdars-diagram`.
  *Fix (one line, site-wide):* add
  `[data-md-color-scheme="slate"] .fdars-diagram { background:#fff; border-radius:8px; padding:.5rem; }`
  to extra.css (or add a `<rect width="100%" height="100%" fill="#fff"/>` as the first child of each SVG).
- **COSMETIC — footer caption struck through by the axis line.** In the right-hand
  panel of every learn diagram the caption text at y=250 sits on the panel's
  baseline (`<line y1="120">` inside `translate(...,124)` = y 244), so it looks crossed out:
  introduction.svg:65 ("one object · many operations"), smoothing.svg:54,
  irregular-sampling.svg:69, simulation.svg:65 and :29 (left-panel "λ (decay)"), custom-plotting.svg:60.
  *Fix:* move the right-panel baseline up (y1=y2=108 in the group) or move the caption to y=254
  and grow the panel rect height from 188 to 196.

---

## docs/index.md

Live example (fences l.56, l.80): runs OK; output `converged: True`, variance
0.0601 → 0.0014. Figure index_1: the left panel shows misaligned two-peak curves with a blurred mean, the right panel aligned
curves with a clean Karcher mean at about 0.37 / 0.70, close to the template's 0.35 / 0.70. The figure matches the prose (l.52-54). OK.

- **IMPRECISE — the elastic-alignment area thumbnail shows the opposite of alignment.**
  `docs/assets/thumb/elastic-alignment.svg` (index.md:107) draws two faint shifted
  peaks plus a bold *broad, flattened* peak between them, which is what a cross-sectional
  mean looks like. The arrow implies "shift", but the bold result reads as the blurred
  average, not a registered template. *Fix:* make the bold curve a sharp peak with the same width and height as
  the faint ones, placed at the average location (path like `M30 128 C110 124 130 52 156 52 C182 52 202 124 298 116`),
  or draw both faint curves re-aligned on top of it.
- **COSMETIC — the Berkeley-growth gallery thumb does not read as growth or alignment.**
  `assets/thumb/ex-growth-alignment.svg` (index.md:176) is a curve shooting up
  near-vertically to a ringed point, with a flat shaded area to its right. It does not read as a height
  curve or a velocity spurt. *Fix:* draw 2–3 velocity curves with pubertal peaks at different
  ages, plus one aligned bold peak.
- **COSMETIC — the Canadian-weather thumb has its peak in the wrong place.** `assets/thumb/ex-canadian-weather.svg`
  (index.md:186): the curves peak at about 1/3 of the year and fall to the end. Temperature curves peak mid-year
  (July). *Fix:* centre the hump.
- **COSMETIC — the scalar-on-function thumb has a confusing "y".** `assets/thumb/scalar-on-function.svg`
  (index.md:117) puts a red dot on the y-axis *and* a "y" label above the curve, so the curve
  reads as the response. *Fix:* put the "y" label next to the dot and label the curve "x(t)".
- **COSMETIC — low-contrast thumb labels in dark mode.** "faulty" (#3f51b5) in
  ex-biopharma-monitoring.svg and "UCL" (#6610f2) in process-monitoring.svg are
  dark-on-dark in slate. The `.fdars-area img` background is a 7 % tint over a transparent
  card (extra.css:442-449). *Fix:* lighten these fills in slate, or give the thumb a
  white or near-white backing.
- **COSMETIC — callable count differs from the references page.** index.md:24 and :237 say 571
  public callables, which matches ai-capability-map.md:5 and llms.txt. references.md:10-12 says
  "33 of 599 public callables" and "all 599 callables". The commit message says 599 total and 571 public, so the word "public" in
  references.md:10 is wrong. *Fix:* in references.md write "599 callables (571 public)" or drop "public".
- Counts checked OK: 24 worked examples (25 md minus index), 28 sklearn estimators,
  pandas plus numpy as runtime deps (matches pyproject).

---

## docs/learn/introduction.md

Diagram (introduction.svg): OK apart from the cross-cutting issues. The small ringed marker on the
right-panel curve is unexplained (COSMETIC: drop it, or label it "evaluate anywhere").

- **IMPRECISE — the static outputs assume a different `fd` than the one in scope.** Reading top to bottom, `fd`
  is rebound at l.172 to the 50-curve `simulate` sample. The comments then disagree with each other:
  l.252 `(5, 100)` is OK; **l.257 says `(20, 50)`, but the actual value is `(50, 50)`**; **l.309 says `(30,)`, but the actual value is `(50,)`**
  (l.357 and l.400 correctly use 50). *Fix:* change l.257 to `# (50, 50)` and l.309 to `# (50,)`.
- **IMPRECISE — l.71 "The only runtime dependency is NumPy."** pyproject `dependencies = ["numpy", "pandas"]`
  and index.md:224 already says NumPy and pandas. *Fix:* "Runtime dependencies are NumPy and pandas."
- **IMPRECISE — l.348-350: `kernel_functional_spatial` is listed as available via `fd.depth(...)`,
  but it raises.** `fd.depth("kernel_functional_spatial")` gives `TypeError: kernel_functional_spatial_1d()
  missing 1 required positional argument: 'argvals'`, because `Fdata.depth` (fdata_class.py:959-962) never passes
  argvals. *Fix:* drop it from the list, or say "(needs `argvals=fd.argvals`)". Better, fix
  `Fdata.depth` to forward argvals where the native function takes it.
- **IMPRECISE — l.365: the `Fdata.distance` route fails for `dtw`, `soft_dtw` and `fourier`.**
  `Fdata.distance` (fdata_class.py:985-987) always passes `self.argvals` as the 2nd positional argument, so
  `fd.distance(method="dtw"|"soft_dtw"|"fourier")` raises (argvals lands in `p`, `gamma` or `n_basis`). The Fdata
  docstring itself names `"dtw"` as an example. `hausdorff` and `hshift` work. *Fix (docs):* say these
  variants are called via `fdars.metric.*_self_1d` directly. *Fix (code):* make `Fdata.distance` pass
  argvals only to metrics whose signature takes it.
- **IMPRECISE — l.479 figure title "Outlier detection via magnitude-shape depth".** MS is an
  *outlyingness* measure, not a depth, and the code flags `argmax(hypot(|mag|,|shape|))` rather than
  MS's own cutoff. *Fix:* title "…via magnitude-shape outlyingness" and say in l.452-454 that we take the
  curve with the largest MS distance.
- **IMPRECISE — l.539-542 "500×500 L2 distance matrix in milliseconds".** Measured
  `Fdata(randn(500,1000)).distance("lp")` takes about 0.32 s. *Fix:* "in well under a second".
- Fence outputs: see the "Fence run results" section at the end.

---

## docs/learn/smoothing.md

Diagram (smoothing.svg):
- **IMPRECISE — the middle panel is headed `nadaraya_watson()` with "local averaging", but its pills
  list basis expansion and P-spline.** Those are not Nadaraya-Watson. *Fix:* retitle the
  panel `smooth(...)`, `smoothing / basis`, or "pick a smoother", and give the sub-caption "kernel, k-NN or penalized basis".

Text and static code:
- **ERROR — l.374-377 `fdata_to_basis_1d` returns a tuple.** `coefs = fdata_to_basis_1d(...)` gives
  `(coefficients, n_basis)`. Passing it to `basis_to_fdata_1d` raises
  `TypeError: argument 'coefficients': 'tuple' object is not an instance of 'ndarray'`.
  irregular-sampling.md:277 documents the tuple correctly. *Fix:* `coefs, nb = fdata_to_basis_1d(...)`
  and `basis_to_fdata_1d(coefs, age, nb, basis_type="bspline")`.
- **ERROR (method, upstream fdars-core) — l.351-359 `knn_gcv` always returns `optimal_k = 1` on
  this data.** On the noisy girls' curves (σ = 2 cm, so leave-one-out error should be at least about 2σ² = 8) it gives
  `cv_errors[0]` ≈ 1.0–2.7 and picks k = 1 for each of the first four curves. The cause is in
  fdars-core `src/smoothing.rs:806-829`. For k=1 on an equispaced stretch the 1st and 2nd neighbour distances tie,
  so `h = d_k`, `u = 1`, and the Epanechnikov weight is 0. Then `den = 0` and the fallback `y_hat = y[i]` returns the
  *held-out value itself*, giving zero LOO error. The same happens for any k whose k-th and (k+1)-th distances tie.
  *Fix upstream:* fall back to the unweighted mean of the k neighbours (or use `h = d_{k+1}·(1+ε)`), never to `y[i]`.
  *Fix docs meanwhile:* do not advertise `knn_gcv`, or print its output and note the problem.
- **IMPRECISE — l.562-564 "GCV settles on roughly 8 EDF with a GCV score near 5.7".** For the
  `smooth_basis_gcv(..., n_basis=25)` call directly above, the actual values are **EDF 10.05, GCV 5.62**. EDF ≈ 8.26 / GCV 5.60
  is `pspline_fit_gcv`. *Fix:* "roughly 10 effective degrees of freedom with a GCV score near 5.6".
- **IMPRECISE — l.52 "fdars ships it via `docs_data.load_growth`".** `docs_data` is the docs-build
  helper in `scripts/`, not part of the fdars package. *Fix:* "the docs load it with the `docs_data.load_growth` helper"
  (derivatives.md:40-41 already phrases it this way).
- **COSMETIC — the l.458 fence is `html="1"` but prints plain text.** Its three lines collapse into one
  paragraph, and the internal marker `FDARS_FENCE_OK` is shown to readers. *Fix:* wrap the output in
  `print("<pre>")…print("</pre>")` as irregular-sampling.md:449-454 does (or use `result="text"`), and drop the marker.
- **IMPRECISE — l.411 / l.481-485: AIC is said to pick "slightly more complex models" than GCV.** On this data,
  `optim_bandwidth` with gcv, cv and aic all return the identical h = 1.7108. `basis_nbasis_cv` gives
  GCV → 11 but AIC → 20, the *opposite* of l.443's "AIC's stronger EDF penalty pushes toward sparser
  representations". *Fix:* remove the directional claim at l.443 ("AIC … sparser"), which contradicts l.411.
- Static outputs that do match: smoothing matrix (31,31) equals the NW fit; `local_polynomial` degree 0 and 1 equal NW and LL;
  `smooth_basis_gcv` output shapes (54,31) and (54,25); the `basis_nbasis_cv` keys.

---

## docs/learn/derivatives.md

Diagram (derivatives.svg):
- **ERROR — the acceleration curve has the wrong sign.** derivatives.svg:56: the velocity (l.51) rises
  until x≈90 and then falls, so x″ must be positive on [0,90] and negative after. The drawn x″ starts
  positive, crosses zero at x≈25, has its trough at x≈60 (while velocity is still rising), and is back above zero
  at x≈100–156, where velocity is falling. *Fix:* use the path
  `M0 14 C30 10 60 14 90 30 C112 42 132 46 156 40` (baseline y=30): positive before the velocity peak,
  zero at the peak, negative after.
- COSMETIC: the pill "finite differences" is fine. The 2nd-order accuracy claim holds (see the fence results).

Text and static code:
- **ERROR — l.593-602 "Practical workflow" features pick the *infant* peak.** `v.max(axis=1)` is the
  velocity at age 1 for 48 of 54 girls, and `a.min(axis=1)` is at age 1.5–2 for 49 of 54. So "max_velocity" is not
  peak pubertal velocity, and the printed correlation with age at PHV is a meaningless r = 0.10.
  *Fix:* restrict both to the pubertal window:
  `"max_velocity": v[:, pubertal].max(1)`, `"min_acceleration": a[:, pubertal].min(1)`.
- **IMPRECISE — l.53 "yearly up to age 8, then biannual".** The real grid is quarterly from 1 to 2
  (1, 1.25, 1.5, 1.75, 2), then yearly to 8, then every half year. *Fix:* "quarterly in the second year, yearly
  to age 8, then half-yearly".
- **IMPRECISE — l.444-453 the central-difference formula and O(h²) claim are for uniform grids.** On the growth
  grid (non-uniform at ages 2 and 8) the 3-point quotient is only first-order at the junctions. *Fix:* add
  "(on non-uniform grids the quotient is first-order where the spacing changes)".
- Static numbers that match: PHV mean 11.4, SD 1.1, range 9.5–14.0; correlations 0.699 / 0.442;
  `fd_d2.shape` (54,31); `fd.summary()` exists. The λ-sweep claims (reference peak near 10–10.5; λ=10 a monotone decline)
  agree with the computed velocities.

---

## docs/learn/irregular-sampling.md

Diagram (irregular-sampling.svg):
- **IMPRECISE — the right-panel dots are not on the curves.** The 5 dots on the vertical grid lines
  (meant as "evaluated on the common grid") sit off both curves (e.g. x≈1160,y≈407 is below
  both). *Fix:* place each dot on the bold curve at its grid line.
- **COSMETIC — the pill text "evaluate on common grid" overflows its 136-px pill** (irregular-sampling.svg:47).
  *Fix:* shorten it to "eval on shared grid" or widen the pill.

Text:
- **IMPRECISE — l.28-37 "The Python fdars bindings do not expose that class".** fdars 0.15 has
  `fdars.pace_fpca.irreg_fdata_from_lists` → `PyIrregFdata` and `pace_fpca(...)` (PACE, Yao-Müller-Wang
  2005, which the page cites at l.588). There is also `alignment.sparse_curves_from_irreg`. The class is an opaque
  handle with no mean/metric methods, so the core message stands, but the page never mentions the
  native sparse route. *Fix:* in the note add "for genuinely sparse designs, `fdars.pace_fpca` takes ragged
  lists directly via `irreg_fdata_from_lists` and estimates mean, covariance and FPC scores by PACE; see
  [PACE FPCA](../represent/pace-fpca.md)". Also add it to "Next Steps".

---

## docs/learn/simulation.md

Diagram (simulation.svg):
- **IMPRECISE — `gaussian_process` is drawn as a pill inside the `simulate(...)` box.** It is a
  separate function, not a `simulate` option. *Fix:* rename the pill to "eval_type decay", and mention
  `gaussian_process()` in the sub-caption ("or gaussian_process()").
- **COSMETIC — the λ bars float above the baseline** (simulation.svg:27: bars end at y=114, baseline at 120), and the
  "λ (decay)" label (l.29, y=127) crosses the axis line. *Fix:* make the bars end at y=120 and put the label at y=134.

Text:
- **IMPRECISE — l.186 / l.637-639: "wiener … rough, drifting paths of Brownian motion" and "non-differentiable,
  random-walk-like paths".** With `n_basis=5` (l.177) or `n_basis=10` (l.624) the truncated KL sum is a finite
  sum of sines, which is smooth (C^∞). It is not rough. *Fix:* "smooth, low-frequency approximations to Brownian paths;
  raise `n_basis` (e.g. 100) for visibly rough paths". Alternatively set `n_basis=100` in the l.624 fence.
- **COSMETIC — l.465 / l.609 cost notation mixes m and M** ("O(m³) … O(nM)"). KL costs O(n·m·K).
  *Fix:* "O(m³) once vs. O(n·m·K) for KL".
- **COSMETIC — l.741 "the depth-based median falls in the expected group".** No group is "expected".
  *Fix:* drop the clause, or print which group the median comes from.
- Checked OK: the `simulate`/`eigenvalues` defaults (fourier/linear) and eigenvalue formulas (1/k, e^{-k},
  1/((k-½)²π²)); orthonormal eigenfunctions; the seed reproducibility claim; `covariance_matrix` supporting only
  gaussian and exponential; GP kernels gaussian, exponential, matern and periodic; no "brownian" kernel.

---

## docs/learn/custom-plotting.md

Diagram (custom-plotting.svg):
- **ERROR — the subtitle "fdars ships no plotting layer"** (and the page text at l.7, see below). The right panel is captioned
  "mean ± sd band + median", but only a mean line plus band is drawn, with no median. *Fix:* subtitle
  "draw curve families with plain matplotlib (or `fdars.plot` for ready-made views)". Caption "mean ± sd band".

Text:
- **ERROR — l.7 "fdars deliberately ships **no plotting layer**".** `fdars.plot` exists in 0.15.0 with
  `plot_fdata`, `plot_mean_band`, `plot_boxplot`, `plot_fpca`, `plot_alignment`, `plot_outliergram`,
  `plot_spm_chart` and `plot_tolerance_band` (`fdars[plot]` extra, index.md:210). *Fix:* "fdars ships a small
  `fdars.plot` module for standard views; this guide shows how to build custom figures directly with
  matplotlib." Also rename the l.793 helper (it shadows `fdars.plot.plot_fdata`) or point to it.
- **IMPRECISE — l.586-588 "central curves at the bottom, outliers at the top" contradicts the code.** The code
  sorts shallow → deep with `origin="lower"`, so outliers are at the bottom and deep curves at the top, and the
  ylabel (l.609) says "deep at top". *Fix:* the prose should say "outliers at the bottom, central curves at the top".
- **COSMETIC — l.211-212 "36 raw curves"** in the ±sd section, whose fence uses 25+25 = 50 curves. *Fix:* "50 raw curves".
- **COSMETIC — l.72-75 "Fdata accessors … return Rust-backed sequences".** `fd.data`, `fd.argvals` and `fd.mean()`
  are plain `numpy.ndarray`. *Fix:* soften to "most fdars functions return NumPy arrays; `np.asarray` is a
  harmless safety net".

---

## Fence run results and figure findings (all fences: 0 runtime errors)

All 61 exec fences on the 7 pages ran OK. index has 2 fences, introduction 5, smoothing 8, derivatives 8,
irregular-sampling 10, simulation 13 and custom-plotting 16. Printed numbers checked: derivatives fence 7 gives
max interior error 0.00273 and ratio 4.09, matching the prose. The introduction outlier fence flags index 25 = the
appended curve. irregular fence 8 gives integrals 1 / 2 and norms 1 / 2.

### Cross-page — `optim_bandwidth` default search grid clamps h_opt (ERROR, upstream fdars-core)
fdars-core `src/smoothing.rs:728-736`: when `h_min`/`h_max` are not given, the grid is
`[h0/5, 5·h0]` with `h0 = range/n^0.2`. On the docs data the GCV minimum lies *below* h0/5, so the
returned "GCV-optimal" bandwidth is just the grid's lower edge:
- smoothing.md (growth, n=31) returns h = 1.7108 for gcv, cv **and** aic alike (GCV there = 14.5), yet the
  GCV curve in smoothing fig 3 has its minimum at **h = 0.63 (GCV 5.77)** with an explicit `h_min=0.4`. The
  static claims at l.256-261 and l.269-271, the "AIC vs GCV" comparison (identical h), the comparison figure
  (fence l.647: local linear with h=1.71 is over-smoothed) and the MSE table (l.688) all use the clamped value.
- introduction.md fig 5 (l.505): the printed h=0.080 is the lower grid edge. A wide grid gives h≈0.029.
- irregular-sampling.md fig 3 / fig 4 (l.189, l.241): h=0.099 is the lower edge again. The prose l.171-173 ("sparser
  curves get more smoothing automatically") only holds because the edge scales with n^-0.2.
*Fix upstream:* default `h_min` should be about the median grid spacing (or h0/50), and the result should warn or flag when
the optimum sits on a grid edge. *Fix docs now:* pass `h_min`/`h_max` explicitly (as smoothing fence 3 does), or
show the GCV curve and the chosen h together.

### introduction.md
- IMPRECISE — fig 2 (fence l.274) and prose l.294-297: "Centering slides the whole family down so it
  fluctuates around zero". `simulate` is already zero-mean (the raw mean in the left panel is about 0), so the two panels look
  the same and the figure demonstrates nothing. *Fix:* add a mean function, e.g. `+ 2*np.sin(2*np.pi*t) + 1`.
- COSMETIC — fig 3 prose l.445-448 ("curves sharing a colour rise and fall together … by *shape*"). The
  clusters split mainly by level (high, middle, low), not by shape. *Fix:* "…groups curves by overall level and shape".

### smoothing.md
- IMPRECISE — fig 3 prose l.327 "The curve falls steeply, bottoms out…". The plotted GCV is almost flat
  from 0.4 to 1 (6.5 → 5.8 → 7) and only rises after that, with no steep fall. *Fix:* start the h grid at 0.1, or reword to "is
  flat near its minimum at h≈0.63 and then rises steeply".
- IMPRECISE — fig 4 prose l.598: "tiny penalty … interpolating the noise point-to-point". The
  λ=0.001 panel is almost the same as the GCV panel. *Fix:* use λ=1e-6, or change the text to "follows the noise slightly".
- IMPRECISE — fig 5 prose l.634 "recover the dashed true signal almost exactly". The fits deviate visibly
  (one is flat at about 0.6 near t=0.3, one overshoots near t=0.8), and the 3 fitted lines have no legend entry.
  *Fix:* "close to the true signal", and add `label="fitted (3 curves)"` to the first fit.
- COSMETIC — fig 6 legend: "P-spline" (`pspline_fit_gcv`) and "penalized (GCV)" (`smooth_basis_gcv`)
  are both penalized GCV fits. *Fix:* label them "pspline_fit_gcv (20)" and "smooth_basis_gcv (25)".
- COSMETIC — fig 7 prose l.733-734 "narrows in late adolescence". The SD goes from 7.3 at age 12 to 6.3, and the band
  hardly narrows visibly. *Fix:* "peaks around age 11–12 and narrows slightly afterwards".

### derivatives.md
- **ERROR — 2D partial-derivative figure (fence l.402) is wrong: flatten-order mismatch.** fdars-core
  stores a surface column-major (`idx = si + ti*m1`, `fdars-core/src/fdata.rs:1075`). The page flattens with
  C order (`.ravel()` of an `(m1,m2)` 'ij' grid, l.413) and reshapes back with `.reshape(m1, m2)` (l.417-419).
  Checked against the analytic partials: the returned "∂x/∂s" correlates 0.999 with the true ∂x/∂t, and the returned
  "∂x/∂t" and mixed partial do not match their truths either. With `ravel(order="F")` and
  `reshape(m1, m2, order="F")` all three correlate 1.000 with the truth. The panel looks plausible, which makes the error
  easy to miss. *Fix (docs):* use F order at l.413 and l.417-419, and correct l.399-400 and l.437 to say "flattened
  column-major (s varies fastest)". *Fix (code):* `python/fdars/fdata_class.py:176` reshapes 3-D input
  `(n,m1,m2)` with C order, which gives the same mismatch for every 2-D `Fdata` built from a 3-D array. It needs
  `data.reshape(n, m1*m2, order="F")` (worth checking other 2-D docs too).
- **ERROR — fig 5 (fence l.340) prose l.370-371 "clusters separate mainly by timing and sharpness of the
  pubertal spurt".** The figure shows a tiny orange cluster defined by the boundary spike of the *infant* velocity
  (25–28 cm/yr at age 1). Pubertal timing plays no visible role. *Fix:* cluster on the pubertal window
  (`kmeans_fd(vel[:, age>=8], age[age>=8], k=2, ...)`) and plot that window, or change the prose.
- IMPRECISE — fig 1 prose l.107-111 "swings violently … tens of cm/year of spurious velocity". The noisy velocity
  differs from the clean one by at most about 3–4 cm/yr (range −2 to 16). *Fix:* "a few cm/year of spurious
  wiggle, even going negative", or raise the noise SD to show the effect.
- COSMETIC — fig 2: the infant boundary artefact (acceleration down to −20, velocity spike 28 at age 1) dominates the
  y-scales. *Fix:* plot ages ≥ 2, or say that the boundary values are unreliable.

### irregular-sampling.md
- **ERROR — "direct basis fit extrapolates" (fence l.356, prose l.350-354, l.392-395, table l.548) is an
  artefact.** `basis_to_fdata_1d` lays the B-spline basis over the range of the grid it is *given*.
  Evaluating coefficients fitted on `ti ∈ [0.13,0.84]` on `t ∈ [0,1]` returns *exactly the same values*
  as evaluating on `linspace(ti.min(), ti.max())` (checked with `np.allclose` → True). The dashed curve is the
  in-range fit stretched over [0,1], which is why it misses the truth inside the observed range too: its peak is shifted
  about 0.2 left and it fails to pass the observations at t≈0.81. There is no extrapolation. The same stretch distorts
  fig 5 (l.300: the reconstructed peak sits about 0.06 right of the truth), fig 8 (l.464: basis-mean RMSE worse than the
  kernel mean) and fig 9 (l.504 distances). *Fix:* evaluate only inside `[ti.min(), ti.max()]` and remove every
  "basis fit extrapolates" claim (l.264-266, l.350-354, l.392-395, l.548, l.555-556). *Better, upstream / binding:*
  add an explicit `rangeval` (domain) argument to `fdata_to_basis_1d`/`basis_to_fdata_1d`, so that curves on
  different sub-grids share one basis domain.
- IMPRECISE — fig 3 prose l.204-205 "recover the true signal well through the interior". Both fits miss the
  peak at t≈0.7 by about 0.45 (over-smoothing from the clamped h; see the cross-page item above).
- IMPRECISE — l.144-145 "We will lean on `dense_at_edges` later". The later demo (l.366) uses *edge-sparse*
  sampling (inner window only), not `dense_edge`. *Fix:* "…the opposite, edge-sparse, case later".

### simulation.md
- IMPRECISE — fig 2 and fig 11 confirm the item above: KL "wiener" curves with 5 or 10 terms are smooth,
  and fig 11 sets them next to visibly rough OU paths while l.637 says both are "non-differentiable".
- IMPRECISE — fig 9 prose l.502 / l.528 "periodic … repeats its pattern along the domain". The period is fixed at
  1 (no `period` argument in `gaussian_process`), so on [0,1] there is a single period and nothing repeats; only
  X(0)≈X(1). *Fix:* "is periodic with period 1 (the domain length), so the two ends join up".
- IMPRECISE — fig 6 prose l.368-369 "at sd=0.5 the curves are barely distinguishable from noise". With signal
  amplitude ±3 the curves are still clearly distinguishable. *Fix:* add sd=1.5, or tone down to "visibly roughened".
- COSMETIC — fig 1: the φ legend sits on top of the Fourier curves (centre of the panel). *Fix:*
  `legend(loc="upper center", bbox_to_anchor=(0.5,-0.25), ncol=5)`, or a legend on the figure.
- COSMETIC — fig 13 (fence l.694) renders three text lines as a matplotlib image. *Fix:* print them in
  `<pre>` like irregular-sampling fence 8. Fig 13 shows the deepest curve is index 32, i.e. group 2, which resolves
  l.741 ("expected group").

### custom-plotting.md
- IMPRECISE — fig 11 prose l.521-525 "Each closed loop … the two groups separate by loop geometry". The treatment
  curves (+1.5t) do not close, and the groups overlap heavily in the plot. *Fix:* "…roughly loop-shaped; the
  treatment loops are shifted right by the trend", and drop "separate".
- COSMETIC — fig 12: the red outlier curves have no legend entry. *Fix:* `label="outliers (depth < 10th pct)"` on the first.
- COSMETIC — fig 16: the bottom-centre legend sits on top of the Control CI band, and the title has a double space
  ("95% CI  (publication…"). *Fix:* `legend(loc="upper center", bbox_to_anchor=(0.5,-0.18), ncol=2)`.
- OK: figs 1–10, 13–15 match their captions. The heatmap matches its ylabel (only the prose at l.587 is wrong, see above).
