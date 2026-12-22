# TSRVF: Linearized Elastic Analysis

Elastic alignment lives on a curved manifold: the space of functions modulo warping is not a vector space, so ordinary sums, means, and PCA do not apply directly. The **Transported Square-Root Velocity Function (TSRVF)** representation solves this by parallel-transporting every curve's SRVF to a single reference point -- the Karcher mean -- so that the resulting tangent vectors live in a common linear (Euclidean) space. Once curves are represented as TSRVF tangent vectors, standard linear statistics -- means, covariances, principal components -- become valid again.

The figure below shows a phase-varying sample, its SRSF representation (where the elastic metric becomes the $L^2$ metric), and the mean SRSF recovered by the TSRVF procedure.


![TSRVF: Linearized Elastic Analysis — concept diagram](../assets/diagrams/tsrvf.svg){ .fdars-diagram }

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render
from fdars.alignment import tsrvf_transform, srsf_transform

rng = np.random.default_rng(4)
n, m = 16, 120
t = np.linspace(0, 1, m)
base = np.sin(2 * np.pi * t) + 0.5 * np.sin(4 * np.pi * t)

# Phase-varying sample: compose the base with random monotone warps
data = np.zeros((n, m))
for i in range(n):
    warp = t ** rng.uniform(0.7, 1.5)
    warp = (warp - warp.min()) / np.ptp(warp)
    data[i] = np.interp(t, warp, base)

res = tsrvf_transform(data, t, max_iter=20, tol=1e-4)
mean_srsf = np.asarray(res["mean_srsf"])
q = np.array([srsf_transform(data[i], t) for i in range(n)])

f, (a1, a2) = fig(ncols=2, figsize=(9.5, 4.0))
a1.plot(t, data.T, color="#3f51b5", lw=1, alpha=0.5)
a1.set(title="Phase-varying curves $f_i$", xlabel="t", ylabel="f(t)")

a2.plot(t, q.T, color="#6f42c1", lw=1, alpha=0.35)
a2.plot(t, mean_srsf, color="#e8710a", lw=2.6, label="mean SRSF $\\mu_q$")
a2.set(title="SRSF representation", xlabel="t", ylabel="q(t)")
a2.legend(fontsize=8)
print(render(f))
print("FDARS_FENCE_OK")
```

On the left the raw curves are spread by phase; on the right their SRSFs (thin purple) still differ by warping, but the orange mean SRSF $\mu_q$ recovered by the TSRVF procedure is a clean, un-blurred central shape. That $\mu_q$ is the base point every curve gets transported to -- the origin of the tangent space in which linear statistics become valid.

---

## How it works (intuition)

After elastic alignment the curve *shapes* live on a curved surface -- the quotient manifold $\mathcal{F}/\Gamma$. Ordinary statistics assumes flat, Euclidean data, so applying PCA or regression directly distorts the geometry. The TSRVF fixes this by projecting each curve onto a flat tangent plane at the mean shape -- like laying a flat map tangent to the globe at a single point. Near the point of contact the map faithfully approximates the sphere.

Each curve becomes a **tangent vector** measuring its deviation from the mean shape, and these vectors live in ordinary Euclidean space. That unlocks PCA (to find the dominant modes of shape variation), regression (tangent vectors as predictors), and clustering/classification with any Euclidean method. The projection is invertible, so tangent vectors -- or PC scores, or model predictions -- can be mapped back onto the manifold to reconstruct curves.

---

## Concepts

### From SRSF to a shared tangent space

The **Square-Root Velocity Function (SRVF)**, also called the SRSF, maps a function $f$ to

$$
q(t) = \operatorname{sign}\!\big(\dot f(t)\big)\,\sqrt{\lvert \dot f(t)\rvert}.
$$

Under this map the Fisher-Rao elastic metric becomes the ordinary $L^2$ metric, so distances and geodesics can be computed with straightforward $L^2$ geometry. However, SRVFs of *misaligned* curves still differ by their warping, so their $L^2$ average blurs phase structure just like a cross-sectional mean.

`tsrvf_transform` builds the representation in four steps:

1. **Align.** Compute the elastic Karcher mean and the warp $\gamma_i$ that registers each curve to it; the aligned SRSFs are $\tilde q_i=(q_i\circ\gamma_i)\sqrt{\dot\gamma_i}$.
2. **Smooth.** Smooth each aligned SRSF with a Nadaraya–Watson kernel smoother of bandwidth two grid spacings. This step is specific to fdars (fdasrvf does not do it); it removes the DP's staircase artefacts from the derivative-based SRSFs.
3. **Normalise.** Divide each SRSF (and the mean SRSF) by its $L^2$ norm, so that all of them lie on the unit Hilbert sphere. The norms are returned as `srsf_norms` and `mean_srsf_norm`, so no amplitude information is lost.
4. **Log map.** Map each normalised SRSF to the tangent space at the normalised mean $\bar q=\mu_q/\lVert\mu_q\rVert$:

   $$
   v_i \;=\; \log_{\bar q}\!\big(\tilde q_i/\lVert\tilde q_i\rVert\big).
   $$

   These are the **tangent vectors** returned by the transform. They live in a single Euclidean space $T_{\bar q}$, so their sample mean, covariance and principal components are meaningful.

Because $v_i$ are ordinary vectors, downstream analysis -- regression on scores, Gaussian modelling, hypothesis tests -- can proceed with classical multivariate tools while still respecting the elastic geometry that generated the data.

### The log and exp maps on the sphere

Unit SRSFs live on the Hilbert sphere $\mathbb{S}^\infty\subset L^2$, where the log map has a closed form. Writing $\tilde q_i$ for the smoothed, normalised aligned SRSF, $\bar q$ for the normalised mean SRSF, and $\theta_i=\cos^{-1}\langle\tilde q_i,\bar q\rangle_{L^2}$ for the geodesic angle between them, the tangent vector is

$$
v_i = \log_{\bar q}(\tilde q_i) = \frac{\theta_i}{\sin\theta_i}\,\big(\tilde q_i - \cos\theta_i\,\bar q\big),
$$

which is orthogonal to $\bar q$ and satisfies $\lVert v_i\rVert_{L^2}=\theta_i$, so tangent-space distances equal geodesic distances *exactly at* the mean and approximately nearby. The inverse (exponential) map reconstructs the aligned SRSF from any tangent vector $v$,

$$
\tilde q = \exp_{\bar q}(v) = \cos(\lVert v\rVert)\,\bar q + \sin(\lVert v\rVert)\,\frac{v}{\lVert v\rVert},
$$

multiplying by the stored norm `srsf_norms[i]` restores the scale, and `srsf_inverse` then turns the SRSF back into a curve (using the recovered $f_i(0)$). This is the reconstruction used in the [Inverse transform](#inverse-transform-reconstruction) section below. Note that `mean_srsf` is returned *un-normalised*: divide it by `mean_srsf_norm` before using it as the base point.

### Transport methods

The TSRVF is defined by *parallel transport*: the vector at $\tilde q_i$ that points away from the mean, $v = -\log_{\tilde q_i}(\bar q)$, is carried along the geodesic to $T_{\bar q}$ (Su et al. 2014). `tsrvf_transform_with_method(..., method=...)` offers three ways to compute it:

| `method` | What it computes |
|---|---|
| `"log_map"` (default, what `tsrvf_transform` does) | $\log_{\bar q}(\tilde q_i)$ directly, the closed form above |
| `"schilds_ladder"` | one rung of Schild's ladder: shoot $x_0 = \exp_{\tilde q_i}(v)$, take the geodesic midpoint $p$ of $x_0$ and $\bar q$, extend the geodesic $\tilde q_i \to p$ to twice its length, and take the log at $\bar q$ of its endpoint |
| `"pole_ladder"` | one rung of the pole ladder: reflect $x_0 = \exp_{\tilde q_i}(v)$ through the midpoint ("pole") of $\tilde q_i$ and $\bar q$, and take minus the log at $\bar q$ of the reflected point |

Both ladders are the one-rung constructions of Lorenzi & Pennec (2014), built only from exp and log maps, so they work on any manifold where those are available. On the sphere the pole ladder is exact (the reflection through the pole is an isometry), and Schild's ladder is exact for a vector that lies along the geodesic, as $-\log_{\tilde q_i}(\bar q)$ does. The three methods therefore return the same tangent vectors, up to round-off:

```python exec="1" source="above" result="text"
import numpy as np
from fdars.alignment import tsrvf_transform_with_method

rng = np.random.default_rng(4)
n, m = 16, 120
t = np.linspace(0, 1, m)
base = np.sin(2 * np.pi * t) + 0.5 * np.sin(4 * np.pi * t)
data = np.zeros((n, m))
for i in range(n):
    warp = t ** rng.uniform(0.7, 1.5)
    data[i] = np.interp(t, (warp - warp.min()) / np.ptp(warp), base) + 0.05 * rng.standard_normal(m)

V = {method: np.asarray(tsrvf_transform_with_method(data, t, method=method)["tangent_vectors"])
     for method in ("log_map", "schilds_ladder", "pole_ladder")}
for method, v in V.items():
    norm = np.sqrt(np.trapezoid(v ** 2, t, axis=1)).mean()
    print(f"{method:15s} mean ||v_i|| = {norm:.3f}   max |v - v_log_map| = {np.abs(v - V['log_map']).max():.1e}")
print("FDARS_FENCE_OK")
```

Use `log_map`: it is the closed form, and the ladders add nothing on the sphere. The ladders are useful as an independent numerical check of a transport-based pipeline, or when comparing against implementations that define the TSRVF through a ladder scheme; their run time is about the same, since the Karcher mean dominates.

---

## Usage

`tsrvf_transform(data, argvals, ...)` returns the mean, its SRSF, and the transported tangent vectors in one call.

```python
import numpy as np
from fdars.alignment import tsrvf_transform

t = np.linspace(0, 1, 120)
# ... build an (n, m) array `data` of phase-varying curves ...

res = tsrvf_transform(data, t, max_iter=20, tol=1e-4, lambda_=0.0)

V          = res["tangent_vectors"]   # (n, m) -- transported tangent vectors
mu         = res["mean"]              # (m,)   -- Karcher mean function
mu_q       = res["mean_srsf"]         # (m,)   -- mean in SRSF space
srsf_norms = res["srsf_norms"]        # (n,)   -- ||q_i|| for each curve
gammas     = res["gammas"]            # (n, m) -- warps to the mean
converged  = res["converged"]         # bool
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `data` | `ndarray (n, m)` | Sample of $n$ curves on a common grid |
| `argvals` | `ndarray (m,)` | Evaluation grid (strictly increasing) |
| `max_iter` | `int` | Maximum Karcher-mean iterations (default `20`) |
| `tol` | `float` | Convergence tolerance (default `1e-4`) |
| `lambda_` | `float` | Warp regularization (default `0.0`) |

| Key | Type | Description |
|-----|------|-------------|
| `tangent_vectors` | `ndarray (n, m)` | Transported SRVF tangent vectors $v_i$ |
| `mean` | `ndarray (m,)` | Karcher mean function $\mu$ |
| `mean_srsf` | `ndarray (m,)` | Mean SRSF $\mu_q$, un-normalised; the base point is $\mu_q/\lVert\mu_q\rVert$ |
| `mean_srsf_norm` | `float` | $\lVert\mu_q\rVert$ |
| `srsf_norms` | `ndarray (n,)` | Norm of each aligned, smoothed SRSF (multiply back after the exp map) |
| `initial_values` | `ndarray (n,)` | Recovered $f_i(0)$ (SRSF drops the offset) |
| `gammas` | `ndarray (n, m)` | Optimal warps to the mean |
| `converged` | `bool` | Whether the Karcher mean converged |

To select the tangent-space mapping explicitly, use the method variant:

```python
from fdars.alignment import tsrvf_transform_with_method

res = tsrvf_transform_with_method(data, t, method="log_map")   # or "schilds_ladder" / "pole_ladder"
V = res["tangent_vectors"]     # same keys as tsrvf_transform
```

---

## Linear statistics in the tangent space

The point of the TSRVF is that the transported vectors behave like ordinary data. Their sample covariance has interpretable eigenvectors, and an SVD of the stacked tangent vectors yields **elastic principal components** -- a linear PCA that nonetheless respects the warping geometry, because it operates *after* transport.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.alignment import tsrvf_transform

rng = np.random.default_rng(11)
n, m = 24, 120
t = np.linspace(0, 1, m)
data = np.zeros((n, m))
for i in range(n):
    k = rng.uniform(0.1, 0.9)   # relative weight of the 2nd harmonic -- real shape variation
    shape_i = np.sin(2 * np.pi * t) + k * np.sin(4 * np.pi * t)
    warp = t ** rng.uniform(0.6, 1.6)
    warp = (warp - warp.min()) / np.ptp(warp)
    data[i] = np.interp(t, warp, shape_i)

res = tsrvf_transform(data, t, max_iter=20, tol=1e-4)
V = np.asarray(res["tangent_vectors"])
mu_q = np.asarray(res["mean_srsf"])

# Linear PCA on the transported tangent vectors
Vc = V - V.mean(0)
U, S, Wt = np.linalg.svd(Vc, full_matrices=False)
var_ratio = S**2 / np.sum(S**2)
pc1, pc2 = Wt[0], Wt[1]

f, (a1, a2) = fig(ncols=2, figsize=(9.5, 4.0))
a1.plot(t, mu_q, color="#e8710a", lw=2.2, label="$\\mu_q$")
a1b = a1.twinx()
a1b.plot(t, pc1, color="#3f51b5", lw=1.8, label="PC1")
a1b.plot(t, pc2, color="#198754", lw=1.8, label="PC2")
a1.set(title="Elastic PCs (tangent space)", xlabel="t", ylabel="$\\mu_q(t)$")
a1b.set_ylabel("PC loading")
lines = a1.get_lines() + a1b.get_lines()
a1.legend(lines, [l.get_label() for l in lines], fontsize=8)

scores = Vc @ np.vstack([pc1, pc2]).T
a2.scatter(scores[:, 0], scores[:, 1], color="#6f42c1", s=28, alpha=0.8)
a2.set(title=f"Scores (PC1 {var_ratio[0]*100:.0f}%, PC2 {var_ratio[1]*100:.0f}%)",
       xlabel="PC1 score", ylabel="PC2 score")
print(render(f))
print("FDARS_FENCE_OK")
```

The scores are ordinary coordinates: cluster them, regress a response on them, or feed them to a Gaussian model. Because they were computed after transport to $T_{\mu_q}$, distances between scores approximate elastic distances between the original curves.

!!! tip "Why transport at all?"
    Averaging SRVFs without alignment reintroduces phase blur. Transport to a *common* base point is what makes the tangent vectors comparable -- it is the step that turns a curved problem into a flat one.

### Visualizing the first mode of variation

Because the tangent space is linear and the exp map is invertible, the leading elastic PC can be turned back into curves: walk along $\pm c\,\sigma\,\mathrm{PC}_1$ from the origin of the tangent space at $\mu_q$, exp-map each point onto the SRSF sphere, and invert with `srsf_inverse`. The result is a family of curves that shows, in the original data domain, exactly what shape variation PC1 encodes.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.alignment import tsrvf_transform, srsf_inverse

rng = np.random.default_rng(11)
n, m = 24, 120
t = np.linspace(0, 1, m)
data = np.zeros((n, m))
for i in range(n):
    k = rng.uniform(0.1, 0.9)   # relative weight of the 2nd harmonic -- real shape variation
    shape_i = np.sin(2 * np.pi * t) + k * np.sin(4 * np.pi * t)
    warp = t ** rng.uniform(0.6, 1.6)
    warp = (warp - warp.min()) / np.ptp(warp)
    data[i] = np.interp(t, warp, shape_i)

res = tsrvf_transform(data, t, max_iter=20, tol=1e-4)
V = np.asarray(res["tangent_vectors"])
mu_q = np.asarray(res["mean_srsf"])
iv = float(np.asarray(res["initial_values"]).mean())

Vc = V - V.mean(0)
_, S, Wt = np.linalg.svd(Vc, full_matrices=False)
pc1 = Wt[0]
sd1 = S[0] / np.sqrt(len(V))          # score std along PC1
var_ratio1 = (S[0]**2 / np.sum(S**2))

def exp_map(v, mu_q, t):
    # exp map at the *normalised* mean SRSF (a point on the unit sphere)
    base = mu_q / np.sqrt(np.trapezoid(mu_q ** 2, t))
    norm = np.sqrt(np.trapezoid(v ** 2, t))
    if norm < 1e-9:
        return base
    return np.cos(norm) * base + np.sin(norm) * (v / norm)

curves = {}
for c in (-1.5, 0.0, 1.5):
    q = float(res["mean_srsf_norm"]) * exp_map(c * sd1 * pc1, mu_q, t)   # restore the scale
    curves[c] = srsf_inverse(q, t, initial_value=iv)

# PC1 here carries most of the variance, and the three reconstructions must actually
# separate in shape -- the earlier pure-amplitude recipe left them indistinguishable
assert var_ratio1 > 0.8, var_ratio1
spread = np.abs(curves[1.5] - curves[-1.5]).max()
assert spread > 0.1, spread

f, ax = fig()
for c, col in [(-1.5, "#3f51b5"), (0.0, "#e8710a"), (1.5, "#198754")]:
    lab = r"$\mu$" if c == 0 else fr"$\mu {'+' if c > 0 else '-'} {abs(c)}\sigma\,\mathrm{{PC}}_1$"
    ax.plot(t, curves[c], color=col, lw=2.2 if c == 0 else 1.6, label=lab)
ax.set(title=f"First elastic mode of variation (PC1: {var_ratio1*100:.0f}% of variance)",
       xlabel="t", ylabel="f(t)")
ax.legend(fontsize=8)
print(render(f))
print("FDARS_FENCE_OK")
```

The three curves are $\mu$ and $\mu \pm 1.5\sigma$ along PC1, all reconstructed through the exp map. Here they differ in the relative weight of the two harmonics -- the dominant *shape* mode in this sample -- with phase already absorbed by the alignment step; overall amplitude is fixed by construction (every reconstruction is rescaled by the same `mean_srsf_norm`, so this view can only ever show shape, never scale -- amplitude is carried separately in `srsf_norms`). Sweeping the coefficient $c$ traces a geodesic on the SRSF sphere, so this is a genuine shape interpolation rather than a naive pointwise average.

---

## Raw FPCA vs. TSRVF FPCA

The payoff of transport is dimensionality. Standard FPCA on *unaligned* curves conflates amplitude and phase, so variance spreads across more components before it crosses a given coverage threshold. TSRVF FPCA operates on aligned shapes, so a single component already explains the dominant amplitude mode: it clears 95 % of variance with one PC here, where raw FPCA needs two (even though raw's curve catches up to 100 % by the second component, since this sample is an exactly rank-2 family, `amp * sin(2*pi*(t - shift))`, before alignment).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.alignment import tsrvf_transform

rng = np.random.default_rng(42)
n, m = 24, 100
t = np.linspace(0, 1, m)
# amplitude + phase variation on a common shape
data = np.zeros((n, m))
for i in range(n):
    amp = rng.normal(1.0, 0.2)
    shift = rng.uniform(-0.1, 0.1)
    data[i] = amp * np.sin(2 * np.pi * (t - shift))

def cum_var(X):
    Xc = X - X.mean(0)
    s = np.linalg.svd(Xc, compute_uv=False)
    return np.cumsum(s ** 2) / np.sum(s ** 2)

raw = cum_var(data)                                    # FPCA on unaligned curves
V = np.asarray(tsrvf_transform(data, t, max_iter=20, tol=1e-4)["tangent_vectors"])
tsrvf = cum_var(V)                                     # FPCA on tangent vectors

k = np.arange(1, 6)
f, ax = fig()
ax.plot(k, 100 * raw[:5], "o-", color="#6c757d", lw=1.8, label="Raw FPCA")
ax.plot(k, 100 * tsrvf[:5], "o-", color="#3f51b5", lw=1.8, label="TSRVF FPCA")
ax.set(title="Cumulative variance explained", xlabel="number of PCs",
       ylabel="cumulative % variance", ylim=(0, 101))
ax.legend(fontsize=9)
print(render(f))

print(f"PCs to reach 95%  -- raw: {int(np.searchsorted(raw, 0.95)) + 1}, "
      f"TSRVF: {int(np.searchsorted(tsrvf, 0.95)) + 1}")
print("FDARS_FENCE_OK")
```

TSRVF FPCA typically needs fewer components to clear a given coverage threshold: it has already removed phase variation, leaving lower-dimensional amplitude variation behind.

---

## Inverse transform (reconstruction)

Aligned curves can be rebuilt from their tangent vectors via the [exponential map](#the-log-and-exp-maps-on-the-sphere). There is **no dedicated `tsrvf_inverse` binding** in the Python surface, but the reconstruction is three transparent steps: apply the exp map at the normalised mean, multiply by the stored norm `srsf_norms[i]`, then `srsf_inverse` (with the recovered initial value). The result matches the aligned curve up to the Nadaraya–Watson smoothing of step 2, which slightly flattens sharp features.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.alignment import tsrvf_transform, srsf_inverse

rng = np.random.default_rng(4)
n, m = 12, 100
t = np.linspace(0, 1, m)
base = np.sin(2 * np.pi * t) + 0.5 * np.sin(4 * np.pi * t)
data = np.zeros((n, m))
for i in range(n):
    warp = t ** rng.uniform(0.7, 1.5)
    data[i] = np.interp(t, (warp - warp.min()) / np.ptp(warp), base)

res = tsrvf_transform(data, t, max_iter=20, tol=1e-4)
V = np.asarray(res["tangent_vectors"])
mu_q = np.asarray(res["mean_srsf"])
iv = np.asarray(res["initial_values"])

def exp_map(v, mu_q, t):
    # exp map at the *normalised* mean SRSF (a point on the unit sphere)
    base = mu_q / np.sqrt(np.trapezoid(mu_q ** 2, t))
    norm = np.sqrt(np.trapezoid(v ** 2, t))
    if norm < 1e-9:
        return base
    return np.cos(norm) * base + np.sin(norm) * (v / norm)

norms = np.asarray(res["srsf_norms"])
recon = np.array([srsf_inverse(norms[i] * exp_map(V[i], mu_q, t), t, initial_value=float(iv[i]))
                  for i in range(n)])
mu = np.asarray(res["mean"])

f, ax = fig()
ax.plot(t, recon.T, color="#198754", lw=1, alpha=0.5)
ax.plot(t, mu, color="#e8710a", lw=2.4, label="Karcher mean")
ax.set(title="Curves reconstructed from TSRVF tangent vectors",
       xlabel="t", ylabel="f(t)")
ax.legend(fontsize=9)
print(render(f))
print("FDARS_FENCE_OK")
```

Reconstruction from PC scores works the same way: form a tangent vector as mean-plus-a-few-eigenvectors, exp-map it, and invert. This is what lets you *synthesize* new aligned curves from a fitted low-dimensional model.

!!! success "Numerical validation: tangent geometry and reconstruction"
    Two properties the TSRVF construction must satisfy, asserted below on the pure-phase sample above (all curves are warps of one shape, so after alignment they collapse onto the common Karcher mean):

    1. **Tangent vectors lie in $T_{\mu_q}$.** By construction $v_i = \log_{\mu_q}(\tilde q_i)$ is orthogonal to the base point $\mu_q$, i.e. $\langle v_i, \mu_q\rangle_{\mathbb{L}^2}=0$. This is the exact property that makes linear statistics on the $v_i$ valid, and it holds to machine precision.
    2. **Reconstruction recovers the shape.** Mapping each $v_i$ back through the exp map and `srsf_inverse` reproduces the aligned curve; since the sample is pure phase, every reconstruction lands on the common shape (the Karcher mean) to within a small fraction of the signal amplitude.

    ```python exec="1"
    import numpy as np
    from fdars.alignment import tsrvf_transform, srsf_inverse

    rng = np.random.default_rng(4)
    n, m = 12, 100
    t = np.linspace(0, 1, m)
    base = np.sin(2 * np.pi * t) + 0.5 * np.sin(4 * np.pi * t)
    data = np.zeros((n, m))
    for i in range(n):
        warp = t ** rng.uniform(0.7, 1.5)
        data[i] = np.interp(t, (warp - warp.min()) / np.ptp(warp), base)

    res = tsrvf_transform(data, t, max_iter=20, tol=1e-4)
    V = np.asarray(res["tangent_vectors"])
    mu_q = np.asarray(res["mean_srsf"])
    mu = np.asarray(res["mean"])
    iv = np.asarray(res["initial_values"])

    # (1) tangent vectors are orthogonal to the base point mu_q
    ortho = max(abs(np.trapezoid(V[i] * mu_q, t)) for i in range(n))
    assert ortho < 1e-10, ortho
    print(f"max |<v_i, mu_q>| (tangency): {ortho:.2e}  (< 1e-10 required)")

    # (2) exp map + srsf_inverse reconstructs the common shape
    def exp_map(v, mu_q, t):
        # exp map at the *normalised* mean SRSF (a point on the unit sphere)
        base = mu_q / np.sqrt(np.trapezoid(mu_q ** 2, t))
        norm = np.sqrt(np.trapezoid(v ** 2, t))
        if norm < 1e-9:
            return base
        return np.cos(norm) * base + np.sin(norm) * (v / norm)

    norms = np.asarray(res["srsf_norms"])
    recon = np.array([srsf_inverse(norms[i] * exp_map(V[i], mu_q, t), t, initial_value=float(iv[i]))
                      for i in range(n)])
    rel_err = np.max(np.abs(recon - mu)) / np.ptp(base)
    assert rel_err < 0.1, rel_err
    print(f"max reconstruction error vs shape / amplitude: {rel_err:.3f}  (< 0.1 required)")
    print("FDARS_FENCE_OK")
    ```

Both invariants hold: the tangent vectors are orthogonal to $\mu_q$ to machine precision (confirming they genuinely live in $T_{\mu_q}$), and the exp-map reconstruction lands on the common Karcher mean to within a small fraction of the amplitude. Together these certify that the log/exp round-trip is faithful, so PC scores computed on the $v_i$ can be safely mapped back to curves.

---

## When to use TSRVF

| Scenario | Recommended approach |
|----------|----------------------|
| Exploratory alignment & visualization | [`karcher_mean`](elastic-alignment.md#group-alignment-karcher-mean) |
| PCA on aligned data | `tsrvf_transform` + SVD (or [`vert_fpca`](shape-analysis.md#elastic-fpca)) |
| Regression with aligned predictors | `tsrvf_transform` + standard regression on scores |
| Clustering aligned curves | `tsrvf_transform` + any Euclidean clustering |
| Classification | TSRVF scores as features |

The one-liner: TSRVF converts a nonlinear shape-analysis problem into a standard multivariate one, at the cost of a single up-front alignment step.

!!! info "Curves in the plane or in R^d"
    For outlines and trajectories, where rotation and scale are also nuisance, the shape-space module has its own transform, `curve_shape_tsrvf(model, curves)`, which maps curves to the tangent space at a `curve_shape_karcher_mean` model; `curve_shape_tangent_to_curve` maps back.

!!! info "Relationship to elastic FPCA"
    `tsrvf_transform` supplies the transported representation that vertical (amplitude) FPCA operates on. If you want ready-made eigenfunctions and cumulative-variance summaries, use [`vert_fpca`](shape-analysis.md#elastic-fpca); use the raw tangent vectors here when you need full control over the downstream linear model.

See also [Elastic Alignment](elastic-alignment.md) for the underlying SRSF machinery and Karcher mean, and [Shape Analysis](shape-analysis.md) for the amplitude/phase decomposition built on this representation.

## References

- Srivastava, A., Klassen, E., Joshi, S.H., Jermyn, I.H. (2011). *Shape analysis of elastic curves in Euclidean spaces.* IEEE TPAMI 33(7):1415-1428.
- Srivastava, A., Klassen, E. (2016). *Functional and Shape Data Analysis.* Springer. (Exp/log maps on the SRVF sphere.)
- Su, J., Kurtek, S., Klassen, E., Srivastava, A. (2014). *Statistical analysis of trajectories on Riemannian manifolds: bird migration, hurricane tracking and video surveillance.* Annals of Applied Statistics 8(1):530-552.
- Lorenzi, M., Pennec, X. (2014). *Efficient parallel transport of deformations in time series of images: from Schild's to pole ladder.* Journal of Mathematical Imaging and Vision 50(1-2):5-17.
- Kurtek, S., Srivastava, A., Klassen, E., Ding, Z. (2012). *Statistical modeling of curves using shapes and related features.* Journal of the American Statistical Association 107(499):1152-1165.
