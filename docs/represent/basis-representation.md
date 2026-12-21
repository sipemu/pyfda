# Basis Representation

Representing functional data in a finite basis -- B-splines, Fourier, or P-splines -- converts a discrete set of evaluations into a compact coefficient vector. This enables smoothing, differentiation, integration, and dimensionality reduction, all while preserving the continuous nature of the underlying functions.


![Basis Representation — concept diagram](../assets/diagrams/basis-representation.svg){ .fdars-diagram }

## When to use basis representations

- **Smoothing noisy data** -- P-spline penalties remove high-frequency noise while preserving shape.
- **Dimension reduction** -- a curve with 500 grid points can be faithfully captured by 15-20 basis coefficients.
- **Derivative computation** -- analytic derivatives come for free from the basis expansion.
- **Regularization** -- roughness penalties in the basis domain prevent overfitting in regression.

A basis representation writes each curve as a finite linear combination of $K$ fixed basis functions $\phi_j$,

$$
X(t) \;\approx\; \sum_{j=1}^{K} c_j\,\phi_j(t),
$$

so the entire curve is compressed into the coefficient vector $\mathbf c = (c_1, \ldots, c_K)$. For discretized data observed at grid points with design matrix $B_{ij} = \phi_j(t_i)$, the unpenalized coefficients are the ordinary least-squares solution

$$
\hat{\mathbf c} \;=\; \arg\min_{\mathbf c}\, \lVert \mathbf y - B\mathbf c \rVert^2 \;=\; (B^\top B)^{-1} B^\top \mathbf y .
$$

The core trade-off is resolution versus compression: too few basis functions oversmooth and miss features, too many reproduce noise. The figure below projects one curve onto B-spline bases of increasing size and reconstructs it -- the fit sharpens as the basis grows.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate
from fdars.basis import fdata_to_basis_1d, basis_to_fdata_1d

t = np.linspace(0, 1, 200)
X = np.asarray(simulate(n=1, argvals=t, n_basis=8, efun_type="fourier", seed=3))

f, ax = fig()
errs = []
actuals = []
for nb in (4, 8, 20):
    c, actual = fdata_to_basis_1d(X, t, n_basis=nb, basis_type="bspline")
    rec = np.asarray(basis_to_fdata_1d(c, t, n_basis=actual, basis_type="bspline"))
    ax.plot(t, rec[0], lw=1.8, label=f"n_basis = {actual}")
    errs.append(float(np.sqrt(np.mean((rec[0] - X[0]) ** 2))))
    actuals.append(int(actual))
ax.plot(t, X[0], color="k", lw=2.4, ls=":", alpha=0.9, zorder=5,
        label="target curve")
ax.set(title="B-spline reconstruction at increasing basis size",
       xlabel="t", ylabel="X(t)")
ax.legend()
print(render(f))
assert actuals[0] == 6, f"request n_basis=4 should return actual=6, got {actuals[0]}"
assert errs[0] > errs[1] > errs[2], f"RMSE should strictly decrease as basis grows, got {errs}"
print(f"<p>actual n_basis: {actuals}; reconstruction RMSE: {[round(e, 4) for e in errs]}</p>")
print("FDARS_FENCE_OK")
```

The smallest basis in the legend has 6 functions (a request of `n_basis=4` returns 6 -- B-spline counts are rounded up to the nearest valid size) and is a smooth caricature that misses the finer wiggles of the target (black dotted); by 20 it is visually indistinguishable from the target. This illustrates the resolution-versus-compression trade-off: more coefficients buy fidelity at the cost of a larger representation.

## B-spline vs Fourier basis

| Property | B-spline | Fourier |
|----------|----------|---------|
| Support | Local (compact) | Global |
| Best for | Non-periodic data, local features | Periodic / seasonal data |
| Boundary behavior | Handles edges naturally | Assumes periodicity |
| Derivative stability | Excellent | Excellent |
| Basis count rule of thumb | ~1 per interior knot + order | Odd recommended ($2k + 1$: constant + matched sine/cosine pairs) |

### When the basis matters: a non-periodic signal

The choice really bites when the signal is *non-periodic with local features*. Consider a curve built from a polynomial trend, a narrow Gaussian bump, and a one-sided sharp edge -- exactly the kind of structure a global sinusoidal basis struggles with. Selecting the number of basis functions by GCV for each family and reconstructing the smooth signal (here the sample mean of a noisy ensemble) shows the B-spline winning by a wide margin, while the Fourier fit rings around the bump and the edge (a Gibbs phenomenon).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.basis import basis_nbasis_cv, fdata_to_basis_1d, basis_to_fdata_1d

rng = np.random.default_rng(123)
t = np.linspace(0, 1, 120)

def complex_signal(t):
    trend = 2 * t ** 2 - t
    bump = 0.8 * np.exp(-((t - 0.3) ** 2) / (2 * 0.05 ** 2))   # localized feature
    sharp = 0.5 * np.sqrt(np.maximum(0.0, t - 0.7))            # sharp edge
    return trend + bump + sharp

true = complex_signal(t)
X = np.array([true + 0.15 * rng.standard_normal(t.size)
              for _ in range(30)])

# GCV-select the basis count for each family (over the noisy ensemble).
cb = basis_nbasis_cv(X, t, nbasis_min=5, nbasis_max=25, basis_type="bspline")
cf = basis_nbasis_cv(X, t, nbasis_min=5, nbasis_max=25, basis_type="fourier")
nb, nf = int(cb["optimal_nbasis"]), int(cf["optimal_nbasis"])

# Reconstruct the smooth sample mean at each family's optimum. Projecting the
# smooth target (rather than a single noisy realization) isolates the basis's
# approximation error from the observation noise.
mean = X.mean(axis=0, keepdims=True)
cbc, ab = fdata_to_basis_1d(mean, t, n_basis=nb, basis_type="bspline")
recb = np.asarray(basis_to_fdata_1d(cbc, t, n_basis=ab, basis_type="bspline"))
cfc, af = fdata_to_basis_1d(mean, t, n_basis=nf, basis_type="fourier")
recf = np.asarray(basis_to_fdata_1d(cfc, t, n_basis=af, basis_type="fourier"))

f, (a0, a1) = fig(1, 2, figsize=(11, 3.9))
a0.plot(np.asarray(cb["nbasis_range"]), np.asarray(cb["scores"]), "o-",
        color="#3f51b5", label=f"B-spline (min GCV {min(cb['scores']):.3f})")
a0.plot(np.asarray(cf["nbasis_range"]), np.asarray(cf["scores"]), "s-",
        color="#e8710a", label=f"Fourier (min GCV {min(cf['scores']):.3f})")
a0.set(title="GCV vs basis count (lower is better)",
       xlabel="number of basis functions", ylabel="GCV score")
a0.legend()

a1.plot(t, true, color="#6c757d", lw=2, ls="--", label="true signal")
a1.plot(t, recb[0], color="#3f51b5", lw=1.8, label=f"B-spline (K={ab})")
a1.plot(t, recf[0], color="#e8710a", lw=1.8, label=f"Fourier (K={af})")
a1.set(title="B-spline captures the bump; Fourier rings",
       xlabel="t", ylabel="X(t)")
a1.legend()
print(render(f))
assert min(cb["scores"]) < min(cf["scores"]), "B-spline should reach lower GCV on this signal"
rmse_b = float(np.sqrt(np.mean((recb[0] - true) ** 2)))
rmse_f = float(np.sqrt(np.mean((recf[0] - true) ** 2)))
assert rmse_b < rmse_f, "B-spline reconstruction should track the true signal more closely"
print(f"<p>min GCV: B-spline {min(cb['scores']):.4f}, Fourier {min(cf['scores']):.4f}; "
      f"reconstruction RMSE: B-spline {rmse_b:.4f}, Fourier {rmse_f:.4f}</p>")
print("FDARS_FENCE_OK")
```

For this signal the B-spline optimum reaches a markedly lower GCV than the Fourier optimum, and its reconstruction tracks the bump and the edge closely while the Fourier fit oscillates around them -- confirming the rule of thumb that local, non-periodic features call for a locally supported basis. (The Fourier oscillation around the bump and edge is the expected Gibbs phenomenon for a global sinusoidal basis on non-periodic data, not a numerical defect.)

!!! note "Basis-count selection vs. penalised smoothing"
    `basis_nbasis_cv` selects the basis *dimension* with **no roughness penalty** by
    default (`lambda_=0`): the number of basis functions *is* the smoothing control, so its
    GCV/AIC/BIC curve has a genuine interior minimum. (Applying a positive `lambda_` here
    would saturate the effective degrees of freedom and flatten the curve toward the
    largest `n_basis`.) When you instead want to fix the basis count and tune smoothness
    continuously, use **P-splines** (`pspline_fit_gcv`, below), whose roughness penalty
    selects smoothness directly.

## Quick start: project and reconstruct

```python
import numpy as np
from fdars import Fdata
from fdars.basis import fdata_to_basis_1d, basis_to_fdata_1d

# Simulate some data
argvals = np.linspace(0, 1, 200)
data = np.column_stack([np.sin(2 * np.pi * argvals) + 0.2 * np.random.randn(200)
                        for _ in range(30)]).T  # shape (30, 200)
fd = Fdata(data, argvals=argvals)

# Project onto a B-spline basis with 15 functions
coeffs, actual_nbasis = fdata_to_basis_1d(fd.data, fd.argvals, n_basis=15,
                                           basis_type="bspline")
print(f"Coefficients shape: {coeffs.shape}")   # (30, 15)
print(f"Actual n_basis used: {actual_nbasis}")

# Reconstruct back to the evaluation grid
reconstructed = basis_to_fdata_1d(coeffs, fd.argvals, n_basis=actual_nbasis,
                                   basis_type="bspline")
print(f"Reconstructed shape: {reconstructed.shape}")  # (30, 200)
```

### Fourier basis for periodic data

```python
# Periodic data: use Fourier basis
argvals_p = np.linspace(0, 2 * np.pi, 200)
periodic_data = np.column_stack([
    np.sin(argvals_p) + 0.5 * np.cos(3 * argvals_p) + 0.15 * np.random.randn(200)
    for _ in range(30)
]).T
fd_p = Fdata(periodic_data, argvals=argvals_p)

coeffs_f, nbasis_f = fdata_to_basis_1d(fd_p.data, fd_p.argvals, n_basis=11,
                                         basis_type="fourier")
reconstructed_f = basis_to_fdata_1d(coeffs_f, fd_p.argvals, n_basis=nbasis_f,
                                     basis_type="fourier")
```

## Constant basis

The **constant basis** is the simplest possible basis: a single function $\phi_1(t) = 1$ that is one everywhere on the domain. Its basis matrix is an $m \times 1$ all-ones vector, so projection onto it computes the curve mean and reconstruction gives the constant mean surface.

Use cases include:

- **Intercept column** in a functional regression design matrix (the "level" component in a model $X(t) = c_0 \cdot 1 + \sum_{j>0} c_j \phi_j(t)$).
- **Mean-correction reference** -- subtract the constant-basis projection before applying depth or alignment methods to remove the global offset.
- **Sanity check** -- if a functional method is tested against the constant basis, its output should collapse to a scalar (the projected coefficient equals the observed mean).

```python
from fdars.basis import constant_basis
```

The function takes a single argument -- the evaluation grid -- and returns a 1-D array of ones with the same length.

```python exec="1" html="1" source="above"
import numpy as np
from fdars.basis import constant_basis

t = np.linspace(0, 1, 50)
phi = np.asarray(constant_basis(t))

print(f"Shape:   {phi.shape}")       # (50,)
print(f"All ones: {np.all(phi == 1.0)}  FDARS_FENCE_OK")
```

| Parameter | Description |
|-----------|-------------|
| `argvals` | Evaluation grid, length m |

| Return | Description |
|--------|-------------|
| `ndarray (m,)` | All-ones float64 array |

!!! note "One function, one coefficient"
    Because the constant basis has exactly one function, `fdata_to_basis_1d` with `n_basis=1` and any basis type does NOT produce the constant basis — it produces the first B-spline or Fourier function. Use `constant_basis` directly when you need the intercept vector.

---

## Evaluating basis matrices directly

For advanced use (e.g., building your own penalty matrices), you can evaluate the raw basis matrix.

### B-spline basis

```python
from fdars.basis import bspline_basis

argvals = np.linspace(0, 1, 100)
B = bspline_basis(argvals, nknots=10, order=4)
print(B.shape)  # (100, 14) -- nknots + order = 14 basis functions
```

| Parameter | Description |
|-----------|-------------|
| `argvals` | Evaluation points |
| `nknots` | Number of equally spaced interior knots |
| `order` | Spline order: 4 = cubic (default), 3 = quadratic |

### Fourier basis

```python
from fdars.basis import fourier_basis

argvals = np.linspace(0, 2 * np.pi, 100)
F = fourier_basis(argvals, n_basis=11)
print(F.shape)  # (100, 11)
```

The Fourier basis consists of $1, \sin(\omega t), \cos(\omega t), \sin(2\omega t), \cos(2\omega t), \ldots$ where $\omega = 2\pi / T$ and $T$ is the period (range of `argvals`).

The two basis families look very different: B-splines are local bumps with compact support, while Fourier functions are global sinusoids. This is why B-splines excel at local features and Fourier at periodic signals.

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render
from fdars.basis import bspline_basis, fourier_basis

f, (a0, a1) = fig(1, 2, figsize=(10, 3.8))

tb = np.linspace(0, 1, 200)
B = np.asarray(bspline_basis(tb, nknots=6, order=4))
a0.plot(tb, B, lw=1.4)
a0.set(title=f"B-spline basis ({B.shape[1]} local functions)",
       xlabel="t", ylabel="$B_j(t)$")

tf = np.linspace(0, 2 * np.pi, 200)
F = np.asarray(fourier_basis(tf, n_basis=7))
a1.plot(tf, F, lw=1.4)
a1.set(title="Fourier basis (7 global functions)",
       xlabel="t", ylabel="$F_j(t)$")
print(render(f))
assert B.shape[1] == 6 + 4, f"nknots + order basis functions expected, got {B.shape[1]}"
assert F.shape[1] == 7, f"fourier_basis(n_basis=7) should return 7 columns, got {F.shape[1]}"
print("FDARS_FENCE_OK")
```

Each B-spline (left) is a localized bump that is non-zero only over a short sub-interval, so changing one coefficient perturbs the fit locally. The Fourier functions (right) are global sinusoids of increasing frequency spanning the whole domain, so each coefficient affects the fit everywhere -- which is why B-splines suit local features and Fourier suits periodic signals.

!!! info "Fourier n_basis"
    `n_basis` is accepted as given, even values included -- `fourier_basis(t, 10)` returns exactly 10 columns, it is not rounded up. An odd count ($2k+1$: the constant function plus $k$ matched sine/cosine pairs) is still recommended so every sine has its cosine partner; an even count's last harmonic has only the sine (or only the cosine) term.

## P-spline smoothing

P-splines combine a rich B-spline basis with a discrete roughness penalty on the coefficients. The penalty parameter $\lambda$ controls the trade-off between fit and smoothness.

$$
\hat{\mathbf{c}} = \arg\min_{\mathbf{c}} \left\| \mathbf{y} - B\mathbf{c} \right\|^2 + \lambda \left\| D^d \mathbf{c} \right\|^2
$$

where $B$ is the B-spline basis matrix, $D^d$ is the $d$-th order difference matrix, and $\lambda \ge 0$.

### Fixed lambda

```python
from fdars.basis import pspline_fit_1d

result = pspline_fit_1d(fd.data, fd.argvals, n_basis=25, lambda_=1e-2, order=2)

print(result.keys())
# dict_keys(['fitted', 'coefficients', 'edf', 'rss', 'gcv', 'aic', 'bic'])
```

| Key | Description |
|-----|-------------|
| `fitted` | Smoothed curves, shape (n, m) |
| `coefficients` | B-spline coefficients, shape (n, n_basis) |
| `edf` | Effective degrees of freedom |
| `rss` | Residual sum of squares |
| `gcv` | Generalized cross-validation score |
| `aic` | Akaike information criterion |
| `bic` | Bayesian information criterion |

### Automatic lambda via GCV

When you do not know the right smoothing level, let GCV choose:

```python
from fdars.basis import pspline_fit_gcv

result = pspline_fit_gcv(fd.data, fd.argvals, n_basis=25, order=2)
print(f"GCV score: {result['gcv']:.6f}")
print(f"Effective degrees of freedom: {result['edf']:.1f}")
```

!!! tip "Choosing n_basis for P-splines"
    With P-splines the exact number of basis functions matters less because the penalty controls smoothness. A safe rule is to use a generous basis (e.g., 20-40 functions for 100-500 grid points) and rely on $\lambda$ to prevent overfitting.

### Comparing smoothing levels

The penalty $\lambda$ interpolates between an unpenalized (wiggly) B-spline fit and a nearly-linear fit. Sweeping it over several orders of magnitude on a noisy sinusoid shows the effect directly, with the effective degrees of freedom shrinking as $\lambda$ grows.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.basis import pspline_fit_1d

rng = np.random.default_rng(11)
t = np.linspace(0, 1, 120)
true = np.sin(2 * np.pi * t) + 0.5 * np.sin(4 * np.pi * t)
X = np.array([true + 0.3 * rng.standard_normal(t.size) for _ in range(30)])

lambdas = [1e-4, 1e-2, 1.0, 1e2]
f, axes = fig(1, 4, figsize=(14, 3.4), sharey=True)
edfs = []
rmses = []
for ax, lam in zip(axes, lambdas):
    res = pspline_fit_1d(X, t, n_basis=25, lambda_=lam, order=2)
    fitted = np.asarray(res["fitted"])[0]
    ax.plot(t, X[0], ".", ms=2, alpha=0.35, color="#6c757d", label="raw")
    ax.plot(t, fitted, color="#dc3545", lw=2,
            label=f"edf={res['edf']:.1f}")
    ax.set(title=f"$\\lambda$ = {lam:.0e}", xlabel="t")
    ax.legend(fontsize=8)
    edfs.append(float(res["edf"]))
    rmses.append(float(np.sqrt(np.mean((fitted - true) ** 2))))
axes[0].set_ylabel("X(t)")
print(render(f))
assert edfs == sorted(edfs, reverse=True), f"edf should fall monotonically as lambda grows, got {edfs}"
best = int(np.argmin(rmses))
assert lambdas[best] == 1.0, f"lambda=1 should give the lowest RMSE vs the true signal, got best={lambdas[best]} ({rmses})"
print(f"<p>edf by lambda: {[round(e, 1) for e in edfs]}; RMSE vs true signal: {[round(r, 4) for r in rmses]}</p>")
print("FDARS_FENCE_OK")
```

As $\lambda$ increases from left to right the fitted curve (red) chases less of the noise and the effective degrees of freedom in each legend fall accordingly. The $\lambda = 1$ panel strikes the balance -- tracking the true sinusoid without chasing the scatter -- while $\lambda=10^{-4}$ and $10^{-2}$ still interpolate most of the noise (edf close to the 25-function basis) and $\lambda=10^2$ is oversmoothed (edf 4.4).

## Automatic basis selection

`select_basis_auto_1d` jointly selects:

1. **Basis type** -- B-spline or Fourier (optionally using an FFT-based seasonality hint).
2. **Number of basis functions** -- optimizing GCV, AIC, or BIC.
3. **P-spline penalty** -- when using B-splines.

```python
from fdars.basis import select_basis_auto_1d

selections = select_basis_auto_1d(fd.data, fd.argvals, criterion="gcv")

# Each element corresponds to one curve
for i, sel in enumerate(selections[:3]):
    print(f"Curve {i}: basis={sel['basis_type']}, nbasis={sel['nbasis']}, "
          f"score={sel['score']:.4f}, seasonal={sel['seasonal_detected']}")
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `criterion` | `"gcv"` | `"gcv"`, `"aic"`, or `"bic"` |
| `nbasis_min` | 0 (auto) | Lower bound for basis count search |
| `nbasis_max` | 0 (auto) | Upper bound for basis count search |
| `lambda_pspline` | -1.0 (auto) | P-spline penalty; negative triggers GCV selection |
| `use_seasonal_hint` | `True` | Use FFT to detect periodicity and prefer Fourier |

Each element of the returned list is a dict with:

| Key | Description |
|-----|-------------|
| `basis_type` | `"bspline"` or `"fourier"` |
| `nbasis` | Optimal number of basis functions |
| `score` | Information criterion score |
| `coefficients` | Basis coefficients for this curve |
| `fitted` | Fitted values for this curve |
| `edf` | Effective degrees of freedom |
| `seasonal_detected` | Whether the FFT hint detected periodicity |
| `lambda_val` | Selected P-spline penalty (if B-spline) |

## Cross-validated basis count

When you want to fix the basis type and only search over the number of basis functions:

```python
from fdars.basis import basis_nbasis_cv

cv_result = basis_nbasis_cv(
    fd.data, fd.argvals,
    nbasis_min=4,
    nbasis_max=30,
    basis_type="bspline",
    criterion="gcv",
    n_folds=5,
)

print(f"Optimal n_basis: {cv_result['optimal_nbasis']}")
print(f"Criterion used:  {cv_result['criterion']}")
```

### Plotting the CV curve

```python
import matplotlib.pyplot as plt

nbasis_range = cv_result["nbasis_range"]
scores = cv_result["scores"]

plt.figure(figsize=(7, 4))
plt.plot(nbasis_range, scores, "o-", color="steelblue")
plt.axvline(cv_result["optimal_nbasis"], ls="--", color="coral",
            label=f"Optimal = {cv_result['optimal_nbasis']}")
plt.xlabel("Number of basis functions")
plt.ylabel(f"{cv_result['criterion'].upper()} score")
plt.title("Basis count selection")
plt.legend()
plt.tight_layout()
plt.show()
```

## Information criteria reference

| Criterion | Formula | Tends to select |
|-----------|---------|-----------------|
| GCV | $\displaystyle\frac{n^{-1}\,\text{RSS}}{(1 - \text{edf}/n)^2}$ | Moderate smoothness |
| AIC | $n\log(\text{RSS}/n) + 2\,\text{edf}$ | Slightly more complex models |
| BIC | $n\log(\text{RSS}/n) + \log(n)\,\text{edf}$ | Simpler (sparser) models |

!!! note "GCV vs CV"
    GCV is a leave-one-out cross-validation approximation that avoids refitting. For small samples, explicit $k$-fold CV (set `criterion="cv"` in `basis_nbasis_cv`) may be more reliable.

## Comparing the smoothing approaches

The three routes -- a fixed basis, a CV-selected basis count, and a P-spline with GCV-selected penalty -- can be run side by side. On noisy sinusoidal data, the CV-optimal basis and the P-spline both recover the underlying signal closely, while a too-small fixed basis oversmooths. The two plain-basis routes reconstruct the smooth sample mean (isolating approximation error from noise), while the P-spline denoises a single raw curve directly.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.basis import (fdata_to_basis_1d, basis_to_fdata_1d,
                         basis_nbasis_cv, pspline_fit_gcv)

rng = np.random.default_rng(7)
t = np.linspace(0, 1, 150)
true = np.sin(2 * np.pi * t) + 0.5 * np.sin(4 * np.pi * t)
X = np.array([true + 0.3 * rng.standard_normal(t.size) for _ in range(30)])
mean = X.mean(axis=0, keepdims=True)   # smooth target for the plain-basis routes

# 1. Fixed small B-spline basis -- reconstructing the smooth mean.
c5, n5 = fdata_to_basis_1d(mean, t, n_basis=5, basis_type="bspline")
fix = np.asarray(basis_to_fdata_1d(c5, t, n_basis=n5, basis_type="bspline"))

# 2. CV-selected B-spline basis count.
cv = basis_nbasis_cv(X, t, nbasis_min=5, nbasis_max=21, basis_type="bspline")
kcv = int(cv["optimal_nbasis"])
ccv, ncv = fdata_to_basis_1d(mean, t, n_basis=kcv, basis_type="bspline")
cvfit = np.asarray(basis_to_fdata_1d(ccv, t, n_basis=ncv, basis_type="bspline"))

# 3. P-spline with GCV-selected lambda -- denoising a single raw curve.
ps = pspline_fit_gcv(X[:1], t, n_basis=25, order=2)
psfit = np.asarray(ps["fitted"])

f, ax = fig()
ax.plot(t, X[0], ".", ms=2, alpha=0.3, color="#6c757d", label="observed")
ax.plot(t, true, color="k", lw=1.6, ls="--", label="true signal")
ax.plot(t, fix[0], color="#0dcaf0", lw=1.8, label=f"fixed B-spline (K={n5})")
ax.plot(t, cvfit[0], color="#198754", lw=1.6, label=f"CV B-spline (K={ncv})")
ax.plot(t, psfit[0], color="#6f42c1", lw=1.6, label="P-spline (GCV λ)")
ax.set(title="Fixed vs CV-selected basis vs P-spline", xlabel="t", ylabel="X(t)")
ax.legend(fontsize=8)
print(render(f))
rmse = lambda a: float(np.sqrt(np.mean((a - true) ** 2)))
rmse_fix, rmse_cv, rmse_ps = rmse(fix[0]), rmse(cvfit[0]), rmse(psfit[0])
assert rmse_cv < rmse_fix and rmse_ps < rmse_fix, (
    f"CV B-spline and P-spline should both beat the too-small fixed basis, got {rmse_fix, rmse_cv, rmse_ps}"
)
print(f"<p>RMSE vs true signal: fixed (K={n5}) {rmse_fix:.4f}, CV (K={ncv}) {rmse_cv:.4f}, P-spline {rmse_ps:.4f}</p>")
print("FDARS_FENCE_OK")
```

The CV-selected B-spline (green) and the GCV P-spline (purple) both hug the dashed true signal, whereas the small fixed basis (cyan) visibly oversmooths and misses the second harmonic. This is the practical payoff of letting a criterion choose the complexity rather than fixing it too low.

## Wavelet decomposition

B-splines and Fourier functions are smooth and global, so a sharp, local feature needs many of them. The **discrete wavelet transform** (DWT) instead represents a signal by coefficients that are localised in both time and scale: a jump or a short burst affects only a few coefficients at each level. `fdars.basis` provides the orthogonal Daubechies DWT used by the [wavelet regression](../regression/peer-wavelet-regression.md#wavelet-domain-regression) estimators.

| Function | Returns |
|---|---|
| `wavelet_decompose(signal, wavelet="db4", mode="periodic", level=None)` | `{"approx", "details", "levels", "signal_len", "wavelet", "mode", "coeffs"}` |
| `wavelet_decompose_matrix(data, ...)` | one such dict per row of an `(n, m)` matrix |
| `wavelet_reconstruct(coeffs, approx=None, details=None)` | the signal, optionally from modified bands |
| `wavelet_max_level(signal_len, wavelet="db4")` | the deepest useful level |

- `wavelet` is `"haar"` (= `"db1"`) or `"db2"` … `"db10"`; longer filters give smoother wavelets.
- `mode` handles the ends: `"periodic"` wraps the signal around; `"symmetric"` mirrors it at each end.
- `level=None` uses the deepest useful level, $\lfloor \log_2(n / (L - 1)) \rfloor$ for a filter of length $L$ ($\lfloor \log_2 n \rfloor$ for Haar).
- `details` is ordered **finest first**: `details[0]` is level 1, the highest frequencies.
- `coeffs` is an opaque handle for `wavelet_reconstruct`. Without replacements it inverts the transform to rounding error. Pass modified `approx` or `details` arrays of the same lengths to rebuild a filtered signal; the handle itself is never changed.

The classic use is **denoising** (Donoho & Johnstone 1994). Estimate the noise level from the finest details, shrink every detail coefficient towards zero by the universal threshold $\hat\sigma\sqrt{2\log n}$, and invert:

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.basis import wavelet_decompose, wavelet_reconstruct, wavelet_max_level

rng = np.random.default_rng(11)
n = 128
t = np.arange(n) / n
signal = np.sin(4 * np.pi * t) + np.where((t > 0.6) & (t < 0.7), 1.5, 0.0)   # smooth wave + a block
noisy = signal + 0.25 * rng.standard_normal(n)

dec = wavelet_decompose(noisy, wavelet="db4")           # deepest useful level
sigma = np.median(np.abs(dec["details"][0])) / 0.6745   # noise level from the finest details
thr = sigma * np.sqrt(2 * np.log(n))                    # universal threshold
soft = lambda d: np.sign(d) * np.maximum(np.abs(d) - thr, 0.0)
denoised = wavelet_reconstruct(dec["coeffs"], details=[soft(d) for d in dec["details"]])

f, ax = fig(figsize=(8, 3.4))
ax.plot(t, noisy, color="#6c757d", lw=0.9, alpha=0.6, label="noisy")
ax.plot(t, signal, color="#1a1a2e", lw=2.0, ls="--", label="true signal")
ax.plot(t, denoised, color="#198754", lw=2.2, label="db4, soft-thresholded details")
ax.set(title="Wavelet denoising by soft thresholding", xlabel="t")
ax.legend(fontsize=8.5)
print(render(f))
rmse = lambda a: np.sqrt(np.mean((a - signal) ** 2))
kept = sum(int(np.count_nonzero(soft(d))) for d in dec["details"])
print(f"<p>levels: {dec['levels']} (max for n={n}: {wavelet_max_level(n, 'db4')}); band lengths: approx "
      f"{len(dec['approx'])}, details {[len(d) for d in dec['details']]}; "
      f"exact inverse: {np.allclose(wavelet_reconstruct(dec['coeffs']), noisy)}; "
      f"detail coefficients kept: {kept} of {sum(len(d) for d in dec['details'])}; "
      f"RMSE noisy {rmse(noisy):.3f} → denoised {rmse(denoised):.3f}</p>")
print("FDARS_FENCE_OK")
```

Soft thresholding sets all but a handful of the 120 detail coefficients to zero. The reconstruction removes most of the noise in the smooth parts and keeps the block, with its edges somewhat rounded by the db4 filter; `"haar"` keeps jumps sharper at the cost of a blocky smooth part.

## Recommendations

| Situation | Recommended approach |
|-----------|----------------------|
| Periodic data | Fourier basis with GCV-selected `n_basis` |
| Non-periodic data with local features | B-spline basis with GCV-selected `n_basis` |
| Heavy noise | P-splines with automatic $\lambda$ (`pspline_fit_gcv`) |
| Fast processing | Fixed basis type and count (`fdata_to_basis_1d`) |
| Don't know the family | `select_basis_auto_1d` (chooses type + count) |
| Robust selection | `basis_nbasis_cv` with `criterion="cv"` and `n_folds` |
| Jumps, bursts or other local features | Wavelet decomposition (`wavelet_decompose`) with thresholding |

## API summary

| Function | Description |
|----------|-------------|
| `fdata_to_basis_1d(data, argvals, n_basis, basis_type)` | Project curves onto a basis |
| `basis_to_fdata_1d(coeffs, argvals, n_basis, basis_type)` | Reconstruct curves from coefficients |
| `bspline_basis(argvals, nknots, order)` | Evaluate raw B-spline basis matrix |
| `fourier_basis(argvals, n_basis)` | Evaluate raw Fourier basis matrix |
| `pspline_fit_1d(data, argvals, n_basis, lambda_, order)` | P-spline fit with fixed $\lambda$ |
| `pspline_fit_gcv(data, argvals, n_basis, order)` | P-spline fit with GCV-selected $\lambda$ |
| `select_basis_auto_1d(data, argvals, ...)` | Automatic basis type + count selection |
| `basis_nbasis_cv(data, argvals, ...)` | Cross-validated basis count selection |
| `smooth_basis_gcv(data, argvals, n_basis, ...)` | Basis smoothing with GCV penalty selection |
| `constant_basis(argvals)` | Constant (intercept) basis — all-ones vector |
| `wavelet_decompose(signal, wavelet, mode, level)` | Multi-level discrete wavelet transform of one signal |
| `wavelet_decompose_matrix(data, wavelet, mode, level)` | Wavelet transform of every row of a matrix |
| `wavelet_reconstruct(coeffs, approx=None, details=None)` | Inverse wavelet transform, optionally from modified bands |
| `wavelet_max_level(signal_len, wavelet)` | Deepest useful decomposition level |

All functions are imported from `fdars.basis`.

## References

- Ramsay, J.O., Silverman, B.W. (2005). *Functional Data Analysis*, 2nd ed. Springer.
- Eilers, P.H.C., Marx, B.D. (1996). *Flexible smoothing with B-splines and penalties.* Statistical Science 11(2), 89-121.
- de Boor, C. (1978). *A Practical Guide to Splines.* Springer.
- Daubechies, I. (1992). *Ten Lectures on Wavelets.* SIAM.
- Donoho, D.L., Johnstone, I.M. (1994). *Ideal spatial adaptation by wavelet shrinkage.* Biometrika 81(3), 425-455.
- Craven, P., Wahba, G. (1979). *Smoothing noisy data with spline functions: estimating the correct degree of smoothing by the method of generalized cross-validation.* Numerische Mathematik 31(4), 377-403.
