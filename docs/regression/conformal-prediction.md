# Conformal Prediction

Conformal prediction provides **distribution-free, finite-sample prediction intervals** (for regression) and **prediction sets** (for classification). Unlike asymptotic confidence intervals, conformal guarantees hold for any sample size and any data distribution:

$$
P\bigl(Y_{\text{new}} \in \hat{C}(X_{\text{new}})\bigr) \geq 1 - \alpha
$$

`fdars` implements split conformal methods for functional regression and classification.


---

![Conformal Prediction — concept diagram](../assets/diagrams/conformal-prediction.svg){ .fdars-diagram }

## How split conformal works

1. **Split** the training data into a *proper training set* and a *calibration set*.
2. **Fit** the model on the proper training set.
3. **Compute residuals** (nonconformity scores) on the calibration set.
4. **Construct** prediction intervals/sets for new observations using the calibration quantile.

!!! info "Coverage guarantee"
    For a calibration set of size $n_{\text{cal}}$ and miscoverage level $\alpha$, the coverage guarantee is:

    $$
    P\bigl(Y_{\text{new}} \in \hat{C}(X_{\text{new}})\bigr) \geq 1 - \alpha
    $$

    This holds marginally (over both the calibration set and new data) without any distributional assumptions.

## Choosing a method

Conformal comes in several flavors that trade data efficiency against computation. The
`fdars` Python bindings implement the **split** variants — one model fit, a clean $\ge 1-\alpha$
guarantee, at the cost of holding out a calibration fraction.

| Variant | Data use | Model fits | Guarantee | In `fdars` Python? |
|---------|----------|------------|-----------|--------------------|
| Split | reserves a calibration fraction | 1 | $\ge 1-\alpha$ | **yes** (`conformal_fregre_lm`, `conformal_fregre_np`, `conformal_classif`, ...) |
| CV+ | all data used | $K$ folds | $\ge 1-2\alpha$ | not yet |
| Jackknife+ | all data used | $n$ (leave-one-out) | $\ge 1-2\alpha$ | not yet |
| Generic | pre-fitted model | 0 | heuristic only | not yet |

!!! warning "CV+, jackknife+ and generic conformal are R-only for now"
    The R `fdars` package also ships `cv.conformal.regression()`, `jackknife.plus()` and
    `conformal.generic.regression()`. These are **not yet exposed** in the Python bindings, so
    this page uses only the split-conformal functions that exist here. For limited data where
    you would reach for CV+, the practical Python substitute is a larger `cal_fraction`
    (0.3-0.5) or repeating the split across seeds and averaging.

---

## Conformal FPC regression

Wraps `fregre_lm` with split conformal calibration to produce prediction intervals.

```python
import numpy as np
from fdars import Fdata
from fdars.conformal import conformal_fregre_lm

# --- Simulate data ---
np.random.seed(42)
n_train, n_test, m = 200, 50, 81
t = np.linspace(0, 1, m)
beta_true = np.sin(4 * np.pi * t)

def make_data(n):
    raw = np.zeros((n, m))
    for i in range(n):
        raw[i] = (
            np.random.randn() * np.sin(2 * np.pi * t)
            + np.random.randn() * np.cos(2 * np.pi * t)
            + 0.3 * np.random.randn(m)
        )
    fd = Fdata(raw, argvals=t)
    response = np.trapz(fd.data * beta_true, fd.argvals, axis=1) + 0.5 * np.random.randn(n)
    return fd, response

fd_train, train_response = make_data(n_train)
fd_test, test_response = make_data(n_test)

# --- Conformal prediction ---
result = conformal_fregre_lm(
    fd_train.data, train_response, fd_test.data,
    ncomp=3,
    cal_fraction=0.25,   # 25% of training data for calibration
    alpha=0.1,           # 90% prediction intervals
    seed=42,
)

lower       = result["lower"]        # (n_test,)
upper       = result["upper"]        # (n_test,)
predictions = result["predictions"]  # (n_test,)
coverage    = result["coverage"]     # empirical coverage (if test labels provided)

# Check coverage on test set
actual_coverage = np.mean((test_response >= lower) & (test_response <= upper))
print(f"Target coverage:  {1 - 0.1:.0%}")
print(f"Empirical coverage: {actual_coverage:.0%}")
print(f"Mean interval width: {np.mean(upper - lower):.4f}")
```

| Key | Type | Description |
|-----|------|-------------|
| `lower` | `ndarray (n_test,)` | Lower bounds of prediction intervals |
| `upper` | `ndarray (n_test,)` | Upper bounds of prediction intervals |
| `predictions` | `ndarray (n_test,)` | Point predictions |
| `coverage` | `float` | Reported coverage |

Each vertical band is a 90% conformal prediction interval for a test observation (sorted by prediction). Points inside their band are covered (green); the occasional miss (red) is expected at the 10% miscoverage level:

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render
from fdars.conformal import conformal_fregre_lm

np.random.seed(2)
n_train, n_test, m = 120, 30, 81
t = np.linspace(0, 1, m)
beta_true = np.sin(4 * np.pi * t)

def make(n):
    raw = np.zeros((n, m))
    for i in range(n):
        raw[i] = (np.random.randn() * np.sin(2 * np.pi * t)
                  + np.random.randn() * np.cos(2 * np.pi * t)
                  + 0.3 * np.random.randn(m))
    y = np.trapezoid(raw * beta_true, t, axis=1) + 0.5 * np.random.randn(n)
    return raw, y

Xtr, ytr = make(n_train)
Xte, yte = make(n_test)
res = conformal_fregre_lm(Xtr, ytr, Xte, ncomp=3, cal_fraction=0.25, alpha=0.1, seed=2)
lo, hi = np.asarray(res["lower"]), np.asarray(res["upper"])
pr = np.asarray(res["predictions"])

order = np.argsort(pr)
x = np.arange(n_test)
cov = ((yte >= lo) & (yte <= hi))[order]

f, ax = fig()
ax.vlines(x, lo[order], hi[order], color="#3f51b5", alpha=0.35, lw=6)
ax.scatter(x[cov], yte[order][cov], color="#198754", s=26, label="covered", zorder=3)
if (~cov).any():
    ax.scatter(x[~cov], yte[order][~cov], color="#dc3545", s=32, label="missed", zorder=3)
ax.plot(x, pr[order], color="#e8710a", lw=1.5, label="prediction")
widths = hi - lo
assert widths.std() < 1e-6 * max(widths.mean(), 1.0), widths.std()  # see note below
ax.set(title="90% conformal prediction intervals (test set)",
       xlabel="test observation (sorted by prediction)", ylabel="y")
ax.legend()
print(render(f))
print(f"interval width: {widths.mean():.4f} (constant across all test points)")
print("FDARS_FENCE_OK")
```

Every bar has the same height: `conformal_fregre_lm` calibrates on absolute
residuals, so the half-width is one shared quantile $\hat q$ added to each
point prediction, not an adaptive, per-curve width. The bands only shift up
or down with the prediction — they do not widen or narrow with it. (A
normalized-residual or CQR-style score would give adaptive widths, but no
such variant is exposed in this Python binding yet.) The handful of red
misses is consistent with the 10% miscoverage budget — roughly three misses
out of thirty is what $\alpha=0.1$ predicts.

| Parameter | Default | Description |
|-----------|---------|-------------|
| `ncomp` | 3 | Number of FPC components |
| `cal_fraction` | 0.25 | Fraction of training data reserved for calibration |
| `alpha` | 0.1 | Miscoverage level ($1 - \alpha$ = coverage target) |
| `seed` | 42 | Random seed for the train/calibration split |

!!! success "Validation — empirical coverage matches the $1-\alpha$ guarantee"
    The split-conformal guarantee $P(Y \in \hat C) \ge 1-\alpha$ is marginal (over
    calibration and test draws), so a single split is noisy. Averaging held-out
    coverage over many independent train/test draws must land at (or just above) the
    nominal target. Below, 40 replicates at $\alpha=0.1$ give a mean coverage within a
    tolerance of the 0.90 target — a genuine check that the calibration quantile is
    correct.

```python exec="1" source="above"
import numpy as np
from fdars.conformal import conformal_fregre_lm

m = 60
t = np.linspace(0, 1, m)
beta_true = np.sin(4 * np.pi * t)
alpha = 0.10

def make(n, rng):
    raw = np.zeros((n, m))
    for i in range(n):
        raw[i] = (rng.standard_normal() * np.sin(2 * np.pi * t)
                  + rng.standard_normal() * np.cos(2 * np.pi * t)
                  + 0.3 * rng.standard_normal(m))
    y = np.trapezoid(raw * beta_true, t, axis=1) + 0.5 * rng.standard_normal(n)
    return raw, y

covs = []
for rep in range(40):
    rng = np.random.default_rng(1000 + rep)
    Xtr, ytr = make(160, rng)
    Xte, yte = make(80, rng)
    r = conformal_fregre_lm(Xtr, ytr, Xte, ncomp=3, cal_fraction=0.25,
                            alpha=alpha, seed=rep)
    lo, hi = np.asarray(r["lower"]), np.asarray(r["upper"])
    covs.append(float(np.mean((yte >= lo) & (yte <= hi))))

mean_cov = float(np.mean(covs))
target = 1 - alpha
print(f"nominal coverage   = {target:.2f}")
print(f"mean empirical cov = {mean_cov:.3f}  (over 40 replicates)")

# The guarantee is marginal and exact only in expectation, so a finite average
# of replicates can land slightly below target; check it is within a tight
# band rather than requiring literal >= target on every finite run.
assert abs(mean_cov - target) <= 0.02, mean_cov
print("validation OK: mean coverage ~= 1 - alpha (within tolerance)")
print("FDARS_FENCE_OK")
```

The averaged coverage sits within ±0.01 of the 0.90 target (here just below it):
split conformal's $P(Y\in\hat C)\ge 1-\alpha$ guarantee is marginal and exact only
in expectation, so any single finite average of replicates can land a touch above
or below nominal — the check is that it stays inside a tight band, not that it is
always on one side.

---

## Conformal nonparametric regression

Uses kernel regression (`fregre_np`) as the base model, with conformal calibration on top.

```python
from fdars.conformal import conformal_fregre_np

result = conformal_fregre_np(
    fd_train.data, train_response, fd_test.data, fd_train.argvals,
    cal_fraction=0.25,
    alpha=0.1,
    h_func=1.0,
    h_scalar=1.0,
    seed=42,
)

actual_coverage = np.mean((test_response >= result["lower"]) &
                          (test_response <= result["upper"]))
print(f"NP conformal coverage: {actual_coverage:.0%}")
print(f"Mean interval width:   {np.mean(result['upper'] - result['lower']):.4f}")
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `h_func` | 1.0 | Functional bandwidth |
| `h_scalar` | 1.0 | Scalar bandwidth |
| `cal_fraction` | 0.25 | Calibration fraction |
| `alpha` | 0.1 | Miscoverage level |

---

## Linear vs. nonparametric width

Conformal coverage is guaranteed *regardless of the base model* — but the base model
determines how *tight* the intervals are. Whichever model best captures the
predictor-response relationship produces the smallest calibration residuals and hence the
narrowest intervals. The following simulation mimics near-infrared spectra with a
localized absorption peak near $t=0.4$ whose height drives the response, then compares the two
base models at the same 90% level.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.conformal import conformal_fregre_lm, conformal_fregre_np

def make(n, rng):
    m = 80
    t = np.linspace(0, 1, m)
    raw = np.zeros((n, m))
    for i in range(n):
        baseline = 0.8 * np.sin(np.pi * t) + 0.3 * np.cos(2 * np.pi * t)
        peak_loc = 0.4 + 0.03 * rng.standard_normal()
        peak_h = 2.0 + 0.6 * rng.standard_normal()
        peak = np.exp(-((t - peak_loc) / 0.05) ** 2 / 2)     # unit-height Gaussian bump
        raw[i] = baseline + peak_h * peak + 0.08 * rng.standard_normal(m)
    beta_true = np.exp(-((t - 0.4) / 0.06) ** 2 / 2)
    y = np.trapezoid(raw * beta_true, t, axis=1) + 0.15 * rng.standard_normal(n)
    return raw, y, t

# Both conformal_fregre_lm and conformal_fregre_np return ONE calibration-quantile
# width shared by every test row (split conformal on absolute residuals is not
# adaptive), so a single split gives one number per model, not a distribution
# worth a boxplot. Repeat the split-and-calibrate step over independent
# replicates instead, to get a genuine spread of widths and coverages.
widths_lm, widths_np, cov_lm, cov_np = [], [], [], []
for rep in range(25):
    rng = np.random.default_rng(100 + rep)
    Xtr, ytr, t = make(200, rng)
    Xte, yte, _ = make(100, rng)
    lm = conformal_fregre_lm(Xtr, ytr, Xte, ncomp=5, cal_fraction=0.25, alpha=0.10, seed=100 + rep)
    npr = conformal_fregre_np(Xtr, ytr, Xte, t, cal_fraction=0.25, alpha=0.10,
                              h_func=1.0, h_scalar=1.0, seed=100 + rep)
    lo, hi = np.asarray(lm["lower"]), np.asarray(lm["upper"])
    widths_lm.append(float(np.mean(hi - lo)))
    cov_lm.append(float(np.mean((yte >= lo) & (yte <= hi))))
    lo, hi = np.asarray(npr["lower"]), np.asarray(npr["upper"])
    widths_np.append(float(np.mean(hi - lo)))
    cov_np.append(float(np.mean((yte >= lo) & (yte <= hi))))

mean_cov_lm, mean_cov_np = float(np.mean(cov_lm)), float(np.mean(cov_np))
assert mean_cov_lm >= 0.85, mean_cov_lm
assert mean_cov_np >= 0.85, mean_cov_np

f, ax = fig()
names = [f"linear\n(cov {mean_cov_lm*100:.0f}%)", f"nonparametric\n(cov {mean_cov_np*100:.0f}%)"]
means = [float(np.mean(widths_lm)), float(np.mean(widths_np))]
stds = [float(np.std(widths_lm)), float(np.std(widths_np))]
ax.bar(names, means, yerr=stds, capsize=4, color=["#3f51b5", "#e8710a"], alpha=0.85)
ax.set(title="Conformal interval width by base model (90% nominal, 25 replicates)",
       ylabel="mean interval width (+/- sd across replicates)")
print(render(f))
print(f"linear:        mean width={means[0]:.3f}  mean coverage={mean_cov_lm:.3f}")
print(f"nonparametric: mean width={means[1]:.3f}  mean coverage={mean_cov_np:.3f}")
print("FDARS_FENCE_OK")
```

Averaged over 25 replicates, both models cover at or above the 90% target, and the
two are close on width, with the linear base slightly tighter here even though the
peak-height signal is mildly nonlinear. Neither base model wins outright — the
error bars (the sd of the per-replicate mean width) overlap — which is itself the
practical lesson: compare widths directly, over several splits, rather than
assuming one base model always dominates.

---

## Conformal classification

Produces **prediction sets** for classification: a set of possible labels for each test observation, with guaranteed marginal coverage.

```python
import numpy as np
from fdars import Fdata
from fdars.conformal import conformal_classif

# --- Simulate three-class data ---
np.random.seed(7)
n_train, n_test = 150, 30
m = 101
t = np.linspace(0, 1, m)

templates = [
    np.sin(2 * np.pi * t),
    np.cos(2 * np.pi * t),
    np.sin(4 * np.pi * t),
]

def make_classif_data(n):
    raw = np.zeros((n, m))
    labels = np.zeros(n, dtype=np.int64)
    for i in range(n):
        k = i % 3
        raw[i] = templates[k] + 0.4 * np.random.randn(m)
        labels[i] = k
    fd = Fdata(raw, argvals=t)
    return fd, labels

fd_train, train_labels = make_classif_data(n_train)
fd_test, test_labels = make_classif_data(n_test)

result = conformal_classif(
    fd_train.data, train_labels, fd_test.data,
    ncomp=3,
    classifier="lda",
    cal_fraction=0.25,
    alpha=0.1,
    seed=42,
)

pred_sets = result["prediction_sets"]  # list of lists
coverage  = result["coverage"]

# Inspect prediction sets
for i in range(min(5, n_test)):
    correct = test_labels[i] in pred_sets[i]
    print(f"  Test {i}: set={pred_sets[i]}, true={test_labels[i]}, "
          f"covered={'yes' if correct else 'NO'}")

actual_coverage = np.mean([test_labels[i] in pred_sets[i] for i in range(n_test)])
print(f"\nTarget coverage:   {1 - 0.1:.0%}")
print(f"Empirical coverage: {actual_coverage:.0%}")
print(f"Mean set size:      {np.mean([len(s) for s in pred_sets]):.2f}")
```

| Key | Type | Description |
|-----|------|-------------|
| `prediction_sets` | `list[list[int]]` | Prediction set for each test observation |
| `coverage` | `float` | Reported coverage |

| Parameter | Default | Description |
|-----------|---------|-------------|
| `classifier` | `"lda"` | Base classifier: `"lda"`, `"qda"`, or `"knn"` |
| `ncomp` | 3 | Number of FPC components |
| `cal_fraction` | 0.25 | Calibration fraction |
| `alpha` | 0.1 | Miscoverage level |

!!! tip "Interpreting prediction set sizes"
    - **Set size = 1**: the model is confident about a single class.
    - **Set size > 1**: ambiguity -- multiple classes are plausible at the specified confidence level.
    - **Empty set**: can occur in rare edge cases; indicates the calibration set was too small.

The coverage guarantee applies to prediction *sets* exactly as it does to intervals. Sweeping
$\alpha$ and averaging over independent splits, the empirical label-coverage should track the
$1-\alpha$ diagonal, while the mean set size is the classification analogue of interval width —
the efficiency metric that measures how much ambiguity the method retains.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.conformal import conformal_classif

m = 101
t = np.linspace(0, 1, m)
templates = [np.sin(2 * np.pi * t), np.cos(2 * np.pi * t), np.sin(4 * np.pi * t)]

def make(n, rng):
    raw = np.zeros((n, m))
    lab = np.zeros(n, dtype=np.int64)
    for i in range(n):
        k = i % 3
        raw[i] = templates[k] + 1.4 * rng.standard_normal(m)
        lab[i] = k
    return raw, lab

alphas = [0.02, 0.05, 0.10, 0.20]
mean_cov, mean_size = [], []
for a in alphas:
    covs, sizes = [], []
    for rep in range(15):
        rng = np.random.default_rng(rep)
        Xtr, ytr = make(240, rng)
        Xte, yte = make(120, rng)
        r = conformal_classif(Xtr, ytr, Xte, ncomp=3, classifier="lda",
                              cal_fraction=0.3, alpha=a, seed=rep)
        ps = r["prediction_sets"]
        covs.append(np.mean([yte[i] in ps[i] for i in range(len(yte))]))
        sizes.append(np.mean([len(s) for s in ps]))
    mean_cov.append(np.mean(covs)); mean_size.append(np.mean(sizes))

targets = [1 - a for a in alphas]
f, ax = fig()
ax.plot(targets, mean_cov, "o-", color="#198754", label="empirical coverage")
ax.plot([0.75, 1], [0.75, 1], color="#6c757d", ls="--", lw=1, label="target = 1 - alpha")
ax.set(title="Conformal classification coverage tracks the target",
       xlabel=r"target coverage $1-\alpha$", ylabel="empirical label coverage")
ax2 = ax.twinx()
ax2.plot(targets, mean_size, "s--", color="#7b2d8e", alpha=0.7, label="mean set size")
ax2.set_ylabel("mean prediction-set size", color="#7b2d8e")
ax.legend(loc="upper left", fontsize=8)
print(render(f))
print("FDARS_FENCE_OK")
```

Empirical label coverage lands right on the diagonal at every level, confirming the split-conformal
guarantee transfers verbatim to prediction sets. The mean set size (purple) grows as the coverage
demand tightens — buying a stronger guarantee costs larger, less decisive label sets, exactly
mirroring the width penalty seen in the regression case.

---

## Practical considerations

### Choosing `cal_fraction`

The calibration fraction controls the bias-variance trade-off:

- **Larger** calibration set (e.g., 0.3--0.5): tighter, more accurate coverage but the model is trained on less data.
- **Smaller** calibration set (e.g., 0.1--0.2): more training data but wider intervals and noisier coverage.

A common choice is `cal_fraction=0.25`. The sweep below makes the trade-off visible: coverage
holds at the target across the whole range (the guarantee does not depend on the split ratio),
while the *variability* of coverage and the mean width respond to how the data is partitioned.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.conformal import conformal_fregre_lm

m = 70
t = np.linspace(0, 1, m)
beta_true = np.exp(-((t - 0.5) ** 2) / 0.02)

def make(n, rng):
    raw = np.zeros((n, m))
    for i in range(n):
        raw[i] = sum(rng.standard_normal() * np.sin((2 * k + 1) * np.pi * t)
                     for k in range(4)) + 0.2 * rng.standard_normal(m)
    y = np.trapezoid(raw * beta_true, t, axis=1) + 0.4 * rng.standard_normal(n)
    return raw, y

fracs = [0.10, 0.20, 0.30, 0.40, 0.50]
mean_cov, sd_cov, mean_w = [], [], []
for frac in fracs:
    cs, ws = [], []
    for rep in range(25):
        rng = np.random.default_rng(500 + rep)
        Xtr, ytr = make(200, rng)
        Xte, yte = make(80, rng)
        r = conformal_fregre_lm(Xtr, ytr, Xte, ncomp=4, cal_fraction=frac,
                                alpha=0.10, seed=rep)
        lo, hi = np.asarray(r["lower"]), np.asarray(r["upper"])
        cs.append(float(np.mean((yte >= lo) & (yte <= hi))))
        ws.append(float(np.mean(hi - lo)))
    mean_cov.append(np.mean(cs)); sd_cov.append(np.std(cs)); mean_w.append(np.mean(ws))

f, ax = fig()
ax.errorbar(fracs, mean_cov, yerr=sd_cov, fmt="o-", color="#198754",
            capsize=3, label="empirical coverage +/- sd")
ax.axhline(0.90, color="#6c757d", ls="--", lw=1, label="target 0.90")
ax.set(title="cal_fraction: coverage stable, variability shrinks with more calibration",
       xlabel="cal_fraction", ylabel="empirical coverage")
ax2 = ax.twinx()
ax2.plot(fracs, mean_w, "s--", color="#7b2d8e", alpha=0.7, label="mean width")
ax2.set_ylabel("mean interval width", color="#7b2d8e")
ax.legend(loc="lower right", fontsize=8)
print(render(f))
print(f"mean width by cal_fraction: {[round(w, 3) for w in mean_w]}")
print("FDARS_FENCE_OK")
```

Coverage sits on the 0.90 line for every split, but the error bars tighten as more data is
reserved for calibration — larger calibration sets estimate the nonconformity quantile more
precisely. The width (purple) stays flat within noise (the five means span about ±2%, with
no consistent trend) rather than drifting up with less training data — at this sample size the
model-quality cost of a larger `cal_fraction` is too small to show up in the width here.
`cal_fraction=0.25` remains a sensible default: it is in the middle of the range and keeps the
coverage error bars reasonably tight.

### Choosing `alpha`

| `alpha` | Coverage target | Typical use case |
|---------|-----------------|------------------|
| 0.01 | 99% | Safety-critical applications |
| 0.05 | 95% | Standard scientific inference |
| 0.10 | 90% | Exploratory analysis |
| 0.20 | 80% | Screening / ranking |

As $\alpha$ shrinks, the guarantee tightens and the intervals must widen to keep up. Sweeping
$\alpha$ makes the trade-off concrete: empirical coverage tracks the $1-\alpha$ target while
the mean width grows monotonically.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.conformal import conformal_fregre_lm

m = 80
t = np.linspace(0, 1, m)
beta_true = np.exp(-((t - 0.5) ** 2) / 0.02)

def make(n, rng):
    raw = np.zeros((n, m))
    for i in range(n):
        raw[i] = sum(rng.standard_normal() * np.sin((2 * k + 1) * np.pi * t)
                     for k in range(4)) + 0.2 * rng.standard_normal(m)
    y = np.trapezoid(raw * beta_true, t, axis=1) + 0.4 * rng.standard_normal(n)
    return raw, y

# A single small test set makes the coverage curve noisy (e.g. 1.0 at alpha=0.02
# with only 60 test points, which says little). Average over replicates instead.
alphas = [0.02, 0.05, 0.10, 0.20]
mean_cov, mean_width = [], []
for a in alphas:
    covs, widths = [], []
    for rep in range(20):
        rng = np.random.default_rng(700 + rep)
        Xtr, ytr = make(200, rng)
        Xte, yte = make(80, rng)
        r = conformal_fregre_lm(Xtr, ytr, Xte, ncomp=4, cal_fraction=0.25, alpha=a, seed=700 + rep)
        lo, hi = np.asarray(r["lower"]), np.asarray(r["upper"])
        covs.append(float(np.mean((yte >= lo) & (yte <= hi))))
        widths.append(float(np.mean(hi - lo)))
    mean_cov.append(float(np.mean(covs))); mean_width.append(float(np.mean(widths)))

targets = [1 - a for a in alphas]
width_increasing = all(w1 >= w2 for w1, w2 in zip(mean_width, mean_width[1:]))
assert width_increasing, mean_width  # tighter alpha -> wider intervals, monotonically

f, ax = fig()
ax.plot(targets, mean_cov, "o-", color="#198754", label="empirical coverage")
ax.plot([min(targets), 1], [min(targets), 1], color="#6c757d", ls="--", lw=1,
        label="target = 1 - alpha")
ax.set(title="Coverage tracks the target as alpha varies (20 replicates)",
       xlabel=r"target coverage $1-\alpha$", ylabel="empirical coverage")
ax2 = ax.twinx()
ax2.plot(targets, mean_width, "s--", color="#7b2d8e", alpha=0.7, label="mean width")
ax2.set_ylabel("mean interval width", color="#7b2d8e")
ax.legend(loc="upper left", fontsize=8)
print(render(f))
print(f"targets:  {[round(t, 2) for t in targets]}")
print(f"coverage: {[round(c, 3) for c in mean_cov]}")
print(f"width:    {[round(w, 3) for w in mean_width]}")
print("FDARS_FENCE_OK")
```

Averaged over replicates, coverage tracks the diagonal closely at every level instead of
sitting visibly above it (a single 60-curve test set can show 100% coverage purely from
having too few points to resolve a 2% miss rate), and the widths (purple) climb
monotonically as the guarantee tightens — the price of higher confidence.

---

## Full example: comparing conformal methods

```python
import numpy as np
from fdars import Fdata
from fdars.conformal import conformal_fregre_lm, conformal_fregre_np

np.random.seed(123)
n_train, n_test, m = 300, 100, 81
t = np.linspace(0, 1, m)
beta_true = np.exp(-((t - 0.5)**2) / 0.02)

def make_data(n):
    raw = np.zeros((n, m))
    for i in range(n):
        raw[i] = sum(
            np.random.randn() * np.sin((2*k+1) * np.pi * t)
            for k in range(4)
        ) + 0.2 * np.random.randn(m)
    fd = Fdata(raw, argvals=t)
    resp = np.trapz(fd.data * beta_true, fd.argvals, axis=1) + 0.4 * np.random.randn(n)
    return fd, resp

fd_train, train_resp = make_data(n_train)
fd_test, test_resp = make_data(n_test)

for alpha in [0.05, 0.10, 0.20]:
    # Linear conformal
    lm = conformal_fregre_lm(
        fd_train.data, train_resp, fd_test.data,
        ncomp=4, cal_fraction=0.25, alpha=alpha,
    )
    cov_lm = np.mean((test_resp >= lm["lower"]) & (test_resp <= lm["upper"]))
    width_lm = np.mean(lm["upper"] - lm["lower"])

    # Nonparametric conformal
    np_r = conformal_fregre_np(
        fd_train.data, train_resp, fd_test.data, fd_train.argvals,
        cal_fraction=0.25, alpha=alpha,
    )
    cov_np = np.mean((test_resp >= np_r["lower"]) & (test_resp <= np_r["upper"]))
    width_np = np.mean(np_r["upper"] - np_r["lower"])

    print(f"alpha={alpha:.2f} | LM: cov={cov_lm:.0%} width={width_lm:.3f} | "
          f"NP: cov={cov_np:.0%} width={width_np:.3f}")
```

## See also

- [Uncertainty quantification](uncertainty-quantification.md) — bootstrap/analytic bands; contrast with the finite-sample guarantee here.
- [Conformal classification](conformal-classification.md) — the same split-conformal machinery for label sets.
- [Partial-curve conformal](partial-conformal.md) — bands and warp sets for the unobserved remainder of a partly observed curve.
- [Inference after Alignment](../align/alignment-inference.md) — conformal and permutation methods built on elastic alignment.
- [Cross-validation](cross-validation.md) — honest error estimation feeding the nonconformity scores.

## References

- Vovk, V., Gammerman, A., & Shafer, G. (2005). *Algorithmic Learning in a Random World.* Springer.
- Barber, R. F., Candès, E. J., Ramdas, A., & Tibshirani, R. J. (2021). *Predictive inference with the jackknife+.* Annals of Statistics, 49(1), 486–507.
- Romano, Y., Patterson, E., & Candès, E. (2019). *Conformalized quantile regression.* Advances in Neural Information Processing Systems, 32.
- Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J., & Wasserman, L. (2018). *Distribution-free predictive inference for regression.* Journal of the American Statistical Association, 113(523), 1094–1111.
