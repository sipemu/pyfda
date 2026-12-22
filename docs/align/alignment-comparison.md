# Comparing Alignment Methods

[Choosing an Alignment Method](choosing-a-method.md) argues from the assumptions of each method. This page is the evidence: eight registrations of **one** sample whose true warps are known, scored on how well they recover those warps, how much variance they remove, how much warping they apply and how long they take; then the same methods on the Berkeley growth velocities, where the truth is unknown but one feature (the pubertal growth spurt) is. Later sections take a closer look at elastic, landmark and constrained elastic alignment, the metrics used to score them, and the regimes where each fails.

![Comparing Alignment Methods — concept diagram](../assets/diagrams/alignment-comparison.svg){ .fdars-diagram }

Eight registrations of one mixed-warp sample; the lowest variance is not always the best warp.

---

## Bake-off on simulated data with known warps

Twenty-four two-bump curves, each warped by a **mixture** of a shift, a change of tempo and a smooth non-linear bend, $w_i(t) = a_i t + b_i + c_i\,t(1-t)$, with ±10 % amplitude scaling and white noise. No method's warp class matches exactly: shift and affine models miss the bend, the elastic and continuous classes cannot shift the end points, landmark registration sees only the two peaks, and pairwise synchronisation uses two-knot piecewise-linear warps.

Scores (interior $t \in [0.15, 0.85]$):

- **warp error**: mean $\lvert\hat h_i - h_i\rvert$ against the true registering warp, after removing the common warp no method can identify ($\times 10^{-3}$);
- **variance ratio**: total pointwise variance of the registered curves over that of the raw curves;
- **complexity**: mean Fisher–Rao distance of the estimated warps from the identity (`warp_complexity`; "—" for shift and affine warps, which are not warps of $[0,1]$ onto itself);
- **time** in seconds.

```python exec="1" source="above" result="text"
import time
import numpy as np
from fdars import alignment as A

rng = np.random.default_rng(11)
n, m = 24, 101
t = np.linspace(0, 1, m)
mu = lambda s: np.exp(-(s - 0.35) ** 2 / 0.008) + 0.7 * np.exp(-(s - 0.68) ** 2 / 0.01)
X, H = [], []
for _ in range(n):
    b, a, c = rng.uniform(-0.04, 0.04), rng.uniform(0.93, 1.07), rng.uniform(-0.4, 0.4)
    w = a * t + b + c * t * (1 - t)                          # shift + tempo + bend
    X.append(rng.uniform(0.9, 1.1) * mu(w) + 0.02 * rng.standard_normal(m))
    H.append(np.interp(t, w, t))                             # true registering warp
X, H = np.array(X), np.array(H)
inner = (t > 0.15) & (t < 0.85)

def iterative_shift():
    seed = A.least_squares_shift_registration(X, t, 0.15)["shifts"]
    r = A.iterative_shift_registration(X, t, initial=seed, max_iter=20, tol=1e-6)
    return t - r["shifts"][:, None]

def affine():
    r = A.affine_registration(X, t)
    return (t - r["shifts"][:, None]) / r["dilations"][:, None]

methods = {
    "none":               (lambda: np.tile(t, (n, 1)), True),
    "iterative shift":    (iterative_shift, False),
    "affine":             (affine, False),
    "landmark (2 peaks)": (lambda: A.landmark_detect_and_register(X, t, kind="peak", min_prominence=0.2,
                                                                  expected_count=2)["gammas"], True),
    "continuous":         (lambda: A.continuous_registration(X, t, lambda_=1e-3, max_template_iter=5)["warps"], True),
    "elastic DP":         (lambda: A.karcher_mean(X, t)["gammas"], True),
    "elastic RBFGS+l2":   (lambda: A.karcher_mean_with_config(X, t, method="rbfgs", lambda_=0.01)["gammas"], True),
    "pairwise sync":      (lambda: A.pairwise_synchronization(X, t)["warps"], True),
}
print(f"{'method':20s} {'warp error':>10s} {'var ratio':>9s} {'complexity':>10s} {'time s':>7s}")
for name, (fit, interval_warp) in methods.items():
    t0 = time.perf_counter()
    W = np.asarray(fit())
    dt = time.perf_counter() - t0
    R = np.array([np.interp(w, t, x) for w, x in zip(W, X)])          # registered curves x_i(h_i(t))
    err = 1000 * np.abs(((W - W.mean(0)) - (H - H.mean(0)))[:, inner]).mean()
    vr = R[:, inner].var(0).sum() / X[:, inner].var(0).sum()
    cx = f"{np.mean([A.warp_complexity(w, t) for w in W]):10.3f}" if interval_warp else f"{'—':>10s}"
    print(f"{name:20s} {err:10.2f} {vr:9.3f} {cx} {dt:7.3f}")
print("FDARS_FENCE_OK")
```

How to read it:

- **Rigid models fall short when the phase is not rigid.** A pure shift cannot follow the tempo change and the bend (error about six times the best). The affine model gets the shift and the tempo and comes close.
- **The flexible methods recover the warps best**, and they do it with very different amounts of warping. The elastic DP reaches the lowest variance ratio but applies three to five times as much warping as the other flexible methods for about the same accuracy: it also "explains" part of the noise and amplitude scaling as phase. The penalised RBFGS variant warps far less and is about as accurate; penalised continuous registration is as accurate with the least warping of all.
- **Lowest variance is not best warps.** Variance reduction rewards any warp that makes curves look alike, including over-registration. When the warps themselves matter (timing estimates, phase statistics), judge methods by warp plausibility, not by how flat the registered sample looks.
- **Landmark registration** is competitive because the two peaks carry most of the timing here; it is the cheapest flexible method.
- **Pairwise synchronisation** is limited by its two-knot warps on this smooth design; its strength is noisy data ([Pairwise Synchronisation](pairwise-synchronization.md#example-robustness-to-noise)).

---

## Bake-off on the growth data

The first 30 girls of the Berkeley growth study, height velocity from age 3 to 18 (smoothing-spline derivative of the heights). There are no true warps, but one feature has a well-defined timing: the age of peak growth velocity (PGV) in the pubertal spurt. A good registration lines it up; the table reports the standard deviation of the PGV age across the registered curves (1.1 years before registration), next to the variance ratio and the warp complexity. The landmark method registers the PGV ages, detected as the maximum between ages 9 and 15, to their mean.

```python exec="1" source="above" result="text"
import time
import numpy as np
from scipy.interpolate import make_smoothing_spline
from docs_data import load_growth
from fdars import alignment as A

age, heights, meta = load_growth()
girls = heights[(meta["sex"] == "female").to_numpy()][:30]
a = np.linspace(3, 18, 101)
V = np.array([make_smoothing_spline(age, h, lam=0.5).derivative()(a) for h in girls])   # cm / year
n = len(V)
inner = (a > 4) & (a < 17)
spurt = (a > 9) & (a < 15)
u = (a - a[0]) / (a[-1] - a[0])                       # [0, 1] grid for warp_complexity

def iterative_shift():
    seed = A.least_squares_shift_registration(V, a, 2.0)["shifts"]
    r = A.iterative_shift_registration(V, a, initial=seed, max_iter=20, tol=1e-4)
    return a - r["shifts"][:, None]

def affine():
    r = A.affine_registration(V, a)
    return (a - r["shifts"][:, None]) / r["dilations"][:, None]

def landmark():
    pgv = [[a[spurt][np.argmax(v[spurt])]] for v in V]
    return A.landmark_register(V, a, pgv)["gammas"]

methods = {
    "none":             (lambda: np.tile(a, (n, 1)), True),
    "iterative shift":  (iterative_shift, False),
    "affine":           (affine, False),
    "landmark (PGV)":   (landmark, True),
    "continuous":       (lambda: A.continuous_registration(V, a, lambda_=1e-2, max_template_iter=5)["warps"], True),
    "elastic DP":       (lambda: A.karcher_mean(V, a)["gammas"], True),
    "elastic RBFGS+l2": (lambda: A.karcher_mean_with_config(V, a, method="rbfgs", lambda_=0.01)["gammas"], True),
    "pairwise sync":    (lambda: A.pairwise_synchronization(V, a)["warps"], True),
}
print(f"{'method':18s} {'sd PGV age':>10s} {'var ratio':>9s} {'complexity':>10s} {'time s':>7s}")
for name, (fit, interval_warp) in methods.items():
    t0 = time.perf_counter()
    W = np.asarray(fit())
    dt = time.perf_counter() - t0
    R = np.array([np.interp(w, a, v) for w, v in zip(W, V)])
    sd_pgv = np.std([a[spurt][np.argmax(r[spurt])] for r in R])
    vr = R[:, inner].var(0).sum() / V[:, inner].var(0).sum()
    cx = f"{np.mean([A.warp_complexity((w - a[0]) / (a[-1] - a[0]), u) for w in W]):10.3f}" if interval_warp else f"{'—':>10s}"
    print(f"{name:18s} {sd_pgv:10.2f} {vr:9.3f} {cx} {dt:7.3f}")
print("FDARS_FENCE_OK")
```

- **Landmark and elastic registration line up the spurt** (PGV-age spread below 0.1 years); the penalised RBFGS variant does so with less than half the warping of the elastic DP.
- **Continuous registration removes the most variance but leaves the spurt spread** (about half a year): its criterion is dominated by the large, steeply falling velocities of early childhood, so it spends its smooth warp there. This is the "lowest variance is not best" lesson on real data, and a reminder to check the registration on the feature you care about.
- **Shift and affine** reduce the PGV spread (to about 0.7 and 0.4 years); children differ in tempo as well as timing, but not in one global linear way.
- **Pairwise synchronisation** sits in between; its two-knot warps cannot follow both the infancy decline and the spurt.

---

## What is being compared: distances and warp metrics

To compare methods *quantitatively* rather than by eye, we need the geometry underneath elastic alignment. It rests on the **square-root slope function (SRSF)**. For an absolutely continuous curve $f:[0,1]\to\mathbb{R}$,

$$
q(t) \;=\; \operatorname{sgn}\!\big(\dot f(t)\big)\,\sqrt{\,\lvert \dot f(t)\rvert\,}.
$$

The point of this transform is that the awkward, non-invariant $\mathbb{L}^2$ distance between curves becomes the well-behaved **Fisher-Rao metric**, which the SRSF turns into a plain $\mathbb{L}^2$ distance. Crucially, under a warp $\gamma$ (a boundary-preserving diffeomorphism of $[0,1]$, i.e. $\gamma(0)=0,\ \gamma(1)=1,\ \dot\gamma>0$), the SRSF transforms by the isometric group action

$$
(q\ast\gamma)(t) \;=\; q\big(\gamma(t)\big)\,\sqrt{\dot\gamma(t)} .
$$

Because the action is by isometries, $\lVert q_1\ast\gamma - q_2\ast\gamma\rVert = \lVert q_1 - q_2\rVert$, and every distance below is invariant to simultaneous rewarping.

**Amplitude distance** — the residual *shape* difference after optimal time-warping. It is the Fisher-Rao distance minimized over the warping group $\Gamma$:

$$
d_a(f_1,f_2) \;=\; \min_{\gamma\in\Gamma}\; \big\lVert\, q_1 \;-\; (q_2\ast\gamma) \,\big\rVert_{\mathbb{L}^2}.
$$

This is exactly the objective elastic alignment solves by dynamic programming, so `elastic_distance` and `amplitude_distance` coincide (verify below: both return the same value).

**Phase distance** — the amount of *timing* difference removed to achieve that match. Warps live on a sphere in SRSF coordinates via $\psi=\sqrt{\dot\gamma}$ with $\lVert\psi\rVert=1$, so phase difference is the geodesic (arc) distance on that sphere between the optimal warp $\gamma^\ast$ and the identity, measured through the Fisher-Rao angle:

$$
d_p(f_1,f_2) \;=\; \cos^{-1}\!\Big(\textstyle\int_0^1 \sqrt{\dot\gamma^\ast(t)}\;dt\Big).
$$

Together the pair splits total variation into *what the curve looks like* ($d_a$) and *when it happens* ($d_p$) — the amplitude-phase separation that alignment exists to produce.

**Warp complexity** — how far a single warp $\gamma$ departs from doing nothing, again as a Fisher-Rao geodesic distance but now between $\gamma$ and the identity $\gamma_{\mathrm{id}}(t)=t$:

$$
c(\gamma) \;=\; d_{FR}(\gamma,\gamma_{\mathrm{id}})
\;=\; \cos^{-1}\!\Big(\textstyle\int_0^1 \sqrt{\dot\gamma(t)}\;dt\Big)\in[0,\tfrac{\pi}{2}).
$$

Larger $c$ means more time-warping was applied; $c=0$ means the curve was already aligned.

**Warp smoothness** — the *roughness* (bending energy) of a warp, penalizing kinks:

$$
s(\gamma) \;=\; \int_0^1 \big(\ddot\gamma(t)\big)^2\,dt .
$$

A smooth diffeomorphism has small $s$; a warp with corners -- a hand-rolled piecewise-linear interpolant between anchors, for instance -- has $\ddot\gamma$ concentrated at those corners, so its bending energy is large. fdars' own `landmark_register` avoids this: it builds a monotone cubic, smooth everywhere, but blind to the curve between its anchors (next section).

The figure below computes all four quantities on the phase-varying dataset, each curve measured against the elastic Karcher mean.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.alignment import (karcher_mean, amplitude_distance, phase_distance,
                             elastic_distance, warp_complexity, warp_smoothness)

rng = np.random.default_rng(11)
n, m = 14, 150
t = np.linspace(0, 1, m)
base = np.exp(-((t - 0.35) ** 2) / 0.006) + 0.8 * np.exp(-((t - 0.70) ** 2) / 0.006)
data = np.zeros((n, m))
for i in range(n):
    w = t ** rng.uniform(0.7, 1.6)
    data[i] = np.interp(t, (w - w.min()) / np.ptp(w), base)

km = karcher_mean(data, t, max_iter=20)
mu = np.asarray(km["mean"])
gam = np.asarray(km["gammas"])

amp = np.array([amplitude_distance(data[i], mu, t) for i in range(n)])
pha = np.array([phase_distance(data[i], mu, t) for i in range(n)])
cx = np.array([warp_complexity(gam[i], t) for i in range(n)])
sm = np.array([warp_smoothness(gam[i], t) for i in range(n)])

f, axes = fig(ncols=2, figsize=(11, 3.8))
axes[0].scatter(amp, pha, c=cx, cmap="viridis", s=45, edgecolor="k", lw=0.4)
axes[0].set(title="Per-curve split to the elastic mean",
            xlabel=r"amplitude distance $d_a$", ylabel=r"phase distance $d_p$")
cb = f.colorbar(axes[0].collections[0], ax=axes[0])
cb.set_label("warp complexity $c(\\gamma)$", fontsize=8)

axes[1].scatter(cx, sm, color="#6f42c1", s=45, edgecolor="k", lw=0.4)
axes[1].set(title="Warp complexity vs. bending energy",
            xlabel=r"complexity $c(\gamma)$", ylabel=r"smoothness $s(\gamma)$")
print(render(f))

# amplitude distance IS the minimized elastic distance
d_el = np.array([elastic_distance(data[i], mu, t) for i in range(n)])
print(f"max |amplitude_distance - elastic_distance| = {np.abs(amp - d_el).max():.2e}")
print(f"mean phase distance d_p = {pha.mean():.4f} rad "
      f"({np.degrees(pha.mean()):.1f} deg on the warp sphere)")
print("FDARS_FENCE_OK")
```

The left panel shows the amplitude-phase split per curve, coloured by how much warping each needed; curves needing large warps (bright) sit high on the phase axis. The right panel confirms these elastic warps are non-trivial (positive complexity), but their bending energy (here 47-165) is well above a genuinely smooth reference warp (about 11 for a mild sinusoidal warp, see [Elastic Optimisers](elastic-optimisers.md)): the default DP lattice is piecewise linear, so even a well-behaved elastic warp is not smooth in this sense. Use `method="rbfgs"` with a roughness penalty when smoothness matters. The printout verifies $d_a$ equals the minimized elastic distance to machine precision.

---

## Warping functions: the mechanism differs

The warps expose the fundamental difference. Elastic produces a smooth diffeomorphism with no anchors at all; landmark and constrained are both pinned at the landmark times, but landmark's cubic depends only on those two knots, while constrained also optimises the elastic criterion against the data in between.

```python exec="1" html="1" source="above"
import numpy as np
from scipy.signal import find_peaks
from docs_fig import fig, render
from fdars.alignment import karcher_mean, landmark_register, elastic_align_pair_constrained_with_config

rng = np.random.default_rng(9)
n, m = 16, 150
t = np.linspace(0, 1, m)
base = np.exp(-((t - 0.35) ** 2) / 0.006) + 0.8 * np.exp(-((t - 0.70) ** 2) / 0.006)
data = np.zeros((n, m))
for i in range(n):
    w = t ** rng.uniform(0.7, 1.5)
    data[i] = np.interp(t, (w - w.min()) / np.ptp(w), base)

# elastic warps
gam_el = np.asarray(karcher_mean(data, t, max_iter=20)["gammas"])

# landmark warps -- fdars' landmark_register, a monotone cubic through the knots
def top_peaks(y, k, mp=0.2):
    idx, props = find_peaks(y, prominence=mp)
    return np.sort(t[idx[np.argsort(props["prominences"])[::-1][:k]]])
L = np.array([top_peaks(r, 2) for r in data]); target = L.mean(0)
gam_lm = np.asarray(landmark_register(data, t, L)["gammas"])

# constrained warps -- pinned at the same anchors, RBFGS + a small penalty for smooth segments
ref = data[0]
gam_c = np.array([np.asarray(elastic_align_pair_constrained_with_config(
    ref, data[i], t, target, L[i], method="rbfgs", lambda_=0.1)["gamma"]) for i in range(n)])

f, axes = fig(ncols=3, figsize=(12, 3.6))
for ax, (g, title, c) in zip(axes, [
        (gam_el, "Elastic (smooth, no anchors)", "#198754"),
        (gam_lm, "Landmark (smooth, data-blind)", "#6f42c1"),
        (gam_c, "Constrained (smooth, anchored)", "#0dcaf0")]):
    ax.plot(t, g.T, color=c, lw=1.0, alpha=0.6)
    ax.plot([0, 1], [0, 1], color="#6c757d", ls="--", lw=1.2)
    for x in target:
        ax.axvline(x, color="#adb5bd", ls=":", lw=0.8)
    ax.set(title=title, xlabel="t", aspect="equal")
axes[0].set(ylabel="$\\gamma(t)$")
print(render(f))
print("FDARS_FENCE_OK")
```

All three warps look smooth here (dotted verticals mark the landmark times): elastic has no anchors, while landmark and constrained both pass exactly through them. The difference is what each does with the rest of the curve -- landmark's cubic depends only on the two landmark times (swap in a different curve with the same landmarks and `landmark_register` draws the identical warp), while constrained also fits the data between the anchors, like the elastic DP. At $\lambda=0$ with the plain DP, constrained warps can show visible kinks at the anchors; `method="rbfgs"` with a small penalty (here $\lambda=0.1$) keeps the anchors exact while smoothing the segments between them.

---

## Quantifying alignment quality

The distances above act *per pair*; to score a whole method we aggregate. Sharper means come from lower cross-sectional variance, so the headline metric is **variance reduction**

$$
\mathrm{VR} \;=\; 1-\frac{\overline{\operatorname{Var}}_{\text{aligned}}}{\overline{\operatorname{Var}}_{\text{original}}},
\qquad
\overline{\operatorname{Var}} = \frac{1}{m}\sum_{j=1}^{m}\operatorname{Var}_i\!\big(f_i(t_j)\big),
$$

the fraction of mean pointwise variance each method removes ($\mathrm{VR}=1$ is perfect collapse; $\mathrm{VR}=0$ is no help). We compare all three on **two** datasets: smooth global phase shifts, and distinct independently-shifting features.

```python exec="1" html="1" source="above"
import numpy as np
from scipy.signal import find_peaks
from docs_fig import fig, render
from fdars.alignment import karcher_mean, elastic_align_pair_constrained

t = np.linspace(0, 1, 160)

def make_smooth(seed):
    rng = np.random.default_rng(seed)
    out = np.zeros((15, len(t)))
    for i in range(15):
        s = rng.uniform(-0.1, 0.1); a = rng.normal(1, 0.15)
        out[i] = a * np.sin(2 * np.pi * (t - s)) + 0.4 * a * np.sin(4 * np.pi * (t - 0.7 * s))
    return out

def make_features(seed):
    rng = np.random.default_rng(seed)
    out = np.zeros((15, len(t)))
    for i in range(15):
        p1 = rng.uniform(0.15, 0.35); p2 = rng.uniform(0.55, 0.75)
        out[i] = rng.normal(1, 0.2) * np.exp(-200 * (t - p1) ** 2) + \
                 rng.normal(0.8, 0.15) * np.exp(-200 * (t - p2) ** 2)
    return out

def vr(orig, aligned):
    return 1 - np.var(aligned, axis=0).mean() / np.var(orig, axis=0).mean()

def top_peaks(y, k, mp):
    idx, props = find_peaks(y, prominence=mp)
    if len(idx) == 0:
        return np.array([t[np.argmax(y)]] * k)
    o = np.argsort(props["prominences"])[::-1][:k]
    pk = np.sort(t[idx[o]])
    return np.pad(pk, (0, k - len(pk)), constant_values=pk[-1]) if len(pk) < k else pk

def landmark_align(data, k, mp):
    L = np.array([top_peaks(r, k, mp) for r in data]); target = L.mean(0)
    def reg(y, s):
        kt = np.concatenate(([0.], target, [1.])); ks = np.concatenate(([0.], s, [1.]))
        return np.interp(np.interp(t, kt, ks), t, y)
    return np.array([reg(data[i], L[i]) for i in range(len(data))]), L, target

def constrained_align(data, L, target):
    ref = data[0]
    return np.array([np.asarray(elastic_align_pair_constrained(
        ref, data[i], t, target, L[i], lambda_=0.0)["f_aligned"]) for i in range(len(data))])

results = {}
for name, mk, k, mp in [("smooth", make_smooth, 1, 0.3), ("features", make_features, 2, 0.2)]:
    data = mk(42)
    el = np.asarray(karcher_mean(data, t, max_iter=20)["aligned_data"])
    lm, L, target = landmark_align(data, k, mp)
    cn = constrained_align(data, L, target)
    results[name] = {"Elastic": vr(data, el), "Landmark": vr(data, lm), "Constrained": vr(data, cn)}

methods = ["Elastic", "Landmark", "Constrained"]
x = np.arange(len(methods)); w = 0.38
f, ax = fig()
ax.bar(x - w / 2, [results["smooth"][m] for m in methods], w,
       color="#3f51b5", label="smooth shifts")
ax.bar(x + w / 2, [results["features"][m] for m in methods], w,
       color="#e8710a", label="distinct features")
ax.set(title="Variance reduction by method and dataset",
       ylabel="VR (higher = better)", xticks=x, ylim=(0, 1.05))
ax.set_xticklabels(methods)
ax.legend(fontsize=9)
print(render(f))

for ds in ("smooth", "features"):
    print(ds, {m: round(results[ds][m], 3) for m in methods})
print("FDARS_FENCE_OK")
```

The pattern mirrors the R reference: on **smooth global shifts**, elastic and constrained lead and landmark trails (broad oscillations give it few clean anchors); on **distinct features**, all three do well, with elastic and constrained excellent because the peaks are unambiguous.

### Elastic diagnostics

For the elastic method, `alignment_quality` decomposes the variance and `warp_statistics` summarizes the warps -- reporting *how much* work alignment did and *how* the total splits into amplitude and phase.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.alignment import karcher_mean, alignment_quality, warp_statistics

rng = np.random.default_rng(9)
n, m = 16, 140
t = np.linspace(0, 1, m)
base = np.exp(-((t - 0.35) ** 2) / 0.006) + 0.8 * np.exp(-((t - 0.70) ** 2) / 0.006)
data = np.zeros((n, m))
for i in range(n):
    w = t ** rng.uniform(0.7, 1.5)
    data[i] = rng.uniform(0.75, 1.25) * np.interp(t, (w - w.min()) / np.ptp(w), base)  # phase + a little amplitude

q = alignment_quality(data, t, lambda_=0.0, max_iter=15)
km = karcher_mean(data, t, max_iter=20)
ws = warp_statistics(np.asarray(km["gammas"]), t, confidence_level=0.95)

f, ax = fig()
labels = ["amplitude\nvariance", "phase\nvariance"]
vals = [float(q["amplitude_variance"]), float(q["phase_variance"])]
ax.bar(labels, vals, color=["#198754", "#6f42c1"])
for i, v in enumerate(vals):
    ax.text(i, v, f"{v:.4f}", ha="center", va="bottom", fontsize=9)
ax.set(title=f"Variance decomposition "
             f"(phase share {float(q['phase_amplitude_ratio']):.0%})",
       ylabel="variance")
print(render(f))

print(f"mean pointwise var ratio: {float(q['mean_variance_reduction']):.4f}   (key mean_variance_reduction)")
print(f"phase / amplitude ratio : {float(q['phase_amplitude_ratio']):.4f}")
print(f"mean warp complexity    : {float(q['mean_warp_complexity']):.4f}")
print(f"mean geodesic dist warps: {np.asarray(ws['geodesic_distances']).mean():.4f}")
print("FDARS_FENCE_OK")
```

The bar chart splits the total variation into an amplitude part (genuine shape differences) and a phase part (timing). Both bars are visible because this sample carries a little amplitude scaling alongside the phase warp, but phase still dominates (96 %) -- the printed phase/amplitude ratio confirms most of the spread was timing that alignment could remove. The pointwise variance ratio (about 0.06: most pointwise variance is removed) and the warp complexity quantify how much was removed and how hard the warps had to work to do it.

| `alignment_quality` key | Meaning |
|-------------------------|---------|
| `mean_variance_reduction` | Despite its name, the grid average of the pointwise post/pre variance ratio (0 = all variance removed, 1 = none); not the VR above, which is one minus a ratio of averages |
| `total_variance` | Total variance before decomposition |
| `amplitude_variance` / `phase_variance` | $\frac1n\sum_i\int(y_i-\bar y)^2$ of the aligned curves / the rest of the total (clamped at 0) |
| `phase_amplitude_ratio` | `phase_variance / total_variance` -- high means phase-dominated; scikit-fda's $R^2$ only when $C_R = 1$ (below) |
| `mean_warp_complexity` / `mean_warp_smoothness` | Average warp magnitude / roughness |
| `pointwise_variance_ratio` | Per-point post/pre variance ratio, shape `(m,)` |

A high `phase_amplitude_ratio` (near 1) confirms the variation is mostly timing -- precisely where alignment helps most.

### Kneip–Ramsay decomposition: `amplitude_phase_decomposition`

`alignment_quality` splits the variance in the simplest way: amplitude is the spread of the aligned curves, phase is what is left. Kneip & Ramsay (2008) add a correction factor for the change of the curves' $L^2$ energy under registration. `amplitude_phase_decomposition(data, registered, argvals)` computes their decomposition, the estimand of scikit-fda's `AmplitudePhaseDecomposition` (fdars-core tests it against scikit-fda 0.10.1 to about $10^{-12}$ on uniform grids with an odd number of points; with an even number of points the last interval uses the trapezoidal rule, so the integrals differ slightly from SciPy's). With $x_i$ the unregistered and $y_i$ the registered curves, bars their pointwise means and integrals by Simpson's rule:

$$
C_R = \frac{\sum_i \int x_i^2}{\sum_i \int y_i^2},\qquad
\mathrm{MSE}_{\text{amp}} = C_R\,\frac1n\sum_i\int (y_i-\bar y)^2,\qquad
\mathrm{MSE}_{\text{phase}} = C_R\int \bar y^{\,2} - \int \bar x^{\,2},
$$

$$
\mathrm{MSE}_{\text{total}} = \mathrm{MSE}_{\text{amp}} + \mathrm{MSE}_{\text{phase}} = \frac1n\sum_i\int (x_i-\bar x)^2,\qquad
R^2 = \frac{\mathrm{MSE}_{\text{phase}}}{\mathrm{MSE}_{\text{total}}}.
$$

The relation to `alignment_quality` (for the same registration) is exact: `total_variance` $=\mathrm{MSE}_{\text{total}}$, `amplitude_variance` $=\mathrm{MSE}_{\text{amp}}/C_R$ (the $C_R$ factor is omitted), `phase_variance` $=\max(\text{total} - \text{amplitude}, 0)$, and therefore `phase_amplitude_ratio` equals $R^2$ only when $C_R = 1$. $\mathrm{MSE}_{\text{phase}}$ is not clamped and can be slightly negative. The function takes any registration, not only an elastic one: pass the unregistered and the registered curves. `alignment_quality(data, t, max_iter=15)` runs the same Karcher alignment as `karcher_mean(data, t, max_iter=15)`, so the two can be compared directly:

```python exec="1" source="above" result="text"
import numpy as np
from fdars.alignment import karcher_mean, alignment_quality, amplitude_phase_decomposition

rng = np.random.default_rng(9)
n, m = 16, 140
t = np.linspace(0, 1, m)
base = np.exp(-((t - 0.35) ** 2) / 0.006) + 0.8 * np.exp(-((t - 0.70) ** 2) / 0.006)
data = np.zeros((n, m))
for i in range(n):
    w = t ** rng.uniform(0.7, 1.5)
    data[i] = np.interp(t, (w - w.min()) / np.ptp(w), base)
scaled = data * rng.uniform(0.7, 1.3, (n, 1))                  # add amplitude variation

for name, X in (("timing only", data), ("timing + scaling", scaled)):
    d = amplitude_phase_decomposition(X, np.asarray(karcher_mean(X, t, max_iter=15)["aligned_data"]), t)
    q = alignment_quality(X, t, max_iter=15)
    print(f"{name:17s} C_R {d['c_r']:.4f}  R^2 {d['r_squared']:.4f}  phase_amplitude_ratio {q['phase_amplitude_ratio']:.4f}"
          f"  |amplitude_variance * C_R - MSE_amp| {abs(q['amplitude_variance'] * d['c_r'] - d['mse_amplitude']):.1e}")
print("FDARS_FENCE_OK")
```

Here the registration changes the curves' energy by little ($C_R$ about 0.99), so $R^2$ and `phase_amplitude_ratio` differ only in the third or fourth decimal; the last column confirms the exact relation (zero up to rounding). Report $R^2$ (with $C_R$) when results must be comparable with scikit-fda or with the Kneip–Ramsay literature; `phase_amplitude_ratio` is a quick descriptive share.

---

## When each method succeeds -- and fails

Real data is messier than tidy examples. These scenarios show where each method shines and where it breaks.

```python exec="1" html="1" source="above"
import numpy as np
from scipy.signal import find_peaks
from docs_fig import fig, render
from fdars.alignment import karcher_mean

t = np.linspace(0, 1, 200)

# Scenario A: smooth global warp -- no clean features (elastic wins, landmark struggles)
rng = np.random.default_rng(101)
smooth = np.zeros((12, 200))
for i in range(12):
    ws_ = rng.uniform(-0.15, 0.15)
    tw = t + ws_ * np.sin(np.pi * t)
    tw = (tw - tw.min()) / np.ptp(tw)
    smooth[i] = np.sin(2 * np.pi * tw) + 0.3 * np.cos(6 * np.pi * tw)

# Scenario B: mixed 1-peak & 2-peak curves (elastic handles, landmark forced-template fails)
rng = np.random.default_rng(7)
mixed = np.zeros((12, 200))
for i in range(12):
    if i < 6:
        mixed[i] = 1.5 * np.exp(-300 * (t - rng.uniform(0.3, 0.5)) ** 2)
    else:
        mixed[i] = np.exp(-300 * (t - rng.uniform(0.2, 0.35)) ** 2) + \
                   np.exp(-300 * (t - rng.uniform(0.6, 0.75)) ** 2)

# Scenario C: noisy -- raw vs pre-smoothed elastic
rng = np.random.default_rng(3)
noisy = np.array([np.sin(2 * np.pi * (t - rng.uniform(-0.08, 0.08))) + rng.normal(0, 0.35, 200)
                  for _ in range(12)])
# simple moving-average pre-smoothing
kern = np.ones(11) / 11
smoothed = np.array([np.convolve(y, kern, mode="same") for y in noisy])

el_smooth = np.asarray(karcher_mean(smooth, t, max_iter=20)["aligned_data"])
el_mixed = np.asarray(karcher_mean(mixed, t, max_iter=20)["aligned_data"])
el_noisy_raw = np.asarray(karcher_mean(noisy, t, max_iter=20)["aligned_data"])
el_noisy_sm = np.asarray(karcher_mean(smoothed, t, max_iter=20)["aligned_data"])

f, axes = fig(ncols=3, figsize=(12.5, 3.6))
axes[0].plot(t, el_smooth.T, color="#198754", lw=0.9, alpha=0.5)
axes[0].plot(t, el_smooth.mean(0), color="#e8710a", lw=2.2)
axes[0].set(title="A: smooth warp -> elastic aligns cleanly", xlabel="t", ylabel="f(t)")

axes[1].plot(t, el_mixed.T, color="#3f51b5", lw=0.9, alpha=0.5)
axes[1].plot(t, el_mixed.mean(0), color="#e8710a", lw=2.2)
axes[1].set(title="B: mixed 1-/2-peak -> elastic copes", xlabel="t")

axes[2].plot(t, el_noisy_raw.mean(0), color="#dc3545", lw=2.0, label="raw (over-warps)")
axes[2].plot(t, el_noisy_sm.mean(0), color="#198754", lw=2.0, label="smooth then align")
axes[2].set(title="C: noisy -> smooth first", xlabel="t")
axes[2].legend(fontsize=8)
print(render(f))
print("FDARS_FENCE_OK")
```

Each panel isolates a regime where the method choice matters; the sharpened means are orange in A and B, red (raw) vs green (pre-smoothed) in C:

- **A -- elastic excels on smooth warping.** Broad overlapping oscillations have no clear anchors, so landmark detection has nothing to grab; the Fisher-Rao metric captures the continuous phase change naturally.
- **B -- elastic copes with a variable feature count, but the pointwise mean can still mix the regimes.** Half the curves have one peak, half have two. Elastic makes no template assumption; a landmark method with a fixed `expected_count=2` would force a spurious second peak onto the single-peak curves. But averaging pointwise after alignment is not free of the mixture: the orange mean here is a real peak near $t=0.37$ plus a spurious half-height bump near $t=0.82$ inherited from the two-peak half of the sample. When the feature count genuinely varies, cluster first (`elastic_dpmeans`, see [clustering without choosing k](alignment-inference.md#clustering-without-choosing-k-elastic-dp-means)) and average within clusters.
- **C -- smooth before aligning noisy data.** The SRSF differentiates the curve, so noise drives over-warping. Pre-smoothing (here a moving average; splines or a kernel smoother work too) or a larger `lambda_` tames it.

### Scenario summary

| Scenario | Best method | Why |
|----------|-------------|-----|
| Smooth global warping | Elastic | No features to anchor; optimal continuous warp |
| Independent feature shifts | Landmark | Guarantees feature-to-feature correspondence |
| Noisy data | Elastic (with `lambda_`) or pre-smoothing | Penalty / smoothing controls over-warping |
| Variable number of features | Elastic | No feature template required |
| Features + smooth variation between them | Constrained elastic | Anchors features *and* smooths between them |

---

## Decision guide

The tables below compare the three methods examined in detail on this page. For every method, including shift, affine, continuous, sparse, likelihood-based, Bayesian and DTW alignment, use the decision tree on [Choosing an Alignment Method](choosing-a-method.md).

| | Warping | Automation | Cost | Smoothness | Feature control |
|--|---------|-----------|------|-----------|-----------------|
| **Elastic** | Smooth diffeomorphism | Fully automatic | $O(nm^2)$ | High | None |
| **Landmark** | Monotone cubic (C1) | Needs feature type | $O(nm+nk)$ | High, but blind between knots | Full |
| **Constrained** | Smooth with anchors | Needs feature type | $O(nm^2/k)$ | High between anchors | Partial |
| **TSRVF** | (uses elastic) | Fully automatic | $O(nm^2)$ + PCA | High | None |

| Situation | Recommended |
|-----------|-------------|
| No prior on which features correspond; smooth timing differences | **Elastic** (`karcher_mean`) |
| Want a principled metric / amplitude-phase decomposition | **Elastic** + [Shape Analysis](shape-analysis.md) |
| Well-defined, domain-meaningful features; need guaranteed correspondence | **Landmark** ([Landmark Registration](landmark-registration.md)) |
| Features must align exactly *and* the warp between them should be smooth | **Constrained** ([`elastic_align_pair_constrained`](landmark-registration.md#landmarks-elastic-between-them)) |
| PCA / regression / clustering on aligned curves | **Elastic** + [TSRVF](tsrvf.md) |

### Pitfalls

| Method | Common pitfall | Mitigation |
|--------|----------------|-----------|
| Elastic | Over-warping ("pinching") on noisy data | Increase `lambda_`, or pre-smooth |
| Landmark | Mismatched landmark correspondence | Use a fixed count, raise the prominence threshold |
| Constrained | Too few landmarks = barely constrained | Detect more / multiple landmark types |
| TSRVF | Linearization error for curves far from the mean | Check reconstruction quality |

---

## A worked workflow

A typical analysis chains the methods: explore, detect features to *understand structure*, align with the method the structure suggests, then linearize with TSRVF for downstream statistics.

```python
import numpy as np
from scipy.signal import find_peaks
from fdars.alignment import karcher_mean, tsrvf_transform

# 1) explore, 2) understand structure via landmark counts
counts = [len(find_peaks(row, prominence=0.2)[0]) for row in data]
print("peaks per curve:", counts)   # variable count -> prefer elastic

# 3) align (elastic here, since the feature count varies)
km = karcher_mean(data, t, max_iter=15)

# 4) linearize for PCA on the tangent vectors
V = np.asarray(tsrvf_transform(data, t, max_iter=15)["tangent_vectors"])
Vc = V - V.mean(0)
s = np.linalg.svd(Vc, compute_uv=False)
cum = np.cumsum(s ** 2) / np.sum(s ** 2)
print("variance explained (first 3 PCs):", (cum[:3] * 100).round(1))
```

---

See [Elastic Alignment](elastic-alignment.md), [Advanced Elastic Alignment](advanced-alignment.md), [Landmark Registration](landmark-registration.md), and [TSRVF](tsrvf.md) for the individual methods, and [Shape Analysis](shape-analysis.md) for the amplitude/phase decomposition that alignment enables.

---

## References

The elastic framework, SRSF transform, Fisher-Rao metric, and the amplitude/phase distances used above:

- Srivastava, A. and Klassen, E. P. (2016). *Functional and Shape Data Analysis*. Springer Series in Statistics. Springer, New York. (Canonical reference for the SRSF, the Fisher-Rao metric, and the amplitude-phase geometry; see Ch. 4-8.)
- Srivastava, A., Wu, W., Kurtek, S., Klassen, E., and Marron, J. S. (2011). *Registration of Functional Data Using Fisher-Rao Metric*. arXiv:1103.3817. (Introduces the elastic alignment objective $\min_\gamma \lVert q_1 - (q_2\ast\gamma)\rVert$ and the amplitude/phase separation.)
- Tucker, J. D., Wu, W., and Srivastava, A. (2013). *Generative models for functional data using phase and amplitude separation*. Computational Statistics & Data Analysis, 61, 50-66. doi:10.1016/j.csda.2012.12.001. (Karcher mean under the elastic metric, variance decomposition, and the alignment-quality diagnostics.)
- Marron, J. S., Ramsay, J. O., Sangalli, L. M., and Srivastava, A. (2015). *Functional Data Analysis of Amplitude and Phase Variation*. Statistical Science, 30(4), 468-484. doi:10.1214/15-STS524. (Survey contrasting landmark registration with metric-based elastic alignment.)
- Kneip, A. and Gasser, T. (1992). *Statistical Tools to Analyze Data Representing a Sample of Curves*. The Annals of Statistics, 20(3), 1266-1305. (Foundational treatment of landmark registration and structural averaging.)
- Kneip, A. and Ramsay, J. O. (2008). *Combining Registration and Fitting for Functional Models*. Journal of the American Statistical Association, 103(483), 1155-1165. doi:10.1198/016214508000000517. (The amplitude/phase decomposition $\mathrm{MSE}_{\text{amp}}$, $\mathrm{MSE}_{\text{phase}}$, $R^2$, $C_R$.)

fdars companions: `vignette("elastic-alignment")`, `vignette("landmark-registration")`, `vignette("tsrvf")`, and `vignette("distance-metrics")` in the [R package](https://sipemu.github.io/fdars-r/).
