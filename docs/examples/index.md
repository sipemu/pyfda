# Examples

End-to-end case studies on **real, classic functional-data datasets**. Each
page loads a vendored dataset, runs a genuine `fdars` analysis, and generates
its figures at build time — so the code you read is exactly the code that
produced the plots.

The datasets (Berkeley Growth, Canadian Weather, Tecator, Phoneme, Wine, Sonar)
live under `docs/data/` with sources and licenses documented in the
[data README](../data/README.md); the penicillin batches are synthetic. All are
loaded through the small helper `docs_data`.

## Alignment &amp; shape

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="growth-alignment/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-growth-alignment.svg" alt="">
<div class="fdars-gallery-title">Growth curve alignment</div>
<div class="fdars-gallery-desc">Berkeley Growth: separate the timing of the pubertal growth spurt from its size with elastic alignment and the Karcher mean.</div>
</a>

<a class="fdars-gallery-item" href="sonar-tsrvf/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-sonar-tsrvf.svg" alt="">
<div class="fdars-gallery-title">Sonar: mine vs rock</div>
<div class="fdars-gallery-desc">Does elastic/TSRVF alignment help classify sonar returns? An honest head-to-head against the raw curves.</div>
</a>

<a class="fdars-gallery-item" href="phoneme-shape/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-phoneme-shape.svg" alt="">
<div class="fdars-gallery-title">Phoneme spectra: when shape hurts</div>
<div class="fdars-gallery-desc">Elastic vs L2 distance on phoneme spectra, clustered and compared — a case where shape-based alignment makes things worse.</div>
</a>

</div>

## Representation: Andrews curves

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="andrews-wine-intro/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-andrews-wine-intro.svg" alt="">
<div class="fdars-gallery-title">Andrews Wine: why curves?</div>
<div class="fdars-gallery-desc">Turn a 13-dimensional wine table into curves and watch three cultivars separate visually.</div>
</a>

<a class="fdars-gallery-item" href="andrews-wine/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-andrews-wine.svg" alt="">
<div class="fdars-gallery-title">Andrews Wine: outliers</div>
<div class="fdars-gallery-desc">Functional depth and the outliergram flag atypical wines among the Andrews curves.</div>
</a>

<a class="fdars-gallery-item" href="andrews-wine-clustering/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-andrews-wine-clustering.svg" alt="">
<div class="fdars-gallery-title">Andrews Wine: clustering</div>
<div class="fdars-gallery-desc">Cluster the curves, compare to the true cultivars, and see which chemical features drive the split.</div>
</a>

<a class="fdars-gallery-item" href="andrews-wine-qc/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-andrews-wine-qc.svg" alt="">
<div class="fdars-gallery-title">Andrews Wine: quality control</div>
<div class="fdars-gallery-desc">Treat one cultivar as in-control and flag out-of-spec wines with a functional tolerance view.</div>
</a>

</div>

## Regression &amp; explainability

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="tecator-regression/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-tecator-regression.svg" alt="">
<div class="fdars-gallery-title">Predicting fat from NIR spectra</div>
<div class="fdars-gallery-desc">Tecator: scalar-on-function PLS predicts meat fat content, with an interpretable coefficient curve.</div>
</a>

<a class="fdars-gallery-item" href="cross-validation/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-cross-validation.svg" alt="">
<div class="fdars-gallery-title">Honest model comparison</div>
<div class="fdars-gallery-desc">Out-of-fold cross-validation compares FPC-LM, PLS and NP regression — and exposes optimistic in-sample R².</div>
</a>

<a class="fdars-gallery-item" href="explainability-regions/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-explainability-regions.svg" alt="">
<div class="fdars-gallery-title">Recovering predictive regions</div>
<div class="fdars-gallery-desc">Which wavelengths drive the fat prediction? Significant-region and importance tools localize the signal.</div>
</a>

</div>

## Classification

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="phoneme-shapelets/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/shapelets.svg" alt="">
<div class="fdars-gallery-title">Phoneme classification with shapelets</div>
<div class="fdars-gallery-desc">Discover short discriminative subsequences in phoneme spectra and classify with a shapelet transform.</div>
</a>

</div>

## Depth &amp; outlier analysis

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="functional-outlier-workflow/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/functional-outlier-workflow.svg" alt="">
<div class="fdars-gallery-title">Functional outlier workflow</div>
<div class="fdars-gallery-desc">Combine magnitude and shape scores to flag atypical curves end-to-end.</div>
</a>

</div>

## Seasonal &amp; regional analysis

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="canadian-weather/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-canadian-weather.svg" alt="">
<div class="fdars-gallery-title">Weather curves: FANOVA &amp; FOSR</div>
<div class="fdars-gallery-desc">Canadian Weather: functional ANOVA tests regional differences, FOSR regresses temperature on latitude/longitude, and LDA recovers region from curve shape.</div>
</a>

<a class="fdars-gallery-item" href="canadian-seasonal/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-canadian-seasonal.svg" alt="">
<div class="fdars-gallery-title">Annual cycle detection</div>
<div class="fdars-gallery-desc">Recover the ~365-day period, quantify seasonal strength, and decompose a station with STL.</div>
</a>

<a class="fdars-gallery-item" href="canadian-precipitation/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-canadian-precipitation.svg" alt="">
<div class="fdars-gallery-title">Geographic effects on rainfall</div>
<div class="fdars-gallery-desc">Precipitation profiles by region, with FOSR tracking latitude/longitude effects across the country.</div>
</a>

<a class="fdars-gallery-item" href="canadian-depth-centrality/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/canadian-depth-centrality.svg" alt="">
<div class="fdars-gallery-title">Canadian depth &amp; centrality</div>
<div class="fdars-gallery-desc">Rank 35 Canadian weather curves from most central to most atypical.</div>
</a>

<a class="fdars-gallery-item" href="canadian-function-on-scalar/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/function-on-scalar.svg" alt="">
<div class="fdars-gallery-title">Function-on-scalar regression</div>
<div class="fdars-gallery-desc">How does a station's whole annual temperature curve depend on latitude? fosr fits a coefficient function β(t).</div>
</a>

<a class="fdars-gallery-item" href="frechet-density-regression/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/frechet-regression.svg" alt="">
<div class="fdars-gallery-title">Fréchet regression on densities</div>
<div class="fdars-gallery-desc">Regress each station's temperature distribution on latitude in Wasserstein space.</div>
</a>

<a class="fdars-gallery-item" href="fts-forecast/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/functional-time-series.svg" alt="">
<div class="fdars-gallery-title">Functional time series forecast</div>
<div class="fdars-gallery-desc">Forecast northern stations' annual cycles from a model trained only on southern ones.</div>
</a>

</div>

## Process monitoring

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="tecator-monitoring/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-tecator-monitoring.svg" alt="">
<div class="fdars-gallery-title">Inline spectra monitoring</div>
<div class="fdars-gallery-desc">Tecator: a T²/SPE control chart flags off-spec spectra and contribution plots localize the fault.</div>
</a>

<a class="fdars-gallery-item" href="inline-monitoring/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-inline-monitoring.svg" alt="">
<div class="fdars-gallery-title">Detection power &amp; false alarms</div>
<div class="fdars-gallery-desc">Trade off detection rate against false-alarm rate as the control limit is tightened.</div>
</a>

<a class="fdars-gallery-item" href="biopharma-monitoring/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/ex-biopharma-monitoring.svg" alt="">
<div class="fdars-gallery-title">Penicillin batch monitoring</div>
<div class="fdars-gallery-desc">Monitor fermentation batches (synthetic) and catch faulty batches as their trajectories drift.</div>
</a>

</div>

## Tolerance &amp; uncertainty

<div class="fdars-gallery fdars-sec-examples">

<a class="fdars-gallery-item" href="tolerance-vs-conformal/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/tolerance-vs-conformal.svg" alt="">
<div class="fdars-gallery-title">Tolerance vs conformal</div>
<div class="fdars-gallery-desc">Two band philosophies — FPCA-based vs distribution-free — compared side by side.</div>
</a>

<a class="fdars-gallery-item" href="tecator-conformal-coverage/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="../assets/thumb/conformal-prediction.svg" alt="">
<div class="fdars-gallery-title">The conformal coverage guarantee</div>
<div class="fdars-gallery-desc">Split conformal prediction intervals for meat fat content, with empirical coverage checked by simulation.</div>
</a>

</div>

## What each example shows

| Example | Dataset | fdars techniques |
|---------|---------|------------------|
| [Growth curve alignment](growth-alignment.md) | Berkeley Growth | `deriv_1d`, `elastic_align_pair`, `karcher_mean` |
| [Sonar: mine vs rock](sonar-tsrvf.md) | Sonar | `tsrvf_transform`, `elastic_self_distance_matrix`, `fclassif_cv` |
| [Andrews Wine: why curves?](andrews-wine-intro.md) | Wine | Andrews transform, `Fdata` |
| [Andrews Wine: outliers](andrews-wine.md) | Wine | `depth`, `outliergram`, `magnitude_shape` |
| [Andrews Wine: clustering](andrews-wine-clustering.md) | Wine | `kmeans_fd`, `fuzzy_cmeans_fd`, `silhouette_score_data` |
| [Andrews Wine: quality control](andrews-wine-qc.md) | Wine | `fpca_tolerance_band` / `spm` |
| [Predicting fat from NIR spectra](tecator-regression.md) | Tecator | `fregre_pls`, `predict_fregre_pls`, `fregre_np` |
| [Honest model comparison](cross-validation.md) | Tecator | `fregre_cv`, `fregre_lm`, `fregre_np` |
| [Recovering predictive regions](explainability-regions.md) | Tecator | `significant_regions`, `pointwise_importance`, `functional_pdp` |
| [Phoneme spectra: when shape hurts](phoneme-shape.md) | Phoneme | `alignment_quality`, `shape_self_distance_matrix`, `kmedoids_from_distances` |
| [Weather curves: FANOVA &amp; FOSR](canadian-weather.md) | Canadian Weather | `fanova`, `fosr`, `fclassif_cv` |
| [Annual cycle detection](canadian-seasonal.md) | Canadian Weather | `estimate_period_fft`, `seasonal_strength`, `stl_decompose` |
| [Geographic effects on rainfall](canadian-precipitation.md) | Canadian Weather | `pspline_fit_1d`, `fosr`, `fanova` |
| [Function-on-scalar regression](canadian-function-on-scalar.md) | Canadian Weather | `fosr`, `predict_fosr` |
| [Inline spectra monitoring](tecator-monitoring.md) | Tecator | `spm_phase1`, `spm_monitor`, `t2_pc_contributions` |
| [Detection power &amp; false alarms](inline-monitoring.md) | Penicillin (synthetic) | `spm_phase1`, `spm_monitor`, `ewma_scores` |
| [Penicillin batch monitoring](biopharma-monitoring.md) | Penicillin (synthetic) | `spm_phase1`, `spm_monitor`, `fregre_cv` |
| [The conformal coverage guarantee](tecator-conformal-coverage.md) | Tecator | `conformal_fregre_lm` |
| [Canadian Weather: Fréchet Regression](frechet-density-regression.md) | Canadian Weather | `frechet_global_reg`, `frechet_local_reg`, `wasserstein_barycenter` |
| [Canadian Weather: FTS Forecast](fts-forecast.md) | Canadian Weather | `ftsm`, `ftsm_forecast_multistep`, `stationarity_test`, `functional_acf` |
| [Phoneme: Shapelet Classification](phoneme-shapelets.md) | Phoneme | `discover_shapelets`, `shapelet_transform_fit`, `shapelet_transform`, `shapelet_classifier_fit` |
| [Functional outlier workflow](functional-outlier-workflow.md) | Synthetic | `simulate`, `magnitude_shape`, `outliergram` |
| [Ranking curves by centrality](canadian-depth-centrality.md) | Canadian Weather | `Fdata.depth` (`fraiman_muniz`, `modified_band`) |
| [Tolerance vs conformal bands](tolerance-vs-conformal.md) | Canadian Weather | `fpca_tolerance_band`, `conformal_prediction_band` |

!!! tip "Reproducing locally"
    Every dataset is loadable outside the docs too:

    ```python
    import sys; sys.path.insert(0, "scripts")
    from docs_data import (load_growth, load_canadian_weather, load_tecator,
                           load_phoneme, load_wine, load_sonar, load_penicillin)

    age, X, meta = load_growth()          # (argvals, curves, labels)
    ```
