# docs/align/ graphics + prose review (fdars 0.15.0 / fdars-core 0.49.1)

Method: every exec fence run in isolation (figreview runner); every figure PNG and every
embedded concept-diagram PNG inspected; printed numbers checked against prose; DP defaults
verified with `inspect.signature` (all `*_with_config`: `nbhd_dim=10, dp_cost="piecewise_linear"`).
No runtime errors in any align page (all fences OK).

Good news first: no page or diagram still claims the old 7x7 / 35-move / slopes 1/7..7 DP as the
default. Every mention of `nbhd_dim=7` is explicitly labelled legacy / pre-0.49, and 63 moves for
`nbhd_dim=10` is correct (2*sum phi(k) - 1). The elastic-optimisers diagram, warp-classes
diagram, choosing-a-method table, curve-shapes, bayesian-alignment and dtw prose are all
consistent with fdars-core 0.49.

Severity key: ERROR = wrong / contradicted by output or by the API; IMPRECISE = misleading,
stale number, or inconsistent across pages; COSMETIC = visual / wording only.

---

## Cross-cutting

### X1 ERROR — all 23 align concept diagrams are unreadable in dark mode
- Files: every `docs/assets/diagrams/*.svg` embedded by `docs/align/*.md` (e.g.
  `docs/assets/diagrams/elastic-alignment.svg:6-12`), rendered via `{ .fdars-diagram }`;
  CSS `docs/stylesheets/extra.css:2-8`.
- None of the SVGs has a `prefers-color-scheme` block, `currentColor`, or a full-canvas
  background rect (the first `<rect>` is always a panel). Titles use `fill:#1a1a2e`,
  subtitles `#6c757d`, axis/arrow strokes `#adb5bd`/`#495057`, all drawn on a transparent
  canvas. `.fdars-diagram` (an `<img>`) gets no background in the slate scheme (only
  `.fdars-figure` does, extra.css:21-25). Result in dark mode: title, subtitle, inter-panel
  arrows, footers (e.g. choosing-alignment "Families" legend, warp-classes footnote,
  pairwise-synchronization bottom line, ab-elastic-metric left labels) are near-invisible on
  `#1e2129`-ish background.
- Fix (one line, site-wide): add to extra.css
  `[data-md-color-scheme="slate"] .fdars-diagram { background:#fff; border-radius:8px; padding:.5rem; }`
  (or insert `<rect width="100%" height="100%" fill="#fff"/>` as first child of each SVG).
  (Probably affects other sections too; flagging here because it is in scope.)

---

## advanced-alignment.md

1. IMPRECISE — geodesic figure (fig 2, fence line 239) shows an unexplained spike at t≈0.03
   growing to 0.35 at alpha=1; and the red curve labelled `$f_2$ ($\alpha$=1)` is the
   *unaligned* f2, while the alpha=1 path curve is the aligned f2∘γ (yellow).
   - Where: `docs/align/advanced-alignment.md:257` (label), prose `:264`.
   - The spike is f2's small bump at 0.3 being squeezed against t=0 by the alignment
     (pinching); prose says "features stay at f1's times and their heights and widths change"
     which does not cover a new feature appearing at the boundary.
   - Fix: relabel red as `"$f_2$ (unaligned)"`, and add one sentence: "f2 has an extra bump
     that f1 lacks; the alignment compresses it into a narrow spike near t = 0, which the path
     grows in — a reminder that elastic alignment pinches unmatched features." (Or choose f2
     with the same number of bumps.)
2. IMPRECISE — partial matching (fig 1, `:178`): match covers t=0.47..0.72 = 25 % =
   exactly `min_span=0.25`, i.e. the search sits on its lower bound (planted region is 30 %).
   Prose "overlaps the green planted region almost exactly". Fix: say "the match hits the
   `min_span` floor (25 %) inside the planted 30 % window — shorter windows always look
   better, as noted below", or set `min_span=0.3`.
3. COSMETIC/IMPRECISE — `:56` "a few sweeps already cost about as much as the exact DP":
   output 3 sweeps 123 ms vs exact DP 248 ms (half). Fix: "three sweeps cost about half the
   exact DP, ten about twice".
- Diagram advanced-alignment.svg: OK (λ panel illustrative).

## affine-registration.md — OK
All printed numbers match prose (6 % residual for one-parameter classes, 0.13–0.18 dilation
error for L2 criteria, Pearson exact, affine >20x faster than elastic: 0.28 s vs 9.19 s).
Diagram consistent (a=1.15 compresses peak positions by 1/1.15; b>0 moves left; clamped edge).

## alignment-comparison.md

1. ERROR — "constrained warps are smooth" contradicted by its own figure.
   - Fig 2 (fence `:248`), title `"Constrained (smooth + anchored)"` (`:283`), prose `:246`
     and `:293` ("the elastic and constrained warps are smooth").
   - The cyan constrained warps have visible near-vertical jumps/kinks at both landmark
     times (t≈0.3, 0.65): the segment-wise DP with λ=0 pinches at the anchors.
   - Fix: either use `elastic_align_pair_constrained_with_config(..., method="rbfgs")`
     (the page's own recommendation for smooth pinned warps) or `lambda_>0`, or change title
     to "Constrained (anchored)" and prose to "pass through the anchors; with DP and λ=0 they
     can kink there — use method='rbfgs' for smooth segments".
2. IMPRECISE — "landmark = piecewise-linear" is not what fdars does.
   - `:193`, `:246`, `:264-272` (hand-rolled `np.interp` warps), table `:564`
     ("Landmark | Piecewise-linear | ... Low (corners)").
   - fdars `landmark_register` builds monotone Fritsch–Carlson cubics (C1, no corners) —
     see landmark-registration.md:34-40 and warp-classes diagram. The page demonstrates a
     textbook variant, not the library.
   - Fix: use `A.landmark_register(data, t, L)["gammas"]` in fig 2 and update the table row
     to "monotone cubic (C1) | smooth between knots", or label explicitly "piecewise-linear
     landmark warps (classical recipe; fdars' landmark_register uses monotone cubics)".
3. IMPRECISE — "elastic warps are smooth diffeomorphisms … modest bending energy".
   - `:240`, `:246`, fig 1 right panel: bending energies 47–165 per warp (DP warps are
     piecewise linear on the lattice; kinks visible in fig 2 left at t≈0.08). For scale, the
     warp-penalties diagram's smooth γ = t+0.12 sin 2πt has 11.2.
   - Fix: "DP warps are piecewise linear on the DP lattice, so their bending energy is not
     small; use method='rbfgs' with a penalty for genuinely smooth warps."
4. IMPRECISE — scenario panel B (fig 5) "elastic copes" with mixed 1-/2-peak curves: the
   orange Karcher mean is a hybrid (peak 1.25 + spurious half-height 2nd bump at 0.82) that
   represents neither group. `:530`, `:542`, table `:552`.
   - Fix: say the mean is a mixture artefact and recommend clustering first
     (elastic_dpmeans / align_cluster_fd) for variable feature counts.
5. COSMETIC — `:539` "the sharpened orange means show the fix working in every case":
   panel C has no orange (red/green). Fix: "the means (orange in A, B; green in C)".
6. COSMETIC — fig 4 (fence `:388`) amplitude bar is 0.0000 and title "phase share 100%":
   the bar chart conveys nothing because the simulated data are pure warps. Consider adding
   amplitude scaling (as in the `:453` fence) so both bars are visible.
- Bake-off tables (fences `:22`, `:87`) match prose; diagram alignment-comparison.svg
  variance ratios (0.394/0.047/0.076/0.044/0.028/0.034/0.194) equal the fence output exactly.

## alignment-inference.md — OK (numbers)
All printed values match prose: rejection rates (raw amp 0.50, smoothed 0.10, phase 0.70/0.80),
ITP/SCB regions incl. SCB sliver [0.51, 0.53], ladder (7 alternating regions up to 15, GCV
floor 30, auto 50, p 0.022→0.039), power table 0.92/0.75/0.67, box-plot regions [3,2,4]/[4,2,3],
phase fence [7, 24], DP-means 0.52/k=4.
1. COSMETIC — `:293` "the typical curve inside the central regions of both": it is in region
   2 for both (inside the (1-α) region, not the 50 % region). Fix: "in region 2 of both".
- Diagrams phase-amplitude-test.svg and partial-conformal.svg: OK (illustrative p-values).
2. COSMETIC — outlier figure (fig 2, fence `:316`): annotation "7 · timing" is struck
   through by the amplitude-fence line and "24 · timing" by the phase-fence line. Fix: offset
   annotations (e.g. `(8, 6)`) or draw fences with `zorder=1` and text with a white bbox.
- Fig 1 (local test): regions and directions match the table; OK.

## banded-alignment.md

1. IMPRECISE — banded diagram warp path is DTW-like, not an elastic DP path.
   - `docs/assets/diagrams/banded-alignment.svg` (DP cost table): the "optimal warp path"
     is a staircase of unit horizontal and vertical steps (slopes 0 and ∞). The elastic DP
     never takes those moves (coprime moves, slopes in [1/10, 10]).
   - Fix: draw the path with diagonal/coprime steps (e.g. (1,1),(1,2),(2,1)), as in
     elastic-optimisers.svg.
2. IMPRECISE — same diagram, band-edge labels: the "upper band edge" leader line ends in
   the grey outside region (no dashed line there) and "lower band edge" points at the
   upper-right dashed line; the evaluated (blue) shading is asymmetric (dark on the upper
   side only). Fix: point each leader at its own dashed line and shade |i−j|≤B symmetrically.
3. IMPRECISE — same diagram, bottom panels: (a) "mean (blurred)" of two well-separated
   bumps is drawn as one unimodal bump at 0.8 height (the pointwise mean of two separated
   bumps is bimodal / flat at ~half height); (b) "After Banded Alignment" curves are still
   visibly offset (peaks ≈0.03 apart). Fix: draw the bimodal half-height mean and make the
   aligned peaks coincide.
4. IMPRECISE — speed claims. Diagram "band_frac=0.2 · 4–6× speedup"; prose `:81` "faster
   (about 1.6 times here)"; runner output: unbanded 3.88 s, band 0.2 4.14 s (no speed-up on
   365 points with 8 curves). Prose `:49` "band_frac=0.1 … in a quarter of the time" vs
   elastic-optimisers fence (1.57 s → 0.60 s = 38 %, i.e. ~2.6×, matching that page's own "up
   to about three times"). Fix: drop the "4–6×" from the diagram (or say "O(m·B) instead of
   O(m²)"), change `:49` to "in about 40 % of the time", and remove/soften the 1.6× at `:81`
   (timing is load-dependent; the run here showed none).
5. IMPRECISE — `:81` "the largest displacements are cut to the band edge" with R=19 days,
   but output shows max |γ−t| = 20.0 days for band 0.05 (post-hoc centring of warps can
   exceed R). Fix: "cut to about the band edge (centring of the warps can move them slightly
   beyond R)".
6. COSMETIC — `:85` "DP, DP2, RBFGS": DP2 is now the default DP. Fix: "default and legacy
   DP, RBFGS". Diagram: "band_frac=0.2 / 4–6× speedup" text overlaps the arrow.

## bayesian-alignment.md

1. ERROR — pairwise posterior figure contradicts prose (`:186-219`).
   - Fig 1: f2 peak at 0.58, "f2 (aligned)" peak at ≈0.555 — barely moved, not aligned to
     f1 (0.50). The posterior mean γ is almost the identity; the 95 % band is *widest in the
     middle* (0.3–0.7) and pinched at the ends.
   - Prose: "the aligned f2 tracking the reference" and "where it widens (in the flat tails
     …)" — both false for the shown output.
   - Cause: the pair sampler fixes σ²=1 (`:183-184`); with unit-scale curves the likelihood
     is very weak and the chain (step_size=0.85, acceptance 0.78) drifts to the prior.
   - Fix: rescale the example curves (e.g. ×10, or `f1, f2 = 10*base, ...`) or reduce
     `step_size`, re-check, and rewrite `:219` to describe what is shown; or present it
     explicitly as the failure mode of the fixed-σ² sampler (which the note at `:183`
     already warns about).
2. IMPRECISE — `:119` "pCN is two to three times faster per iteration": output 1.3 s (pCN)
   vs 1.6 s (infHMC), ≈1.2×. Fix: "somewhat faster per iteration (here 1.3 s vs 1.6 s)".
   Rest (ESS ≈1/8, R̂ 1.343, tempering numbers, R̂ values in the diagnostics fence) matches.
- Diagram bayesian-alignment.svg: OK (β ladder 1, 0.46, 0.22, 0.1 = 0.1^(k/3)).

## choosing-a-method.md

1. IMPRECISE — `:101` recommends `srsf_presmooth(..., smoothing="box", passes=25)`, while
   alignment-inference.md:78 shows 25 passes cost the phase test much of its power and
   recommends a few passes (5). Fix: "a few passes (5–25; fewer when timing is what you
   test)".
2. IMPRECISE — `:97` "residual floor (about 0.02 in SRSF distance for exactly warped
   copies)": elastic-optimisers fence gives 0.063 (m=101) / 0.030 (m=201) for the default
   DP on sharp two-bump curves; curve-shapes fence 0.0325. Fix: "about 0.03–0.06 at
   m = 100–200 on sharp features, lower on smooth curves".
- Five-method fence matches prose (1.28/1.43, ×3.5 elastic, ×7 shift on affine, continuous
  and elastic best on smooth). Asymmetry numbers 0.29/1.15, 1.06/1.16, 1.13/1.16 re-verified
  under the new default DP. Diagrams choosing-alignment.svg and warp-classes.svg OK
  (DP slopes [1/10, 10]).

## continuous-registration.md — OK
×41 LS vs min-eigenvalue, 4-fold penalty gain, 4 of 20 max_iter, regional lags all match.
Diagram OK.

## curve-shapes.md
1. IMPRECISE — `:103` "floor (about 0.01–0.02 for a smooth outline …)": the very next fence
   gives 0.0325 for the default DP on the five-lobed star (legacy 0.056, RBFGS 0.018).
   Fix: "about 0.03 with the default DP for a smooth outline (0.02 with RBFGS)".
- All other numbers match (×7 within-class, 40 % less than legacy, seed refine
  0.085→0.071 / 0.03→0, PC1 corr 0.9995, outlier 0.423 vs 0.159, exact PL 0.389).
  Diagrams curve-shapes.svg and ab-elastic-metric.svg OK.

## dtw.md — OK
Fence output matches (DTW warps amplitude pair 0.0166, elastic 0.0000; DBA medoid closest).
Prose "slope of 1/10 (default DP; 1/7 with nbhd_dim=7)" correct. Diagram dtw.svg OK.

## elastic-alignment.md

1. ERROR — `mean_variance_reduction` documented as VR, but it is the mean post/pre ratio.
   - `docs/align/elastic-alignment.md:539` table: "Fraction of pointwise variance removed
     by alignment (the VR metric)"; `:865` prints `100 * q['mean_variance_reduction']` as
     "Variance reduction: …%"; `:530`/`:535` print/describe it as "mean variance reduction".
   - Verified: for the fence at `:501`, `mean_variance_reduction = 0.1488` =
     mean(var_after/var_before); actual VR = 0.757. alignment-comparison.md:427 documents it
     correctly ("despite its name … 0 = all variance removed").
   - Fix: copy the alignment-comparison.md:427 wording into `:539`; at `:865` print
     `1 - q['mean_variance_reduction']`-style or compute VR directly; relabel `:530` output
     "mean pointwise post/pre variance ratio".
2. IMPRECISE — warp interpretation table contradicts its own snippet.
   - `:370-371`: "γ' > 1 … stretched — features spread over more reference time;
     γ' < 1 … compressed"; snippet `:412-413` labels `speed > 1.2` "compressed (sped up)"
     and `speed < 0.8` "stretched (slowed down)". With x̃(t)=x(γ(t)), γ'>1 means a long stretch
     of the original is squeezed into a short reference interval.
   - Fix: γ'>1: "the original runs slow here; alignment compresses it (more original time per
     unit of reference time)"; γ'<1 the opposite; make the snippet comments match.
3. IMPRECISE — warp_statistics panel (fig 11, `:802`): "The left band shows the spread of
   individual γ_i around their mean" — the band is the 95 % confidence band of the *mean*
   warp and is so narrow it is hidden under the mean line; the spread is the grey curves.
   Fix: "the thin band is the 95 % confidence band for the mean warp; the grey curves show
   the spread of the individual warps".
4. COSMETIC — robust-centres fence (`:354-355`) prints
   `curves trimmed: [np.int64(0), np.int64(1), np.int64(15)]` into the page.
   Fix: `[int(i) for i in np.flatnonzero(...)]`. (Also: curve 15, an inlier, is trimmed
   because ceil(30·0.1)=3 — fine, but worth one word.)
5. COSMETIC — fig 7 (pointwise variance) legend sits on the dashed "before" curve near
   t≈0.4; move to `loc="upper center"` with `bbox_to_anchor` above data, or `loc="lower center"`.
   fig 11 title "(1 outliers)" → "(1 outlier)".
- Other numbers match: VR 0.930, round-trip 1.6e-3, 27 % "about a quarter", corr 0.70,
  raw/smoothed 0.036 vs 0.007 ("five times"). Diagram elastic-alignment.svg OK.

## elastic-optimisers.md — OK (minor)
Defaults, 63 moves, 1/10..10, pruning bit-identical (True), floors (40–48 % lower than legacy,
RBFGS 43–46 % below default), λ table and band timings (2.6× at 0.1; 8 % residual at 0.05) all
match.
1. COSMETIC/IMPRECISE — `:73` "at roughly 1.6 times its time per pair": output 1.55× at
   m=101 but 2.2× at m=201. Fix: "1.5–2 times".
- Diagrams elastic-optimisers.svg (63 moves fanned, path steps within slope limits) and
  warp-penalties.svg (0.284 / 0.0841 / 11.2 / 0.0847 re-computed exactly) OK.

## expfam-registration.md — OK
20–40 % better than smoothing workaround (27/23/20/40 %), |corr| 0.954/0.980, two-step 131×
slower, λ_inc table — all match. Diagram OK.

## landmark-registration.md
1. IMPRECISE — growth example fig 1 (fence `:56`): one child's "most prominent velocity
   peak" in 8–18 is a ~1.8 cm/yr bump; after registration that curve shows a small bump at
   the target age instead of a spurt (visible as the low green curve at registered age
   12.8 in the middle panel). The prose (`:98`) does not mention it, though the next
   section is about exactly this failure.
   - Fix: restrict the search to the spurt window (as alignment-comparison does, ages 9–15)
     or add "one child's most prominent peak is a small late bump (its spurt lies outside
     the window) — always inspect the matched landmarks".
- Numbers match: target 12.83, 7.7e-4, variance 0.49, mean peak 6.1→8.7, 11.48/0.95,
  0.099/0.096/0.081, enforced (0.7, 0.74). Diagram OK (Fritsch–Carlson).

## shape-analysis.md
2. IMPRECISE — opening figure (fig 1, fence `:19`) does not show the claimed contrast:
   cross-sectional mean (peak 0.80) and elastic mean shape (0.83) nearly coincide; prose
   `:15`/`:52` "washed-out compromise … crisp representative". Fix: use narrower bumps /
   larger phase spread (as in elastic-alignment fig 1) or soften the prose.
3. IMPRECISE — geodesic figure (fig 3, fence `:199`): same pinching artefact as
   advanced-alignment (f2's bump at 0.3 is crushed into a 0.78-high spike at t≈0.03 on the
   aligned end curve), and the orange curve labelled "f2 (end)" is the unaligned f2, not the
   path end. Prose `:231` explains the aligned end but not the spike. Fix: relabel
   "f2 (unaligned)" and mention the spike, or use an f2 with a matching feature count.
4. IMPRECISE — two-group example (fence `:316`, prose `:371`): printed within-group 0.711
   vs cross-group 0.912 is hardly "small vs large" (the heatmap blocks are clearer). Also the
   label "(1 vs 5)" uses indices 0 and 5. Fix: print block means of D (within vs between)
   and fix the label to "(0 vs 5)".
1. IMPRECISE — `docs/assets/diagrams/shape-analysis.svg` subtitle "Factor out timing,
   shift, and scale": `shape_mean` / `shape_distance` default to the reparametrisation
   quotient only and are NOT scale-invariant (shape-analysis.md:248). Fix: "Factor out
   timing (and vertical offset); scale only with quotient=…_scale".

## tsrvf.md
2. ERROR — "first elastic mode of variation" figure (fig 3, fence `:237`) shows three
   indistinguishable curves, while prose `:281` says "They differ mainly in amplitude here".
   The sample (`:243-250`) is pure phase (warped copies of one base), so after alignment PC1
   is residual smoothing/DP noise. Fix: add amplitude variation to that sample (e.g. multiply
   each curve by `rng.uniform(0.7, 1.3)`), re-check that ±1.5σ curves separate, or rewrite
   the prose.
3. COSMETIC — fig 2 (fence `:189`): PC1/PC2 (|·|≈0.4) plotted on the same axis as μ_q
   (range ±3.5) are flat lines; plot PCs on a twin axis or separate panel. Same pure-phase
   sample, so "PC1 47 %" is noise structure — worth one sentence.
4. COSMETIC — fig 4 (fence `:289`): TSRVF curve is above raw only at k=1 and below it from
   k=2 (99.4 % vs 100 %); prose `:287` "rises faster" → "starts higher (98.8 % with one PC)".
   y-axis starts at 88 %, which exaggerates the gap; consider ylim (0, 101) or annotate.
1. COSMETIC — `:235` "walk along μ_q ± c·PC1 in the tangent space": the tangent-space origin
   is 0 (μ_q is the base point), and the code uses v = c·σ·PC1. Fix: "walk along ±c·σ·PC1
   from the origin of the tangent space at μ_q".
- Diagram tsrvf.svg OK.

## pairwise-synchronization.md — OK
Noise table (pairwise 9.6→11.4 vs Karcher raw 7.8→28.5; smoothed+λ 8.2/9.2) and settings
table (n=10: 16.4 → 6.5 with subset_prop=1) match prose. Diagram OK.

## shift-registration.md — OK
LS 0.0035 vs tight iterative 0.0025, defaults stop after 3 iterations, St. Johns 20 flat
days / jump 0.89 °C vs 0.00, regional means (Atlantic −3.0, Pacific +4.2), landmark-shift
error 1.6 grid steps — all match. Diagram OK (sign convention, Newton step formula).

## sparse-elastic.md
1. IMPRECISE — `:112` "The pointwise mean of interpolated curves is the worst": output
   0.898, but the 5- and 9-knot polygon means (1.115, 0.992) are worse. Fix: "worse than
   every smooth sparse mean and than interpolate + Karcher mean".
- Other numbers match (sampling floor 0.500 → 0.031; dense 0.019; 13-knot smooth 0.495 vs
  interpolate+Karcher 0.543; closure residual 4.5e-3 → 3.8e-16). Diagram OK.

---

## Counts
ERROR 5 (X1 dark mode, alignment-comparison constrained "smooth", bayesian pair figure,
elastic-alignment mean_variance_reduction, tsrvf mode-of-variation figure);
IMPRECISE 22; COSMETIC 10; COSMETIC/IMPRECISE 2 (timing wording).
OK pages (no findings beyond cross-cutting X1): affine-registration, continuous-registration,
dtw, expfam-registration, pairwise-synchronization, shift-registration.
No runtime errors in any align page.

