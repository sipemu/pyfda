# Canadian Weather: Regional Climate Patterns

**Dataset:** Canadian Weather — daily mean temperature (°C) and precipitation
(mm) over a 365-day year for 35 weather stations, each tagged with its climatic
region: **Arctic** (3 stations), **Atlantic** (15), **Continental** (12), and
**Pacific** (5), plus its latitude and longitude.

A climate analyst asks two linked questions. First, *do the regions genuinely
differ* in their seasonal temperature and precipitation, or could the spread be
chance? That is a hypothesis test on whole curves — **functional ANOVA**.
Second, *which geographic variables drive* the seasonal pattern? Latitude and
longitude are scalars; the response is a curve, so this is **function-on-scalar
regression** (FOSR). We answer both with `fdars`, then close by predicting the
temperature curve of a station that does not exist and classifying region from
shape alone.

![Canadian Weather: Regional Climate Patterns — fanova, FOSR, and region classification workflow](../assets/diagrams/ex-canadian-weather.svg){ .fdars-diagram }

## Temperature curves by region

```python exec="1" html="1" source="above"
--8<-- "includes/load-canadian-weather.md"
region = meta["region"].to_numpy()
colors = {"Atlantic": "#3f51b5", "Continental": "#e8710a",
          "Pacific": "#198754", "Arctic": "#dc3545"}

winter = list(range(0, 30)) + list(range(335, 365))
summer = list(range(150, 210))
means = {r: X[region == r].mean(0) for r in colors}
winter_spread = (max(means[r][winter].mean() for r in colors)
                 - min(means[r][winter].mean() for r in colors))
summer_spread = (max(means[r][summer].mean() for r in colors)
                 - min(means[r][summer].mean() for r in colors))
assert winter_spread > 2 * summer_spread, (winter_spread, summer_spread)

f, ax = fig()
for r, c in colors.items():
    ax.plot(day, X[region == r].T, color=c, lw=1, alpha=0.55)
for r, c in colors.items():
    ax.plot([], [], color=c, label=r)
ax.set(title="Daily mean temperature, 35 Canadian stations",
       xlabel="day of year", ylabel="temperature (°C)")
ax.legend(ncol=2)
print(render(f))
print("FDARS_FENCE_OK")
```

Every station shows the same summer-peaked annual cycle, but they differ in
**level** (Arctic stations sit far below Pacific ones) and in **amplitude**
(coastal Pacific stations are mild year-round; Continental ones swing hard
between summer and winter). The regional separation is largest in **winter** —
keep that in mind, because the analyses below quantify it.

## Functional ANOVA: do the regions differ?

`fanova` tests the null hypothesis that all four regions share one mean
temperature curve. It computes a pointwise F-statistic — at each day $t$, the
ratio of between-region to within-region variance,

$$
F(t) = \frac{\sum_{g=1}^{G} n_g\,\bigl(\bar Y_g(t) - \bar Y(t)\bigr)^2 \big/ (G-1)}
            {\sum_{g=1}^{G} \sum_{i \in g} \bigl(Y_i(t) - \bar Y_g(t)\bigr)^2 \big/ (n-G)},
$$

with $\bar Y_g$ the region-$g$ mean curve and $\bar Y$ the grand mean — aggregates
it to a global statistic, and calibrates a **p-value by permutation** —
reshuffling the region labels `n_perm` times and asking how often the shuffled
data produce as extreme a statistic. The group codes are integer-encoded region
labels.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.regression import fanova

day, X, meta = load_canadian_weather("temperature")
X = np.ascontiguousarray(X, dtype=np.float64)
region = meta["region"].to_numpy()
classes = sorted(set(region))
grp = np.array([classes.index(r) for r in region], dtype=np.int64)

res = fanova(X, grp, n_perm=500)
means = np.asarray(res["group_means"])          # (4, 365)
fstat = np.asarray(res["f_statistic_t"])        # pointwise F(t)
assert abs(res["global_statistic"] - 22.5) < 0.5, res["global_statistic"]
assert res["p_value"] < 0.01, res["p_value"]
winter_f = np.r_[fstat[:90], fstat[274:]].mean()
summer_f = fstat[150:210].mean()
assert winter_f > 2 * summer_f, (winter_f, summer_f)

colors = {"Atlantic": "#3f51b5", "Continental": "#e8710a",
          "Pacific": "#198754", "Arctic": "#dc3545"}
f, (a1, a2) = fig(nrows=2, figsize=(7.5, 5.6), sharex=True,
                  gridspec_kw={"height_ratios": [2, 1]})
for k, cls in enumerate(classes):
    a1.plot(day, means[k], color=colors[cls], lw=2.2, label=cls)
a1.set(ylabel="mean temp (°C)",
       title=f"FANOVA: regional mean curves "
             f"(F={res['global_statistic']:.1f}, p={res['p_value']:.3f})")
a1.legend(ncol=2)
a2.plot(day, fstat, color="#6f42c1", lw=1.6)
a2.fill_between(day, 0, fstat, color="#6f42c1", alpha=0.15)
a2.set(xlabel="day of year", ylabel="pointwise F(t)")
print(render(f))
print("FDARS_FENCE_OK")
```

The global F-statistic is about **22.5** with a permutation p-value of **0.002**:
the regions are separated far beyond chance. The pointwise $F(t)$ panel shows
*where* — it towers in the winter months (days 1–90 and 275–365) and dips in
summer, confirming visually that regions diverge most when it is cold and
converge when it is warm.

### Which pairs of regions differ?

A significant global test does not say *which* regions differ. Running `fanova`
on each pair localises the contrasts.

```python exec="1" html="1" source="above"
import numpy as np, itertools
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.regression import fanova

day, X, meta = load_canadian_weather("temperature")
X = np.ascontiguousarray(X, dtype=np.float64)
region = meta["region"].to_numpy()
classes = sorted(set(region))
grp = np.array([classes.index(r) for r in region], dtype=np.int64)

labels, fstats = [], []
for a, b in itertools.combinations(range(4), 2):
    m = (grp == a) | (grp == b)
    g2 = (grp[m] == b).astype(np.int64)
    r = fanova(np.ascontiguousarray(X[m]), g2, n_perm=500)
    labels.append(f"{classes[a][:4]}–{classes[b][:4]}")
    fstats.append(r["global_statistic"])

order = np.argsort(fstats)
assert labels[np.argmin(fstats)] == "Atla–Paci"
assert min(fstats[labels.index("Arct–Atla")], fstats[labels.index("Arct–Paci")]) > 50

f, ax = fig(figsize=(6.4, 4.0))
ax.barh(range(len(labels)), np.array(fstats)[order], color="#3f51b5")
ax.set_yticks(range(len(labels)))
ax.set_yticklabels([labels[i] for i in order])
ax.set(title="Pairwise FANOVA F-statistics", xlabel="global F")
print(render(f))
print("FDARS_FENCE_OK")
```

The largest contrasts are **Arctic vs Pacific** and **Arctic vs Atlantic** — the
climatic extremes — with F-statistics above 50. The smallest is **Atlantic vs
Pacific** (both maritime, both mild). Every pair is significant, but the ordering
recovers the intuitive geography: the further apart two regions sit on the
warmth–continentality spectrum, the larger their curves diverge.

## FOSR: temperature ~ latitude + longitude

Functional ANOVA treats region as a category. `fosr` goes further and regresses
the whole temperature *curve* on continuous predictors — here latitude and
longitude — fitting a **coefficient function** $\beta_j(t)$ for each. The model is

$$
x_i(t) \;=\; \beta_0(t) \;+\; \sum_j \beta_j(t)\,z_{ij} \;+\; \varepsilon_i(t),
$$

so $\beta_{\text{lat}}(t)$ reads as "°C of temperature change per degree of
latitude, on day $t$." The `lambda_` argument penalises roughness in the
coefficient curves.

!!! warning "Use a small `lambda_` here"
    `fdars-core`'s `fosr` penalises *across* the list of coefficient
    functions, not *along* time. At `lambda_=1.0` this over-shrinks a
    2-predictor fit badly — R² collapses from 0.81 (at `lambda_=0`, matching
    pointwise OLS at 0.80) to 0.47, and the winter $\beta_{\rm lat}$ value
    shrinks from about −1.1 to about −0.7.
    Reported as [sipemu/fdars#108](https://github.com/sipemu/fdars/issues/108). We use `lambda_=0.01` throughout this page.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.regression import fosr

day, X, meta = load_canadian_weather("temperature")
X = np.ascontiguousarray(X, dtype=np.float64)
lat = meta["lat"].to_numpy()
lon = meta["lon"].to_numpy()
predictors = np.column_stack([lat, lon])

fo = fosr(X, predictors, lambda_=0.01)
beta = np.asarray(fo["beta"])                    # (2, 365): lat, lon
assert (beta[0] < 0).all(), beta[0].max()                 # negative all year
assert abs(fo["r_squared"] - 0.81) < 0.01, fo["r_squared"]
assert beta[0][0] < beta[0][179]                          # more negative in winter than summer

f, ax = fig()
ax.axhline(0, color="#6c757d", lw=0.8)
ax.plot(day, beta[0], color="#3f51b5", lw=2, label=r"$\beta_{\rm lat}(t)$")
ax.plot(day, beta[1], color="#e8710a", lw=2, label=r"$\beta_{\rm lon}(t)$")
ax.set(title=f"FOSR coefficient functions ($R^2$={fo['r_squared']:.3f})",
       xlabel="day of year", ylabel="°C per unit predictor")
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

The model explains about **81%** of the curve-to-curve variation. The **latitude
coefficient is negative all year** — higher latitude means colder — and it is
*most* negative in winter, exactly where the regional means fan out. The
**longitude coefficient is subtler**: western stations run slightly warmer in
winter (the Pacific's maritime moderation) and the effect flattens in summer.
Latitude is by far the stronger driver of seasonal temperature.

### FPC-based FOSR: a tighter fit

Penalised FOSR works pointwise; `fosr_fpc` first projects the response curves
onto their leading functional principal components, regresses in that
low-dimensional space, and maps back. With a well-chosen `lambda_`, the two
approaches agree closely overall — `fosr_fpc`'s main advantage is that it
returns the pointwise `r_squared_t` directly, without having to compute
residual sums of squares by hand.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.regression import fosr, fosr_fpc

day, X, meta = load_canadian_weather("temperature")
X = np.ascontiguousarray(X, dtype=np.float64)
predictors = np.column_stack([meta["lat"].to_numpy(), meta["lon"].to_numpy()])

r2_pw = fosr(X, predictors, lambda_=0.01)["r_squared"]
fpc = fosr_fpc(X, predictors, n_comp=5)
r2_fpc_t = np.asarray(fpc["r_squared_t"])        # pointwise R^2(t)
assert abs(r2_pw - fpc["r_squared"]) < 0.02, (r2_pw, fpc["r_squared"])
assert 0.9 < r2_fpc_t.max() and r2_fpc_t.min() < 0.65, (r2_fpc_t.max(), r2_fpc_t.min())

f, ax = fig()
ax.plot(day, r2_fpc_t, color="#198754", lw=2,
        label=f"FPC-FOSR, 5 comp ($R^2$={fpc['r_squared']:.3f})")
ax.axhline(r2_pw, color="#3f51b5", ls="--", lw=1.4,
           label=f"penalised FOSR ($R^2$={r2_pw:.3f})")
ax.set(title="Variance explained by geography, across the year",
       xlabel="day of year", ylabel=r"$R^2(t)$", ylim=(0, 1))
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

With a sensible penalty, the penalised and FPC-based fits land on essentially
the same overall $R^2$ (**≈0.81** either way). The pointwise $R^2(t)$ curve is
*not* simply "high in winter, low in summer": it peaks in the shoulder
seasons (spring and autumn, roughly days 90–110 and 250–300, $R^2(t)$ up to
~0.95) and dips at both the depth of winter (around day 9, down to ~0.60) and
at midsummer (around day 180, ~0.64). Geography — mainly latitude — pins down
the shoulder-season temperature very precisely, but both the coldest and the
warmest points of the year are noisier to predict from lat/lon alone.

### Predicting an unobserved station

Because FOSR is a genuine regression, `predict_fosr` returns a full temperature
curve for any latitude/longitude — including coordinates no station occupies.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.regression import predict_fosr

day, X, meta = load_canadian_weather("temperature")
X = np.ascontiguousarray(X, dtype=np.float64)
predictors = np.column_stack([meta["lat"].to_numpy(), meta["lon"].to_numpy()])

new_locs = np.array([[45., -75.],    # Montreal-like (Continental)
                     [55., -120.],   # Northern BC
                     [65., -135.]])  # Yukon (Arctic)
names = ["45°N, 75°W (Montreal-like)", "55°N, 120°W (Northern BC)",
         "65°N, 135°W (Yukon)"]
pred = np.asarray(predict_fosr(X, predictors, new_locs, lambda_=0.01))  # (3, 365)
winter_gap = pred[0, 0] - pred[2, 0]
summer_gap = pred[0, 179] - pred[2, 179]
assert (pred[0] >= pred[1]).all() and (pred[0] >= pred[2]).all()   # Montreal-like always warmest
assert summer_gap < 0.5 * winter_gap, (summer_gap, winter_gap)      # gap narrows a lot, doesn't invert

f, ax = fig()
for row, name, c in zip(pred, names, ["#3f51b5", "#e8710a", "#dc3545"]):
    ax.plot(day, row, color=c, lw=2, label=name)
ax.set(title="Predicted temperature curves at hypothetical locations",
       xlabel="day of year", ylabel="temperature (°C)")
ax.legend(fontsize=8)
print(render(f))
print("FDARS_FENCE_OK")
```

The three predicted curves order by latitude at **every** point in the year:
the Montreal-like station is warmest, the Yukon coordinate coldest, winter
*and* summer. The gap just narrows a great deal by summer (from about
**16 °C** apart in deep winter to about **6 °C** apart in midsummer) rather
than disappearing or reversing. What latitude really controls is the
**amplitude**: the further north, the deeper the winter trough and the larger
the annual swing, while the summer peak moves much less. All three share the
summer-peaked shape the coefficient functions encode, so FOSR has effectively
learned a *map* from geography to seasonal climate — one dominated by winter,
not summer, contrasts.

## Precipitation: same tools, weaker geography

Repeating the workflow on **precipitation** (log₁₀ mm, to match the multiplicative
nature of rainfall) tests whether geography drives *how much it rains* as cleanly
as it drives temperature.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.regression import fanova, fosr

day, Xp, meta = load_canadian_weather("precipitation")
Xp = np.ascontiguousarray(np.log10(np.maximum(Xp, 0.05)), dtype=np.float64)
region = meta["region"].to_numpy()
classes = sorted(set(region))
grp = np.array([classes.index(r) for r in region], dtype=np.int64)
predictors = np.column_stack([meta["lat"].to_numpy(), meta["lon"].to_numpy()])

fa = fanova(Xp, grp, n_perm=500)
means = np.asarray(fa["group_means"])
fo = fosr(Xp, predictors, lambda_=0.01)
arctic_i = classes.index("Arctic"); atlantic_i = classes.index("Atlantic")
log_gap = (means[atlantic_i] - means[arctic_i]).mean()
assert log_gap > 0.5, log_gap   # Atlantic-Arctic gap: several-fold in mm, not "modest"

colors = {"Atlantic": "#3f51b5", "Continental": "#e8710a",
          "Pacific": "#198754", "Arctic": "#dc3545"}
f, ax = fig()
for k, cls in enumerate(classes):
    ax.plot(day, means[k], color=colors[cls], lw=2.2, label=cls)
ax.set(title=f"Regional mean precipitation "
             f"(FANOVA F={fa['global_statistic']:.1f}, "
             f"FOSR $R^2$={fo['r_squared']:.3f})",
       xlabel="day of year", ylabel="log₁₀ precipitation (mm)")
ax.legend(ncol=2)
print(render(f))
print("FDARS_FENCE_OK")
```

Precipitation regions differ significantly too (FANOVA F ≈ **14**, p ≈ 0.002).
The **Atlantic** curve sits highest for most of the year, but **Pacific**
matches or exceeds it from October through February — Pacific has the
distinct *seasonal shape* instead, the only region clearly wetter in winter
than in summer (the maritime wet-winter/dry-summer signature). The regional
gaps are not modest: Atlantic and Arctic differ by roughly **0.7 log₁₀ units**
on average, a five- to six-fold difference in millimetres. Geography still
explains less of precipitation than of temperature, though: the FOSR $R^2$ is
only about **0.41** versus 0.81. Rainfall is governed by local terrain and
storm tracks that latitude and longitude capture poorly — a genuine
scientific finding, not a modelling artefact.

## Classifying region from the temperature curve

Finally, can we *recover* a station's region from its temperature curve alone?
`fclassif_cv` runs cross-validated functional LDA — projecting each curve onto
FPCA scores, then discriminating — and reports an honest out-of-fold error rate.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.classification import fclassif_cv, fclassif_lda

day, X, meta = load_canadian_weather("temperature")
X = np.ascontiguousarray(X, dtype=np.float64)
day = np.ascontiguousarray(day, dtype=np.float64)
region = meta["region"].to_numpy()
classes = sorted(set(region))
grp = np.array([classes.index(r) for r in region], dtype=np.int64)

cv = fclassif_cv(X, day, grp, method="lda", nfold=5)
acc_cv = 1.0 - float(cv["error_rate"])
assert abs(acc_cv - 0.857) < 0.01, acc_cv

# full-data (resubstitution) confusion matrix — NOT the same thing as the
# cross-validated accuracy above; it will look more optimistic because it
# re-tests on the rows the model was fit on.
pred = np.asarray(fclassif_lda(X, grp, ncomp=int(cv["best_ncomp"]))["predicted"])
K = len(classes)
cm = np.zeros((K, K), int)
for t_, p_ in zip(grp, pred):
    cm[t_, p_] += 1
acc_resub = cm.trace() / cm.sum()
assert abs(acc_resub - 31 / 35) < 1e-6, acc_resub

f, ax = fig(figsize=(5.2, 4.4))
ax.imshow(cm, cmap="Blues", aspect="auto")
ax.set_xticks(range(K)); ax.set_xticklabels(classes, rotation=30, ha="right")
ax.set_yticks(range(K)); ax.set_yticklabels(classes)
for i in range(K):
    for j in range(K):
        ax.text(j, i, cm[i, j], ha="center", va="center",
                color="#222" if cm[i, j] < cm.max() * 0.6 else "white")
ax.set(title=f"Region from temperature (CV acc {acc_cv:.0%}, "
             f"resubstitution {acc_resub:.0%}, ncomp={int(cv['best_ncomp'])})",
       xlabel="predicted", ylabel="true region")
ax.grid(False)
print(render(f))
print("FDARS_FENCE_OK")
```

Cross-validated accuracy is about **86%** (error rate 0.14) with just a few FPCA
components. The confusion matrix shown is the **resubstitution** fit (86%
rises to 89%, 31/35, when re-tested on its own training rows) — it shows
**Arctic** and **Pacific** stations recognised perfectly, while **Continental**
is the most confused region: one Continental station each is misread as
Arctic, Atlantic, and Pacific. That lines up with the pairwise FANOVA, where
every contrast involving Continental (vs. Atlantic, Pacific, or Arctic) has a
smaller F-statistic than either Arctic–Atlantic or Arctic–Pacific — Arctic and
Pacific are the two climatic extremes and are never confused with each other
or with anything else here.

## Parameters

| Function | Key parameters | Description |
|----------|----------------|-------------|
| `fanova(data, groups, n_perm)` | `n_perm` | Permutation F-test across groups; `global_statistic`, `p_value`, `f_statistic_t`, `group_means` |
| `fosr(response, predictors, lambda_)` | `lambda_` | Function-on-scalar regression; `beta` (one row per predictor), `fitted`, `r_squared` — penalises across the predictor list, not along time; use a small `lambda_` (e.g. `0.01`) |
| `fosr_fpc(data, predictors, n_comp)` | `n_comp` | FPC-based FOSR; `beta`, `r_squared`, `r_squared_t`, `intercept` |
| `predict_fosr(response, predictors, new_predictors, lambda_)` | `new_predictors` | Predicted response curves at new predictor values |
| `fclassif_cv(data, argvals, labels, method, nfold)` | `method`, `nfold` | Cross-validated `error_rate`, `best_ncomp` |
| `fclassif_lda(data, labels, ncomp)` | `ncomp` | LDA on FPCA scores; `predicted`, `accuracy` |

!!! note "FOSR beta rows"
    `fosr` returns one coefficient curve per predictor column (here row 0 =
    latitude, row 1 = longitude); the intercept curve is fit internally.
    `fosr_fpc` additionally exposes the fitted `intercept` and a pointwise
    `r_squared_t`. R's reference uses `log10precip`; the Python loader returns raw
    mm, so we log-transform to reproduce the same coefficients and $R^2$.

## See also

- [Canadian temperature: seasonal analysis](canadian-seasonal.md) — the same
  stations treated as periodic signals (period detection, STL/SSA, peak timing).
- [Functional PCA](../represent/fpca.md) for the decomposition underlying
  FPC-FOSR and the classifier.
- [Scalar-on-function regression](../regression/scalar-on-function.md) for the
  complementary direction (curve predictors, scalar response).

## References

- Ramsay, J.O., Silverman, B.W. (2005). *Functional Data Analysis*, 2nd ed. Springer.
- Ramsay, J.O., Hooker, G., Graves, S. (2009). *Functional Data Analysis with R and MATLAB.* Springer.
- Febrero-Bande, M., Oviedo de la Fuente, M. (2012). *Statistical computing in functional data analysis: fda.usc.* JSS 51(4):1-28.
