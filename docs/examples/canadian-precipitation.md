# Canadian Precipitation: Geographic Effects on Rainfall Profiles

**Dataset:** Canadian Weather — daily precipitation (mm) over a 365-day year for
35 weather stations, each tagged with its climatic region (Arctic, Atlantic,
Continental, Pacific) and its geographic coordinates (latitude, longitude).

Precipitation across Canada varies dramatically with *place*. Pacific stations
receive heavy winter rain from moisture-laden air masses off the ocean,
Continental stations see summer-dominated convective rainfall, and Arctic
stations stay driest for most of the year — with a modest late-summer bump —
because cold air holds little moisture outside the warm season. Each
station is a precipitation **curve**, and the question is how **geography shapes
its shape**. We use `fdars` to smooth the noisy daily curves, then fit
**function-on-scalar regression** (FOSR) on latitude and longitude and a
**functional ANOVA** on region to quantify how geography drives the whole annual
profile.

![Canadian Precipitation: P-spline Smoothing then FOSR and FANOVA on Geographic Profiles](../assets/diagrams/ex-canadian-precipitation.svg){ .fdars-diagram }

## The data

Raw daily precipitation (mm/day) has many near-zero days and a long right tail,
so a `log1p` transform stabilises the variance and handles the zeros gracefully.
We work on `log1p(precip)` throughout, exactly as the R reference does. The four
regions are unbalanced — Atlantic (15) and Continental (12) dominate, with only
5 Pacific and 3 Arctic stations.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather

day, X, meta = load_canadian_weather("precipitation")
X = np.log1p(X)                                   # stabilise variance, handle zeros
region = meta["region"].to_numpy()
colors = {"Arctic": "#0dcaf0", "Atlantic": "#e8710a",
          "Continental": "#198754", "Pacific": "#6f42c1"}

f, ax = fig()
for r, c in colors.items():
    ax.plot(day, X[region == r].T, color=c, lw=0.5, alpha=0.5)
for r, c in colors.items():
    n = int((region == r).sum())
    ax.plot([], [], color=c, label=f"{r} ({n})")
ax.set(title="Daily precipitation profiles, 35 Canadian stations",
       xlabel="day of year", ylabel="log1p(precipitation, mm)")
ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.18))
print(render(f))
print("FDARS_FENCE_OK")
```

Several patterns emerge at once. Pacific stations sit high in winter and drop in
summer, Continental stations peak in mid-summer, Arctic stations hug the bottom
most of the year (with a late-summer bump), and Atlantic stations are
intermediate and comparatively uniform. The shapes differ, not just the
averages — exactly what functional methods exploit.

## Regional patterns

Averaging within each region isolates the between-group contrast from the
station-to-station scatter. The regional mean curve (dark) rides through its
band of member stations (light).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render, plt
from docs_data import load_canadian_weather

day, X, meta = load_canadian_weather("precipitation")
X = np.log1p(X)
region = meta["region"].to_numpy()
regions = ["Arctic", "Atlantic", "Continental", "Pacific"]
colors = ["#0dcaf0", "#e8710a", "#198754", "#6f42c1"]

f, axes = plt.subplots(2, 2, figsize=(8.4, 5.4), sharex=True, sharey=True)
for ax, r, c in zip(axes.ravel(), regions, colors):
    m = region == r
    ax.plot(day, X[m].T, color="#adb5bd", lw=0.5, alpha=0.7)
    ax.plot(day, X[m].mean(0), color=c, lw=2.0)
    ax.set_title(f"{r} ({int(m.sum())})", color=c)
    ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
for ax in axes[:, 0]:
    ax.set_ylabel("log1p(precip)")
f.suptitle("Precipitation by region (coloured = regional mean)", y=1.0)
print(render(f))
print("FDARS_FENCE_OK")
```

The regional signatures are clear: the **Pacific** wet-winter/dry-summer cycle
driven by frontal systems, the **Continental** summer convective hump, the
**Atlantic** near-uniform year with a slight autumn lift, and the **Arctic**
low except for a late-summer bump. Clear by eye, these differences are what
the FANOVA below tests formally.

## Smoothing

Daily precipitation is noisy even after averaging over 30+ years. Before fitting
any regression we fit each curve with a **penalised B-spline** (P-spline) on 40
basis functions, which removes high-frequency day-to-day fluctuation while
preserving the seasonal signal. For a curve with B-spline coefficients $c$ the
smoother minimizes a penalized least-squares criterion,

$$
\min_{c}\ \bigl\lVert y - Bc \bigr\rVert^2 \;+\; \lambda \int \bigl(m''(t)\bigr)^2\,dt,
\qquad m(t) = \sum_k c_k\,B_k(t),
$$

where $B$ is the B-spline design matrix and the second-derivative penalty
enforces smoothness. `fdars.basis.pspline_fit_1d` fits the penalised
coefficients and returns the smoothed curves directly in its `fitted` field; the
roughness penalty `lambda_` ($\lambda$ above) controls how aggressively the daily
noise is damped.

!!! note "Why P-splines rather than a fixed basis?"
    We use the penalised-spline smoother (`pspline_fit_1d`) rather than a plain
    fixed-count B-spline projection (`fdata_to_basis_1d`/`basis_to_fdata_1d`)
    because the roughness penalty `lambda_` controls smoothness *directly* — a
    single continuous knob — instead of forcing us to choose an exact number of
    basis functions. On noisy daily precipitation that gives a stable,
    non-negative-respecting fit without hunting for the right `n_basis`.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import pspline_fit_1d

day, X, meta = load_canadian_weather("precipitation")
X = np.ascontiguousarray(np.log1p(X), dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
station = meta["station"].to_numpy()

Xs = np.ascontiguousarray(
    np.asarray(pspline_fit_1d(X, day, n_basis=40, lambda_=10.0)["fitted"]),
    dtype=np.float64)

i = int(np.where(station == "Vancouver")[0][0]) if "Vancouver" in station else 0
f, ax = fig()
ax.plot(day, X[i], color="#adb5bd", lw=0.6, label="raw")
ax.plot(day, Xs[i], color="#3f51b5", lw=1.8, label="P-spline smoothed (40)")
ax.set(title=f"{station[i]}: raw vs. P-spline smoothed precipitation",
       xlabel="day of year", ylabel="log1p(precipitation, mm)")
ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

The smoothed curve captures the winter-peak seasonality without the daily noise,
and stays non-negative like the underlying `log1p` precipitation. All subsequent
analyses use these smoothed curves `Xs`.

## FOSR: latitude and longitude effects

Function-on-scalar regression models each station's whole precipitation curve as
a linear function of its two scalar geographic predictors:

$$
Y_i(t) \;=\; \mu(t) \;+\; \beta_{\text{lat}}(t)\,\text{lat}_i \;+\;
\beta_{\text{lon}}(t)\,\text{lon}_i \;+\; \varepsilon_i(t).
$$

Each coefficient is itself a **curve** $\beta_p(t)$, revealing *when* during the
year each geographic variable matters most. `fdars.regression.fosr` takes the
`(n, m)` response and an `(n, p)` predictor matrix, plus a roughness penalty
`lambda_`.

!!! warning "Use a small `lambda_` here"
    `fdars-core`'s `fosr` penalises *across* the list of coefficient functions,
    not *along* time. With two correlated predictors (lat/lon, $r\approx-0.53$)
    a heavy penalty shrinks the fit badly without smoothing $\beta(t)$ — at
    `lambda_=1.0` R² collapses from 0.47 to 0.12 and $\beta_{\text{lat}}(t)$
    even changes sign in places, an artefact rather than a real seasonal
    reversal (reported as [sipemu/fdars#108](https://github.com/sipemu/fdars/issues/108)). We use `lambda_=0.01` throughout
    this page; see [Model comparison and lambda sensitivity](#model-comparison-and-lambda-sensitivity)
    for the full picture.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import pspline_fit_1d
from fdars.regression import fosr

day, X, meta = load_canadian_weather("precipitation")
X = np.ascontiguousarray(np.log1p(X), dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
lat = meta["lat"].to_numpy(); lon = meta["lon"].to_numpy()

Xs = np.ascontiguousarray(
    np.asarray(pspline_fit_1d(X, day, n_basis=40, lambda_=10.0)["fitted"]),
    dtype=np.float64)

predictors = np.ascontiguousarray(np.column_stack([lat, lon]), dtype=np.float64)
fit = fosr(Xs, predictors, lambda_=0.01)
beta = np.asarray(fit["beta"])                    # (2, 365): lat, lon
assert (beta[0] < 0).all(), beta[0].max()         # beta_lat negative all year
assert abs(fit["r_squared"] - 0.47) < 0.01, fit["r_squared"]
assert abs(beta[1][0]) < 1e-3, beta[1][0]          # beta_lon ~ 0 in deep winter
assert beta[1].max() > 0 and 200 < day[np.argmax(beta[1])] < 230, day[np.argmax(beta[1])]

f, ax = fig()
ax.plot(day, beta[0], color="#e8710a", lw=1.8, label=r"$\beta_{\mathrm{lat}}(t)$")
ax.plot(day, beta[1], color="#0072b2", lw=1.8, label=r"$\beta_{\mathrm{lon}}(t)$")
ax.axhline(0, color="#6c757d", ls="--", lw=1)
ax.set(title=f"FOSR coefficient functions (R² = {fit['r_squared']:.3f})",
       xlabel="day of year", ylabel=r"$\beta(t)$")
ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
ax.legend(loc="upper left")
print(render(f))
print("FDARS_FENCE_OK")
```

The **latitude** coefficient $\hat\beta_{\text{lat}}(t)$ is negative all year —
higher-latitude stations are drier than lower-latitude ones at every point in
the annual cycle — but the effect is weakest in late summer (around day 218,
late July/August) and strongest in winter. The **longitude** coefficient
$\hat\beta_{\text{lon}}(t)$ is near zero in deep winter and positive through
spring, summer, and autumn (peaking around August), when the east–west
position separates the drier interior from the wetter coasts.

### Pointwise R²

The overall R² is a single number, but the explanatory power of latitude and
longitude *varies across the year*. `fosr` does not return a pointwise R²
directly, so we compute it honestly from the fitted residuals as
$R^2(t) = 1 - \mathrm{SS}_{\text{res}}(t)/\mathrm{SS}_{\text{tot}}(t)$ (clipped at
0 where the sample variance is tiny and the estimate is unstable).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import pspline_fit_1d
from fdars.regression import fosr

day, X, meta = load_canadian_weather("precipitation")
X = np.ascontiguousarray(np.log1p(X), dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
lat = meta["lat"].to_numpy(); lon = meta["lon"].to_numpy()

Xs = np.ascontiguousarray(
    np.asarray(pspline_fit_1d(X, day, n_basis=40, lambda_=10.0)["fitted"]),
    dtype=np.float64)
predictors = np.ascontiguousarray(np.column_stack([lat, lon]), dtype=np.float64)
fit = fosr(Xs, predictors, lambda_=0.01)

resid = np.asarray(fit["residuals"])
ss_res = (resid ** 2).sum(axis=0)
ss_tot = ((Xs - Xs.mean(axis=0)) ** 2).sum(axis=0)
r2t = np.clip(1 - ss_res / ss_tot, 0, 1)
assert abs(r2t.max() - 0.68) < 0.02 and 130 < day[np.argmax(r2t)] < 160, (r2t.max(), day[np.argmax(r2t)])
assert abs(r2t.min() - 0.31) < 0.03 and 280 < day[np.argmin(r2t)] < 310, (r2t.min(), day[np.argmin(r2t)])

f, ax = fig()
ax.plot(day, r2t, color="#3f51b5", lw=1.6)
ax.fill_between(day, 0, r2t, color="#3f51b5", alpha=0.12)
ax.set(title="Pointwise R²(t): precipitation ~ latitude + longitude",
       xlabel="day of year", ylabel=r"$R^2(t)$", ylim=(0, 1))
ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
print(render(f))
print("FDARS_FENCE_OK")
```

Explanatory power peaks in late spring (around May, R² ≈ 0.68), when the
coastal moisture gradient creates a strong contrast that latitude and
longitude capture well, dips somewhat over summer, and is lowest in autumn
(around October, R² ≈ 0.31). It never collapses to zero: geography explains a
substantial share of the daily pattern across the whole year, just more in
some months than others.

## FOSR with an FPC basis

An alternative to penalising the coefficient functions directly is to project
the response onto its leading **functional principal components** before fitting,
which compresses the response variation into a few modes and tends to give
smoother coefficient estimates when the sample is small.
`fdars.regression.fosr_fpc` does this and — unlike plain `fosr` — returns the
pointwise `r_squared_t` for free.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render, plt
from docs_data import load_canadian_weather
from fdars.basis import pspline_fit_1d
from fdars.regression import fosr, fosr_fpc

day, X, meta = load_canadian_weather("precipitation")
X = np.ascontiguousarray(np.log1p(X), dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
lat = meta["lat"].to_numpy(); lon = meta["lon"].to_numpy()

Xs = np.ascontiguousarray(
    np.asarray(pspline_fit_1d(X, day, n_basis=40, lambda_=10.0)["fitted"]),
    dtype=np.float64)
predictors = np.ascontiguousarray(np.column_stack([lat, lon]), dtype=np.float64)

fit = fosr(Xs, predictors, lambda_=0.01)
fit_fpc = fosr_fpc(Xs, predictors, n_comp=5)
b_pen = np.asarray(fit["beta"]); b_fpc = np.asarray(fit_fpc["beta"])
assert abs(fit["r_squared"] - fit_fpc["r_squared"]) < 0.01, (fit["r_squared"], fit_fpc["r_squared"])
assert np.abs(b_pen[0] - b_fpc[0]).mean() < 0.005   # beta_lat curves nearly overlap

f, axes = plt.subplots(1, 2, figsize=(9.0, 3.8))
for ax, k, name in zip(axes, range(2), ["Latitude", "Longitude"]):
    ax.plot(day, b_pen[k], color="#e8710a", lw=1.4, label="penalised (λ=0.01)")
    ax.plot(day, b_fpc[k], color="#0072b2", lw=1.4, ls="--", label="FPC-based")
    ax.axhline(0, color="#6c757d", ls=":", lw=1)
    ax.set_title(name); ax.set_xlabel("day of year")
    ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
axes[0].set_ylabel(r"$\beta(t)$"); axes[0].legend()
f.suptitle(f"Penalised (R² = {fit['r_squared']:.3f}) vs "
           f"FPC-based (R² = {fit_fpc['r_squared']:.3f}) coefficients", y=1.02)
print(render(f))
print("FDARS_FENCE_OK")
```

At a sensibly small penalty (λ=0.01) the two fits agree almost exactly: R²
0.473 vs 0.473, and the β(t) curves overlay to within noise. The earlier,
much larger gap reported between "FPC-based" and "penalised" fits was not a
property of the FPC machinery — it was the λ=1 roughness penalty degrading
the penalised fit (see
[Model comparison and lambda sensitivity](#model-comparison-and-lambda-sensitivity)).
With a well-chosen λ, `fosr_fpc`'s main advantage is convenience (it returns
`r_squared_t` directly), not accuracy.

## Regional FANOVA

Function-on-scalar regression treats geography as continuous. **Functional
ANOVA** instead asks the categorical question: do the four regions have
significantly *different mean precipitation profiles*?
`fdars.regression.fanova` runs a permutation-based global F-test and returns the
per-region `group_means`, a pointwise `f_statistic_t`, the `global_statistic`,
and a permutation `p_value`. Group labels are passed as **integer codes**.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import pspline_fit_1d
from fdars.regression import fanova

day, X, meta = load_canadian_weather("precipitation")
X = np.ascontiguousarray(np.log1p(X), dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
region = meta["region"].to_numpy()

Xs = np.ascontiguousarray(
    np.asarray(pspline_fit_1d(X, day, n_basis=40, lambda_=10.0)["fitted"]),
    dtype=np.float64)

labels, codes = np.unique(region, return_inverse=True)
codes = np.ascontiguousarray(codes, dtype=np.int64)
fan = fanova(Xs, codes, n_perm=999)
gm = np.asarray(fan["group_means"])               # (4, 365)
assert fan["p_value"] <= 0.002, fan["p_value"]
arctic_i = list(labels).index("Arctic"); pacific_i = list(labels).index("Pacific")
assert gm[arctic_i].max() > 0.8, gm[arctic_i].max()           # late-summer bump
assert gm[arctic_i][212] > gm[pacific_i][212], (gm[arctic_i][212], gm[pacific_i][212])  # day ~213: Arctic above Pacific

colors = {"Arctic": "#0dcaf0", "Atlantic": "#e8710a",
          "Continental": "#198754", "Pacific": "#6f42c1"}
f, ax = fig()
for k, lab in enumerate(labels):
    ax.plot(day, gm[k], color=colors[lab], lw=1.8, label=lab)
ax.set(title=f"FANOVA regional mean precipitation "
             f"(global F = {fan['global_statistic']:.1f}, p = {fan['p_value']:.3g})",
       xlabel="day of year", ylabel="log1p(precipitation, mm)")
ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
ax.legend(ncol=2, loc="lower left")
print(render(f))
print("FDARS_FENCE_OK")
```

The permutation test rejects the null decisively (a large global F, `p` at the
permutation floor): the four regions genuinely differ. The mean curves rank as
the raw data suggested — Pacific highest and most distinctive in winter,
Continental peaking in summer, and Arctic low except for a late-summer bump
that briefly lifts it above Pacific in August.

## Prediction

With the fitted FOSR model, we can predict a precipitation profile for a
*hypothetical* station at any latitude/longitude. `predict_fosr` takes the same
fitted design plus a `(k, p)` matrix of new predictor rows. Here we predict a
northern Saskatchewan station at 55 °N, 100 °W and overlay the actual smoothed
curves of real *interior* stations near that latitude for context (restricted
to the continental longitude band so we are not comparing against coastal
Pr. Rupert or the mild interior-Pacific Kamloops, which also fall within 5° of
55°N but belong to a different climate).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import pspline_fit_1d
from fdars.regression import predict_fosr

day, X, meta = load_canadian_weather("precipitation")
X = np.ascontiguousarray(np.log1p(X), dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
lat = meta["lat"].to_numpy(); lon = meta["lon"].to_numpy()
station = meta["station"].to_numpy()

Xs = np.ascontiguousarray(
    np.asarray(pspline_fit_1d(X, day, n_basis=40, lambda_=10.0)["fitted"]),
    dtype=np.float64)
predictors = np.ascontiguousarray(np.column_stack([lat, lon]), dtype=np.float64)

new = np.ascontiguousarray(np.array([[55.0, -100.0]]), dtype=np.float64)
pred = np.asarray(predict_fosr(Xs, predictors, new, lambda_=0.01))[0]

near = np.where((np.abs(lat - 55) < 5) & (lon > -115) & (lon < -90))[0]
assert len(near) >= 5, near
assert 200 < day[np.argmax(pred)] < 260, day[np.argmax(pred)]   # late-summer peak

f, ax = fig()
for i in near:
    ax.plot(day, Xs[i], color="#adb5bd", lw=0.8, alpha=0.9)
ax.plot([], [], color="#adb5bd", label="actual interior stations near 55°N")
ax.plot(day, pred, color="#3f51b5", lw=2.4, label="predicted (55°N, 100°W)")
ax.set(title="Predicted vs. actual profiles near 55°N (interior stations)",
       xlabel="day of year", ylabel="log1p(precipitation, mm)")
ax.set_xticks([1, 91, 182, 274]); ax.set_xticklabels(["Jan", "Apr", "Jul", "Oct"])
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

The predicted curve falls within the band of actual interior stations at
similar latitude, reproducing their late-summer precipitation peak.

## Model comparison and lambda sensitivity

How much does each predictor contribute alone versus together, and what does
`lambda_` actually do to that comparison? We fit latitude-only, longitude-only,
and the joint model across a sweep of λ.

!!! warning "`lambda_` is a no-op for a single predictor — and actively harmful for two"
    For the single-predictor fits (latitude-only, longitude-only) R² is
    *bit-identical* across every λ below — `fosr`'s roughness penalty has no
    effect at all when there is only one coefficient function to penalise.
    For the two-predictor (joint) fit, the penalty does change the result, but
    not by smoothing β(t): it shrinks overall fit quality, collapsing R² from
    0.47 at λ=0.01 to a *negative* R² (clipped to 0 in the chart, so the λ=10
    bar is invisible) at λ=10. Reported upstream as
    [sipemu/fdars#108](https://github.com/sipemu/fdars/issues/108).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import pspline_fit_1d
from fdars.regression import fosr

day, X, meta = load_canadian_weather("precipitation")
X = np.ascontiguousarray(np.log1p(X), dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
lat = meta["lat"].to_numpy(); lon = meta["lon"].to_numpy()

Xs = np.ascontiguousarray(
    np.asarray(pspline_fit_1d(X, day, n_basis=40, lambda_=10.0)["fitted"]),
    dtype=np.float64)
Zlat = np.ascontiguousarray(lat.reshape(-1, 1), dtype=np.float64)
Zlon = np.ascontiguousarray(lon.reshape(-1, 1), dtype=np.float64)
Zboth = np.ascontiguousarray(np.column_stack([lat, lon]), dtype=np.float64)

lambdas = [0.01, 0.1, 1.0, 10.0]
specs = [("Latitude only", Zlat, "#e8710a"),
         ("Longitude only", Zlon, "#0072b2"),
         ("Latitude + Longitude", Zboth, "#198754")]

raw_r2 = {name: [float(fosr(Xs, Z, lambda_=lam)["r_squared"]) for lam in lambdas]
          for name, Z, _ in specs}
# single-predictor R² is identical at every lambda (the penalty is a no-op)
assert max(raw_r2["Latitude only"]) - min(raw_r2["Latitude only"]) < 1e-9
assert max(raw_r2["Longitude only"]) - min(raw_r2["Longitude only"]) < 1e-9
# the joint fit degrades monotonically and goes negative by lambda=10
assert raw_r2["Latitude + Longitude"][-1] < 0, raw_r2["Latitude + Longitude"][-1]

f, ax = fig()
w = 0.26
x = np.arange(len(lambdas))
for j, (name, Z, c) in enumerate(specs):
    r2 = [max(v, 0) for v in raw_r2[name]]
    ax.bar(x + (j - 1) * w, r2, w, color=c, label=name)
ax.set_xticks(x); ax.set_xticklabels([f"{lam:g}" for lam in lambdas])
ax.set(title="Single-predictor R² never changes with λ; the joint fit degrades and goes negative",
       xlabel=r"roughness penalty $\lambda$", ylabel="R² (negative values clipped to 0)", ylim=(0, 1))
ax.legend(loc="upper right", ncol=1)
print(render(f))
print("FDARS_FENCE_OK")
```

The single-predictor bars are flat across the whole sweep — λ has zero effect
when there is only one coefficient function. The **joint** model, by contrast,
only beats both single predictors at a small λ (0.01–0.1); by λ=1 it has
fallen *below* both, and by λ=10 its R² is negative (the bar is invisible
because negative values are clipped to 0 for display). None of this is
evidence that two correlated predictors "hurt" the fit — it is the penalty
over-shrinking a `(2, m)` coefficient array. The moderate correlation between
the predictors ($r \approx -0.53$: Canadian stations cluster along a
northwest–southeast line) makes the joint fit more sensitive to this
shrinkage than either predictor alone.

The practical lesson: always check that a chosen `lambda_` is small enough
not to be actively destructive, or use GCV selection (below), which recovers
essentially the same fit as our hand-picked λ=0.01 (R² 0.473 either way).

!!! tip "Automatic penalty selection"
    Pass a **negative** `lambda_` to `fosr` / `predict_fosr` to select the
    roughness penalty automatically by generalized cross-validation instead of
    fixing it by hand — on this dataset it lands on essentially the same fit
    as the `lambda_=0.01` used throughout this page.

## Conclusion

- **Latitude** is negative all year (higher-latitude stations are drier than
  lower-latitude ones at every point in the annual cycle), weakest in late
  summer and strongest in winter. **Longitude** carries a west-to-east
  moisture gradient that is largest in the warmer half of the year.
- `fosr`'s `lambda_` roughness penalty is a no-op for a single predictor and
  actively degrades the two-predictor fit at anything but a small value —
  use `lambda_=0.01` or GCV selection (negative `lambda_`), not `lambda_=1`.
- **Functional ANOVA** confirms highly significant regional differences, with
  Pacific the most distinctive region and Arctic low except for a
  late-summer bump.
- P-spline smoothing removes daily noise while preserving seasonal structure;
  with a well-chosen λ, the FPC-based FOSR variant gives essentially the same
  fit as the penalised one, with the convenience of a built-in pointwise R².

With only 35 stations and 2 predictors the models are necessarily limited, but
they capture the dominant geographic signal.

!!! note "Binding notes vs. the R reference"
    Plain `fosr` here returns `fitted`, `beta`, `residuals`, and a scalar
    `r_squared` — it does **not** expose a `gcv` field or a pointwise
    `r_squared_t`, so the pointwise curve above is computed by hand from the
    residuals. `fosr_fpc` *does* return `r_squared_t` and an explicit
    `intercept`. Absolute R² values differ slightly from the R vignette
    because the smoothing and penalty scaling are not identical. The
    `lambda_` no-op/over-shrinkage behaviour described above is specific to
    this `fdars-core` binding ([sipemu/fdars#108](https://github.com/sipemu/fdars/issues/108)) and has not
    been checked against the R reference implementation.

## Parameters

| Function | Key parameters | Description |
|----------|----------------|-------------|
| `pspline_fit_1d(data, argvals, n_basis, lambda_, order)` | `n_basis`, `lambda_` | Penalised B-spline smooth; returns `fitted`, `coefficients`, `edf`, `gcv`, … |
| `fosr(response, predictors, lambda_)` | `lambda_` | Function-on-scalar regression; returns `fitted`, `beta`, `residuals`, `r_squared` — `lambda_` is a no-op with 1 predictor and over-shrinks with ≥2; use a small value (e.g. `0.01`) or a negative value for GCV |
| `fosr_fpc(data, predictors, n_comp)` | `n_comp` | FPC-basis FOSR; returns `beta`, `intercept`, `r_squared`, `r_squared_t` |
| `predict_fosr(response, predictors, new_predictors, lambda_)` | `new_predictors` | Fitted response curves for new predictor rows |
| `fanova(data, groups, n_perm)` | `groups` (int codes), `n_perm` | Permutation functional ANOVA; returns `group_means`, `f_statistic_t`, `global_statistic`, `p_value` |

## See also

- [Weather curves: FPCA and clustering](canadian-weather.md) — FPCA and
  clustering on the temperature curves for the same stations.
- [Canadian temperature: annual cycle](canadian-seasonal.md) — period detection
  and STL on the seasonal signal.
- [Functional PCA](../represent/fpca.md) for the decomposition in depth.

## References

- Ramsay, J.O., Silverman, B.W. (2005). *Functional Data Analysis*, 2nd ed. Springer.
- Ramsay, J.O., Hooker, G., Graves, S. (2009). *Functional Data Analysis with R and MATLAB.* Springer.
- Reiss, P.T., Huang, L., Mennes, M. (2010). *Fast function-on-scalar regression with penalized basis expansions.* International Journal of Biostatistics 6(1):Article 28.
