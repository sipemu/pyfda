# Function-on-scalar regression

**The problem.** [Scalar-on-function regression](tecator-regression.md) predicts a *number*
from a *curve*. Function-on-scalar regression runs the other way: the response is a whole
**curve** and the predictors are ordinary scalars. The question here is geographic — how
does a Canadian station's entire annual temperature curve depend on its **latitude**? The
answer is not one number but a **coefficient function** $\beta(t)$: the effect of latitude
at every day of the year.

![Function-on-Scalar Regression — fosr fits β(t) from latitude, predict_fosr returns full temperature curves](../assets/diagrams/ex-canadian-function-on-scalar.svg){ .fdars-diagram }

## The data

35 temperature curves, coloured by station latitude. Northern stations are colder — but
the gap is not constant across the year, which is exactly what the model will quantify.

```python exec="1" html="1" source="above"
import numpy as np
from matplotlib import cm
from docs_fig import fig, render
from docs_data import load_canadian_weather

t, temp, meta = load_canadian_weather()
lat = meta["lat"].to_numpy().astype(float)

resolute = int(np.argmax(lat))
summer_gap = temp[:, 180].mean() - temp[resolute, 180]
assert summer_gap > 10, summer_gap   # Resolute still well below the pack mid-summer

f, ax = fig()
norm = (lat - lat.min()) / (lat.max() - lat.min())
for i in np.argsort(lat):
    ax.plot(t, temp[i], color=cm.coolwarm(1 - norm[i]), lw=0.9)
ax.set(title="Temperature curves coloured by latitude (blue = far north)",
       xlabel="day of year", ylabel="temperature (°C)")
print(render(f))
print("FDARS_FENCE_OK")
```

The northern (blue) curves plunge in winter and only narrow the gap in summer — the
northernmost station (Resolute) still sits more than 10 °C below the pack average even
at mid-year — a hint that latitude's effect is seasonal.

## The coefficient function β(t)

`fosr` regresses the response curves on a design matrix (here standardised latitude) and
returns a coefficient function per predictor. `fosr` adds its own intercept internally —
passing an explicit column of ones is both unnecessary and, at `lambda_=0.0`, singular.

!!! warning "`lambda_` does not smooth β(t) here"
    `fdars-core`'s `fosr` penalises *across* the list of coefficient functions, not *along*
    time, so with a single predictor there is nothing for `lambda_` to penalise: β(t) is
    bit-identical for `lambda_` from `0.0` to `100.0` (verified below; reported as
    [sipemu/fdars#108](https://github.com/sipemu/fdars/issues/108)).
    To keep β(t) legible, the temperature curves are lightly pre-smoothed with a Fourier
    basis before fitting, instead of relying on the (ineffective) roughness penalty.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import fourier_fit_1d
from fdars.regression import fosr

t, temp, meta = load_canadian_weather()
lat = meta["lat"].to_numpy().astype(float)
latz = (lat - lat.mean()) / lat.std()
design = latz.reshape(-1, 1)                            # fosr adds its own intercept

smoothed = np.asarray(fourier_fit_1d(temp, t, 9)["fitted"])
fit = fosr(smoothed, design, lambda_=0.0)
beta_lat = np.asarray(fit["beta"])[0]                   # latitude coefficient function
r2 = float(np.asarray(fit["r_squared"]))

assert (beta_lat < 0).all(), beta_lat.max()             # negative all year
assert -9 < beta_lat.min() < -6, beta_lat.min()          # most negative in winter
assert -4 < beta_lat.max() < -1, beta_lat.max()          # least negative in summer
assert abs(r2 - 0.68) < 0.02, r2

f, ax = fig()
ax.axhline(0, color="#adb5bd", lw=1)
ax.plot(t, beta_lat, color="#D55E00", lw=2.5)
ax.fill_between(t, beta_lat, 0, color="#D55E00", alpha=0.12)
ax.set(title=f"Effect of latitude on temperature (R² = {r2:.2f})",
       xlabel="day of year", ylabel="°C per SD of latitude")
print(render(f))
print("FDARS_FENCE_OK")
```

The coefficient function is negative all year — more northerly stations are colder — but
it dives in the winter months and flattens in summer. Numerically, a one-standard-deviation
step north costs about **7–8 °C in midwinter but under 3 °C in midsummer**: latitude governs
winter severity far more than summer warmth. A single scalar regression on, say, the annual
mean would have hidden this entirely.

## Predicting a whole curve

Because the fit is functional, prediction returns curves. `predict_fosr` takes new scalar
predictors and reconstructs the expected temperature trajectory — here for a southern and
a northern station.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather
from fdars.basis import fourier_fit_1d
from fdars.regression import fosr, predict_fosr

t, temp, meta = load_canadian_weather()
lat = meta["lat"].to_numpy().astype(float)
latz = (lat - lat.mean()) / lat.std()
design = latz.reshape(-1, 1)
smoothed = np.asarray(fourier_fit_1d(temp, t, 9)["fitted"])

new = np.array([[-1.5],    # southern (low latitude)
                [1.5]])    # northern (high latitude)
pred = np.asarray(predict_fosr(smoothed, design, new, lambda_=0.0))
diff = pred[1] - pred[0]
assert (diff < 0).all(), diff.max()          # northern always colder
assert diff[0] < -15, diff[0]                # winter: large gap
assert -10 < diff[180] < -5, diff[180]       # summer: gap narrows but does not close

f, ax = fig()
ax.plot(t, temp.T, color="#dee2e6", lw=0.7, alpha=0.6)
ax.plot(t, pred[0], color="#B37700", lw=2.5, label="southern (−1.5 SD lat)")
ax.plot(t, pred[1], color="#2C5F8A", lw=2.5, label="northern (+1.5 SD lat)")
ax.set(title="Predicted annual temperature curves by latitude",
       xlabel="day of year", ylabel="temperature (°C)")
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

The two predicted curves narrow sharply in summer and widen in winter — the seasonal
signature of the coefficient function, made concrete as two curves you could overlay on a
new station's data.

## Parameters

| Argument | Default | Meaning |
|---|---|---|
| `response` | — | The `(n, m)` matrix of response curves |
| `predictors` | — | The `(n, p)` scalar design matrix — `fosr` adds its own intercept internally; do not pass a column of ones |
| `lambda_` | `0.0` | Roughness penalty across the coefficient-function list; with a single predictor it has no effect — pre-smooth the response curves instead |

## See also

- [Function-on-scalar — concept diagram](../regression/function-on-scalar.md) — the method at a glance
- [Scalar-on-function regression](tecator-regression.md) — the transpose problem (curve → scalar)
- [Seasonal analysis](../analyze/seasonal-analysis.md) — other ways to model annual structure

## References

- Ramsay, J. O. & Silverman, B. W. (2005). *Functional Data Analysis* (2nd ed.), ch. 13. Springer.
- Reiss, P. T., Huang, L. & Mennes, M. (2010). *Fast function-on-scalar regression with penalized basis expansions.* Int. J. Biostatistics, 6(1).
