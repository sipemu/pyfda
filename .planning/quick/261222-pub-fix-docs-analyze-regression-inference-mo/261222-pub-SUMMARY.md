---
quick_id: 261222-pub
status: complete
---

# analyze/, regression/, inference/, monitoring/, advisor/, sklearn/ fixes from the figure review

- E1 analyze: outlier-detection (magnitude_shape described as computed, #114; outliergram flags; scaled scores), tolerance-bands (phase band inversion shown with #109, pointwise-quantile reference band, aligned curves in the elastic panel), equivalence-testing (groups split from one pool so only the deliberate shift differs; titles from result["equivalent"]), functional-boxplot, functional-statistics, scoring-metrics (no held-out leak; EV formula in diagram).
- E2 analyze: clustering, advanced-clustering, elastic-clustering, gmm-clustering (measured label recovery), covariance-functions (periodic kernel), density-fda, multi-domain (converged fit), functional-time-series (AR(1) data), seasonal-analysis, time-series-clustering, shapelets (held-out test).
- E3 regression: additive-sof and function-on-function with recoverable signals (R2 > 0.9 / 0.997), function-on-scalar (#108), scalar-on-function, scalar-on-shape, functional-glm (true beta overlaid), robust, concurrent (beta recovery), elastic, frechet, regression-diagnostics.
- E4 regression: classification (CV vs resubstitution), conformal-classification, conformal-prediction (constant-width intervals stated, replicated coverage), partial-conformal, cross-validation, explainability, uncertainty-quantification (held-out coverage).
- E5: functional-inference (random Tecator subset), spm (high-frequency fault), advanced-spm, profile-partial-monitoring, sklearn gridsearch/index, 12 advisor/sklearn/inference diagrams.
- FDARS_FENCE_OK in every exec fence site-wide.
Not reproduced: additive-sof.svg clipping.
