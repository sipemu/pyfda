---
quick_id: 261222-pub
type: quick
mode: quick
---

# Fix analyze/, regression/, inference/, monitoring/, advisor/, sklearn/ pages from the figure review

Findings: REVIEW-rest.md (this directory) — per-page sections plus the "Concept diagrams" and
"Cross-cutting" sections (each task owns the diagrams of its pages). Dark-mode diagram item already fixed.
Library state (fdars 0.15.1): Fdata depth/distance dispatch, 2-D layout, Lp p=inf, elastic length guard fixed.
Upstream issues to link where pages depend on them:
- fosr lambda_ penalises across coefficients: https://github.com/sipemu/fdars/issues/108
- phase_tolerance_band crossing bounds / low coverage: https://github.com/sipemu/fdars/issues/109
- optim_bandwidth default grid: #111 ; knn_gcv: #112 ; spline_interpolate: #110
- magnitude_shape is not Dai–Genton, karcher mean drift, phase_amplitude_ratio = phase/total: #114
(all https://github.com/sipemu/fdars/issues/<n>)

Root cause of many ERRORs: example data that cannot show the claimed effect -> change the data/design so
it does, or state honestly what the output shows. Per page: fix ERRORs, IMPRECISE, COSMETIC; asserts for
every numeric claim (every exec fence prints FDARS_FENCE_OK); verify with scripts/run_page_fences.py
(with and without DOCS_FAST); SVGs rsvg-convert + SVGO gate.

Tasks (parallel, disjoint files):
- E1 analyze: outlier-detection, tolerance-bands, equivalence-testing, functional-boxplot, functional-statistics, scoring-metrics
- E2 analyze: clustering, advanced-clustering, elastic-clustering, gmm-clustering, time-series-clustering, covariance-functions, density-fda, multi-domain, functional-time-series, seasonal-analysis, shapelets
- E3 regression: additive-sof, function-on-function, function-on-scalar, scalar-on-function, scalar-on-shape, functional-glm, robust-regression, concurrent-regression, elastic-regression, frechet-regression, peer-wavelet-regression, regression-diagnostics
- E4 regression: classification, conformal-classification, conformal-prediction, partial-conformal, cross-validation, explainability, uncertainty-quantification
- E5: inference/*, monitoring/*, advisor/*, sklearn/*

Gate: full mkdocs build --strict.
