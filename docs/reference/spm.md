# fdars.spm

Statistical Process Monitoring (SPM) for functional data using FPCA-based control charts.

## Functions

| Function | Description |
|----------|-------------|
| [`spm_phase1`](#spm_phase1) | Phase I estimation (in-control model) |
| [`spm_monitor`](#spm_monitor) | Phase II monitoring (new observations) |
| [`hotelling_t2`](#hotelling_t2) | Hotelling T-squared statistic |
| [`spm_local_phase1`](#spm_local_phase1) | Phase I of the local residual (sup / scan) charts for short events |
| [`spm_local_monitor`](#spm_local_monitor) | Phase II of the local residual charts |

All functions live in the `fdars.spm` submodule (`from fdars.spm import spm_phase1`).

---

### `spm_phase1`

```python
fdars.spm.spm_phase1(data, argvals, ncomp=3, alpha=0.05)
```

Phase I: estimate the in-control model from historical data. Half of the curves fit the FPCA, the other half (the calibration curves) give the T-squared and SPE statistics and the control limits.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `data` | `ndarray (n, m)` | | In-control functional data |
| `argvals` | `ndarray (m,)` | | Evaluation points |
| `ncomp` | `int` | `3` | Number of FPC components |
| `alpha` | `float` | `0.05` | Significance level for control limits |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | Keys: `t2` (n_cal,), `spe` (n_cal,) of the calibration curves, `t2_limit`, `spe_limit`, `mean` (m,), `loadings` (m, ncomp), `weights` (m,), `eigenvalues` (ncomp,) |

```python
t = np.linspace(0, 1, 100)
phase1 = fdars.spm.spm_phase1(data, t, ncomp=3, alpha=0.05)
print(f"T2 limit: {phase1['t2_limit']:.2f}")
print(f"SPE limit: {phase1['spe_limit']:.2f}")
```

---

### `spm_monitor`

```python
fdars.spm.spm_monitor(mean, loadings, weights, eigenvalues,
                      t2_limit, spe_limit, new_data, argvals)
```

Phase II: monitor new observations against the in-control model from Phase I.

| Parameter | Type | Description |
|-----------|------|-------------|
| `mean` | `ndarray (m,)` | FPCA mean from Phase I |
| `loadings` | `ndarray (m, ncomp)` | FPCA rotation matrix from Phase I |
| `weights` | `ndarray (m,)` | Integration weights from Phase I |
| `eigenvalues` | `ndarray (ncomp,)` | Eigenvalues from Phase I |
| `t2_limit` | `float` | T-squared upper control limit |
| `spe_limit` | `float` | SPE upper control limit |
| `new_data` | `ndarray (n_new, m)` | New observations to monitor |
| `argvals` | `ndarray (m,)` | Evaluation points |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | Keys: `t2` (n_new,), `spe` (n_new,), `t2_alarm` (bool array), `spe_alarm` (bool array) |

```python
monitor = fdars.spm.spm_monitor(
    phase1["mean"], phase1["loadings"], phase1["weights"],
    phase1["eigenvalues"], phase1["t2_limit"], phase1["spe_limit"],
    new_data, t
)
if any(monitor["t2_alarm"]):
    print("T2 alarm triggered!")
```

---

### `hotelling_t2`

```python
fdars.spm.hotelling_t2(scores, eigenvalues)
```

Compute the Hotelling T-squared statistic from FPC scores.

| Parameter | Type | Description |
|-----------|------|-------------|
| `scores` | `ndarray (n, p)` | FPC scores |
| `eigenvalues` | `ndarray (p,)` | Eigenvalues |

| Returns | Type | Description |
|---------|------|-------------|
| t2 | `ndarray (n,)` | T-squared statistics |

```python
pca = fdars.regression.fpca(data, t, n_comp=3)
eigenvalues = pca["singular_values"] ** 2 / (len(data) - 1)   # score variances
t2 = fdars.spm.hotelling_t2(pca["scores"], eigenvalues)
```

---

### `spm_local_phase1`

```python
fdars.spm.spm_local_phase1(data, argvals, ncomp=3, alpha=0.05, tuning_fraction=0.5,
                           seed=42, widths=None, direction="two_sided", local_alpha=0.05)
```

Phase I for short local events. Builds the SPE / T-squared chart exactly as `spm_phase1` (same keys and values for the same `ncomp`, `alpha` and default split) and calibrates two statistics of the pointwise-standardised FPCA reconstruction residual $z(t)$ on the calibration curves: the sup statistic $\max_t |z(t)|$ and the scan statistic $\max_w (S_w - a_w)/b_w$, where $S_w$ is the most extreme standardised window mean of width $w$. Both limits are the conformal order statistic $k = \lceil (n_\text{cal}+1)(1-\alpha) \rceil$ of leave-one-out calibration values, with stated false-alarm rate $(n_\text{cal}+1-k)/(n_\text{cal}+1) \le \alpha$ and $\mathrm{ARL}_0 = 1/\text{rate}$. See [advanced monitoring](../monitoring/advanced-spm.md#local-residual-charts-for-short-events).

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `data` | `ndarray (n, m)` | | In-control curves (finite) |
| `argvals` | `ndarray (m,)` | | Evaluation points |
| `ncomp` | `int` | `3` | FPC components of the SPE / T-squared chart |
| `alpha` | `float` | `0.05` | Significance level of the SPE / T-squared limits |
| `tuning_fraction` | `float` | `0.5` | Share of curves used for the FPCA; the rest calibrate the limits |
| `seed` | `int` | `42` | Seed of the tuning / calibration split |
| `widths` | `sequence of int` or `None` | `None` | Scan widths in grid points, each in `1..=m`; `None` gives 1, 2, 4, ... up to `max(1, m // 4)` |
| `direction` | `str` | `"two_sided"` | `"two_sided"`, `"lower"` (alias `"dips"`) or `"upper"` (alias `"spikes"`) |
| `local_alpha` | `float` | `0.05` | Nominal per-curve false-alarm rate of the sup and scan charts, in (0, 1) |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | The `spm_phase1` keys, plus `widths`, `direction`, `local_alpha`, `residual_mean` / `residual_sd` (m,), leave-one-out `sup_phase1` (n_cal,), `scan_by_width_phase1` (n_cal, n_widths), `scan_phase1` (n_cal,), `sup_limit`, `scan_limit`, `scan_width_mean` / `scan_width_sd` (n_widths,), `false_alarm_rate`, `arl0`, and `chart` (a `PyLocalResidualChart` for `spm_local_monitor`) |

Raises `ValueError` when the calibration set holds fewer than `max(3, k)` curves, for `local_alpha` outside (0, 1), a width outside `1..=m`, an unknown `direction`, non-finite data or all-zero calibration residuals.

```python
p1 = fdars.spm.spm_local_phase1(data, t, ncomp=5, local_alpha=0.05)
print(p1["widths"], p1["false_alarm_rate"], p1["arl0"])
```

---

### `spm_local_monitor`

```python
fdars.spm.spm_local_monitor(chart, new_data, argvals)
```

Phase II of the local residual charts. Also runs `spm_monitor` on the embedded SPE / T-squared chart, with identical `t2` / `spe` / alarms.

| Parameter | Type | Description |
|-----------|------|-------------|
| `chart` | `PyLocalResidualChart` | The `"chart"` entry of `spm_local_phase1` |
| `new_data` | `ndarray (n_new, m)` | New curves (finite, same grid) |
| `argvals` | `ndarray (m,)` | Evaluation points |

| Returns | Type | Description |
|---------|------|-------------|
| result | `dict` | `t2`, `spe`, `t2_alarm`, `spe_alarm` (as `spm_monitor`), `scores` (n_new, ncomp), `standardized_residuals` (n_new, m), `sup_stat`, `sup_limit`, `sup_alarm`, `sup_argmax` (grid index), `scan_stat`, `scan_limit`, `scan_alarm`, `scan_width`, `scan_start`, `scan_end` (inclusive grid indices of the most extreme window), `scan_by_width` (n_new, n_widths, raw $S_w$) |

```python
mon = fdars.spm.spm_local_monitor(p1["chart"], new_data, t)
flagged = np.flatnonzero(mon["scan_alarm"])
print(flagged, mon["scan_start"][flagged], mon["scan_end"][flagged])
```
