# Task C summary (tecator-*, tolerance-vs-conformal, cross-validation, fts-forecast)

All findings re-verified under fdars 0.15.1; fences pass with and without DOCS_FAST; 5 SVGs SVGO-idempotent.
- tecator-monitoring: stale binding-gap note rewritten; run-rules prose fixed (WE1 5/6, WE4 skew artefact, Nelson5 trend, UPSTREAM:naming-docs); Phase-II alarms 6/74; PC2/PC3 localisation claim softened (extra finding). Worst fault sample is obs 6, not 7 (review claim not reproduced).
- tecator-regression: fat range 0.9-58.5 %, panel label, PLS beta "rough", 6 significant regions, residual diagnostics honest, separation caveat, fregre_np LOO wording.
- tecator-conformal-coverage: constant band width 15.09, coverage 95 % (3/60 missed), colorbar, bins.
- tolerance-vs-conformal: held-out evaluation (40 splits): FPCA 0.97 vs conformal 0.88; envelope claims fixed.
- cross-validation: shared folds, FPC-LM k_max=25; ranking NP 0.978 > FPC-LM 0.974 > PLS 0.956.
- fts-forecast: forecasts are mean-reverted and biased high (prose fixed), PVE vs total variance, p-value differs between DOCS_FAST (0.010) and full build (0.004), ACF, stations.
