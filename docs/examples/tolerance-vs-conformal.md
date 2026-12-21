# Tolerance bands vs conformal bands

**The problem.** Given a sample of curves, draw a band over the whole domain that will
contain a stated fraction — say 90% — of curves. `fdars` offers two routes with different
philosophies:

- **`fpca_tolerance_band`** — model the in-control variation with FPCA and bootstrap the
  band width. Efficient and *tight* when the FPCA model fits, but it leans on that model.
- **`conformal_prediction_band`** — calibrate the width from held-out residuals with no
  distributional assumptions. *Wider* and slightly conservative, but the coverage holds
  whatever the data look like.

This page draws both bands on the same sample of temperature curves and shows the
efficiency-vs-robustness trade-off directly.

![Tolerance Bands vs Conformal Bands — fpca_tolerance_band FPCA bootstrap vs conformal_prediction_band distribution-free, both at 90% coverage on Canadian weather curves, efficiency vs robustness trade-off](../assets/diagrams/ex-tolerance-vs-conformal.svg){ .fdars-diagram }

## The data

Daily temperature for 35 Canadian weather stations — a moderate sample with a clear mean
seasonal cycle and heteroscedastic spread (much wider in winter than summer).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_canadian_weather

t, temp, meta = load_canadian_weather()

f, ax = fig()
ax.plot(t, temp.T, color="#adb5bd", lw=0.8, alpha=0.5)
ax.set(title="35 temperature curves — the target sample",
       xlabel="day of year", ylabel="temperature (°C)")
print(render(f))
print("FDARS_FENCE_OK")
```

## Two bands, one sample

Both functions return a band as `lower`, `upper`, `center` and `half_width` arrays over
the domain. Overlaying them at the same 90% target shows two very different shapes: the
FPCA band narrows and widens with the season, while the conformal band holds one width
across the whole domain.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render, fast
from docs_data import load_canadian_weather
from fdars.tolerance import fpca_tolerance_band, conformal_prediction_band

t, temp, meta = load_canadian_weather()
fpca = fpca_tolerance_band(temp, ncomp=4, nb=fast(600, 150), coverage=0.90, seed=1)
conf = conformal_prediction_band(temp, coverage=0.90, seed=1)

fpca_hw = np.asarray(fpca["half_width"])
conf_hw = np.asarray(conf["half_width"])
assert np.ptp(conf_hw) < 1e-6, np.ptp(conf_hw)             # one width for the whole domain
assert fpca_hw.min() < 13 and fpca_hw.max() > 33, (fpca_hw.min(), fpca_hw.max())
winter = (t < 90) | (t > 330)
assert np.mean(fpca["upper"][winter] > conf["upper"][winter]) > 0.9   # FPCA outer in winter
summer = (t >= 150) & (t <= 240)
assert np.all(conf["upper"][summer] > fpca["upper"][summer])          # conformal outer in summer

f, ax = fig()
ax.plot(t, temp.T, color="#ced4da", lw=0.6, alpha=0.5)
ax.plot(t, fpca["upper"], color="#4A90D9", lw=2, label="FPCA tolerance band")
ax.plot(t, fpca["lower"], color="#4A90D9", lw=2)
ax.plot(t, conf["upper"], color="#E6A020", lw=2, ls="--", label="conformal band")
ax.plot(t, conf["lower"], color="#E6A020", lw=2, ls="--")
ax.set(title="Two 90% bands on the same curves",
       xlabel="day of year", ylabel="temperature (°C)")
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

Only the FPCA band breathes with the seasonal heteroscedasticity: its half-width runs
from about 11.7 °C in summer to 34.8 °C in winter. The conformal band uses a single
width for the entire domain (half-width ≈ 27.9 °C throughout), calibrated from the
worst held-out residual anywhere on the curve, so it cannot narrow where the data do.
Neither band is uniformly the "outer" one: in winter the wider-there FPCA band is the
outer envelope, while in summer the constant-width conformal band is — its upper edge
reaches about 45 °C, well above the FPCA band's roughly 27 °C there. Both bands are
also considerably wider than the data itself: the 35 curves' own envelope has a mean
half-width of only about 13.9 °C, versus 22.5 °C (FPCA, averaged over the year) and
27.9 °C (conformal).

## Efficiency vs robustness

The trade-off is quantitative, but only if measured honestly. Building a band from all 35
curves and then checking how many of those *same* 35 curves it covers is circular: with
`cal_fraction=0.25` the conformal calibration set is only about 9 curves out of 35, drawn
from the sample being scored, so a 90%-or-better in-sample result is close to guaranteed
rather than evidence of real coverage. Instead we repeatedly hold out a handful of curves,
fit both bands on the rest, and score coverage on the curves neither band has seen.

```python exec="1" source="above"
import numpy as np
from docs_fig import fast
from docs_data import load_canadian_weather
from fdars.tolerance import fpca_tolerance_band, conformal_prediction_band

t, temp, meta = load_canadian_weather()
n = temp.shape[0]

def coverage(band, data):
    lo, up = np.asarray(band["lower"]), np.asarray(band["upper"])
    return np.all((data >= lo) & (data <= up), axis=1).mean()

n_splits, n_holdout = fast(40, 10), 7
fpca_cov, conf_cov, fpca_hw, conf_hw = [], [], [], []
for s in range(n_splits):
    idx = np.random.default_rng(s).permutation(n)
    held, fitset = idx[:n_holdout], idx[n_holdout:]
    fpca = fpca_tolerance_band(temp[fitset], ncomp=4, nb=fast(600, 150), coverage=0.90, seed=1)
    conf = conformal_prediction_band(temp[fitset], coverage=0.90, seed=1)
    fpca_cov.append(coverage(fpca, temp[held]))
    conf_cov.append(coverage(conf, temp[held]))
    fpca_hw.append(np.mean(fpca["half_width"]))
    conf_hw.append(np.mean(conf["half_width"]))

print(f"target coverage: 0.90  ({n_splits} held-out splits of {n_holdout}/{n} curves)\n")
print(f"{'band':<14}{'held-out coverage':>20}{'mean half-width':>18}")
print(f"{'FPCA':<14}{np.mean(fpca_cov):>20.2f}{np.mean(fpca_hw):>18.1f}")
print(f"{'conformal':<14}{np.mean(conf_cov):>20.2f}{np.mean(conf_hw):>18.1f}")
assert np.mean(fpca_cov) > 0.90, np.mean(fpca_cov)
assert np.mean(conf_cov) < 0.90, np.mean(conf_cov)
print("FDARS_FENCE_OK")
```

Held out honestly, the two bands tell a different story than the in-sample numbers
suggest (full build: FPCA 0.975, conformal 0.882 — DOCS_FAST uses fewer, noisier splits
and will print different numbers). The FPCA band stays comfortably above target by
leaning on its 4-component model, which generalises well here. The conformal band,
calibrated from only about 5–6 held-in curves per split, *undershoots* the 90% target —
with this few calibration curves its single sup-norm quantile is noisy, so the textbook
"conservative" framing does not automatically hold at small $n$. Its width is unstable
across splits too (half-width ranging from about 10 to 29 °C depending on which curves
land in the calibration set), and on the full build it is not even wider than the FPCA
band on average (≈ 20.8 °C vs ≈ 22.1 °C): at this sample size the exchange is not a clean
"pay more width for more robustness" trade, it is instability from too little calibration
data.

**Which to reach for.** Use `fpca_tolerance_band` when the sample is well described by a
few principal components and you want a band that adapts to the season; use
`conformal_prediction_band` when you cannot vouch for the model and need a guarantee that
holds asymptotically — but at small $n$, verify its coverage on held-out data rather than
trusting the textbook guarantee at face value. This is the same robustness argument as the
[conformal coverage guarantee](tecator-conformal-coverage.md) for scalar predictions, now
lifted to a whole curve.

## Parameters

| Function | Argument | Meaning |
|---|---|---|
| `fpca_tolerance_band` | `ncomp` | Number of FPCs modelling the in-control variation |
| | `nb` | Bootstrap replicates for the width calibration |
| | `coverage` | Target fraction of curves inside the band |
| `conformal_prediction_band` | `cal_fraction` | Fraction held out to calibrate the width |
| | `coverage` | Target coverage `1 − α` |

## See also

- [Tolerance bands — concept diagram](../analyze/tolerance-bands.md) — the band-construction pipeline
- [Conformal coverage guarantee](tecator-conformal-coverage.md) — conformal intervals for scalar predictions
- [Statistical process monitoring](../monitoring/spm.md) — control limits are one-sided coverage bands

## References

- Degras, D. (2011). *Simultaneous confidence bands for nonparametric regression with functional data.* Statistica Sinica, 21, 1735–1765.
- Lei, J. & Wasserman, L. (2014). *Distribution-free prediction bands for non-parametric regression.* JRSS-B, 76(1), 71–96.
