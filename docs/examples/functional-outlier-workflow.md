# A functional outlier-detection workflow

**The problem.** A curve can be an outlier in two very different ways. A **magnitude**
outlier is shifted away from the crowd but keeps the usual shape; a **shape** outlier
stays in the same value range but wiggles differently. A single detector rarely catches
both, so the practical workflow pairs two complementary views: the **magnitude–shape
plot** (MS-plot) exposes magnitude outliers, and the **outliergram** exposes shape
outliers that hide inside the normal value range.

This page builds a sample with both kinds of injected outlier and shows each tool
catching the type it is designed for.

![Functional Outlier-Detection Workflow — simulate normal plus magnitude and shape outliers, magnitude_shape MS-plot, outliergram MBD vs MEI parabola](../assets/diagrams/ex-functional-outlier-workflow.svg){ .fdars-diagram }

## A sample with two kinds of outlier

Start from 45 well-behaved curves, then inject three **magnitude** outliers (shifted up)
and three **shape** outliers (a high-frequency wiggle at the normal level).

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate

t = np.linspace(0, 1, 80)
normal = np.asarray(simulate(45, t, n_basis=6, seed=5))
sd = normal.std()
mag   = np.asarray(simulate(3, t, n_basis=6, seed=11)) + 6 * sd
shape = np.asarray(simulate(3, t, n_basis=6, seed=12)) + 2.5 * sd * np.sin(11 * np.pi * t)
X = np.vstack([normal, mag, shape])
is_mag   = np.zeros(len(X), bool); is_mag[45:48] = True
is_shape = np.zeros(len(X), bool); is_shape[48:51] = True

f, ax = fig()
ax.plot(t, normal.T, color="#adb5bd", lw=0.8, alpha=0.5)
for i, row in enumerate(X[is_mag]):
    ax.plot(t, row, color="#D55E00", lw=1.6, label="magnitude outliers" if i == 0 else None)
for i, row in enumerate(X[is_shape]):
    ax.plot(t, row, color="#4A90D9", lw=1.6, label="shape outliers" if i == 0 else None)
ax.set(title="45 normal curves + 3 magnitude + 3 shape outliers",
       xlabel="t", ylabel="x(t)")
ax.legend()
print(render(f))

# numeric check for the fig-1 claims: shape outliers share the normal curves'
# typical per-curve mean level (unlike the magnitude outliers, which are
# shifted ~6 normal-sds away by construction), but briefly poke outside the
# full normal envelope at their wiggle peaks
normal_env_lo, normal_env_hi = normal.min(), normal.max()
normal_curve_means = normal.mean(axis=1)
shape_curve_means = X[is_shape].mean(axis=1)
shape_z = (shape_curve_means - normal_curve_means.mean()) / normal_curve_means.std()
assert np.all(np.abs(shape_z) < 2.0), shape_z   # within the normal curves' typical spread
frac_outside = [np.mean((row < normal_env_lo) | (row > normal_env_hi)) for row in X[is_shape]]
assert all(0.05 < f < 0.3 for f in frac_outside), frac_outside
print("FDARS_FENCE_OK")
```

The magnitude outliers (orange) are shifted up for their *entire* domain — obvious
by eye and obviously at an unusual level. The shape outliers (blue) are the hard
case: their per-curve average level matches the normal curves exactly (unlike the
magnitude outliers), so a detector that only looks at overall level would miss
them. They do poke briefly outside the full min/max envelope of the 45 normal
curves — at the peaks of their high-frequency wiggle, about 11–21% of the domain
— but the defining signature is the *wiggle*, not a level shift.

## The MS-plot catches magnitude outliers

`magnitude_shape` returns two outlyingness scores per curve: **MO**, one minus
the curve's modified band depth (how far it sits from the bulk of the sample),
and **"shape" (here plotted as VO)**, the $L^2$ distance between the curve's
centred, normalised direction and the sample's mean direction — not the
Dai–Genton MS-plot's distance-to-centre fluctuation. Because both magnitude
outliers (shifted up) and shape outliers (wiggling) pull a curve's direction
away from the mean, both groups can show elevated VO; plotting VO against MO,
the magnitude outliers land in the **top-right corner** — both scores elevated,
not just MO.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate
from fdars.outliers import magnitude_shape

t = np.linspace(0, 1, 80)
normal = np.asarray(simulate(45, t, n_basis=6, seed=5)); sd = normal.std()
mag   = np.asarray(simulate(3, t, n_basis=6, seed=11)) + 6 * sd
shape = np.asarray(simulate(3, t, n_basis=6, seed=12)) + 2.5 * sd * np.sin(11 * np.pi * t)
X = np.vstack([normal, mag, shape])
is_mag = np.zeros(len(X), bool); is_mag[45:48] = True
is_shape = np.zeros(len(X), bool); is_shape[48:51] = True

ms = magnitude_shape(X)
mo, vo = np.asarray(ms["magnitude"]).ravel(), np.asarray(ms["shape"]).ravel()

f, ax = fig()
normal_mask = ~(is_mag | is_shape)
ax.scatter(mo[normal_mask], vo[normal_mask], color="#adb5bd", s=24, label="normal")
ax.scatter(mo[is_mag], vo[is_mag], color="#D55E00", s=45, label="magnitude")
ax.scatter(mo[is_shape], vo[is_shape], color="#4A90D9", s=45, label="shape")
ax.set(title="MS-plot: magnitude outliers sit top-right (high MO and VO)",
       xlabel="magnitude outlyingness (MO)", ylabel="variation outlyingness (VO)")
ax.legend()
print(render(f))

# numeric check: magnitude outliers are elevated on BOTH axes, not just MO
assert mo[is_mag].min() > mo[normal_mask].max(), (mo[is_mag].min(), mo[normal_mask].max())
assert vo[is_mag].min() > np.percentile(vo[normal_mask], 90)
print("FDARS_FENCE_OK")
```

The orange points sit in the top-right corner — elevated on both MO and VO, not
just MO; the blue shape outliers sit lower on VO and are tangled up with the
normal cloud on MO — the MS-plot alone would let them through.

## The outliergram catches shape outliers

The outliergram compares each curve's **modified band depth** (MBD) with its **modified
epigraph index** (MEI). Well-behaved curves fall on a characteristic parabola; a curve
whose shape is anomalous sits *below* it, and `outliergram` returns the flagged indices.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from fdars.simulation import simulate
from fdars.outliers import outliergram

t = np.linspace(0, 1, 80)
normal = np.asarray(simulate(45, t, n_basis=6, seed=5)); sd = normal.std()
mag   = np.asarray(simulate(3, t, n_basis=6, seed=11)) + 6 * sd
shape = np.asarray(simulate(3, t, n_basis=6, seed=12)) + 2.5 * sd * np.sin(11 * np.pi * t)
X = np.vstack([normal, mag, shape])
is_shape = np.zeros(len(X), bool); is_shape[48:51] = True

og = outliergram(X)
mei, mbd = np.asarray(og["mei"]).ravel(), np.asarray(og["mbd"]).ravel()
flagged = np.asarray(og["outliers"]).ravel()

# theoretical upper-bound parabola (Arribas-Gil & Romo 2014): well-behaved
# curves fall ON or BELOW it; shape outliers drop noticeably below it
n = len(X)
mei_grid = np.linspace(0, 1, 200)
parabola = (-2 / (n * (n - 1)) + 2 * (n + 1) / (n - 1) * mei_grid
            - 2 * n / (n - 1) * mei_grid ** 2)

f, ax = fig()
ax.plot(mei_grid, parabola, color="#495057", lw=1.3, ls="--", label="theoretical bound")
ax.scatter(mei, mbd, color="#adb5bd", s=24, label="all curves")
ax.scatter(mei[is_shape], mbd[is_shape], color="#4A90D9", s=45, label="injected shape")
if flagged.dtype == bool and flagged.any():
    ax.scatter(mei[flagged], mbd[flagged], facecolors="none",
               edgecolors="#D55E00", s=90, lw=1.8, label="flagged by outliergram")
ax.set(title="Outliergram: shape outliers drop below the parabola (2 of 3 flagged)",
       xlabel="modified epigraph index (MEI)", ylabel="modified band depth (MBD)")
ax.legend()
print(render(f))

# numeric check: the injected shape outliers sit well below the theoretical
# bound, while the magnitude outlier (not injected here, but any typical
# well-behaved curve) sits close to it; and exactly 2 of 3 are flagged
pred_at_shape = (-2 / (n * (n - 1)) + 2 * (n + 1) / (n - 1) * mei[is_shape]
                 - 2 * n / (n - 1) * mei[is_shape] ** 2)
assert np.all(pred_at_shape - mbd[is_shape] > 0.15), (pred_at_shape - mbd[is_shape])
assert flagged[is_shape].sum() == 2, flagged[is_shape]
print("FDARS_FENCE_OK")
```

The shape outliers now stand out — they are the points pulled down and away from the
theoretical parabola that the MS-plot could not distinguish, with 2 of the 3
injected shape outliers flagged by `outliergram` (the third sits closer to the
bound and is not flagged — no detector is perfect). Running **both** tools is
the reliable workflow: MS-plot for magnitude/amplitude, outliergram for shape,
and a curve flagged by either deserves a closer look.

## Parameters

| Function | Key argument | Meaning |
|---|---|---|
| `magnitude_shape(data)` | — | Returns `{"magnitude": MO, "shape": VO}` outlyingness scores |
| `outliergram(data, factor=1.5)` | `factor` | Tukey-style fence multiplier; larger = fewer curves flagged |
| `detect_outliers_lrt(data, alpha=…)` | `alpha` | Likelihood-ratio test for a hard outlier decision at level `alpha` |

## See also

- [Outlier detection — concept diagram](../analyze/outlier-detection.md) — the three outlier types and detection methods
- [Depth centrality](canadian-depth-centrality.md) — depth ranks curves; shallow curves are outlier candidates
- [Andrews wine — outlier detection](andrews-wine.md) — the same tools on a real dataset

## References

- Dai, W. & Genton, M. G. (2018). *Multivariate functional outlier detection.* Statistical Methods & Applications, 27, 231–250. (MS-plot)
- Arribas-Gil, A. & Romo, J. (2014). *Shape outlier detection and visualization for functional data: the outliergram.* Biostatistics, 15(4), 603–619.
