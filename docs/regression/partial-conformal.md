# Partial-Curve Conformal Prediction

Some curves are only partly observed when a decision has to be made: a growth curve up to the current age, a batch profile up to the current hour, a signal with dropouts. **Partial-curve conformal prediction** answers two questions about the unobserved remainder, both with a finite-sample coverage guarantee:

- **Amplitude:** after registration to a common template, where will the complete curve lie? This is a prediction band for the *aligned* curve.
- **Phase:** how will the complete curve be warped relative to the template? This is a prediction set of warping functions.

`fdars.conformal` implements the split-conformal SFCP (amplitude) and SFCPP (phase) procedures of Wang, Kurtek & Zhang (2026). It extends them with simultaneous bands, held-out bandwidth tuning and fragmented or sparse observation patterns. For conformal intervals of a **scalar** response, see [Conformal Prediction](conformal-prediction.md); for bands that should contain whole new curves, see [Tolerance Bands](../analyze/tolerance-bands.md).

![Partial-curve conformal: from an observed prefix to an amplitude band and a phase set](../assets/diagrams/partial-conformal.svg){ .fdars-diagram }

## How it works

Fully observed curves $f_1, \dots, f_n$ are available; a new curve $f_{n+1}$ is observed only on part of the domain.

1. **Split.** The curves are split at random (`cal_fraction`, `seed`) into a training part and a calibration part of size $n_2$. The training part is used *only* to estimate the elastic template $\bar f$, a Karcher mean.
2. **Register.** Each calibration curve is registered to the template, $\gamma_i^* = \arg\min_\gamma \lVert \bar q - (q_i \circ \gamma)\sqrt{\dot\gamma}\rVert$ (SRSF dynamic programming, penalty `lambda_`). This gives an amplitude response $Y_i = f_i \circ \gamma_i^*$ (the aligned curve) and a phase response $\gamma_i^*$.
3. **Predict from the observed part.** The new curve's responses are predicted by Nadaraya–Watson smoothing over the calibration curves, with Gaussian kernel weights on the distance between the observed parts (`distance="l2"`, `"srsf"` or `"elastic"`; bandwidth `bandwidth`, by default the median pairwise distance).
4. **Calibrate.** The leave-one-out residuals of the calibration curves, together with a trial value for the new curve (full conformal within the calibration set), give the band. For the amplitude the conformal interval is computed exactly in closed form at every grid point. For the phase, residuals are Fisher–Rao distances $d(\gamma_1, \gamma_2) = \arccos \int \sqrt{\dot\gamma_1 \dot\gamma_2}$ between warps.

Because the template comes from curves that are not used for calibration, the calibration curves and the new curve are exchangeable. That gives, for any sample size,

$$
P\big(Y_{n+1}(t) \in I_t\big) \ge 1 - \alpha \ \text{ for every } t, \qquad P\big(\gamma_{n+1}^* \in I_\gamma\big) \ge 1 - \alpha,
$$

where $Y_{n+1}$ and $\gamma^*_{n+1}$ are the aligned curve and warp of the **complete** new curve, which are unknown at prediction time. The guarantee needs $\alpha \ge 1/(n_2 + 1)$; a smaller `alpha` raises a `ValueError` naming the number of calibration curves required.

## Example: a curve observed up to $t = 0.58$

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
import fdars.conformal as cf
from fdars.alignment import elastic_align_pair

rng = np.random.default_rng(7)
m = 51
t = np.linspace(0, 1, m)
def curve():                     # a main peak and a shoulder, random height and timing
    a, s = rng.uniform(0.8, 1.2), rng.uniform(-0.08, 0.08)
    w = t + s * np.sin(np.pi * t)
    return a * np.exp(-0.5 * ((w - 0.5) / 0.12) ** 2) + 0.3 * a * np.exp(-0.5 * ((w - 0.8) / 0.06) ** 2)

X = np.array([curve() for _ in range(30)])          # fully observed reference curves
new = curve()
k = 30                                              # only the first 30 grid points are observed

model = cf.partial_conformal_fit(X, t, alpha=0.2, seed=1)
pred = cf.partial_conformal_predict(model, new[:k])
truth = elastic_align_pair(model.template, new, t)  # the complete curve, registered (unknown in practice)

f, (a0, a1) = fig(1, 2, figsize=(12, 3.8))
for c in model.calibration_aligned:
    a0.plot(t, c, color="#6c757d", lw=0.8, alpha=0.35)
a0.fill_between(t, pred["amplitude_lower"], pred["amplitude_upper"], color="#dc3545", alpha=0.18,
                label="80% amplitude band")
a0.plot(t, pred["amplitude_center"], color="#dc3545", lw=2.0, label="predicted aligned curve")
a0.plot(t, truth["f_aligned"], color="#1a1a2e", lw=1.8, ls="--", label="complete curve, aligned")
a0.plot(t[:k], new[:k], color="#e8710a", lw=2.4, label="observed prefix (raw)")
a0.axvline(t[k - 1], color="#495057", lw=1.0, ls=":")
a0.set(title="Amplitude: where the aligned curve will lie", xlabel="t")
a0.legend(fontsize=8, loc="upper left")

for g in pred["phase_accepted"][::6]:
    a1.plot(t, g - t, color="#3f51b5", lw=0.7, alpha=0.35)
a1.fill_between(t, pred["phase_lower"] - t, pred["phase_upper"] - t, color="#3f51b5", alpha=0.15,
                label="envelope of accepted warps")
a1.plot(t, pred["phase_center"] - t, color="#3f51b5", lw=2.0, label="predicted warp")
a1.plot(t, truth["gamma"] - t, color="#1a1a2e", lw=1.8, ls="--", label="warp of the complete curve")
a1.axhline(0, color="#495057", lw=1.0)
a1.set(title="Phase: warps, shown as gamma(t) - t", xlabel="t")
a1.legend(fontsize=8)
print(render(f))
inside = np.mean((truth["f_aligned"] >= pred["amplitude_lower"]) & (truth["f_aligned"] <= pred["amplitude_upper"]))
in_env = np.mean((truth["gamma"] >= pred["phase_lower"]) & (truth["gamma"] <= pred["phase_upper"]))
print(f"<p>observed {pred['n_observed']} of {m} points (up to t = {pred['observed_end']:.2f}); "
      f"{len(model.calibration_indices)} calibration curves; bandwidth {pred['bandwidth']:.3f}; "
      f"aligned complete curve inside the band at {inside:.0%} of grid points; "
      f"its warp inside the envelope at {in_env:.0%} of grid points, "
      f"in the phase set: {pred['prediction'].phase_set_contains(truth['gamma'])}</p>")
print("FDARS_FENCE_OK")
```

The grey curves are the registered calibration curves. The band covers where the *registered* complete curve will lie, including the shoulder at $t \approx 0.8$, which has not been observed yet. The raw prefix (orange) need not lie inside the band, because it has not been aligned. On the right, the phase set is drawn through its accepted members: geodesics on the space of warps from the predicted warp towards each calibration warp, kept when they pass the conformal test. The exact set is available as `pred["prediction"].phase_set_contains(gamma)`. The envelope `phase_lower`/`phase_upper` is a pointwise summary for display, not the set itself. In this draw the aligned complete curve leaves the amplitude band at one grid point ($t = 0.72$, see [Where a curve leaves the band](#where-a-curve-leaves-the-band)), and its warp (dashed) lies inside the envelope at 98% of the grid points but is *not* in the 80% phase set: its Fisher–Rao distance from the predicted warp is too large compared with the calibration residuals. The guarantee allows that about one time in five; the simulation below shows the long-run rate.

### Checking the coverage

The guarantee is about repeated use, so check it by simulation: draw a fresh reference sample (and with it a fresh split and template), then fresh new curves, observe the same prefix, and count how often the band contains the registered complete curve. The probability in the guarantee is over the calibration curves *and* the new curve, so the reference sample has to be redrawn too. With only 15 calibration curves the coverage conditional on one fixed reference sample scatters widely around the target, below it for some samples and above it for others.

```python exec="1" source="above" result="text"
import numpy as np
import fdars.conformal as cf
from fdars.alignment import elastic_align_pair
from docs_fig import fast

rng = np.random.default_rng(7)
m = 51
t = np.linspace(0, 1, m)
def curve():
    a, s = rng.uniform(0.8, 1.2), rng.uniform(-0.08, 0.08)
    w = t + s * np.sin(np.pi * t)
    return a * np.exp(-0.5 * ((w - 0.5) / 0.12) ** 2) + 0.3 * a * np.exp(-0.5 * ((w - 0.8) / 0.06) ** 2)

hits_pw, hits_sim, hits_phase, width_pw, width_sim = [], [], [], [], []
for _ in range(fast(50, 4)):                       # fresh reference sample (split, template) ...
    X = np.array([curve() for _ in range(30)])
    pointwise = cf.partial_conformal_fit(X, t, alpha=0.2, seed=1)
    simultaneous = cf.partial_conformal_fit(X, t, alpha=0.2, seed=1, band="simultaneous")
    for _ in range(10):                            # ... and fresh new curves
        c = curve()
        full = elastic_align_pair(pointwise.template, c, t)
        target = full["f_aligned"]
        p = cf.partial_conformal_predict(pointwise, c[:30])
        hits_phase.append(p["prediction"].phase_set_contains(full["gamma"]))
        s = cf.partial_conformal_predict(simultaneous, c[:30])
        hits_pw.append(np.mean((target >= p["amplitude_lower"]) & (target <= p["amplitude_upper"])))
        hits_sim.append(np.all((target >= s["amplitude_lower"]) & (target <= s["amplitude_upper"])))
        width_pw.append(np.mean(p["amplitude_upper"] - p["amplitude_lower"]))
        width_sim.append(np.mean(s["amplitude_upper"] - s["amplitude_lower"]))
print(f"pointwise band   : average pointwise coverage {np.mean(hits_pw):.2f}   (target >= 0.80), mean width {np.mean(width_pw):.3f}")
print(f"simultaneous band: whole curve inside        {np.mean(hits_sim):.2f}   (target >= 0.80), mean width {np.mean(width_sim):.3f}")
print(f"phase set        : warp inside               {np.mean(hits_phase):.2f}   (target >= 0.80)")
print("FDARS_FENCE_OK")
```

All three sets are at their target within Monte Carlo error (500 new curves from 50 reference samples; the phase set's 0.79 is less than one binomial standard error, about 0.02, below 0.80). They promise different things: the **pointwise** band covers the curve at each $t$ separately, while the **simultaneous** band covers the whole curve at once and is about 3 times wider here. Both models use the same `seed`, so they share the split and template.

## Band types

| `band=` | Score | Guarantee | Use when |
|---|---|---|---|
| `"pointwise"` (default) | $\lvert Y_i(t) - \hat Y_i(t)\rvert$ at each $t$ | each $t$ covered with probability $\ge 1-\alpha$ | you look at the band one time point at a time |
| `"simultaneous"` | $\sup_t \lvert Y_i(t) - \hat Y_i(t)\rvert / \sigma(t)$ | the whole curve inside with probability $\ge 1-\alpha$ | decisions depend on the entire remaining trajectory |

For the simultaneous band, `band_scale` sets the shape $\sigma(t)$ of the band, which also standardises the score $\sup_t \lvert Y_i(t) - \hat Y_i(t)\rvert / \sigma(t)$:

- `"constant"` (default): equal width;
- `"training_sd"`: the pointwise SD of the aligned training curves, floored at 5% of its maximum, so wider where curves vary more;
- `"training_residual_sd"`: the root mean square of the leave-one-out Nadaraya–Watson residuals $Y_i(t) - \hat Y_{-i}(t)$ of the aligned training curves, computed under the new curve's observation pattern (floored at 5% of its maximum; needs at least 3 training curves). The band is then narrow where the observed part predicts the rest well and wide where it does not, instead of letting the noisiest region set the width everywhere;
- `"tuning_residual_sd"`: the same, estimated on the held-out tuning split (needs `tuning_fraction` and at least 3 tuning curves);
- a positive array of length $m$.

Every option depends only on curves disjoint from the calibration set (and on the observation pattern), so the finite-sample coverage is kept. The result's `amplitude_radius` is the calibrated multiplier $R$, and the band is $\hat c(t) \pm R\,\sigma(t)$.

## Where a curve leaves the band

Once the complete curve has been observed and registered, `pred["prediction"].exceedance_regions(aligned, argvals, min_duration=0.0)` reports where it lies outside the amplitude band: per curve the maximal intervals above or below the band, with linearly interpolated start and end, duration, side, largest deviation (absolute and in band half-widths) and the area outside, in the format of [`tolerance.band_exceedance_regions`](../analyze/tolerance-bands.md#where-curves-leave-a-band). `aligned` are curves already registered to `model.template` (e.g. `elastic_align_pair(model.template, f, t)["f_aligned"]`). For `band="simultaneous"` the per-curve `flagged` is the calibrated decision (a curve like the calibration curves is flagged with probability at most `alpha`); for the pointwise band, flags and regions are descriptive only. The regions are descriptive in both cases.

```python exec="1" source="above" result="text"
import numpy as np
import fdars.conformal as cf
from fdars.alignment import elastic_align_pair

rng = np.random.default_rng(7)
m = 51
t = np.linspace(0, 1, m)
def curve():
    a, s = rng.uniform(0.8, 1.2), rng.uniform(-0.08, 0.08)
    w = t + s * np.sin(np.pi * t)
    return a * np.exp(-0.5 * ((w - 0.5) / 0.12) ** 2) + 0.3 * a * np.exp(-0.5 * ((w - 0.8) / 0.06) ** 2)

X = np.array([curve() for _ in range(30)])
new = curve()                                      # the curve of the first example
for band in ("pointwise", "simultaneous"):
    model = cf.partial_conformal_fit(X, t, alpha=0.2, seed=1, band=band)
    pred = cf.partial_conformal_predict(model, new[:30])
    aligned = elastic_align_pair(model.template, new, t)["f_aligned"][None, :]
    c = pred["prediction"].exceedance_regions(aligned, t)["curves"][0]
    print(f"{band:12s}: flagged={c['flagged']}, {len(c['regions'])} region(s)")
    for r in c["regions"]:
        print(f"    {r['side']} on [{r['start']:.3f}, {r['end']:.3f}], max deviation {r['max_deviation']:.4f} "
              f"at t = {r['max_deviation_t']:.2f} ({r['max_deviation_bandwidths']:.2f} half-widths)")
print("FDARS_FENCE_OK")
```

The complete curve of the first example pokes above the pointwise band on $[0.705, 0.735]$, by 0.05 half-widths at most: a marginal miss at one grid point, which a pointwise band is allowed to have. The simultaneous band contains the whole curve, so it is not flagged.

## Observation patterns

`partial_conformal_predict(model, observed)` handles the common case: the curve is observed on a **prefix** of the grid, `observed = values[:k]`. `partial_conformal_predict_observed` also covers the other patterns:

| `observation=` | Arguments | Meaning |
|---|---|---|
| `"prefix"` | `values`, `n_observed=None` (= `len(values)`) | the first `n_observed` grid points |
| `"fragments"` | `values`, `fragments` `(K, 2)` | inclusive grid-index ranges, increasing and disjoint; `values` concatenated in fragment order |
| `"sparse"` | `values`, `times` | values at increasing times inside the domain, not necessarily on the grid |

For fragments, the distance between observed parts is a length-weighted sum of per-fragment distances; for sparse times it is the Euclidean distance of the values, with calibration curves interpolated linearly at those times. Each fragment is also located in the template by elastic partial matching (`fragment_registrations`), for information only: the registration of the observed part (`registration`) does not enter the conformal sets. The guarantee assumes the observation pattern does not depend on the curve's values.

```python exec="1" source="above" result="text"
import numpy as np
import fdars.conformal as cf

rng = np.random.default_rng(7)
m = 51
t = np.linspace(0, 1, m)
def curve():
    a, s = rng.uniform(0.8, 1.2), rng.uniform(-0.08, 0.08)
    w = t + s * np.sin(np.pi * t)
    return a * np.exp(-0.5 * ((w - 0.5) / 0.12) ** 2) + 0.3 * a * np.exp(-0.5 * ((w - 0.8) / 0.06) ** 2)

X = np.array([curve() for _ in range(30)])
new = curve()
model = cf.partial_conformal_fit(X, t, alpha=0.2, seed=1)

frag = np.array([[0, 9], [30, 39]])                       # two windows of 10 grid points
fr = cf.partial_conformal_predict_observed(model, np.r_[new[0:10], new[30:40]],
                                           observation="fragments", fragments=frag)
times = np.array([0.1, 0.3, 0.45, 0.6])                   # four off-grid measurements
sp = cf.partial_conformal_predict_observed(model, np.interp(times, t, new),
                                           observation="sparse", times=times)
for name, r in [("fragments", fr), ("sparse", sp)]:
    print(f"{name:9s}: mean band width {np.mean(r['amplitude_upper'] - r['amplitude_lower']):.3f}, "
          f"phase radius {r['phase_radius']:.3f}")
print("fragment registrations:", len(fr["fragment_registrations"]))
print("FDARS_FENCE_OK")
```

## Fragmented or sparse reference curves

By default every training and calibration value must be finite: a `NaN` in the reference curves raises a `ValueError` (`reference_missing="reject"`). When the reference curves are themselves fragmented or sparse, pass `reference_missing="observed_support"` and code the unobserved values as `NaN`:

- the template and the registrations use the linearly completed curves;
- each calibration curve's amplitude response is kept only where that curve was observed (its observed response support);
- only calibration curves observed on the new curve's observation pattern enter a prediction; their number is `n_calibration_used` (the others get kernel weight 0 in `weights`);
- pointwise intervals use the calibration curves with a response at $t$; simultaneous bands use a bound that is valid for any response support of the new curve.

Coverage stays finite-sample valid when the values are missing completely at random, i.e. which values are missing does not depend on the values. `min_reference_observed` (default 0.5) is the smallest observed fraction of the grid a reference curve may have (at least 3 points); a curve with less raises a clear `ValueError`. With complete data both settings give identical results.

```python exec="1" source="above" result="text"
import numpy as np
import fdars.conformal as cf

rng = np.random.default_rng(7)
m = 51
t = np.linspace(0, 1, m)
def curve():
    a, s = rng.uniform(0.8, 1.2), rng.uniform(-0.08, 0.08)
    w = t + s * np.sin(np.pi * t)
    return a * np.exp(-0.5 * ((w - 0.5) / 0.12) ** 2) + 0.3 * a * np.exp(-0.5 * ((w - 0.8) / 0.06) ** 2)

X = np.array([curve() for _ in range(30)])
new = curve()
X_frag = X.copy()
for row in X_frag[::2]:                    # every other reference curve misses 10 consecutive points
    start = rng.integers(0, m - 10)
    row[start:start + 10] = np.nan

try:
    cf.partial_conformal_fit(X_frag, t, alpha=0.2, seed=1)
except ValueError as e:
    print("reference_missing='reject' -> ValueError:", str(e).split(": ")[1])
complete = cf.partial_conformal_fit(X, t, alpha=0.2, seed=1)
fragmented = cf.partial_conformal_fit(X_frag, t, alpha=0.2, seed=1, reference_missing="observed_support")
for name, model in [("complete references  ", complete), ("fragmented references", fragmented)]:
    p = cf.partial_conformal_predict(model, new[:30])
    print(f"{name}: {p['n_calibration_used']} of {len(model.calibration_indices)} calibration curves used, "
          f"mean band width {np.mean(p['amplitude_upper'] - p['amplitude_lower']):.3f}, "
          f"phase radius {p['phase_radius']:.3f}")
print("FDARS_FENCE_OK")
```

The new curve is observed on the first 30 grid points, so the 6 calibration curves with a gap inside that prefix drop out; with 9 instead of 15 calibration curves both sets are wider.

## Choosing the bandwidth

The kernel bandwidth decides how many calibration curves contribute to the prediction. Choosing it by minimising band width on the calibration curves themselves would break the coverage guarantee. fdars therefore offers a **held-out** selector:

- `partial_conformal_fit(..., tuning_fraction=0.3)` reserves that share of the calibration curves as a tuning set. Each tuning curve is predicted from the others under the observation pattern of the new curve, and the candidate bandwidth with the smallest mean band width is used. The remaining calibration curves are then exchangeable with the new curve, so coverage stays exact; the cost is fewer calibration curves. `bandwidth_candidates` overrides the default candidates (quantiles of the pairwise distances).
- `partial_conformal_select_bandwidth(tuning_model, observation=..., n_observed=...)` runs the same selector on the calibration curves of `tuning_model` and returns `{bandwidth, candidates, mean_width, n_tuning}`. Pass the result as `bandwidth=` to a model fitted on **other** curves.

```python exec="1" source="above" result="text"
import numpy as np
import fdars.conformal as cf

rng = np.random.default_rng(7)
m = 51
t = np.linspace(0, 1, m)
def curve():
    a, s = rng.uniform(0.8, 1.2), rng.uniform(-0.08, 0.08)
    w = t + s * np.sin(np.pi * t)
    return a * np.exp(-0.5 * ((w - 0.5) / 0.12) ** 2) + 0.3 * a * np.exp(-0.5 * ((w - 0.8) / 0.06) ** 2)

X = np.array([curve() for _ in range(30)])
new = curve()
tuned = cf.partial_conformal_fit(X, t, alpha=0.2, seed=1, tuning_fraction=0.4)
p = cf.partial_conformal_predict(tuned, new[:30])
sel = p["bandwidth_selection"]
print(f"tuning curves: {sel['n_tuning']}, calibration curves left: {len(tuned.calibration_indices)}")
print("candidates :", np.round(sel["candidates"], 3))
print("mean width :", np.round(sel["mean_width"], 3))
print(f"chosen bandwidth {sel['bandwidth']:.3f}")
print("FDARS_FENCE_OK")
```

Here the mean tuning width keeps falling across the whole candidate grid, so the
selector lands on the largest candidate (the grid edge, 0.282) rather than an
interior minimum — on this small, fairly homogeneous curve set, weighting the
calibration curves almost uniformly predicts the held-out tuning curves best. If
your own data shows the same pattern, pass a wider `bandwidth_candidates` to check
whether an even larger bandwidth keeps helping.

## Using a known template

If a template is available from earlier, independent data, `partial_conformal_fit_with_template(calibration, argvals, template, ...)` skips the split: every curve passed is used for calibration. The template must not be estimated from those calibration curves, otherwise exchangeability, and with it the guarantee, is lost. `band_scale="training_sd"` and `"training_residual_sd"` are unavailable here, since there are no training curves.

## Parameters and results

| Parameter | Default | Meaning |
|---|---|---|
| `alpha` | 0.1 | miscoverage; can be overridden per prediction (`alpha=`) |
| `cal_fraction`, `seed` | 0.5, 42 | calibration share and split seed |
| `distance` | `"l2"` | distance between observed parts: `"l2"`, `"srsf"` (L² between SRSFs, no alignment) or `"elastic"` (elastic amplitude distance) |
| `bandwidth` | `None` | kernel bandwidth; `None` = median pairwise distance (or the tuned value) |
| `lambda_` | 0.0 | registration penalty |
| `karcher_max_iter`, `karcher_tol` | 20, 1e-3 | template estimation |
| `n_phase_radii` | 25 | radii per geodesic direction when listing accepted warps |
| `band`, `band_scale` | `"pointwise"`, `None` | see [Band types](#band-types) |
| `tuning_fraction`, `bandwidth_candidates` | `None` | see [Choosing the bandwidth](#choosing-the-bandwidth) |
| `reference_missing`, `min_reference_observed` | `"reject"`, 0.5 | see [Fragmented or sparse reference curves](#fragmented-or-sparse-reference-curves) |

The fitted model exposes `template`, `calibration_indices`, `training_indices`, `tuning_indices`, `calibration_data`, `calibration_aligned`, `calibration_gammas` and `training_sd`. A prediction returns `amplitude_center/lower/upper`, `phase_center/lower/upper`, `phase_radius`, `phase_accepted`, `weights` (the kernel weights of the calibration curves, 0 for those not observed on the new curve's pattern), `n_calibration_used`, `registration` (partial match of the observed part to the template: `start_index`, `end_index`, `gamma`, `distance`, `domain_fraction`), `full_registration` (only for a fully observed curve), `bandwidth`, `bandwidth_selection` and `prediction` (the handle with `phase_set_contains` and `exceedance_regions`).

!!! warning "What the guarantee does not cover"
    Coverage is marginal over new curves drawn like the calibration curves, and it is about the **registered** curve and the warp to *this* template. It does not cover the raw, unaligned curve, and it does not hold if the new curve comes from a different population (drift) or if its observation pattern depends on its values. With few calibration curves the bands are wide and very small `alpha` is not attainable.


## See also

- [Inference after Alignment](../align/alignment-inference.md) — the other tests, box plots and uncertainty tools built on elastic alignment.
- [Elastic Alignment](../align/elastic-alignment.md) — the Karcher template and the registration these sets refer to.

## References

1. Wang, Kurtek & Zhang (2026). Joint registration and conformal prediction for partially observed functional data. *Journal of Computational and Graphical Statistics* (PMC13160368).
2. Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J. & Wasserman, L. (2018). Distribution-free predictive inference for regression. *Journal of the American Statistical Association*, 113(523), 1094–1111.
3. Srivastava, A. & Klassen, E. P. (2016). *Functional and Shape Data Analysis*. Springer.
