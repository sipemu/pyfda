# Task B summary: canadian-depth-centrality, canadian-function-on-scalar, canadian-precipitation, canadian-seasonal, canadian-weather, index

All findings reproduced with `.venv/bin/python` (fdars 0.15.1) unless noted. All pages pass
`PYTHONPATH=scripts DOCS_FAST=1 .venv/bin/python scripts/run_page_fences.py docs/examples/<page>.md`
(canadian-weather's `--8<--` block verified manually by expanding the include into a temp copy).
All touched SVGs re-rendered with rsvg-convert and pass the SVGO idempotence check.

## canadian-depth-centrality.md
- Fixed FM/MBD correlation 0.99->0.98 (computed 0.977) in diagram text (prose already computed it dynamically).
- Fixed "central: mid-continental / peripheral: maritime+far-north" -> "central: Thunder Bay + S. Quebec; peripheral: Arctic (Resolute, Iqaluit) + interior-Pacific Kamloops" in prose, diagram panel, and <desc>.
- Widened province column format <8-><17 (fixes "British Colombia" overflow).
- Added asserts (rho~0.98, station identities) + FDARS_FENCE_OK to all 4 fences.

## canadian-function-on-scalar.md
- Dropped the explicit intercept column (fosr adds its own; confirmed lambda_=0.0 + explicit ones -> Cholesky singular error).
- Confirmed lambda_ is a no-op for this single-predictor fit (bit-identical beta across lambda 0-100) -- added UPSTREAM:fosr-penalty warning admonition; pre-smooth curves (Fourier, nbasis=9) instead of relying on the penalty.
- Fixed diagram R^2=0.47->0.68, beta_lat(t) sketch (was inverted/crossing zero; now U-shape staying negative all year).
- Softened "rejoin the pack"/"converge" -> "narrow" (Resolute stays >10C below mid-summer; predicted curves narrow 16->6C, never cross).
- Updated Parameters table re: no intercept column / lambda no-op.

## canadian-precipitation.md (largest fix -- upstream fosr bug central to this page)
- Refit main FOSR, pointwise-R^2, FPC-comparison, prediction, and model-comparison sections at lambda_=0.01 (was 1.0, degenerate: R^2 0.47->0.12 raw, 0.36->0.11 smoothed).
- Removed the false "seasonal sign flip" claim (beta_lat negative all year, weakest ~day 218/late Aug) from prose, diagram, and Conclusion; added UPSTREAM:fosr-penalty warnings (2 spots).
- Rewrote the lambda-sensitivity section: single-predictor R^2 is bit-identical across every lambda (no-op); joint-model R^2 goes negative by lambda=10 (previously unmentioned).
- Recomputed pointwise R^2(t): peaks ~0.68 in May (not April/0.23), never collapses to ~0, lowest ~0.31 in Oct.
- Fixed FPC-vs-penalised comparison: now near-identical (0.473 vs 0.473) at the corrected lambda, not "0.47 vs 0.12 artefact".
- Fixed Arctic "uniformly low"->"low except late-summer bump" (3 occurrences); restricted the 55N prediction overlay to interior stations (dropped coastal Pr. Rupert / Kamloops).
- Moved 2 overlapping legends out of the data.
- Diagram: R^2/lambda numbers, beta_lat label, removed "sign flip", fixed overflow (shortened fosr/fanova labels, trimmed the lambda-sensitivity line, repositioned pspline curve).

## canadian-seasonal.md
- STL trend: flagged the boundary distortion (dips to 2.5, then false 5->9.4 shoot at the far edge); now reports interior slope (~+0.4C/yr, shaded first/last year in the figure) instead of claiming the raw endpoints recovered +0.3C/yr.
- Peak-timing: analyze_peak_timing's own std_timing (day~196, std 0.48d) and the smoothed-argmax estimate (day~214, std 3.8d) disagree by ~18 days -- now plotted and explained as two different estimators, not claimed to "match".
- Lomb-Scargle: "two orders of magnitude" -> "more than an order of magnitude" (verified ~20-30x); moved the "365 d" label off the peak.
- Added asserts + FDARS_FENCE_OK to all 9 fences (previously 0 had the sentinel).

## canadian-weather.md
- Same upstream fosr bug: switched FOSR/FOSR-FPC/predict_fosr from lambda_=1.0->0.01 (R^2 0.47->0.81, matching FPC and pointwise OLS 0.80); added warning admonition.
- Fixed pointwise R^2(t) claim: was "high in winter, low in summer" -- actually peaks in shoulder seasons (days 90-110, 250-300, ~0.95), dips at both deep winter (day 9, ~0.60) and midsummer (day 180, ~0.64).
- Fixed predict_fosr section: at the correct lambda the three predicted curves never cross (previously an artefact); gap narrows 16C->6C, doesn't invert.
- Precipitation sub-section: R^2 0.25->0.41; "Atlantic wettest year-round" -> "Pacific matches/exceeds Oct-Feb"; "modest gaps" -> "~0.7 log10 (5-6x)".
- Classification: labelled the confusion matrix as resubstitution (89%) vs CV (86%); broadened "Atl/Con confused" to the full picture (Continental misread as Arctic, Atlantic, and Pacific).
- Diagram: R^2 numbers, ncomp 5->3, "Jan"->"winter", removed overflowing dataset mini-curves, shortened pairwise/fclassif/result-box text.

## index.md
- Moved phoneme-shape (actually unsupervised clustering: alignment_quality, shape_self_distance_matrix, kmedoids_from_distances) out of "Classification" into "Alignment & shape"; added a genuine classification card for phoneme-shapelets.
- Rewrote the Canadian Weather card (was "FPCA + k-means", page actually does FANOVA/FOSR/LDA).
- Added missing cards + table rows for canadian-function-on-scalar and tecator-conformal-coverage; added missing cards (rows already existed) for frechet-density-regression, fts-forecast, phoneme-shapelets -- reusing existing concept-page thumbs since no dedicated example thumbs exist.
- Fixed 8 table rows naming functions the pages don't import: sonar-tsrvf, andrews-wine-clustering, cross-validation, canadian-precipitation, tecator-monitoring, inline-monitoring, biopharma-monitoring, functional-outlier-workflow, canadian-depth-centrality.

## Findings not reproduced / deviations
- None -- every reviewed finding in these 6 pages' sections reproduced as described.

## Open items
- tecator-conformal-coverage and fts-forecast gallery cards reuse generically-related existing thumbs (conformal-prediction.svg, functional-time-series.svg) rather than dedicated example thumbnails, since none exist and generating new hand-authored SVG thumbnails is out of scope for this content-fix task.
