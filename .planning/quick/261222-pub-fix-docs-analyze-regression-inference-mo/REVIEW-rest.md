# Figure/graphics review C — analyze/, regression/, inference/, monitoring/, advisor/, sklearn/

Reviewer: agent (read-only). fdars 0.15.0 / fdars-core 0.49.1, `.venv`.
Method: every `python exec="1"` fence executed in a fresh namespace (as markdown-exec does, no sessions on these pages), figures saved via patched `docs_fig.render` to `~/.cache/figreview/png/<section>_<page>_<n>.png`, stdout to `~/.cache/figreview/out/<section>_<page>.txt`; concept diagrams rendered with rsvg-convert -w 1400 to `~/.cache/figreview/diagC/`.
Runtime errors: none (all 48 pages with exec fences ran clean) unless noted below.

Severity: ERROR = figure/prose states something false or method-inaccurate; IMPRECISE = misleading/unexplained/partly wrong; COSMETIC = visual defect.

## analyze/outlier-detection.md

- **ERROR — fig 6 (per-curve outlierness bars, line 488) contradicts prose (l.476-479, 524-527).** Prose: "magnitude score peaks on curve 0, outliergram score on the shape-inverted curve 1, MS shape on the amplitude-scaled curve 2". Rendered: all three scores are 1.0 on curve 0; outliergram |MEI-0.5| on curve 1 is ~0.08 (indistinguishable from normals); MS shape is ~0.52 on both curves 1 and 2. Nothing shows the "division of labour". Fix: rewrite the paragraph to what is shown (curve 0 dominates every normalised score because min-max scaling lets the +3 shift swamp the others) or change the scores, e.g. use the outliergram's parabola distance (not |MEI-0.5|, which is a magnitude proxy) and normalise each score by its robust z (median/MAD) instead of min-max.
- **ERROR — fig 4 (magnitude-shape plot, l.350) does not show what prose claims (l.347-348, 377-380).** Injected shape outlier curve 1 (negated) is NOT flagged; its "curve 1" label sits next to a blue "normal" point at shape≈1.15 (mid-cloud). Two non-injected curves are flagged red. The +7 magnitude outlier (curve 0) has magnitude 0.95 vs normal 0.48-0.78 and the *highest* shape score (1.97) — the opposite of "pure magnitude outlier = large MO, small VO". Probe: `magnitude_shape` returns a bounded magnitude (≈0.5-0.95) that barely separates even a +5 shift (0.93 vs 0.91 for a normal curve). Either the binding/core quantity is not the Dai-Genton |MO|/VO the Theory section derives, or the example is badly chosen. Fix: check upstream definition (possible fdars-core issue); then either correct the Theory/Returns text to the implemented quantity or pick an example where it works; at minimum stop labelling curve 1 as an outlier in the plot and drop the "far right = magnitude, high up = shape" claim unless the figure shows it.
- **ERROR — fence 8 (four v6.0 detectors, l.636) output contradicts prose l.659.** Output: tvdmss magnitude=[], depthgram magnitude=[], seq_trans union=[], muod magnitude=[19] (19 is not injected). Prose: "tvdmss and depthgram are particularly sensitive to magnitude shifts; sequential_transform_outliers catches shape anomalies through d1/d2". None of them flags injected curves 0/1. Fix: use a clearly extreme shift (e.g. +8 on simulate data with range ±3), print shape_outliers too, and rewrite the sentence to the actual output; also `transforms=["t0","d1"]` has no "d2" though prose cites it.
- **IMPRECISE — fig 3 (outliergram, l.243).** The single red (flagged) curve is the 2.5x *amplitude* outlier (X[2]); the reversed curve X[1] is not flagged and the +6 magnitude outlier is drawn grey. Prose (l.271-273) says the red curves are the shape outliers. Fix: say the outliergram flags the amplitude-scaled curve; colour the injected-but-unflagged curves differently (e.g. dashed orange "injected, not flagged") so readers see the magnitude outlier sits in the MEI≈0 corner, not below the parabola.
- **IMPRECISE — fig 1 (LRT, l.61).** Bootstrap null is bimodal (≈100 replicates at 1-2, ≈190 at 28-30): the outlier is resampled into the null — exactly the masking the warning describes — and the threshold 30.0 sits on top of the outlier's own distance; detection is marginal. Also the x-axis "max distance from robust centre" is ≈30 for a +3 shift, i.e. a sum over 100 grid points (3·√100), not the $L^2$ integral of the formula (which would give 3). Fix: add one sentence under the figure explaining the two modes, and either state that distances are unnormalised grid sums or rescale by √Δt.
- **COSMETIC — diagram outlier-detection.svg.** Bottom chips: "depth() → low depth = outlier" and "magnitude_shape() → M-S plane" overflow their boxes; "3×" label collides with the amplitude curve's peak. Fix: widen chips / smaller font; move "3×" right of the dashed line. Also "depth()" chip conflicts with the page note that depth detectors have no one-call binding — label it "depth + MAD fence".
- **COSMETIC — diagram functional-outliers.svg.** The "hypograph_index ≈ 0.88" callout box covers the start of the red reference curve. 0.88 = 7/8 implies the reference is not counted in its own hypograph (fdars counts it → 8/8 = 1.0 for the top curve); minor.
- OK: fig 2 (depth + MAD fence, prose matches [0,1,39]), fig 5 (three types), fences 6, 9, 10 (numbers match prose: phase p=0.08 false alarm, intervals [0.31,0.58]/[0.61,0.87]).

## analyze/tolerance-bands.md

- **ERROR — fig 6 (phase tolerance band, l.421): the "95% phase band" does not contain the warps.** Reproducing the fence data: the Karcher warps deviate from identity by ±0.07 at every interior t (2.5/97.5% at t=0.25, 0.5, 0.75 ≈ -0.07/+0.065), yet `phase_tolerance_band` returns `gamma_lower > gamma_upper` at 17 of 50 grid points (e.g. t=0.51: lower-t=+0.012, upper-t=-0.009), 0 % of the training warps lie fully inside, pointwise only 43 %. `fill_between` hides the inversion, so the plot shows a plausible-looking but much too narrow band pinched to zero at t≈0.5 and t≈0.8. Looks like an upstream fdars-core bug (tangent-space band endpoints mapped back to γ independently via the exp map are not ordered/valid bounds). Fix: file upstream; meanwhile drop the figure or plot the `tangent_band` / the pointwise quantiles of the Karcher warps, and do not claim "95%".
- **IMPRECISE — "same data feed every construction" (l.92) is false.** Figs 1-2 use `simulate(60, …, seed=1)`, fig 4 uses `seed=7`, fig 3 its own sample; hence FPCA half-width 5.798 in fig 2 vs 5.435 in fig 4. Fix: use seed=1 in fence 4 (or reword).
- **IMPRECISE — fig 2 FPCA band is very conservative.** Mean half-width 5.8 while the data span ±3; Monte-Carlo on 2000 fresh curves from the same generator: 99.8 % lie inside (95 % sup-quantile half-width ≈ 4.1). Not wrong for a (coverage, confidence) tolerance band, but the page never mentions the confidence level and the figure invites "why so wide?". Fix: one sentence stating the band is a tolerance band with coverage 0.95 at confidence 1-α and is conservative by design; or show the empirical coverage as for the conformal band.
- **IMPRECISE — fig 5 (FPCA vs elastic, l.360).** The elastic band (which refers to *aligned* curves, l.512) is drawn over the *unaligned* curves, and the two panels look identical (0.868 vs 0.764). Fix: in the right panel plot the aligned curves (`karcher_mean(...)["aligned_data"]`), or overlay the two bands in one axis so the width difference is visible.
- **COSMETIC — fig 4 Degras SCB panel:** the 0.54 half-width band (alpha 0.2) is invisible under the grey curves. Fix: draw SCB edges as solid lines / higher alpha, or zoom an inset.
- OK: fig 1, fig 3 (empirical 0.948 matches prose), fences 7-9 numbers match prose (k=17.79, d²=38.37, 14.62-18.83, 11.34, [0.551,0.802], 0.57 half-widths, 0.008).

## analyze/clustering.md

- **IMPRECISE — fence 6 (l.375) vs prose l.405-408.** Output: best-match accuracy 0.944, mean membership entropy 0.474 (max ln 3 = 1.10). Prose: "essentially perfect best-match accuracy … low entropy … almost every curve assigned near-deterministically". Fix: "recovers the three groups with 94 % best-match accuracy; entropy 0.47 of a possible 1.10" or make the groups more separated.
- COSMETIC/IMPRECISE — fig 5 (DTW vs L2 silhouette): both 0.24/0.29 are weak; prose "higher" is true but modest. Optional: say "slightly higher".
- OK: figs 1-4 (k-means, m-sweep monotone, silhouette peak k=3, elbow k=3 match prose).

## analyze/advanced-clustering.md

- **IMPRECISE — fig 1 (k-NN eps guide, l.94).** The sorted 3rd-NN distances rise smoothly from 0.01 to 0.11 with no elbow, and the chosen `eps=0.5` line sits 5x above every value. The figure contradicts its own tip ("set eps just below that bend"). Fix: add noise/outlier curves so an elbow appears (e.g. 3 noise curves), and place eps at the elbow; or explain that with two far-apart groups any eps between max k-NN distance (0.11) and the between-group gap (≈1) works.
- **IMPRECISE — fence 2 (KCFC, l.167) prints `mean assigned-cluster error 0.0000` and `alternative 0.0000`.** Noise-free phase-shifted sin/cos curves lie exactly in span{sin, cos}, so every cluster's FPCA basis reconstructs every curve perfectly; the "gap = confidence" diagnostic the section promotes shows nothing. Fix: add measurement noise (e.g. `+ rng.normal(0, 0.1, m)`) and different shapes per cluster so the errors differ.
- OK: fence 3 (FunFEM rows sum to 1).

## analyze/covariance-functions.md

- **IMPRECISE (borderline ERROR) — fig 3 "Periodic kernel" panel (l.158).** Prose: "the periodic kernel produces repeating structure". `gaussian_process(kernel="periodic", length_scale=0.15)` has no period argument; the empirical covariance falls to 0.14 at lag 0.05 and never recovers on [0,1] (0.07 at lag 0.5), so the panel shows rough, non-repeating noise — it looks rougher than the exponential panel. Fix: draw this panel with `fdars.covariance.kernel_periodic(lengthscale=1.0, period=0.25)` + `make_gaussian_process` so 4 visible repeats appear, or state the period used and pick parameters that make the repetition visible.
- **IMPRECISE — fig 6 (KL samples, l.268) vs prose l.287-289.** Prose contrasts fast vs slow eigenvalue decay ("smoother … roughens them"), but the figure shows only one setting (linear decay). Fix: two panels, e.g. `eval_type="exponential"` vs `"linear"`, same seed.
- COSMETIC — fig 7 right panel: with periodic `lengthscale=0.5` each 0.2-period contains several sub-wiggles, so the "period-0.2 ripple" is hard to see; use `lengthscale≈1.5` for one smooth bump per period.
- OK: fig 1, 2, 4 (cusp vs rounded top correct), fig 5 (φ1-3 = 32/29/21 % "bulk" ok); Matérn ν=1.5 paths are differentiable (increment lag-1 correlation 0.92) although they look rough at this scale.

## analyze/density-fda.md

- **IMPRECISE (visible artefact) — fig 1 (l.324), left panel.** The orange "Wasserstein barycenter" is smooth up to t≈0.6 and then becomes jagged (5-6 sawtooth wiggles between 0.6 and 1.0). A barycenter of smooth densities is smooth; the wiggles come from the inputs having near-zero valleys (|sin| + 0.02 floor → kinks and tiny densities where the quantile function is steep) and the quantile-grid inversion. Fix: use well-behaved inputs (e.g. normalised Gaussian/Beta bumps with varying location and scale, floor ≥ 0.05), or raise the quantile resolution; also the |sin| inputs themselves have kinks/zeros, unlike any real density example in the prose.
- COSMETIC — fence 3 has no prose before/after explaining what to look for (e.g. "PC1 orders the densities by mode location"). Add one sentence.
- OK: fences 1-2 numbers (n_q=101, integrals 1.0, fve [0.798, 1.0]).

## analyze/elastic-clustering.md

- COSMETIC — colour mapping flips between figures: fig 1 tall-peak cluster = orange, low = blue; fig 5 cluster 0 (blue) = tall medoid, cluster 1 (orange) = low. Fix: map colours by group (sort clusters by mean peak height) so the same group keeps the same colour.
- COSMETIC — fig 3 heatmap title is wider than the axes and runs into the colorbar label column; shorten ("Elastic distances, sorted by cluster").
- OK: fig 2 purity 1.00 / 0.57 matches prose; fig 4 elbow at k=2 (gentle, prose admits it); fig 5 medoids one low/one high.

## analyze/equivalence-testing.md  (worst page in this batch)

Root cause shared by figs 1, 3, 4: groups are drawn from two *independent* `simulate(40, …, seed=10)` / `seed=20` calls; their sample means already differ by up to ≈1.0 in sup-norm before any shift is added, so the "near-identical" groups are not near-identical and the test (correctly) refuses equivalence.

- **ERROR — fig 1 left panel (l.47) is titled "Equivalent" but the test says not equivalent.** Titles are hard-coded case names. Re-running the fence: `equivalence_test(base, other, delta=1.5)` → `equivalent=False, p=0.818, T=1.004`. Prose l.77-80 ("equivalence is plausible") is hedged but the title is false. Fix: put `res["equivalent"]` and p in the title; make the groups genuinely similar (split one `simulate(80, …)` into two halves, add +0.3), or use δ=2.5.
- **ERROR — fig 3 (T vs shift, l.243) has no green "declared equivalent" markers at all.** Legend shows the green marker; prose l.272-274 says green markers "sit exactly where T dips below the dashed margin". At δ=1.0 no shift is declared equivalent (even shift 0 with T=0.70; the base/other0 pair needs δ≈2.0 to be declared equivalent). Fix: use δ=2.0-2.5 or similar groups (see root cause), and rewrite: equivalence needs T + c_α·σ̂ < δ, so the flip happens to the left of where T crosses δ — the figure should show that gap, which is the actual teaching point.
- **ERROR — fig 4 (band vs corridor, l.285) contradicts prose l.312-314.** The hand-made band (`2.5*se`) leaves the ±1 corridor on both sides (down to ≈-2.1 near t=0.3, up to ≈1.1 near t=0.67) and the mean difference itself reaches -1.05, outside the corridor. Prose: "the shaded band stays inside the green corridor across the whole domain … equivalence is declared". `equivalence_test(A, B, delta=1.0)` on this data → `equivalent=False, p=1.0`. Fix: use groups that are actually equivalent (see root cause) or flip the prose to "the band pokes out → not equivalent"; also label the band "pointwise ±2.5·SE (illustrative, not the test's bootstrap SCB)", since the binding does not return the SCB.
- **IMPRECISE — fig 2 (δ sweep):** flip at δ≈0.75 while the mean shift is 0.3; fine, but add a line that the gap between 0.3 and 0.75 is the SCB half-width (the page's own warning makes this point).
- COSMETIC — fig 1 legend (lower left) overlaps the band and mean curves; move outside or upper-right of the right panel. Fig 5: the red "sup-norm T = 0.13" segment is ~3 px and invisible; draw a marker at its location.
- OK: fence 2 (True p=0.0345 / False p=1.0) and fence 6 match prose; fig 5 otherwise fine.

## analyze/functional-boxplot.md

- COSMETIC — fig 1: the six flagged stations (red) have no legend entry; add `label="outliers (6)"` on the first red curve. The prose tip mentions "Pacific-coast stations (unusually mild winters)" but none are flagged here (all six are arctic/subarctic); say so ("here all six are northern stations").
- OK otherwise: median, 50 % region, factor-1.5 fence consistent with the theory section; flagged indices printed = plotted.

## analyze/functional-statistics.md
- OK (text-only fence; numbers consistent: max std 10.19 °C winter, min 3.42 °C summer).

## analyze/functional-time-series.md

- COSMETIC/IMPRECISE — fig 1 (ACF): no prose interprets it. The series has a deliberate slow drift (phase 0.3·k/n), so ACF decays slowly and lags 1-3 exceed the 0.232 band — worth one sentence ("the drift shows up as slowly decaying, significant ACF at lags 1-3 → difference first"). Band is constant across lags in the output, so plotting `upper[0]` is fine.
- IMPRECISE — fence 1 prints `ar_models orders: [0, 0, 0]` while the note right after (l.170-174) shows an order-1 example `{'order': 1, 'phi': [0.83]}`; readers see an AR(0) (= mean forecast) model. Fix: use a series with real AR dependence, or mention that AR(0) was selected here.

## analyze/gmm-clustering.md

- **ERROR — fig 2 (BIC/ICL vs K, l.166) contradicts prose l.194-206.** The plot has a clear minimum at the true K=3 (≈-445; K=4,5 higher). Prose: "Both criteria keep decreasing as K grows rather than dipping at the true K=3" and the warning "BIC selects the largest K offered". (The over-splitting does still occur on fence 5's data: BIC 273/61/34/23/20 for K=2..6.) Fix: rewrite the paragraph to describe the figure honestly ("here BIC/ICL pick K=3, but on other data — e.g. the sine/cos/ramp set below — they keep falling to K=6"), or choose the fence-5 data for the plot so the figure illustrates the warning.
- **IMPRECISE — top-of-page danger note (l.7-18) is partly stale vs fig 5.** Probes: fence-5 data K=3 → best-permutation accuracy 1.00 (fig 5 shows three clean 18-curve blocks); two flat groups y=0/y=10 → 0.875; mean-shifted `simulate` groups → 0.53. So "labels close to random (0.35-0.50)" is not uniformly true any more. Fix: re-measure on fdars-core 0.49.1 and update the numbers; the fig 5 caption ("bright single-cell columns mark near-certain assignments, smeared columns are ambiguous") should note that here every column is certain.
- OK: fig 1, fig 3 (full vs diagonal ellipses), fig 4 (graded posterior, 15 % ambiguous matches print).

## analyze/multi-domain.md

- OK: fig 1 (MFPCA scores separate the two groups on component 1).
- Minor (text, not graphics): fence 3 prints `converged: False, n_iter: 50` — the example's own fit does not converge; the note at l.255 covers it, but better to pass `max_iter=200` in the example so the shown fit is converged. Info box l.334 still says "As of fdars-core 0.48" (now 0.49.1).

## analyze/scoring-metrics.md (text output only)

- **IMPRECISE — fence 1 prints `explained_variance: 0.9644 (1 = perfect; 0 = mean-level)` for a predictor the page calls "worst-case uninformative".** By the page's own formula (l.36) EV is computed from *within-curve* variance about each curve's own mean, so the cross-sectional mean curve — which reproduces the common spectral shape — scores 0.96; 0 corresponds to predicting each curve's own constant level, not the population mean. Fix: change the label to "(1 = perfect; 0 = no better than each curve's own constant level)" and add one sentence explaining why the mean baseline still scores 0.96 (Tecator spectra differ mainly by level); drop "worst-case uninformative".
- Minor: comment says "predict each with the training-set mean" but `ff.mean_1d(X)` uses all 240 spectra including the 12 held-out ones; use `np.delete(X, idx, 0)`.

## analyze/seasonal-analysis.md

- **IMPRECISE — fig 4 (matrix profile, l.358): the two panels use different x-axes** (top: t in 0-24; bottom: window index 0-640), so the red "discord at window 278" line sits visually at t≈10.5 while the shaded injected bump is at t≈12-13.3 (samples 360-400). Readers will think the detector missed. Also MP has a second, almost equal peak near window ≈390 (windows ending in/after the bump) — not mentioned. Fix: plot MP against window-start time `t[:len(prof)]` with `sharex=True`, shade the windows that overlap the bump in the bottom panel too, and mention the discord is "the window that starts just before the bump".
- IMPRECISE — fig 5 (SSA, l.421) prose: "The two leading components recover the trend and the oscillation". The bar chart shows three non-trivial components (0.70 trend, 0.15 + 0.15 the sine/cosine pair). Fix: "the leading component is the trend; components 1-2 form the oscillatory pair".
- IMPRECISE — fig 7 (strength vs candidate period) prose "sharp peaks at the true period and its harmonics": the second, equally high peak is at 4.0 = 2T, a *multiple* (sub-harmonic), not a harmonic. Fix wording; add that strength cannot distinguish T from 2T, hence use the smallest peak.
- IMPRECISE — fig 3 (Lomb-Scargle): y-label "normalised power P_LS" but values reach ≈280; the formula on the page has no 1/σ² normalisation, yet the FAP formula $1-(1-e^{-P})^{N}$ assumes variance-normalised power. Fix: state which normalisation `lomb_scargle_fdata` returns (divide by the sample variance for the FAP formula to apply) and relabel the axis accordingly.
- COSMETIC — fig 8: strength starts falling at t≈15, five units before the cessation line, because of the sliding window; one clause in the prose ("smoothed by the window, so the drop begins half a window early").
- COSMETIC — fig 6 (STL): trend bends down after t≈10.5 although the data keep rising (end effect). Optional note.
- OK: fig 1 (peak 2.403 vs 2.5, bin-limited), fig 2 (prose explicitly allows one-bin error for 9.61 vs 9), fences 4, 8, 10.

## analyze/shapelets.md

- IMPRECISE — fence 2 (l.202): "predictions (4 test): [0, 0, 0, 0]" are made on `X_test = X_train[:4]` (training curves, all class 0) — a self-prediction, not a test. Fix: hold out curves of both classes (e.g. 2 per class) and print true vs predicted.
- COSMETIC — fig 1 title says "K=41 total" while the fences above print 31 and 27 shapelets (different data/params); either align the data or drop K from the title.
- OK: fig 1 separates the classes cleanly on shapelet-1 distance; fence 3 Gram checks.

## analyze/time-series-clustering.md

- COSMETIC — figs 1-2: the left panels colour the true groups blue/orange, the right panels draw centroids in purple/green; the reader cannot tell which centroid belongs to which group. Fix: use the group colours for the matching centroids (and say "L2 centres dashed grey" in a legend).
- OK: ARIs printed (k-Shape 1.00 / SBD 0.54 / DTW 0.14 / L2 0.03; DTW k-means 1.00 vs L2 -0.04) are consistent with the centroids shown (L2 centres are smeared averages).

## regression/additive-sof.md

- **ERROR — fig 1 (FAM partial effects, l.375) is a zig-zag scribble with no meaning.** x = `np.arange(n)[order]/n` is the *original index* re-ordered by fit value, so the line jumps back and forth; partial effects are ±3e-4 (pure noise). Root cause (also fences 1-2): the response `y = ∫ sin²(2πt+φ) dt` equals 0.5 for every phase φ (full period), so y is constant + noise and has no relation to the predictor; fences print `r_squared 0.0002` (fam) and `0.0004` (gkam, `converged: False`). The page's examples therefore demonstrate fits that explain nothing. Fix: make y depend on the curves (random amplitude `a_i·sin(…)` with y = a_i² or y = sin(φ_i)), check R² is high, and plot `component_fits[k]` against the k-th FPC score (`fdars.regression.fpca(...)["scores"][:, k]`) as scatter + sorted line — that is what the section text (l.352-354) says to do.
- IMPRECISE — fence 2 (gkam) shows `converged: False, iterations: 50` in an example; with a meaningful response it may converge — re-check; if not, raise `max_iter` in the example.
- Minor (text): l.271 "not yet implemented in fdars-core 0.48" — update to 0.49.1 if still true.

## regression/classification.md

- **ERROR — fig 3 (logistic probabilities vs FPC-1, l.315) contradicts prose l.349-351.** All points sit at exactly P=0 (class 0, FPC-1 ≈ -0.6…-0.45) or P=1 (class 1, +0.45…+0.6), with a big empty gap and a grey straight line joining them; there is no sigmoid and no point near 0.5. Prose: "probability curve sweeps smoothly from 0 to 1 … points stranded near 0.5 are the ambiguous curves in the overlap region". Perfectly separated data (also IRLS on separable data diverges to 0/1). Fix: increase noise / reduce the sine-cosine contrast so classes overlap on FPC-1, plot a dense fitted sigmoid `1/(1+exp(-(a+b·s)))` rather than a polyline through the points, and re-check that some probabilities are in (0.2, 0.8).
- **IMPRECISE — fig 5 (accuracy by classifier, l.509):** all six bars are exactly 1.0, so the figure carries no comparative information; also mixes CV accuracy (LDA/QDA/KNN/Logistic via `fclassif_cv`) with resubstitution accuracy (Kernel, DD `["accuracy"]`) without saying so, while prose says "cross-validated accuracy". Fix: use a harder problem (more noise/overlap) so the methods differ, and label which bars are CV vs in-sample (or CV all of them). COSMETIC: the "chance" legend label sits on top of the last bar.
- **IMPRECISE — fig 6 (phoneme 3-class) title "accuracy=100.00%" is training accuracy** (fence prints `train_accuracy=1.000`); on aa/ao (the "classic hard case", 20 % CV error in fig 4) 100 % is only resubstitution. Fix: title "train accuracy 100 % (resubstitution)" or report CV accuracy.
- COSMETIC — fence 2 validation prints in-sample error 0.000 and CV 0.000; the "OOF ≥ in-sample" check is vacuous at 0 = 0. Use a noisier problem so the check means something.
- OK: fig 1 (class means, LDA 100 %), fig 2 (CV error valley at ncomp=2 matches prose), fig 4 (aa/ao means and errors 0.20/0.21/0.24 plausible).

## regression/concurrent-regression.md

- **IMPRECISE — fig 1 (β curves, l.69): β₁(t) is strongly attenuated and the figure has no truth to compare to.** The data are generated with β₁(t)=sin(2πt) (amplitude 1) and β₂=0.5; the estimate has β₂≈0.5 (good) but β₁ amplitude ≈0.6. Cause: x1 is the same sin curve for every subject plus 0.1 noise, so x1(t)·β₁(t) is almost collinear with the intercept β₀(t) at each t; the model cannot identify β₁. Fix: give predictors between-subject variation (e.g. `a_i·sin(2πt)` with a_i ~ N(1, 0.5)), overlay the true β curves dashed, and plot β₀ too.
- COSMETIC — fence 3 picks the smallest candidate bandwidth (0.05, on the grid edge); extend the grid down (0.02, 0.03) so the optimum is interior.

## regression/conformal-classification.md

- **IMPRECISE — fig 6 (FPC scatter coloured by set size, l.294) does not show what prose l.328-331 claims.** Class 0 forms the right cluster (all size 1); classes 1 and 2 form one undivided left cluster, and the size-2 (yellow) points are scattered through it — there is no visible "interface between the two cosine classes" because FPC-1/2 do not separate them (their only difference is a small linear drift). Fix: mark the true class by marker shape, and/or plot the score that carries the drift (FPC-3, or project on the class-1-minus-class-2 mean difference) so the boundary is visible; or reword to "size-2 sets occur only within the overlapping cosine group, never for class 0".
- IMPRECISE — figs 2-3 rest on very few test curves (set-size histogram totals 10; coverage moves in steps of ~1/12), so the coverage curve is jagged and at α=0.05-0.15 trivially 1.0. Fix: use ≥100 test curves (or average over several random splits) so the "coverage tracks 1-α" message is visible.
- COSMETIC — fig 5: both legends sit at the bottom over the bars; move above the plot. Fig 2: legend "mean set size" box overlaps the right axis label area.
- OK: fig 4 (three-class data; prose matches).

## regression/conformal-prediction.md

- **ERROR — fig 1 (l.114) prose l.155-156: "the intervals widen smoothly with the prediction, confirming … adaptively-sized intervals".** All 30 bars have the same height (≈1.65): split conformal with absolute-residual scores gives constant-width intervals; they only shift with the prediction. Fix: "every interval has the same width 2q̂ — split conformal with absolute residuals is not adaptive; use a normalised score / CQR for adaptive widths". (Also the prediction line is nearly flat, -0.25…0.1, against responses spread ±0.9: the base model explains little — worth one clause.)
- **ERROR — fig 2 (width by base model, l.260) vs prose l.305: "Both models cover at or above the 90% target".** The x-label shows the nonparametric model at **88 %**. Also each "boxplot" is a single value (constant width per model), drawn as a flat line — a boxplot is the wrong chart. Fix: correct the prose (single split, 88 % is within finite-sample noise, see the replicate study above), and replace the boxplot by a bar/dot chart of width with coverage annotated, or show widths over replicates.
- IMPRECISE — fence 2 prints mean coverage 0.897 while prose l.214 says it "sits just above the 0.90 target" — it is just below. Fix wording ("within ±0.01 of 0.90").
- IMPRECISE — fig 4 (cal_fraction sweep) prose l.507: "The width (purple) drifts up slightly because the model sees less training data". Purple goes 1.333 → 1.36 → 1.32 → 1.30 → 1.32 — no upward drift, net down. Fix: describe it as flat within noise (±2 %), or average over more replicates.
- IMPRECISE — fig 5 (coverage vs 1-α): coverage is well above target at every level (0.867 at 0.80, 0.967 at 0.90, 1.0 at 0.95) — a single small test set; prose "on or above the diagonal" is true but the gap is noise from n_test. Use more test curves/replicates as in fig 3.
- OK: fig 3 (classification coverage on the diagonal).

## regression/cross-validation.md

- COSMETIC — fig 2 (OOF scatter): `fold` colorbar is continuous with ticks 0.0, 0.5, … 4.0; use a discrete legend (5 fold colours) or `BoundaryNorm` with integer ticks.
- COSMETIC — fig 4 (repeated CV): prose l.319-322 points to "brighter, longer bars", but SDs are 0.03-0.15 on a ±1.5 axis so error bars are ~invisible; the colour carries everything. Fix: draw bars thicker/capped or scale-note "bars = ±1 SD (mostly smaller than the marker)".
- IMPRECISE (minor) — fig 1: prose calls it "classic U-shape"; the curve is an L (flat from k=2 to 6, minimum at 3 by 0.003). Prose already hedges ("often an elbow"); suggest "here an elbow at k=2-3".
- OK: fig 3 (shared split, R² 0.64/0.61/0.31), fig 5.

## regression/elastic-regression.md

- **IMPRECISE — fig 2 (raw / SRVF / aligned, l.208), middle and right panels.** (a) The SRVF panel is a band of high-frequency noise (±4, spikes to ±8 at the ends): the 0.1-SD white noise on an 80-point grid dominates the derivative, so nothing "collapses toward a common shape" as prose l.203-205 says. (b) The black "Karcher mean" sits visibly *below* the aligned curves on both plateaus: at t≈0.3 the mean is 0.58 while the average of the aligned curves is 0.74 (template 0.79); max gap 0.24. It is the integrated mean SRSF (fdasrvf convention), which noise shrinks. Fix: smooth the curves before the SRSF (or drop the noise in this illustrative fence) — that cures both; or overlay the pointwise mean of `aligned_data` and say the Karcher mean is the SRSF-domain mean.
- OK: fig 1 (R² 0.12 vs 0.62 consistent with fig 6), fig 3 (prose correctly calls it weak/scattered), fig 4, fig 5 (0.52 vs 0.12 vs 0.15 match prose l.567-570), fig 6 (0.12 / 0.31 / 0.62 rising as prose says).

## regression/explainability.md

- **IMPRECISE (borderline ERROR) — fig 8 "Domain importance (window = 5)" (l.475) contradicts prose l.510-513.** Prose: windowing "turns the spiky importance signal into contiguous regions … suppresses isolated single-point spikes". The plot is *spikier* than the pointwise-importance curve (fig 6): a single spike to 10 at t≈0.31, isolated spikes at t≈0.9 and 0.97 (outside any signal region), many 0-to-4 oscillations. Either the quantity plotted is not the windowed score or the windowing does not smooth. Fix: verify what `domain_selection`/the plotted key returns (per-window score vs pointwise); plot the selected `(start, end)` regions as shaded spans over fig 6's smooth importance, and rewrite the sentence to the actual output.
- **IMPRECISE — fig 10 (LIME, l.604) vs fig 9 (SHAP, l.555) for the same observation of a *linear* model.** SHAP: PC1 +0.65, PC2 -0.04, PC5 ≈0. LIME: PC1 +0.88, PC2 -0.22, PC3 -0.14, PC5 **-0.70**. For a linear model with local R² = 1.000, local contributions must equal SHAP's c_k·(ξ_k-ξ̄_k); the bars look like surrogate *slopes* (coefficients), not contributions. Prose l.641-644 calls them "each component's signed contribution to this single prediction". Fix: check what `lime_explanation` returns; if coefficients, plot coef × (score − mean) or relabel "local slope" and drop the "faithful per-observation breakdown" claim; add a sentence reconciling with SHAP.
- **IMPRECISE — fig 5 (β decomposition, l.246).** Black β̂(t) is very jagged (±1 spikes), while the three plotted PC contributions are smooth; the jaggedness lives in PC4-PC5 which are not drawn, so the plotted parts visibly do *not* add up to the black curve, though the next fence asserts the 5-term sum is exact. Prose "the first two or three contributions already reproduce the shape" is only loosely true. Fix: plot all 5 contributions (or PC1-3 cumulative sum vs β̂), and/or reduce `n_comp` to 3 so β̂ is not dominated by noise components.
- IMPRECISE — fig 11 (prototypes/criticisms, l.684): curves are rough random-walk-like paths, while prose l.718-720 says "smooth combinations of the bump features". Check the data in that fence (seems to be a different generator) and align the prose.
- COSMETIC — fig 1: the green "important region" label collides with the peak of β(t); fig 2: large empty gap under the suptitle; fig 13: with 5 bins the 0.5-bin point (0.33 observed) is clearly off-diagonal — "hug the diagonal" is generous; say "roughly follow".
- OK: fig 3 (ALE linear), fig 4 (Sobol first=total), fence 5 (H²≈0), fig 6/7 (peaks at 0.3 and 0.7 match fence 7 numbers), fig 12 (sigmoid PDP), fig 14 (PC1 = timing, PFI 0.116 matches "0.002 → 0.12").

## regression/function-on-function.md

- **ERROR — fig 1 (β(s,t) heatmap, l.169) is the coefficient surface of a regression on pure noise.** In the fence, `X` (random sin/cos combos) and `Y` (random multiples of cos(πt)) are drawn independently — Y does not depend on X — yet prose l.165-167 invites reading "strong off-diagonal structure … cross-time dependence" into the (structured-looking, ±0.8) surface. Fence 1 is equally degenerate (independent X, Y; `r_squared 0.0156`). Fix: generate Y from X through a known β(s,t) (e.g. `Y = X @ B * ds + noise` with a smooth bump B), print R², and show true vs estimated surface side by side.
- IMPRECISE — fence 4: CV picks (1, 1) with only one component each — consistent with there being no signal; will change once the data have signal.

## regression/frechet-regression.md
- OK: fig 1 (three predicted densities shift with the predictor). COSMETIC: densities are truncated at ±3 (blue/orange tails end at 0.07/0.05, not 0); widen the grid to ±4.

## regression/function-on-scalar.md

- **ERROR — fig 3 (FANOVA, l.307) vs prose l.338-340.** Prose: means "fan apart most strongly near the middle and right of the domain, and F(t) peaks in exactly those regions". The figure: F(t) peaks at t≈0.2 and t≈0.8 and is *minimal* (≈80) around t≈0.45-0.5 where the three means cross. Fix: "F(t) peaks near t≈0.2 and 0.8 where the groups separate and dips near t≈0.45 where all three means cross".
- **IMPRECISE — fig 2 (pointwise R², l.188) vs prose l.213-215.** Prose: "high on the left … sags toward the right, where only the sinusoid contributes and noise dominates". The figure: R²≈0.95 on the left and ≈0.9 on most of the right; the real drops are sharp dips to ≈0 at t=0.5 and t=1.0 where both β's are zero (sin(2πt)=0, second effect switched off). Fix the sentence accordingly.
- OK: fig 1 (estimates hug the dashed truth), fig 4 (residual variance step at t=0.5 = injected heteroscedasticity), fig 5 (treatment bump recovered, peak t=0.50).

## regression/functional-glm.md
- IMPRECISE — fig 1 (binomial / poisson β(t), l.103): no truth overlay, although the fence defines it (∝ sin 2πt for binomial, ∝ cos 2πt for poisson). The poisson estimate starts at 0 at t=0 where the true cos-shaped β is at its maximum, and the binomial peak is at t≈0.38 instead of 0.25 — with n=30 and 3 FPCs that is expected, but the reader cannot judge. Fix: overlay the (scaled) true β dashed and say the FPC truncation limits recovery.
- OK: fences 2-4 (gaussian GLM ≡ fregre_lm, corr 1.000; GCV picks 3).

## regression/partial-conformal.md
- OK: fig 1 (amplitude band + phase envelope) consistent with printed 98 % / 98 % and with fence 3 (pointwise miss on [0.705, 0.735] only). Minor: fence 6 picks the largest candidate bandwidth (0.282, grid edge) — note it or extend the grid.

## regression/peer-wavelet-regression.md
- OK: fig 1 (difference/ridge/decree as described: ridge zig-zags, difference straightens at ends, decree best), fig 2 (WNET sharp blocks, PEER ripples, WCR rough) — prose matches; correlations printed match.

## regression/regression-diagnostics.md

- IMPRECISE — fig 9 (score depth) title says `beta depth = 0.308`; prose l.508 says "A beta depth of ~0.34". Fix the number (or print it from the fence).
- IMPRECISE — fig 6 (scale-location) prose l.377 "The smoother stays flat": the red smoother arches from 0.38 up to 0.50 and down to 0.23 at the right end (driven by 2-3 points). Fix: "roughly flat apart from the sparse right end", or use a wider smoothing span.
- IMPRECISE — fig 1 flags two points (index 5 by Cook's D 1.38, and index 22 with leverage 0.44, D 0.24); prose only mentions 5. Add a clause on 22 (high leverage, small residual — the "influential vs vertical outlier" distinction the page is teaching).
- COSMETIC — figs 4-6 use data without the injected outlier (max |residual| 0.8, Q-Q tail ±2.6) while figs 1-2 have a studentized residual of 5 — say that the residual plots use a clean fit, otherwise readers look for point 5.
- OK: fig 3 (VIF = 1), fig 7-8 (PC2 dominates, conditional ≈ unconditional), fig 10 (CV spikes at t≈0.03 and 0.5 where β crosses 0, as prose says).

## regression/robust-regression.md
- OK: figs 1-5 match prose (OLS corr 0.19 vs L1 0.97 / Huber 0.95; outlier weights ≈0.05; OLS clean-point predictions offset). COSMETIC: fig 5 right panel — the L1 weight 1/|r| runs off the top of the axis (>1) near r=0 without comment; add "(unbounded at r→0, clipped)" or cap at 1 as IRLS implementations do.

## regression/scalar-on-function.md
- IMPRECISE (minor) — fig 2 (predicted vs actual, R² = 0.61) prose l.103-104: "points cluster tightly along the dashed identity line, so the four-component FPC fit recovers most of the response variance". With R² 0.61 and visible fan/shrinkage (observed 2.0 → predicted 0.6), "tightly" is overstated. Fix: "scatter around the identity line (R² = 0.61); the high and low ends are shrunk toward the mean".
- IMPRECISE (minor) — fig 3: prose "flattens and eventually rises — the classic U-shape"; curve is an L (flat 3-9, +0.01 at 10). Say "elbow at K=3".
- OK: fig 1 (FPC smooth, PLS jagged), fig 4, fig 5 (table numbers printed at build).

## regression/scalar-on-shape.md
- IMPRECISE — fig 1 (raw vs aligned, l.27): the left panel draws ~20 curves, the right panel all 60, so the comparison is not like-for-like; and prose l.62-64 ("collapses them onto a common shape around the orange mean") overstates it — aligned curves share bump *locations* but still range from flat to ±2 in amplitude (that amplitude is the response signal, which is the point). Fix: plot the same subset in both panels and reword to "peaks line up at common locations; what remains is amplitude variation, which drives y".
- OK: fig 2 (distance grows with y-rank difference), fig 3, fig 4 (R² 0.87 / 0.68), fig 5 (matches fence 6: 0.733 at k=6, 0.89 at k=10, prose already explains the crossover).

## regression/uncertainty-quantification.md
- IMPRECISE — fig 3 (PI width, l.175): title "coverage = 100%, nominal 95%" on only 10 held-out curves; prose l.199 "lands near the 95% target". 10/10 is consistent with 95 % but uninformative — use ≥50 held-out curves (fence 4 already shows the replicate-based 0.912 check).
- IMPRECISE — fig 5 (in-sample vs LOO residuals) prose l.355-356: "Points drift off the diagonal exactly where leverage is high", but leverage is not shown anywhere in the plot. Fix: colour/size points by leverage h_ii (the LOO residual is e_i/(1-h_ii), so the drift is exactly a leverage effect).
- COSMETIC — fig 4: the conformal "boxplot" is a single value (constant width) — use a dot/bar chart, as for conformal-prediction fig 2.
- OK: fig 1 (simultaneous ⊃ pointwise), fig 2, fence 4 (0.912 / 1.000).

## inference/functional-inference.md
- **IMPRECISE — fig 4 (Tecator fat vs sample index, l.288).** The plot of the response against row index carries no inferential content, and it exposes that `docs/data/tecator.csv` is ordered in sorted runs (fat rises monotonically over rows ≈11-45 and ≈48-79), so "first 80 samples (keeps compute fast)" is a non-random, structured subset. Fix: use a seeded random subset (`rng.choice(240, 80, replace=False)`) and replace the plot by something the F-test is about — e.g. estimated β̂(t) from `fregre_lm` or fitted vs observed fat with the F statistic/p-value in the title. (Check whether other pages' "first n Tecator rows" subsets are affected too, e.g. scoring-metrics uses a random draw and is fine.)
- COSMETIC — fig 2: the orange pointwise CI is almost the same width as the SCB and hides it; draw SCB as outline lines so the difference is visible (mean half-widths could be printed for both).
- OK: fig 1 (T_obs 24.24 far beyond the null, p = 0.005 = 1/(199+1) minimum), fig 3 (regional means, ANOVA), fences 5-7 match prose (PERMANOVA/PERMDISP/energy numbers).

## inference/interval-inference.md
- No figures from exec fences (text only); printed numbers match the prose spot-checked (regions [0.31,0.45]/[0.70,0.81], critical 3.47, 27 % vs 6 %). OK.

## monitoring/spm.md
- **IMPRECISE — figs 1/3 (fault stream and Phase II charts) vs prose l.74, l.331, l.379.** The "oscillatory fault" is `+3.5·sin(15t)` — ~2.4 slow cycles, not "high-frequency wiggle the low-rank model cannot represent"; in fig 1 the red curves look like large smooth curves. Consequently the charts do not split cleanly: T² also flags oscillatory observation 29, and SPE also flags amplitude observations 25 and 27 (fig 3). Prose states T² catches the amplitude faults "while the oscillatory faults spike the bottom (SPE) chart". Fix: use a genuinely high-frequency fault (e.g. `0.8·sin(2π·25t)`, beyond the 6-basis subspace) so the separation holds, or say "mostly" and name the cross-detections. Also label the fault blocks (shade obs 25-27 amplitude, 28-30 oscillatory) in fig 3.
- IMPRECISE — fig 5 (EWMA vs raw T²): title "EWMA reacts … sooner than the raw chart" but the raw chart's limit is not drawn (the only limit is the EWMA one), and the ramp starts at obs 1, so the reader cannot see when either chart alarms. EWMA first crosses at obs ≈19 and ≈23. Fix: draw the raw T² limit (13.3) and mark first-alarm indices for both.
- OK: fig 2 (scree; 95 % at K=5; first three ≈80 % as prose says), fig 4 (ARL0 ≈ 376 vs "roughly 370"; ARL1 drops >10x by 2σ).

## monitoring/advanced-spm.md
- **IMPRECISE — fig 3 (EWMA vs Shewhart, l.191) vs prose l.226-228.** Prose: "The Shewhart trace (grey) wanders around the drift without a decisive crossing". The grey Shewhart T² climbs to 23-29 from obs ≈45 on, far above the 13.3 T² limit (fence 2's `t2 ucl 13.28`) — a decisive crossing, just later than EWMA (≈38). Only one dashed limit (EWMA) is drawn. Fix: draw the Shewhart limit too and say "EWMA alarms at ≈38, Shewhart only at ≈45".
- IMPRECISE — fig 2 (ARL curve) prose l.164: "beyond about a one-sigma shift the detection delay collapses toward a single observation". The plot: ARL ≈ 28 at 1.1σ, ≈ 9 at 1.9σ, ≈ 2.5 at 3σ. Fix: "falls below 10 near 2σ and approaches 2-3 at 3σ".
- IMPRECISE — fig 4 (Nelson rules on T²): one red violation at obs 10 (WE1, before the drift) is a false alarm that prose l.335 ("red points cluster in the drift block") passes over; also Western-Electric zones assume a symmetric, roughly normal statistic, whereas T² is χ²-skewed and bounded below (lower zones never trigger). Add a caveat or apply the rules to the EWMA/a normalised score.
- OK: fig 1, fig 5 (PC1 dominates, total 29.5), fig 6 (scan window w=4 inside injected dip 60-64; sup 3.05 < 3.59, scan 5.98 > 2.65 consistent with fence 9 table).

## monitoring/profile-partial-monitoring.md
- **IMPRECISE — fig 2 (full vs sub-domain T², l.207) vs fence 3 / prose l.202-205.** Fence 3 prints "partial-domain: 8/8 faults caught", but that count is `t2_alarm | spe_alarm`; the figure shows T² only, and on the sub-domain three of the eight red faulty points (obs ≈21 at 8.7, ≈23 at 13.2, ≈27 at 12.7) are *below* the 13.3 T² limit. Prose: "on the sub-domain they jump far above it". Fix: add the SPE panel (or mark SPE-only alarms with a different marker), or say "T² catches 5 of 8, SPE the other 3".
- OK: fig 1, fig 3 (scan windows 0.25-0.40 around the true centre), fig 4 (PC3 dominates, matches "5/5; dominant PC3"), fig 5 (φ3 bump-like where fault is), fig 6 (SPE flags the 4 off-model curves).

## advisor/ (aspects, auto-tuning, comparative-selection, pipeline-report, python-api)
- No figures from exec fences; all fences run offline (FakeProvider / deterministic) and print plausible values. OK.
- COSMETIC — output ordering: in several advisor fences the sentinel `FDARS_FENCE_OK` is printed in the middle of the text block (e.g. aspects fence 1: after `cumulative_variance_explained[0]` but before `phase_leakage_indicator`), i.e. the sentinel appears in the rendered output. See cross-cutting note below.

## sklearn/gridsearch-example.md
- IMPRECISE — fig 1: all four GridSearchCV candidates score exactly 1.00, so `best_params_` = `{'clf__ncomp': 1, 'fpca__n_components': 2}` is just the first tie and the "what the output shows" section (l.105-110) has nothing to show. Fix: noisier / overlapping classes so candidates differ. COSMETIC: the "1.00" value labels touch the title; add headroom (`ylim=(0, 1.12)`).

## sklearn/index.md
- OK: fig 1 (raw curves by class, FPC scores separate perfectly). Minor: "NaN → imputed" in the title is not visible in the plot — mark imputed points or drop the claim.

## Concept diagrams (docs/assets/diagrams, rendered rsvg-convert -w 1400; montages in ~/.cache/figreview/diagC/m/)

Method content of the 58 diagrams embedded by these pages is broadly correct; the issues are mostly text overflow/collisions (which rsvg shows; browsers with the same font metrics will too) plus a few content points.

Content (IMPRECISE):
- **clustering.svg** — uses R-style API names (`kmeans_fd(fd, ncl)`, `cluster.optim()`, `cluster.init()`) and lists "L2, L1, DTW, elastic metrics" for K-means, while the page says `kmeans_fd` uses L² internally (other metrics only via distance matrices + quality indices). Fix: Python names (`kmeans_fd(data, argvals, k)`, `cluster_optim`), metric line "L² (others via distance matrices)".
- **gmm-clustering.svg** — "Model Selection: BIC selects best K · Full / diag / spherical cov" and "Flexible covariance shapes"; the page itself says `gmm_cluster` exposes no covariance-type argument and that BIC over-splits. Fix: drop "Full/diag/spherical" (or mark "R only") and soften "BIC selects best K".
- **outlier-detection.svg** — "depth() → low depth = outlier" chip although the page says depth detectors have no one-call binding (see outlier-detection entry above).
- **classification.svg** — "Predicted Class" panel: the dashed "decision boundary" runs *through* both point clouds like a regression line rather than separating blue from red. Redraw it perpendicular to the cloud separation.
- **cross-validation.svg** — "U-shape picks optimal k"; every CV curve on the CV/SoF pages is L-shaped (elbow). Minor; "elbow/minimum picks k".
- **scoring-metrics.svg** — `explained_variance` given as `1 − SS_res/SS_tot` (that is R²); the page's EV formula uses within-curve *variances* of residual and truth. Align the formula.
- **advisor-agent-skill.svg** — "Install (git-URL until fdars 3.0 ships extras to PyPI)"; package is 0.15 on PyPI (agent-skill.md l.37 also says "when fdars 0.3.0 ships"). Update both.
- **covariance-functions.svg** — Periodic kernel icon is a single bell (same as Gaussian); draw a repeating kernel C(|s-t|) with several peaks.

Text overflow / collisions (COSMETIC) — widen boxes or shorten strings:
- advanced-clustering.svg: `dbscan_fd(X, t, eps, min_points)` overflows and collides with the red dot / "−1 noise" label; captions "Per-cluster FPCA · different variability structures" and "Model-based · discriminative subspace · EM fitting" exceed their boxes; `align_cluster_fd(X, t, k)` clipped at the box bottom.
- elastic-clustering.svg: `elastic_self_distance_matrix` label runs into the Elastic-Distance box; `hierarchical_cut(D, k=2)` overprints "small d / large d".
- density-fda.svg: "normalize" arrow label hidden behind the LQD box; "PC 1 / PC 2" labels sit on the curves.
- functional-statistics.svg: "mean X̄(t)", "narrower σ", "median (obs.)" overprint at the right end of the first panel.
- multi-domain.svg: `result['scores'] — (n, ncomp)` and `eigenfunctions [P × (m_p, ncomp)]` overflow their boxes.
- scoring-metrics.svg: `explained_variance` overprints its formula; the two ⚠ lines overflow the bottom of the box.
- shapelets.svg: "Training Curves" title overprinted by "Shapelet s₁"; "shape (n_test, K)" collides with s₂/s₃ labels; GAK description line exceeds the box.
- additive-sof.svg: last lines of the four family boxes clipped ("residuals, r_squared", "non-Gaussian links", …).
- concurrent-regression.svg: "concurrent regression" arrow label hangs below/outside the boxes.
- scalar-on-function.svg: "fitted vs. actual" overlaps the β(t) inset box.
- inference-anova.svg: "Total = Σ +" truncated; σ bracket label overlaps curves.
- inference-scb.svg: "simultaneous — wider", "μ(t) mean curve" labels sit on the band edges/curve.
- itp-interval-inference.svg: y-tick "0.5" overprinted by "p-value"; "adj ≥ raw (FWER control)" overprints bars; "basis function index" overlaps the x tick labels in both panels.
- advanced-spm.svg: "fault contributions" overprinted by "PC4".
- advisor-auto-tuning.svg: the dashed "iterate" arrow runs through the Goodhart-guard text; advisor-comparative-selection.svg: "build_diagnostics (per-candidate)" header collides with arrows, "fdars-authoritative" clipped, arrows cross "(cannot choose or override the winner)"; advisor-mcp.svg: "call" / "handle + scalars" overprint the Agent box text; advisor-pipeline-report.svg: "caveats computed" overprinted by an arrow; advisor-loop.svg: "com-pare" hyphenated box.
- sklearn-clusterers-outliers.svg: "fit_predict(X) → integer cluster labels" and "MUODDetector · DepthgramDetector" overflow (latter clipped to "DepthgramDetect"); sklearn-regressors-classifiers.svg: "RobustFPCRegressor · GLMRegressor", "FPCQDAClassifier", "DDClassifier" overflow/clipped.
- functional-outliers.svg, outlier-detection.svg: see outlier-detection entry.
- OK (no issues seen): equivalence-testing, functional-boxplot, functional-time-series, seasonal-analysis, tolerance-bands, elastic-multinomial, conformal-classification, conformal-prediction, elastic-regression, explainability, frechet-regression, functional-glm, function-on-function, function-on-scalar, partial-conformal, wavelet-regression, regression-diagnostics, robust-regression, scalar-on-shape, uncertainty-quantification, inference-permutation-test, profile-partial-monitoring, spm, advisor-aspects, advisor-grounding-invariant, advisor-providers, advisor-python-api, sklearn-pipeline-dataflow, sklearn-transformers.

## Cross-cutting
- **COSMETIC (verify on built site) — sentinel `FDARS_FENCE_OK` is printed by fences on 29 pages in scope** (`grep -l FDARS_FENCE_OK docs/{analyze,regression,inference,monitoring,advisor,sklearn}/*.md`). Nothing in mkdocs.yml or scripts strips it (only `scripts/run_page_fences.py` uses it as a test marker), so it likely shows as literal text under figures / at the end of text outputs, sometimes mid-block (advisor fences print it before the last lines). Fix: have `run_page_fences.py` detect success without a printed marker (exit status), or strip it in a markdown-exec post-processing hook.
- **Pattern behind most ERRORs: examples whose data cannot show the claimed effect** — response independent of the predictor (additive-sof, function-on-function), "equivalent" groups that are not (equivalence-testing), perfectly separable classes (classification fig 3/5, sklearn grid search), noise-free data that makes diagnostics degenerate (advanced-clustering KCFC). A quick guard in each such fence (assert R² > x, assert some probabilities in (0.2,0.8), assert `res["equivalent"]` before titling "Equivalent") would have caught them.
- Data: `docs/data/tecator.csv` rows are ordered in sorted runs of fat content; any "first n rows" subset is non-random (functional-inference fig 4).
- Possible upstream fdars-core issues to file: (1) `tolerance.phase_tolerance_band` returns gamma_lower > gamma_upper at many grid points and does not contain the training warps; (2) `outliers.magnitude_shape` magnitude/shape do not behave like Dai–Genton |MO|/VO (bounded magnitude, shifted curves get the largest shape score).

## Pages OK / minor only
analyze: functional-statistics, multi-domain (minor), time-series-clustering (cosmetic), functional-boxplot (cosmetic).
regression: frechet-regression, peer-wavelet-regression, partial-conformal, robust-regression, scalar-on-shape (minor), cross-validation (cosmetic).
inference: interval-inference.
advisor: all five exec pages (no figures; cosmetic sentinel only). sklearn: index (minor), gridsearch-example (imprecise).
Text-only/no-exec pages not reviewed beyond their diagrams (analyze/index, regression/index, monitoring/index, advisor/index, agent-skill, mcp, providers, sklearn clusterers-outliers/coverage/regressors-classifiers/transformers).
