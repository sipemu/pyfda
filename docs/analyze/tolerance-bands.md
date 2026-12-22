# Tolerance Bands

A **tolerance band** for functional data is a region expected to contain a given
fraction of *individual* curves in the population -- the functional analogue of a
classical tolerance interval. It answers the question *"if I observe one more curve,
where will it likely fall?"*

This is a different question from the one a **confidence band** answers. A confidence
band targets the uncertainty in the *mean* function $\mu(t)$; a tolerance band targets
the *spread* of individual curves. Because individual-curve variability always exceeds
mean-estimation uncertainty, tolerance bands are wider than confidence bands -- and,
crucially, they do **not** shrink as the sample size grows.

`fdars` provides four tolerance-band constructions, one elastic tolerance *region* on
joint amplitude + phase scores, and one simultaneous confidence band for the mean:

| Construction | Function | Idea |
|---|---|---|
| FPCA bootstrap | `fpca_tolerance_band` | Bootstrap the principal-component scores |
| Conformal | `conformal_prediction_band` | Distribution-free calibration split |
| Exponential family | `exponential_family_tolerance_band` | Transform to a natural-parameter scale |
| Elastic | `elastic_tolerance_band` | Align away phase, then band the amplitude |
| Elastic PCA region (fdasrvf `pcaTB`) | `elastic_pca_tolerance_region` | Ellipsoid on joint amplitude + phase FPCA scores |
| SCB (Degras) *(mean)* | `scb_mean_degras` | Multiplier bootstrap for $\mu(t)$ |

---

![Tolerance Bands — concept diagram](../assets/diagrams/tolerance-bands.svg){ .fdars-diagram }

## How it works (intuition)

Imagine a stack of daily temperature curves, one per year. A tolerance band should be
wide enough that roughly 95% of *future* years' curves fall inside it.

- **FPCA** decomposes each curve into a mean shape plus a few dominant modes of variation
  (principal components), then *resamples the scores* on those modes to estimate where
  new curves might land.
- **Conformal** is distribution-free: it holds out some curves, measures how far they
  deviate from the rest, and uses those deviations directly to set the band width.
- **Elastic** first aligns the curves to remove *timing* differences (phase variability),
  then builds the band on the aligned data. The result is tighter, because alignment
  concentrates variation into the amplitude component.
- **Exponential family** handles non-Gaussian data (counts, proportions) by transforming
  to the natural-parameter scale, building the band there, and transforming back so the
  band respects constraints such as non-negativity.
- **SCB (Degras)** is different in kind: it is a confidence band for the mean $\mu(t)$,
  answering *"where does the true population mean lie?"* rather than *"where will the next
  curve fall?"*

---

## Mathematical framework

Let $X_1, \dots, X_n$ be i.i.d. random functions on a grid $t_1, \dots, t_m \in [a, b]$,
with mean $\mu(t) = \mathbb{E}[X(t)]$ and covariance $C(s, t) = \operatorname{Cov}(X(s), X(t))$.
A $(1-\alpha)$-**tolerance band** is a region $[\ell(t), u(t)]$ with

$$
\mathbb{P}\big(X_{\text{new}}(t) \in [\ell(t), u(t)] \ \text{for all } t\big) \ge 1 - \alpha .
$$

**FPCA method** (Rathnayake & Cuevas, 2016). Using the Karhunen--Loève expansion

$$
X_i(t) = \mu(t) + \sum_{k=1}^{K} \xi_{ik}\, \phi_k(t),
\qquad \operatorname{Var}(\xi_{ik}) = \lambda_k,
$$

we estimate $\hat\mu$, the eigenfunctions $\hat\phi_k$, and the scores $\hat\xi_{ik}$;
resample the scores; reconstruct bootstrap curves; and read off pointwise quantiles (a
*pointwise* band) or a single scaling $c$ with $\hat\mu(t) \pm c\,\hat\sigma(t)$ chosen so
that $\ge 1-\alpha$ of the bootstrap curves lie entirely inside (a *simultaneous* band).

**Conformal method** (Lei & Wasserman, 2014). Split into training and calibration sets.
Fit $\hat\mu$ on training; for each calibration curve compute a non-conformity score
$R_j = \sup_t |X_j(t) - \hat\mu(t)|$; take $\hat q$ as the
$\lceil (1-\alpha)(n_{\text{cal}}+1)\rceil / n_{\text{cal}}$ quantile; the band is
$\hat\mu(t) \pm \hat q$. This gives $\mathbb{P}(R_{\text{new}} \le \hat q) \ge 1-\alpha$
with *no* distributional assumptions.

**SCB Degras** (Degras, 2011). A simultaneous confidence band for the mean via a Gaussian
multiplier bootstrap: draw $W_i^* \sim N(0,1)$, form
$G^*(t) = \tfrac{1}{\sqrt n\,\hat\sigma(t)} \sum_i W_i^* (X_i(t) - \bar X_n(t))$, take
$c_\alpha$ as the $(1-\alpha)$ quantile of $\sup_t |G^*(t)|$, and report
$\bar X_n(t) \pm c_\alpha\,\hat\sigma(t)/\sqrt n$. The band width is $O(1/\sqrt n)$ -- it
shrinks with $n$, whereas tolerance bands do not.

---

## Sample data

We simulate a small Gaussian functional sample. The same data feed every construction so
the widths are directly comparable.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate

t = np.linspace(0, 1, 80)
X = np.asarray(simulate(60, t, n_basis=5, seed=1))

f, ax = fig()
ax.plot(t, X.T, color="#6c757d", lw=0.6, alpha=0.5)
ax.plot(t, X.mean(0), color="#e8710a", lw=2.2, label="sample mean")
ax.set(title="Simulated functional sample (60 curves)", xlabel="t", ylabel="X(t)")
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

The grey curves scatter symmetrically around the orange sample mean with a roughly constant
spread across the domain -- a clean, trend-free sample that lets the band constructions
below be compared on width alone rather than on any lurking mean structure. (This exact
`seed=1` sample is reused by the FPCA band below; the side-by-side comparison further down
the page draws its own sample with the same seed so the three constructions there are also
directly comparable.)

---

## FPCA bootstrap band

The workhorse construction: resample the FPC scores to generate bootstrap replicates and
read off a simultaneous band.

```python
import numpy as np
from fdars import Fdata
from fdars.simulation import simulate
from fdars.tolerance import fpca_tolerance_band

argvals = np.linspace(0, 1, 80)
fd = Fdata(simulate(60, argvals, n_basis=5, seed=1), argvals=argvals)

band = fpca_tolerance_band(fd.data, ncomp=3, nb=1000, coverage=0.95, seed=42)
```

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate
from fdars.tolerance import fpca_tolerance_band

t = np.linspace(0, 1, 80)
X = np.asarray(simulate(60, t, n_basis=5, seed=1))
band = fpca_tolerance_band(X, ncomp=3, nb=600, coverage=0.95, seed=42)
lower, upper, center = (np.asarray(band[k]) for k in ("lower", "upper", "center"))

f, ax = fig()
ax.plot(t, X.T, color="#6c757d", lw=0.6, alpha=0.4)
ax.fill_between(t, lower, upper, color="#3f51b5", alpha=0.18,
                label="95% tolerance band")
ax.plot(t, center, color="#e8710a", lw=2.2, label="center (mean)")
ax.set(title=f"FPCA bootstrap tolerance band "
             f"(mean half-width {np.asarray(band['half_width']).mean():.3f})",
       xlabel="t", ylabel="X(t)")
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

The band looks wide relative to the data's own spread (mean half-width 5.8 against curves
that span roughly $\pm 5$) because `coverage` is a **simultaneous** requirement: it is
calibrated so that at least 95% of the *bootstrap* curves lie entirely inside the band at
every $t$ simultaneously, not merely on average. That is strictly harder to satisfy than
pointwise 95% coverage, so the band is conservative by construction -- on 2000 fresh
curves from the same generator, 99.7% land fully inside, not 95%.

**Parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data` | `ndarray (n, m)` | -- | Observed functional data |
| `ncomp` | `int` | `3` | Number of FPC components to retain |
| `nb` | `int` | `1000` | Number of bootstrap replicates |
| `coverage` | `float` | `0.95` | Desired coverage probability |
| `seed` | `int` | `42` | Random seed |

**Returns** a dictionary with keys `upper`, `lower`, `center` (each shape `(m,)`) and
`half_width` (the half-width $u(t)-\text{center}$ at each grid point).

---

## Conformal prediction band

A distribution-free alternative that splits the data into a training set and a
calibration set, then uses the sup-norm calibration residuals to set the band width.

```python
from fdars.tolerance import conformal_prediction_band

band_cp = conformal_prediction_band(fd.data, coverage=0.95, cal_fraction=0.25, seed=42)
```

**Parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data` | `ndarray (n, m)` | -- | Observed functional data |
| `coverage` | `float` | `0.95` | Target coverage |
| `cal_fraction` | `float` | `0.25` | Fraction of data reserved for calibration |
| `seed` | `int` | `42` | Random seed |

**Returns** a dictionary with the same keys as the FPCA band.

!!! note "When to prefer conformal bands"
    Conformal bands make no distributional assumptions. They are especially useful when
    the underlying process is non-Gaussian or when the sample is small enough that the
    FPCA bootstrap may be unreliable. The sup-norm score yields a constant-width band
    ($\hat\mu(t) \pm \hat q$), which appears as a band of uniform vertical thickness.

### Validation: empirical coverage ≈ nominal

The defining property of a $(1-\alpha)$ band is that it *actually* contains the target
fraction of new curves. We check it by Monte Carlo: fit the conformal band on one sample,
then draw many independent fresh curves from the same generating process and count how many
fall entirely inside the band. Distribution-free split-conformal calibration guarantees
$\mathbb{P}(X_{\text{new}} \in \text{band}) \ge 1-\alpha$, so the empirical coverage of a
95% band should land near 0.95 (a touch conservative), *not* far below it.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate
from fdars.tolerance import conformal_prediction_band

t = np.linspace(0, 1, 60)
coverage = 0.95

# Fit the band once on a training sample.
X_fit = np.asarray(simulate(200, t, n_basis=5, seed=0))
band = conformal_prediction_band(X_fit, coverage=coverage, cal_fraction=0.3, seed=0)
lower, upper = np.asarray(band["lower"]), np.asarray(band["upper"])

# Draw many FRESH curves from the same process and measure how many land inside.
inside = []
for rep in range(400):
    x_new = np.asarray(simulate(1, t, n_basis=5, seed=1000 + rep))[0]
    inside.append(bool(np.all((x_new >= lower) & (x_new <= upper))))
emp = float(np.mean(inside))

# Ground-truth property: split-conformal is (1-alpha)-valid, so coverage >= nominal
# up to finite-sample Monte-Carlo error. Assert it is not far below nominal.
assert emp >= coverage - 0.05, f"under-coverage: {emp:.3f} < {coverage}"
print(f"nominal coverage = {coverage:.2f}   empirical coverage = {emp:.3f}  (n=400 fresh curves)")

f, ax = fig(figsize=(7, 3.6))
ax.plot(t, X_fit[:40].T, color="#6c757d", lw=0.5, alpha=0.3)
ax.fill_between(t, lower, upper, color="#3f51b5", alpha=0.18,
                label=f"95% conformal band (empirical {emp:.2f})")
ax.plot(t, np.asarray(band["center"]), color="#e8710a", lw=2.0, label="center")
ax.set(title=f"Conformal band achieves its nominal coverage "
             f"(empirical = {emp:.3f})", xlabel="t", ylabel="X(t)")
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

The empirical coverage sits at (or just above) the nominal 0.95, confirming the band is
valid rather than merely plausible-looking -- exactly the finite-sample guarantee split
conformal provides.

---

## Mean confidence band (SCB Degras)

Constructs a simultaneous confidence band for the **mean function** using the Gaussian
multiplier bootstrap of Degras (2011). Note this is a *confidence* band, not a tolerance
band -- it is much narrower.

```python
from fdars.tolerance import scb_mean_degras

band_scb = scb_mean_degras(fd.data, fd.argvals, bandwidth=0.1, nb=1000, confidence=0.95)
```

**Parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data` | `ndarray (n, m)` | -- | Observed data |
| `argvals` | `ndarray (m,)` | -- | Evaluation grid |
| `bandwidth` | `float` | `0.0` | Smoothing bandwidth (`0.0` = automatic selection) |
| `nb` | `int` | `1000` | Number of multiplier-bootstrap samples |
| `confidence` | `float` | `0.95` | Confidence level |

**Returns** the same dictionary structure (`upper`, `lower`, `center`, `half_width`).

!!! warning "Bandwidth must be positive (or use auto)"
    Pass `bandwidth=0.0` to let the routine choose the smoothing bandwidth automatically,
    or supply a small positive value (e.g. `0.1`). A literal zero passed to the smoother
    is treated as the auto path -- do not pass a tiny value that under-smooths.

The three families answer different questions: the tolerance bands are wide enough to
contain individual future curves, while the Degras SCB is a much narrower band around the
*mean function* only. The figure below places the FPCA tolerance band, the conformal
band, and the Degras SCB side by side on the same data.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate
from fdars.tolerance import (
    fpca_tolerance_band, conformal_prediction_band, scb_mean_degras)

t = np.linspace(0, 1, 80)
X = np.asarray(simulate(60, t, n_basis=5, seed=1))  # same seed=1 sample as the figures above
bands = [
    ("FPCA tolerance", fpca_tolerance_band(X, ncomp=3, nb=600, coverage=0.95, seed=1)),
    ("Conformal (sup-norm)", conformal_prediction_band(X, coverage=0.95,
                                                       cal_fraction=0.25, seed=1)),
    ("Degras SCB (mean)", scb_mean_degras(X, t, bandwidth=0.1, nb=600, confidence=0.95)),
]

f, axes = fig(1, 3, figsize=(11.5, 3.4), sharey=True)
for ax, (name, b) in zip(axes, bands):
    lower, upper, center = (np.asarray(b[k]) for k in ("lower", "upper", "center"))
    hw = np.asarray(b["half_width"]).mean()
    ax.plot(t, X.T, color="#6c757d", lw=0.5, alpha=0.35)
    ax.fill_between(t, lower, upper, color="#3f51b5", alpha=0.2)
    # The Degras SCB is so narrow it would otherwise vanish under the grey curves --
    # draw its edges explicitly so the band stays visible at this shared y-scale.
    ax.plot(t, lower, color="#3f51b5", lw=1.3)
    ax.plot(t, upper, color="#3f51b5", lw=1.3)
    ax.plot(t, center, color="#e8710a", lw=1.8)
    ax.set(title=f"{name}\nmean half-width {hw:.3f}", xlabel="t")
axes[0].set_ylabel("X(t)")
print(render(f))
print("FDARS_FENCE_OK")
```

The Degras SCB is visibly the narrowest: its width scales as $O(1/\sqrt n)$ and would
keep shrinking with more data, whereas the two tolerance bands stay wide because they
track a fixed population property (individual-curve spread).

---

## Exponential family band

For non-Gaussian functional data (counts, proportions), the band is built on a
transformed *natural-parameter* scale and mapped back, so it respects the data's
constraints. With `family="gaussian"` (identity link) it coincides with the FPCA band; it
is included here for API completeness and as a baseline.

```python
from fdars.tolerance import exponential_family_tolerance_band

band_exp = exponential_family_tolerance_band(
    fd.data, family="gaussian", ncomp=3, nb=200, coverage=0.95, seed=42)
```

**Parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data` | `ndarray (n, m)` | -- | Observed data |
| `family` | `str` | `"gaussian"` | Exponential-family link (`"gaussian"`, `"poisson"`, ...) |
| `ncomp` | `int` | `3` | FPC components on the transformed scale |
| `nb` | `int` | `200` | Bootstrap replicates |
| `coverage` | `float` | `0.95` | Target coverage |
| `seed` | `int` | `42` | Random seed |

**Returns** the standard band dictionary.

---

## Elastic (alignment-based) band

When curves differ in *timing* (phase), a plain FPCA band is inflated because it treats a
horizontal shift as vertical spread. The elastic band first computes the Karcher mean and
warping functions in the Fisher--Rao (elastic) framework, aligns the curves, and builds
the FPCA band on the aligned amplitudes. The result is tighter because the phase
variability has been factored out.

We demonstrate on a phase-shifted sine sample, and compare against the plain FPCA band on
the same data.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.tolerance import elastic_tolerance_band, fpca_tolerance_band
from fdars.alignment import karcher_mean

rng = np.random.default_rng(42)
t = np.linspace(0, 1, 50)
n = 40
X = np.empty((n, t.size))
for i in range(n):
    shift = rng.uniform(-0.05, 0.05)
    X[i] = (np.sin(2 * np.pi * (t - shift))
            + rng.normal(0, 0.2) + rng.normal(0, 0.05, t.size))

band_el = elastic_tolerance_band(X, t, ncomp=3, nb=200, coverage=0.95,
                                 band_type="simultaneous", max_iter=10, seed=42)
band_fp = fpca_tolerance_band(X, ncomp=3, nb=200, coverage=0.95, seed=42)
# The elastic band is built on ALIGNED amplitudes, so plot those in its panel --
# not the raw, still phase-shifted curves the FPCA panel shows.
aligned = np.asarray(karcher_mean(X, t, max_iter=10)["aligned_data"])

hw_el = np.asarray(band_el["half_width"]).mean()
hw_fp = np.asarray(band_fp["half_width"]).mean()

f, (a1, a2) = fig(1, 2, figsize=(11, 3.6), sharey=True)
for ax, curves, band, title, hw in [
    (a1, X, band_fp, "FPCA (phase treated as amplitude)", hw_fp),
    (a2, aligned, band_el, "Elastic (phase removed, then banded)", hw_el),
]:
    lo, up, ce = (np.asarray(band[k]) for k in ("lower", "upper", "center"))
    ax.plot(t, curves.T, color="#6c757d", lw=0.5, alpha=0.35)
    ax.fill_between(t, lo, up, color="#3f51b5", alpha=0.2)
    ax.plot(t, ce, color="#e8710a", lw=1.8)
    ax.set(title=f"{title}\nmean half-width {hw:.3f}", xlabel="t")
a1.set_ylabel("X(t)")
print(render(f))
print("FDARS_FENCE_OK")
```

The right panel now shows what the elastic band actually bounds: the *aligned* curves,
whose pointwise spread (std $\approx 0.20$ at $t=0.5$) is visibly tighter than the raw,
still phase-shifted curves in the left panel (std $\approx 0.29$). The elastic band is
narrower than the plain FPCA band (half-width 0.76 vs 0.87) because alignment moves part
of the raw curve-to-curve variability from amplitude into the warping functions, leaving
less for the amplitude band to cover.

**Parameters** (`elastic_tolerance_band`)

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data` | `ndarray (n, m)` | -- | Observed data |
| `argvals` | `ndarray (m,)` | -- | Evaluation grid |
| `ncomp` | `int` | `3` | FPC components on aligned data |
| `nb` | `int` | `200` | Bootstrap replicates |
| `coverage` | `float` | `0.95` | Target coverage |
| `band_type` | `str` | `"simultaneous"` | `"pointwise"` or `"simultaneous"` |
| `max_iter` | `int` | `20` | Karcher-mean / alignment iterations |
| `seed` | `int` | `42` | Random seed |

---

## Phase tolerance bands

The `phase_tolerance_band` construction quantifies the *timing* variation directly, in
terms of the warping functions $\gamma$: how far ahead or behind a future curve's clock
may run relative to the aligned template. It returns a band on the warping functions
(`gamma_lower`, `gamma_center`, `gamma_upper`) rather than on the amplitude.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.tolerance import phase_tolerance_band
from fdars.alignment import karcher_mean

rng = np.random.default_rng(42)
t = np.linspace(0, 1, 50)
n = 40
X = np.empty((n, t.size))
for i in range(n):
    shift = rng.uniform(-0.08, 0.08)
    X[i] = np.sin(2 * np.pi * (t - shift)) + rng.normal(0, 0.05, t.size)

pb = phase_tolerance_band(X, t, ncomp=3, nb=200, coverage=0.95, seed=42)
lo, ce, up = (np.asarray(pb[k]) for k in ("gamma_lower", "gamma_center", "gamma_upper"))
inverted = lo > up
n_inverted = int(inverted.sum())
assert n_inverted > 0  # known upstream bug, sipemu/fdars#109 -- see warning below

# A transparent, if less principled, comparison: pointwise 2.5/97.5 percentiles of the
# ACTUAL Karcher warps used to align these curves (not a simultaneous band, but never
# inverted, unlike the construction above).
gammas = np.asarray(karcher_mean(X, t, max_iter=10)["gammas"])
q_lo, q_hi = np.quantile(gammas, [0.025, 0.975], axis=0)

f, ax = fig()
ax.plot(t, t, color="#6c757d", lw=1.0, ls="--", label="identity (no warp)")
ax.fill_between(t, q_lo, q_hi, color="#3f51b5", alpha=0.18,
                label="pointwise 95% of training warps (reference)")
ax.plot(t, lo, color="#dc3545", lw=1.4, ls=":", label="phase_tolerance_band gamma_lower")
ax.plot(t, up, color="#dc3545", lw=1.4, ls="-.", label="phase_tolerance_band gamma_upper")
ax.plot(t, ce, color="#198754", lw=2.0, label="center warp")
ax.scatter(t[inverted], ce[inverted], color="#dc3545", s=20, zorder=5,
           label=f"gamma_lower > gamma_upper ({n_inverted} of {t.size} points)")
ax.set(title="phase_tolerance_band's bounds cross at many grid points",
       xlabel="t", ylabel="γ(t)")
ax.legend(fontsize=7)
print(render(f))
print("FDARS_FENCE_OK")
```

!!! warning "`phase_tolerance_band` returns an invalid band on this data -- sipemu/fdars#109"
    `gamma_lower > gamma_upper` at 17 of the 50 grid points above (red markers), and the
    "band" contains **none** of the 40 training warps in full (0% simultaneous coverage;
    24% pointwise). This looks like an upstream bug in how the tangent-space band
    endpoints are mapped back through the exponential map: the two endpoints are not
    guaranteed to stay ordered. Track it at
    [sipemu/fdars#109](https://github.com/sipemu/fdars/issues/109). Until it is fixed,
    do not treat `phase_tolerance_band`'s output as a valid $(1-\alpha)$ band -- the blue
    pointwise-quantile band above (built directly from the Karcher warps, 77.5% of
    training warps fully inside) is an honest, if less principled, substitute.

---

## Joint amplitude + phase band

`elastic_tolerance_band_with_config` returns *both* an amplitude band and a phase band in
one call, so shape deviations and timing deviations can be bounded separately. The result
is a dictionary with `amplitude` and `phase` sub-dictionaries.

```python
from fdars.tolerance import elastic_tolerance_band_with_config

band_joint = elastic_tolerance_band_with_config(
    X, t, ncomp_amplitude=3, ncomp_phase=3, nb=200, coverage=0.95, seed=42)

amp = band_joint["amplitude"]   # keys: lower, center, upper, half_width
pha = band_joint["phase"]       # keys: gamma_lower, gamma_center, gamma_upper
```

Use the amplitude band to bound shape deviations and the phase band to bound timing
deviations -- a decomposition that a single amplitude-only band cannot provide.

---

## Elastic PCA tolerance region (fdasrvf `pcaTB`)

`elastic_pca_tolerance_region` ports `pcaTB` from the R package fdasrvf 2.6.0. It is not a
band over $t$ but a single region in score space:

1. Karcher alignment of the curves (default DP = fdasrvf 2.6.0's, `nbhd_dim=10` with the
   piecewise-linear edge cost; `warp_optim=` takes the keys of
   `karcher_mean_with_config`);
2. **joint** amplitude + phase FPCA of the aligned curves and their warps, with
   fdasrvf's augmentation coordinate at grid index $\mathrm{round}(m/2)$ and the
   phase/amplitude balance `balance_c` (default: chosen automatically, as fdasrsf
   `find_C`);
3. the multivariate normal tolerance region on the $n \times p$ scores $x_i$,

$$
\big\{x : (x - \bar x)^\top S^{-1} (x - \bar x) \le k\big\},
$$

where $S$ is the sample covariance and the factor $k$ (`tolerance_factor`, from
`mvnorm_tolerance_factor`) makes the ellipsoid contain at least a fraction `coverage` of
the score population with confidence $1-\alpha$ (pcaTB defaults: `ncomp=4`, `alpha=0.05`,
`coverage=0.99`).

The difference from `elastic_tolerance_band` is what is bounded. `elastic_tolerance_band`
aligns the curves and bands the **amplitude** only, pointwise or simultaneously over $t$:
how late a curve is does not matter once it has been aligned. The `pcaTB` region bounds
amplitude **and** phase together, so a curve with a typical shape but unusual timing falls
outside it. It constrains only the `ncomp` retained score directions: a deviation in a
direction the joint FPCA did not retain has a small score and is not detected.

`elastic_pca_tolerance_region_from_karcher(karcher, argvals, ...)` skips the alignment and
takes a `karcher_mean` result (or any dict with `mean`, `aligned_data`, `gammas`), e.g. to
reuse one alignment or to reproduce an fdasrvf `time_warping` run (with the same
`balance_c`). The returned `model` scores new curves without refitting: `project` (align to
the template, then joint scores), `project_aligned` (curves already aligned, with their
warps), `contains_curves`, `contains_scores` and `mahalanobis_sq`.

Below, a typical curve, a late curve with a typical shape, and a tall curve are tested
against the 99% `pcaTB` region (built from a `karcher_mean` result) and a 99% simultaneous
amplitude band. For the band check the new curves are first aligned to the Karcher mean,
because the band refers to aligned curves.

```python exec="1" source="above" result="text"
import numpy as np
from fdars.alignment import karcher_mean, elastic_align_pair
from fdars.tolerance import elastic_pca_tolerance_region_from_karcher, elastic_tolerance_band

rng = np.random.default_rng(42)
t = np.linspace(0, 1, 50)
def peak(shift=None, height=None):            # a Gaussian peak with random timing, height and level
    s = rng.uniform(-0.05, 0.05) if shift is None else shift
    h = rng.normal(1.0, 0.1) if height is None else height
    return h * np.exp(-0.5 * ((t - 0.5 - s) / 0.1) ** 2) + rng.normal(0, 0.05)

X = np.array([peak() for _ in range(40)])
km = karcher_mean(X, t)                        # alignment for the region and the new curves
region = elastic_pca_tolerance_region_from_karcher(km, t, ncomp=3, alpha=0.05, coverage=0.99, seed=42)
band = elastic_tolerance_band(X, t, ncomp=3, nb=200, coverage=0.99, band_type="simultaneous", seed=42)
k = region["tolerance_factor"]
print(f"k = {k:.2f} on {region['ncomp']} joint scores; largest training distance "
      f"{region['training_mahalanobis_sq'].max():.2f}")

new = {"typical": peak(), "late (shift 0.2)": peak(shift=0.2, height=1.0),
       "tall (height 1.5)": peak(shift=0.0, height=1.5)}
model = region["model"]
for name, curve in new.items():
    d2 = model.mahalanobis_sq(model.project(curve[None, :])[0])
    aligned = elastic_align_pair(km["mean"], curve, t)["f_aligned"]
    in_band = bool(np.all((aligned >= band["lower"]) & (aligned <= band["upper"])))
    print(f"{name:18s}: d2 = {d2:6.2f}  in pcaTB region: {d2 <= k!s:5}  in amplitude band: {in_band}")
print("FDARS_FENCE_OK")
```

All training curves lie well inside the region ($d^2 \le 5.60$ against $k = 17.79$). The
typical curve is inside both. The late curve has the shape of the training curves, so
after alignment it lies inside the amplitude band, but its warp is far from the training
warps and its $d^2 = 38.37$ puts it outside the region. The tall curve is outside both.
`project` re-aligns each curve to the template, so even for a training curve its scores
are close to, but not equal to, the training `scores`, which come from the Karcher
iteration's own warps; `project_aligned` with those warps reproduces them exactly.

### The tolerance factor

`mvnorm_tolerance_factor(n, p, alpha=0.05, coverage=0.99, method="km")` is the factor $k$
on its own, a port of `mvtol.region` from the R package tolerance 3.0.0. It depends only on
$(n, p, \alpha, P)$, not on the data. `method="km"` (default, as in the R package and
pcaTB) is the Krishnamoorthy–Mondal Monte Carlo estimate (`n_mc` draws, default 100000,
seeded by `seed`; the draws are fdars' own, so it agrees with R in distribution, and the
result does not depend on the thread count). The closed-form approximations `"am"`, `"gm"`,
`"hm"`, `"mhm"`, `"v11"` and `"hm_v11"` (R's `"HM.V11"`; `"mhm"` and `"hm_v11"` need
$n > p + 2$) match R to about $10^{-9}$.

```python exec="1" source="above" result="text"
from scipy.stats import chi2
from fdars.tolerance import mvnorm_tolerance_factor

p = 3
for n in (40, 400):
    row = {m: mvnorm_tolerance_factor(n, p, alpha=0.05, coverage=0.99, method=m)
           for m in ("km", "am", "gm", "hm", "mhm", "v11", "hm_v11")}
    print(f"n = {n:3d}: " + "  ".join(f"{m} {v:.2f}" for m, v in row.items()))
print(f"n -> inf: chi-square 0.99 quantile, {p} df = {chi2.ppf(0.99, p):.2f}")
print("FDARS_FENCE_OK")
```

For small samples $k$ is much larger than the chi-square quantile that would apply if the
mean and covariance were known, because it has to cover their estimation error; the
approximations differ most there (14.62 to 18.83 against 17.79 for KM at $n = 40$). As $n$
grows they agree and approach the chi-square limit 11.34.

---

## Where curves leave a band

A band answers *whether* a curve is inside. `band_exceedance_regions(data, argvals, lower,
upper, min_duration=0.0)` says *where* it is not: for every curve, the maximal intervals in
which it lies strictly above `upper` or below `lower`. Curve and band limits are treated as
piecewise linear in $t$, so each region has interpolated crossing points `start` / `end`
and a `duration`, plus its `side` (`"above"` / `"below"`), the largest deviation
`max_deviation` at `max_deviation_t` (also in band half-widths $(u - \ell)/2$,
`max_deviation_bandwidths`) and the exact `area` outside the band. Per curve the result
adds `any_exceedance`, `total_time_outside`, `total_area` and `max_deviation`; overall,
`n_flagged` and `n_with_regions`.

Two outputs answer different questions:

- `flagged` (outside the band at one or more grid points) is the band's own decision. For a
  sup-norm `conformal_prediction_band` it is exactly the conformal flag, so it inherits the
  band's calibration. `min_duration` does not change it.
- The regions are **descriptive**. `min_duration` drops regions shorter than the given
  length (in `argvals` units), to hide one-sample blips in a report without changing the
  decision.

It works with the `lower` / `upper` of every band on this page (for
`elastic_tolerance_band`, pass curves aligned to the Karcher mean). Elastic conformal
anomaly detection can attach the same regions to its flags, see
[Outlier Detection](outlier-detection.md#locating-the-anomaly-in-time), and partial-curve
conformal predictions have `prediction.exceedance_regions`, see
[Partial-Curve Conformal Prediction](../regression/partial-conformal.md#where-a-curve-leaves-the-band).

```python exec="1" source="above" result="text"
import numpy as np
from fdars.simulation import simulate
from fdars.tolerance import conformal_prediction_band, band_exceedance_regions

t = np.linspace(0, 1, 80)
X = np.asarray(simulate(60, t, n_basis=5, seed=1))
band = conformal_prediction_band(X, coverage=0.95, cal_fraction=0.25, seed=42)

new = np.asarray(simulate(3, t, n_basis=5, seed=2))
new[1, (t > 0.55) & (t < 0.8)] -= 6.0          # a sustained dip
new[2, 24] += 8.0                               # a one-sample spike at t = 0.30

for min_duration in (0.0, 0.05):
    ex = band_exceedance_regions(new, t, band["lower"], band["upper"], min_duration=min_duration)
    print(f"min_duration = {min_duration}: n_flagged = {ex['n_flagged']}, "
          f"n_with_regions = {ex['n_with_regions']}")
    for i, c in enumerate(ex["curves"]):
        for r in c["regions"]:
            print(f"  curve {i} {r['side']:5s} [{r['start']:.3f}, {r['end']:.3f}]  "
                  f"duration {r['duration']:.3f}  max deviation {r['max_deviation']:.2f} "
                  f"({r['max_deviation_bandwidths']:.2f} half-widths)  area {r['area']:.3f}")
        if c["flagged"] and not c["regions"]:
            print(f"  curve {i} flagged, no region left after the filter")
print("FDARS_FENCE_OK")
```

Curve 1 lies below the band on $[0.551, 0.802]$, by up to 0.57 half-widths. The spike
of curve 2 is outside for only 0.008 time units around $t = 0.30$; `min_duration = 0.05`
removes that region, but the curve stays flagged.

---

## Choosing a method

| Your goal | Recommended construction |
|---|---|
| General-purpose tolerance band | `fpca_tolerance_band` |
| No distributional assumptions | `conformal_prediction_band` |
| Data with timing differences | `elastic_tolerance_band` |
| Bound timing variation only | `phase_tolerance_band` |
| Separate amplitude + phase bounds | `elastic_tolerance_band_with_config` |
| One region over amplitude **and** phase (fdasrvf `pcaTB`) | `elastic_pca_tolerance_region` |
| Where a curve leaves a band | `band_exceedance_regions` |
| Count or proportion functional data | `exponential_family_tolerance_band` |
| Confidence band for the **mean** | `scb_mean_degras` |

!!! info "Tolerance band vs. confidence band"
    A **tolerance band** targets individual future curves (analogous to a prediction
    interval) and does not shrink with sample size. A **confidence band** targets the mean
    function (analogous to a confidence interval) and shrinks as $O(1/\sqrt n)$. Use a
    tolerance construction for the former and `scb_mean_degras` for the latter.

## See also

- [Equivalence testing](equivalence-testing.md) -- test whether two mean functions differ
  by no more than a margin, using functional TOST.
- [Covariance functions](covariance-functions.md) -- the covariance $C(s,t)$ underlying
  the FPCA construction.

## References

- Rathnayake, L. N. & Cuevas, E. (2016). Tolerance bands for functional data.
- Lei, J. & Wasserman, L. (2014). Distribution-free prediction bands for non-parametric
  regression. *JRSS-B*.
- Degras, D. (2011). Simultaneous confidence bands for nonparametric regression with
  functional data. *Statistica Sinica*.
- Krishnamoorthy, K. & Mondal, S. (2006). Improved tolerance factors for multivariate
  normal distributions. *Communications in Statistics -- Simulation and Computation*,
  35(2), 461--478. -- the KM factor of `mvnorm_tolerance_factor`.
- Young, D. S. (2010). tolerance: An R package for estimating tolerance intervals.
  *Journal of Statistical Software*, 36(5), 1--39. -- `mvtol.region`, ported by
  `mvnorm_tolerance_factor`.
- Tucker, J. D. *fdasrvf*: Elastic functional data analysis (R package, version 2.6.0;
  `pcaTB`, `jointFPCA`). -- ported by `elastic_pca_tolerance_region`.
