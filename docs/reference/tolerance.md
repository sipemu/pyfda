# fdars.tolerance

Tolerance bands, confidence bands, and equivalence testing for functional data.

## Functions

| Function | Description |
|----------|-------------|
| [`fpca_tolerance_band`](#fpca_tolerance_band) | FPCA-based simultaneous tolerance band |
| [`conformal_prediction_band`](#conformal_prediction_band) | Conformal prediction band |
| [`scb_mean_degras`](#scb_mean_degras) | Simultaneous confidence band for the mean (Degras) |
| [`equivalence_test`](#equivalence_test) | Functional equivalence test (TOST) |

---

### `fpca_tolerance_band`

```python
fdars.fpca_tolerance_band(data, ncomp=3, nb=1000, coverage=0.95, seed=42)
```

FPCA-based simultaneous tolerance band via bootstrap.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `data` | `ndarray (n, m)` | | Functional data |
| `ncomp` | `int` | `3` | Number of FPC components |
| `nb` | `int` | `1000` | Number of bootstrap replicates |
| `coverage` | `float` | `0.95` | Coverage level |
| `seed` | `int` | `42` | Random seed |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | Keys: `upper` (m,), `lower` (m,), `center` (m,), `half_width` (m,) |

```python
band = fdars.fpca_tolerance_band(data, ncomp=3, coverage=0.95)
```

---

### `conformal_prediction_band`

```python
fdars.conformal_prediction_band(data, coverage=0.95, cal_fraction=0.25, seed=42)
```

Distribution-free conformal prediction band.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `data` | `ndarray (n, m)` | | Functional data |
| `coverage` | `float` | `0.95` | Target coverage level |
| `cal_fraction` | `float` | `0.25` | Fraction used for calibration |
| `seed` | `int` | `42` | Random seed |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | Keys: `upper` (m,), `lower` (m,), `center` (m,), `half_width` (m,) |

```python
band = fdars.conformal_prediction_band(data, coverage=0.90)
```

---

### `scb_mean_degras`

```python
fdars.scb_mean_degras(data, argvals, bandwidth=0.0, nb=1000, confidence=0.95)
```

Simultaneous confidence band for the mean function using the Degras (2011) multiplier bootstrap method.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `data` | `ndarray (n, m)` | | Functional data |
| `argvals` | `ndarray (m,)` | | Evaluation points |
| `bandwidth` | `float` | `0.0` | Kernel smoothing bandwidth; `0.0` for auto |
| `nb` | `int` | `1000` | Number of bootstrap samples |
| `confidence` | `float` | `0.95` | Confidence level |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | Keys: `upper` (m,), `lower` (m,), `center` (m,), `half_width` (m,) |

```python
t = np.linspace(0, 1, 100)
scb = fdars.scb_mean_degras(data, t, confidence=0.95)
```

---

### `equivalence_test`

```python
fdars.equivalence_test(data1, data2, delta, alpha=0.05, nb=1000, seed=42)
```

Functional equivalence test (TOST procedure). Tests whether two groups of curves are equivalent within a margin delta.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `data1` | `ndarray (n1, m)` | | First group |
| `data2` | `ndarray (n2, m)` | | Second group |
| `delta` | `float` | | Equivalence margin |
| `alpha` | `float` | `0.05` | Significance level |
| `nb` | `int` | `1000` | Number of bootstrap replicates |
| `seed` | `int` | `42` | Random seed |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | Keys: `equivalent` (bool), `p_value`, `test_statistic` |

```python
result = fdars.equivalence_test(group1, group2, delta=0.5, alpha=0.05)
if result["equivalent"]:
    print(f"Groups are equivalent (p={result['p_value']:.4f})")
```

---

## Elastic conformal anomaly detection

See [Outlier Detection](../analyze/outlier-detection.md#elastic-conformal-anomaly-detection).

| Function | Returns |
|----------|---------|
| `elastic_nonconformity(curve, template, argvals, lambda_=0.0, variant="combined")` | `float` |
| `elastic_conformal_anomaly(calibration, test, argvals, variant="combined", alpha=0.1, lambda_=0.0, max_iter=20, tol=1e-4, template=None, band_lower=None, band_upper=None, min_duration=0.0)` | `p_values`, `scores`, `flags`, `threshold`, `exceedance` (`None` unless `band_lower` / `band_upper` are given; then as `band_exceedance_regions` for `test`, with `flagged` = `flags`) |

---

## Band exceedance regions

See [Tolerance Bands](../analyze/tolerance-bands.md#where-curves-leave-a-band).

| Function | Returns |
|----------|---------|
| `band_exceedance_regions(data, argvals, lower, upper, min_duration=0.0)` | `curves` (per curve: `flagged`, `regions`, `any_exceedance`, `total_time_outside`, `total_area`, `max_deviation`; each region `side`, `start`, `end`, `duration`, `start_idx`, `end_idx`, `max_deviation`, `max_deviation_t`, `max_deviation_bandwidths`, `area`), `n_flagged`, `n_with_regions` |

---

## Elastic PCA tolerance region (fdasrvf `pcaTB`)

See [Tolerance Bands](../analyze/tolerance-bands.md#elastic-pca-tolerance-region-fdasrvf-pcatb).

| Function | Returns |
|----------|---------|
| `elastic_pca_tolerance_region(data, argvals, ncomp=4, alpha=0.05, coverage=0.99, method="km", n_mc=100000, balance_c=None, augmentation_index=None, max_iter=20, tol=1e-4, warp_optim=None, seed=42)` | `tolerance_factor`, joint FPCA `scores`, `eigenvalues`, `score_mean`, `score_cov`, `training_mahalanobis_sq`, `template`, ... and `model` (`PyElasticPcaToleranceRegion`: `project`, `project_aligned`, `contains_curves`, `contains_scores`, `mahalanobis_sq`, `to_dict`) |
| `elastic_pca_tolerance_region_from_karcher(karcher, argvals, ncomp=4, alpha=0.05, coverage=0.99, method="km", n_mc=100000, balance_c=None, augmentation_index=None, warp_optim=None, seed=42)` | as above, from an existing alignment (`mean`, `aligned_data`, `gammas`) |
| `mvnorm_tolerance_factor(n, p, alpha=0.05, coverage=0.99, method="km", n_mc=100000, seed=42)` | `float`: factor $k$ of the multivariate normal tolerance region (R `tolerance` `mvtol.region`; `method` `"km"`, `"am"`, `"gm"`, `"hm"`, `"mhm"`, `"v11"`, `"hm_v11"`) |
