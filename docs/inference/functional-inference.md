# Functional Inference

Functional inference extends classical hypothesis testing to data where each observation is a curve. Instead of comparing scalar means with a $t$-test, you compare mean *functions*; instead of a pointwise confidence interval, you build a band that covers the entire domain simultaneously. The `fdars.inference` module provides these families of procedures:

| Family | Functions | What it tests | Returns |
|---|---|---|---|
| **Two-sample tests** | `t_perm_test`, `f_perm_test`, `two_sample_mean_test` | Equal mean curves between two groups | `{"statistic", "p_value", "n_perm"}` |
| **Simultaneous confidence bands** | `mean_scb`, `scb_two_sample_test` | Coverage of the mean curve / mean-difference curve | `{"lower","upper","center","half_width"}` or `{"statistic","p_value","n_perm"}` |
| **One-way functional ANOVA** | `oneway_anova_vstat` | Equal mean curves across $k \ge 2$ groups | `{"statistic", "p_value", "n_perm"}` |
| **PERMANOVA** | `permanova` | No difference in group centroids under **any** distance matrix ($k \ge 2$ groups; optional blocked permutations) | `{"statistic", "p_value", "r_squared", "ss_*", "df_*", "n_perm"}` |
| **PERMDISP** | `permdisp` | Equal dispersion (spread around the group centre) under any distance matrix | `{"statistic", "p_value", "parametric_p_value", "distances", "group_mean_distances", "df_*", "n_perm"}` |
| **Energy test** | `energy_test` | Equal distributions (location, spread or shape) under any distance matrix | `{"statistic", "p_value", "pairwise", "group_sizes", "n_perm"}` |

*Where* along the domain two mean curves differ is the subject of the [Interval-wise Inference](interval-inference.md) page (ITP regions, simultaneous bands with exceedance regions).

---

## Two-sample tests

![Permutation Test — observed statistic vs permutation null distribution](../assets/diagrams/inference-permutation-test.svg){ .fdars-diagram }

### Theory

Given two independent samples of curves $\{X_1^{(a)}, \dots, X_{n_a}^{(a)}\}$ and $\{X_1^{(b)}, \dots, X_{n_b}^{(b)}\}$, the null hypothesis $H_0 : \mu_a = \mu_b$ is tested by constructing a permutation null distribution. The observed test statistic is

$$
T_{\mathrm{obs}} \;=\; \left(\int_{\mathcal T}\bigl(\hat\mu_a(t) - \hat\mu_b(t)\bigr)^2\,dt\right)^{1/2}
$$

for `t_perm_test` (integrated $L^2$ distance between sample mean curves) or the analogous integrated $F$-ratio for `f_perm_test`. The permutation null pools all $n_a + n_b$ curves, re-draws a random split of size $n_a$ and $n_b$ via a seeded Fisher–Yates shuffle, and recomputes the statistic. After `n_perm` reshufflings the p-value is

$$
\hat p \;=\; \frac{\#\{T^* \ge T_{\mathrm{obs}}\} + 1}{n_{\mathrm{perm}} + 1}.
$$

The $+1$ numerator and denominator follow the standard conservative correction (Phipson & Smyth, 2010): the observed statistic is always counted once on both sides, preventing an exact $0/n$ p-value.

`two_sample_mean_test` projects both samples onto a shared FPC basis fitted on the pooled data and applies Hotelling $T^2$ on the difference of group score vectors; the p-value is asymptotic ($\chi^2$ with `ncomp` degrees of freedom) and `n_perm` is always `0`.

**Parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data_a` | `ndarray (n_a, m)` | — | First sample; rows are observations |
| `data_b` | `ndarray (n_b, m)` | — | Second sample; must have the same column count |
| `argvals` | `ndarray (m,)` | — | Shared evaluation grid |
| `n_perm` | `int` | `999` | Number of permutations (`t_perm_test`, `f_perm_test`) |
| `seed` | `int \| None` | `None` | RNG seed (`None` → fixed default `0`); `t_perm_test`, `f_perm_test` only |
| `ncomp` | `int` | `5` | FPC components for shared basis (`two_sample_mean_test` only) |

**Returns** a dict `{"statistic": float, "p_value": float, "n_perm": int}`.

```python exec="1" html="1" source="above"
import numpy as np
from docs_data import load_growth
from docs_fig import fig, render, fast
import fdars.inference as fi

age, X, meta = load_growth()
boys_idx = np.where(meta["sex"].values == "male")[0]
girls_idx = np.where(meta["sex"].values == "female")[0]
# Subset: first 20 boys and first 20 girls (keeps compute tiny)
A = X[boys_idx[:20]]
B = X[girls_idx[:20]]

n_perm = fast(199, 19)
r_t = fi.t_perm_test(A, B, age, n_perm=n_perm, seed=0)
r_f = fi.f_perm_test(A, B, age, n_perm=n_perm, seed=0)

# Build permutation null manually for the plot (reuse the same n_perm)
rng = np.random.default_rng(0)
pooled = np.vstack([A, B])
n_a = len(A)
stats_null = []
for _ in range(n_perm):
    perm = rng.permutation(len(pooled))
    ga = pooled[perm[:n_a]]
    gb = pooled[perm[n_a:]]
    diff = ga.mean(0) - gb.mean(0)
    # Simpson integration over age grid for the L2 statistic
    dt = np.diff(age)
    mid = (diff[:-1] ** 2 + diff[1:] ** 2) / 2.0
    stats_null.append(float(np.sqrt((mid * dt).sum())))

obs_t = float(r_t["statistic"])

f, (a0, a1) = fig(1, 2, figsize=(11.0, 3.8))

# Left: curves
colors = {"male": "#3f51b5", "female": "#e8710a"}
for i, idx in enumerate(boys_idx[:20]):
    a0.plot(age, X[idx], color="#3f51b5", lw=0.8, alpha=0.4)
for i, idx in enumerate(girls_idx[:20]):
    a0.plot(age, X[idx], color="#e8710a", lw=0.8, alpha=0.4)
a0.plot(age, A.mean(0), color="#3f51b5", lw=2.2, label="boys mean")
a0.plot(age, B.mean(0), color="#e8710a", lw=2.2, label="girls mean")
a0.set(title="Growth curves (20 boys / 20 girls)",
       xlabel="age (years)", ylabel="height (cm)")
a0.legend(fontsize=9)

# Right: permutation null histogram + observed statistic
a1.hist(stats_null, bins=15, color="#3f51b5", alpha=0.65, label="permutation null T*")
a1.axvline(obs_t, color="#dc3545", lw=2.2, ls="--",
           label=f"T_obs = {obs_t:.2f}")
tail = [s for s in stats_null if s >= obs_t]
if tail:
    a1.hist(tail, bins=6, color="#dc3545", alpha=0.75, label=f"tail (p ≈ {r_t['p_value']:.2f})")
a1.set(title="Permutation null vs observed statistic",
       xlabel="integrated L² distance", ylabel="count")
a1.legend(fontsize=9)

print(render(f))
print(f"t_perm_test:            statistic={r_t['statistic']:.3f}  p_value={r_t['p_value']:.3f}  n_perm={r_t['n_perm']}")
print(f"f_perm_test:            statistic={r_f['statistic']:.3f}  p_value={r_f['p_value']:.3f}  n_perm={r_f['n_perm']}")
print("FDARS_FENCE_OK")
```

---

## Simultaneous confidence bands

![Simultaneous Confidence Band — mean curve with SCB and pointwise CI](../assets/diagrams/inference-scb.svg){ .fdars-diagram }

### Theory

A pointwise confidence interval at level $1-\alpha$ covers the true mean $\mu(t)$ at each *individual* time point with probability $1-\alpha$; the family-wise coverage across the full domain can be much lower. A **simultaneous confidence band** controls coverage over the *entire* domain at once:

$$
P\!\Bigl(\mu(t) \in \bigl[\hat\mu(t) - h(t),\; \hat\mu(t) + h(t)\bigr] \;\forall\, t \in \mathcal T\Bigr) \;\ge\; 1 - \alpha.
$$

`mean_scb` uses the Degras (2011) multiplier bootstrap: generate `nb` independent multiplier vectors $\varepsilon^{(b)} \in \mathbb R^n$ (Gaussian or Rademacher), form the perturbed mean $\hat\mu^{(b)}(t) = n^{-1}\sum_i \varepsilon^{(b)}_i X_i(t)$, and take the $(1-\alpha)$ quantile of $\sup_t |\hat\mu^{(b)}(t)| / \hat\sigma(t)$ as the critical value $q_{1-\alpha}$. The half-width is then

$$
h(t) \;=\; q_{1-\alpha} \cdot \hat\sigma(t) / \sqrt{n},
$$

where $\hat\sigma(t)$ is the local-polynomial pointwise standard error estimated with the given `bandwidth`. The SCB is always wider than the pointwise CI because it must guard against the worst-case excursion over all of $t$ simultaneously.

`scb_two_sample_test` forms the paired difference $d_i(t) = X_i^{(a)}(t) - X_i^{(b)}(t)$ over the first $\min(n_a, n_b)$ rows and builds an SCB for the mean difference; the null $\mu_a = \mu_b$ is rejected when the band excludes zero at any $t$. The returned `statistic` is $\max_t |\hat\mu_d(t)| / h(t)$; it exceeds `1.0` when the null is rejected.

**Parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data` | `ndarray (n, m)` | — | Functional data matrix; `n >= 3` |
| `argvals` | `ndarray (m,)` | — | Evaluation grid |
| `bandwidth` | `float` | — | Kernel bandwidth for local-polynomial smoothing; must be positive |
| `nb` | `int` | `200` | Multiplier bootstrap replicates |
| `confidence` | `float` | `0.95` | Simultaneous coverage level, in `(0, 1)` |
| `multiplier` | `str` | `"gaussian"` | Multiplier distribution: `"gaussian"` or `"rademacher"` |

`mean_scb` returns `{"lower": ndarray, "upper": ndarray, "center": ndarray, "half_width": ndarray}` — each shape `(m,)`.

`scb_two_sample_test` takes `data_a`, `data_b`, `argvals`, `bandwidth` (plus the same optional parameters) and returns `{"statistic": float, "p_value": float, "n_perm": int}` with `n_perm` always `0`.

!!! tip "Where does the band exclude zero?"
    `scb_two_sample_test` gives only the decision. `scb_two_sample_band` takes the same arguments and also returns the band for the mean difference (`estimate`, `lower`, `upper`) and the `regions` of $t$ where it excludes zero, with their direction; `itp_two_pop_regions` answers the same question with the interval-wise testing procedure. See [Interval-wise Inference](interval-inference.md#where-do-the-means-differ-itp_two_pop_regions).

```python exec="1" html="1" source="above"
import numpy as np
from docs_data import load_canadian_weather
from docs_fig import fig, render, fast
import fdars.inference as fi

day, X, meta = load_canadian_weather()
# Subsample: every 4th day → 92-point grid; first 15 stations
step = 4
day_sub = day[::step]
X_sub = X[:15, ::step]

bandwidth = (day_sub[-1] - day_sub[0]) / 6.0  # ~60 days
nb = fast(200, 50)

scb = fi.mean_scb(X_sub, day_sub, bandwidth=bandwidth, nb=nb, confidence=0.95)
center = np.asarray(scb["center"])
lower  = np.asarray(scb["lower"])
upper  = np.asarray(scb["upper"])
hw     = np.asarray(scb["half_width"])

# Pointwise ±1.96·SE for comparison
se = np.std(X_sub, axis=0, ddof=1) / np.sqrt(X_sub.shape[0])
pw_lo = center - 1.96 * se
pw_hi = center + 1.96 * se

f, ax = fig(figsize=(9.0, 4.2))
for xi in X_sub:
    ax.plot(day_sub, xi, color="#6c757d", lw=0.5, alpha=0.25)
ax.fill_between(day_sub, pw_lo, pw_hi, color="#e8710a", alpha=0.35,
                label="95% pointwise CI (narrower)")
# SCB drawn as outline, not fill: its half-width is close to the pointwise
# one here, so a second fill would be hidden under the first.
ax.plot(day_sub, lower, color="#3f51b5", lw=1.6, ls="--",
        label="95% simultaneous band (SCB)")
ax.plot(day_sub, upper, color="#3f51b5", lw=1.6, ls="--")
ax.plot(day_sub, center, color="#3f51b5", lw=2.2, label="mean curve")
ax.set(title="Canadian temperature — simultaneous vs pointwise confidence bands",
       xlabel="day of year", ylabel="temperature (°C)")
ax.legend(fontsize=9)

print(render(f))
print(f"mean_scb:   mean half_width = {hw.mean():.3f} °C  (95% SCB, nb={nb})")
print(f"pointwise:  mean half_width = {(1.96 * se).mean():.3f} °C  (95% CI)")
print("FDARS_FENCE_OK")
```

---

## One-way functional ANOVA

![One-way Functional ANOVA — between-group and within-group variation](../assets/diagrams/inference-anova.svg){ .fdars-diagram }

### Theory

Functional ANOVA decomposes the total variation across $n$ curves from $k$ groups into a **between-group** term (separation of group mean curves from the grand mean) and a **within-group** term (spread of individual curves around their group mean). Denote the grand mean $\bar\mu(t) = n^{-1}\sum_i X_i(t)$, group means $\bar\mu_g(t) = n_g^{-1}\sum_{i \in g} X_i(t)$, and group sizes $n_g$. The decomposition is

$$
\underbrace{\sum_i\!\int_{\mathcal T}\!\bigl(X_i(t)-\bar\mu(t)\bigr)^2 dt}_{\text{total}}
\;=\;
\underbrace{\sum_g n_g\!\int_{\mathcal T}\!\bigl(\bar\mu_g(t)-\bar\mu(t)\bigr)^2 dt}_{\text{between}}
\;+\;
\underbrace{\sum_g\sum_{i\in g}\!\int_{\mathcal T}\!\bigl(X_i(t)-\bar\mu_g(t)\bigr)^2 dt}_{\text{within}}.
$$

`oneway_anova_vstat` computes the V-statistic (Shen & Faraway, 2004; Zhang & Liang, 2014), which aggregates the between-group separation over the domain and applies a Satterthwaite $\chi^2$ approximation to its asymptotic null distribution. Unlike the permutation-based `fanova` (in `fdars.regression`), `oneway_anova_vstat` is a single-pass computation whose `n_perm` is always `0`.

!!! note "Integer group labels required"
    `groups` must be a 1-D `int64` array of **non-negative** labels. Map string or categorical labels to `0, 1, 2, ...` before calling. Labels need not be contiguous — any distinct non-negative `int64` values define the groups.

**Parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `data` | `ndarray (n, m)` | — | Functional data matrix |
| `groups` | `ndarray (n,)` int64 | — | Non-negative integer group labels |
| `argvals` | `ndarray (m,)` | — | Evaluation grid |

**Returns** `{"statistic": float, "p_value": float, "n_perm": int}` with `n_perm` always `0`.

```python exec="1" html="1" source="above"
import numpy as np
from docs_data import load_canadian_weather
from docs_fig import fig, render, fast
import fdars.inference as fi

day, X, meta = load_canadian_weather()
regions = meta["region"].values
unique_regions = sorted(set(regions))
region_map = {r: i for i, r in enumerate(unique_regions)}
groups_all = np.array([region_map[r] for r in regions], dtype=np.int64)

# Downsample: every 5th day → 73-point grid
step = 5
day_sub = day[::step]
X_sub = X[:, ::step]

r_anova = fi.oneway_anova_vstat(X_sub, groups_all, day_sub)

f, ax = fig(figsize=(9.0, 4.2))
palette = ["#3f51b5", "#e8710a", "#198754", "#dc3545"]
for g, region in enumerate(unique_regions):
    idx = np.where(groups_all == region_map[region])[0]
    color = palette[g % len(palette)]
    for i in idx:
        ax.plot(day_sub, X_sub[i], color=color, lw=0.7, alpha=0.35)
    ax.plot(day_sub, X_sub[idx].mean(0), color=color, lw=2.4,
            label=f"{region} (n={len(idx)})")
ax.set(title="Canadian temperature by region — functional ANOVA groups",
       xlabel="day of year", ylabel="temperature (°C)")
ax.legend(fontsize=9)

print(render(f))
print(f"oneway_anova_vstat: statistic={r_anova['statistic']:.2f}  "
      f"p_value={r_anova['p_value']:.4f}  n_perm={r_anova['n_perm']}")
print("FDARS_FENCE_OK")
```

---

## Functional linear model inference

Two additional functions test the scalar-on-function regression model $Y_i = \int X_i(t)\,\beta(t)\,dt + \varepsilon_i$ fitted via `fregre_lm` with `n_comp` FPC components. Both are asymptotic (no permutations; `n_perm` always `0`).

**`flm_f_test(data, response, n_comp=5)`** — overall F-test for the regression. A significant result (small `p_value`) means the functional predictor explains a statistically significant fraction of the variance in the scalar response, i.e. the regression is globally meaningful.

**`flm_gof_test(data, response, n_comp=5)`** — Ramsey–RESET-style goodness-of-fit test. A significant result (small `p_value`) indicates that the functional linear specification is inadequate: a nonlinear effect of the functional predictor is present.

Both accept `data` of shape `(n, m)`, a 1-D `response` of length `n`, and an optional `n_comp` (default `5`; must satisfy `n > n_comp + 4` for sufficient residual degrees of freedom).

**Returns** `{"statistic": float, "p_value": float, "n_perm": int}`.

```python exec="1" html="1" source="above"
import numpy as np
from docs_data import load_tecator
from docs_fig import fig, render
import fdars.inference as fi
import fdars.regression as fr

wav, X, meta = load_tecator()
fat = meta["fat"].values
# Subset: 80 samples drawn at random (docs/data/tecator.csv rows are sorted
# in runs by fat content, so "first 80 rows" would be a biased, low-fat slice)
rng = np.random.default_rng(0)
idx = rng.choice(len(fat), 80, replace=False)
X_sub = X[idx]
fat_sub = fat[idx]

r_f   = fi.flm_f_test(X_sub, fat_sub, n_comp=3)
r_gof = fi.flm_gof_test(X_sub, fat_sub, n_comp=3)
lm = fr.fregre_lm(X_sub, fat_sub, n_comp=3)
fitted = np.asarray(lm["fitted_values"])

assert r_f["p_value"] < 0.05, "expected the FLM to be globally significant on this subset"

f, ax = fig(figsize=(7.5, 4.0))
ax.scatter(fat_sub, fitted, s=18, color="#3f51b5", alpha=0.65)
lims = [min(fat_sub.min(), fitted.min()), max(fat_sub.max(), fitted.max())]
ax.plot(lims, lims, color="#6c757d", lw=1.2, ls="--", label="y = ŷ")
ax.set(title=f"Tecator: fitted vs observed fat (R²={lm['r_squared']:.2f}, "
             f"F p={r_f['p_value']:.1e})",
       xlabel="observed fat (%)", ylabel="fitted fat (%)")
ax.legend(fontsize=9)

print(render(f))
print(f"flm_f_test:   statistic={r_f['statistic']:.3f}  p_value={r_f['p_value']:.2e}")
print(f"flm_gof_test: statistic={r_gof['statistic']:.3f}  p_value={r_gof['p_value']:.3f}")
print("FDARS_FENCE_OK")
```

!!! tip "Which test to use?"
    - Run `flm_f_test` first: a non-significant result means the functional predictor is not useful at all.
    - If `flm_f_test` is significant, run `flm_gof_test`: a significant result flags that the linear model is misspecified and a nonlinear extension may be warranted.

---

## PERMANOVA on a distance matrix

The tests above compare mean curves in $L^2$. **PERMANOVA** (Anderson 2001) only needs a matrix of pairwise distances, so you choose what "different" means: $L^2$ for overall differences, an elastic amplitude distance for differences in shape after alignment, a phase distance for differences in timing, DTW or SBD for time series.

### Theory

For $N$ observations in $k$ groups of sizes $n_g$ with distances $d_{ij}$, the sums of squares are computed from the distances alone,

$$
SS_T = \frac{1}{N}\sum_{i<j} d_{ij}^2, \qquad
SS_W = \sum_g \frac{1}{n_g}\sum_{\substack{i<j\\ i,j \in g}} d_{ij}^2, \qquad
SS_A = SS_T - SS_W ,
$$

and the pseudo-$F$ statistic is

$$
F = \frac{SS_A/(k-1)}{SS_W/(N-k)}, \qquad R^2 = SS_A / SS_T .
$$

For Euclidean distances this is the classical one-way ANOVA $F$ on the points; for other distances it compares group centroids in the space the distance defines. The p-value is $(1 + \#\{F^* \ge F\})/(n_{\text{perm}} + 1)$ over `n_perm` random relabellings of the groups. Each permutation is seeded from `seed`, so results are reproducible. The statistic, sums of squares and $R^2$ match R's `vegan::adonis2` for a single factor.

| Parameter | Default | Description |
|---|---|---|
| `dist` | — | symmetric `(n, n)` distance matrix with zero diagonal |
| `labels` | — | non-negative integer group labels (any integer dtype), at least 2 groups and $N > k$ |
| `n_perm` | `999` | permutations; `0` skips them and reports `p_value = 1.0` |
| `seed` | `42` | permutation seed |
| `strata` | `None` | non-negative integer stratum per observation; labels are then permuted only within strata (see [Blocked permutations](#blocked-permutations-with-strata)) |

The 24 curves below fall into three groups that differ **only in when** the peak occurs; peak heights vary within each group.

```python exec="1" source="above" result="text"
import numpy as np
import fdars.inference as fi
from fdars.metric import lp_self_1d
from fdars.alignment import amplitude_self_distance_matrix, phase_self_distance_matrix

rng = np.random.default_rng(12)
t = np.linspace(0, 1, 60)
groups = np.repeat([0, 1, 2], 8)
X = np.array([rng.uniform(0.8, 1.2)                                  # height varies within groups
              * np.exp(-0.5 * ((t - 0.45 - 0.05 * g - rng.normal(0, 0.01)) / 0.08) ** 2)
              for g in groups])                                     # peak at 0.45, 0.50, 0.55

for name, D in [("L2", lp_self_1d(X, t)),
                ("elastic amplitude", amplitude_self_distance_matrix(X, t)),
                ("elastic phase", phase_self_distance_matrix(X, t))]:
    r = fi.permanova(np.asarray(D), groups, n_perm=999, seed=1)
    print(f"{name:18s} pseudo-F={r['statistic']:6.2f}  R2={r['r_squared']:.2f}  p={r['p_value']:.3f}")
print("FDARS_FENCE_OK")
```

The $L^2$ test detects a difference but cannot say what kind. The elastic decomposition can: after alignment the group shapes are indistinguishable (amplitude: $p \approx 0.4$), while the timing differs strongly (phase: $R^2 = 0.85$). The Align section's `elastic_phase_amplitude_test` runs both tests, plus a joint one, from the raw curves in one call.

!!! warning "Location or spread?"
    PERMANOVA tests whether the group centroids differ, but with unbalanced group sizes it is also sensitive to differences in **dispersion** (Anderson 2001). If one group is merely more variable, a significant result does not imply that its centre is shifted. Run `permdisp` next to it ([below](#permdisp-differences-in-dispersion)).

### Blocked permutations with `strata`

When a nuisance factor (batch, site, operator, day) shifts the curves and is unevenly spread over the groups, free relabelling breaks the link between the nuisance factor and the curves, and its effect is counted as a group effect. With `strata=` a stratum label per observation, `permanova` permutes the group labels only within strata (blocked permutations, as `vegan::adonis2(..., permutations = how(blocks = strata))`). Every permuted data set then keeps the stratum composition of each group, so the reference distribution includes the nuisance effect, and the test is exact for "no group effect within strata". The statistic, sums of squares and $R^2$ are unchanged; only the p-value differs. `energy_test` and `permdisp` take the same argument.

Below, batch 1 reads 0.3 higher everywhere, and 15 of the 20 treated curves are in batch 1:

```python exec="1" source="above" result="text"
import numpy as np
import fdars.inference as fi
from fdars.metric import lp_self_1d

rng = np.random.default_rng(4)
t = np.linspace(0, 1, 60)
shape = np.exp(-0.5 * ((t - 0.5) / 0.12) ** 2)
# Two batches of 20 curves; batch 1 reads 0.3 higher everywhere.
# The treatment has no effect, but it is unevenly spread over the batches.
batch = np.repeat([0, 1], 20)
treat = np.concatenate([np.repeat([0, 1], [15, 5]), np.repeat([0, 1], [5, 15])])
X = (rng.normal(1.0, 0.15, 40)[:, None] * shape + 0.3 * batch[:, None]
     + rng.normal(0, 0.05, (40, t.size)))

for name, data in [("no treatment effect", X), ("treatment +0.15 at the peak", X + 0.15 * treat[:, None] * shape)]:
    D = np.asarray(lp_self_1d(data, t))
    free = fi.permanova(D, treat, n_perm=999, seed=1)
    blocked = fi.permanova(D, treat, n_perm=999, seed=1, strata=batch)
    print(f"{name:28s} pseudo-F={free['statistic']:5.2f}  free p={free['p_value']:.3f}  "
          f"within-batch p={blocked['p_value']:.3f}")
print("FDARS_FENCE_OK")
```

Without any treatment effect, free permutations report a treatment effect ($p = 0.006$), because the treated group is mostly batch 1; within batches, there is none ($p = 0.685$). With a real effect of 0.15 at the peak, the blocked test detects it ($p = 0.026$). Blocking needs both groups present in each stratum: within a stratum that holds only one group, permuting changes nothing.

### PERMDISP: differences in dispersion

**PERMDISP** (Anderson 2006) tests whether the groups are equally spread around their centres. The distance matrix is embedded in principal coordinates (PCoA; axes with negative eigenvalues are kept as imaginary axes, so non-Euclidean distances are handled), each observation's distance $z_i$ to its group centre is computed, and a one-way ANOVA $F$ statistic compares the mean $z_i$ across groups. The p-value comes from permuting the residuals $z_i - \bar z_g$; `parametric_p_value` is the $F$-distribution p-value on $(k-1, N-k)$ degrees of freedom. This is R's `vegan::betadisper` followed by `permutest`.

| Parameter | Default | Description |
|---|---|---|
| `dist`, `labels`, `n_perm`, `seed`, `strata` | | as for `permanova` (residuals are permuted within strata) |
| `kind` | `"centroid"` | group centre: `"centroid"` (Anderson's centroid) or `"median"` (spatial median, vegan's default) |
| `bias_adjust` | `False` | multiply each $z_i$ by $\sqrt{n_g/(n_g-1)}$ before the ANOVA (vegan `bias.adjust = TRUE`, Stier et al. 2013); corrects the downward bias of the dispersion of small groups; needs at least 2 observations per group |

`group_mean_distances` are the group dispersions (mean $z_i$), in increasing label order; `distances` are the $z_i$ in input order.

### Energy test: any difference in distribution

PERMANOVA compares centres and PERMDISP compares spreads. The **energy test** (Székely and Rizzo 2004; the $k$-sample form in Rizzo and Székely 2010) compares whole distributions. With $M_{gh}$ the mean distance between members of groups $g$ and $h$ (for $g = h$ including the zero diagonal), the energy distance between two groups is

$$
e(g, h) = \frac{n_g n_h}{n_g + n_h}\bigl(2M_{gh} - M_{gg} - M_{hh}\bigr),
\qquad E = \sum_{g<h} e(g, h),
$$

and the p-value is $(1 + \#\{E^* \ge E\})/(n_{\text{perm}} + 1)$ over `n_perm` label permutations. For distances of negative type, which include the Euclidean and any $L^2$ distance, $e(g, h)$ is zero only when the two distributions are equal, so the test is consistent against any difference: location, spread or shape. For other distances it is still a valid permutation test, but it can miss some differences. `pairwise` holds the $k \times k$ matrix of $e(g, h)$, in increasing label order, to see which groups differ. Statistic and pairwise values match R's `energy::eqdist.etest` and `energy::edist`. The parameters are `dist`, `labels`, `strata`, `n_perm` and `seed`, as for `permanova`.

### Location, dispersion, or both

Three groups of 20 curves share one peak shape and differ in its height: a control group, a group whose peak is 25 % higher on average, and a group with the same mean height whose heights vary four times as much. Each test is run on $L^2$ distances, first for control against each other group, then for all three groups at once.

```python exec="1" source="above" result="text"
import numpy as np
import fdars.inference as fi
from fdars.metric import lp_self_1d

rng = np.random.default_rng(3)
t = np.linspace(0, 1, 60)
shape = np.exp(-0.5 * ((t - 0.5) / 0.12) ** 2)

def curves(height_mean, height_sd, n=20):
    heights = rng.normal(height_mean, height_sd, n)
    return heights[:, None] * shape + rng.normal(0, 0.05, (n, t.size))

control = curves(1.0, 0.10)
higher = curves(1.25, 0.10)      # location: peak 25 % higher on average
spread = curves(1.0, 0.40)       # dispersion: same mean, heights vary 4x more

labels = np.repeat([0, 1], 20)
for name, other in [("location", higher), ("dispersion", spread)]:
    D = np.asarray(lp_self_1d(np.vstack([control, other]), t))
    pa = fi.permanova(D, labels, n_perm=999, seed=1)
    pd = fi.permdisp(D, labels, n_perm=999, seed=1)
    en = fi.energy_test(D, labels, n_perm=999, seed=1)
    print(f"{name:10s}  PERMANOVA p={pa['p_value']:.3f}  PERMDISP p={pd['p_value']:.3f} "
          f"(dispersions {np.round(pd['group_mean_distances'], 3).tolist()})  energy p={en['p_value']:.3f}")

# all three groups at once: which pairs differ?
D3 = np.asarray(lp_self_1d(np.vstack([control, higher, spread]), t))
labels3 = np.repeat([0, 1, 2], 20)
en = fi.energy_test(D3, labels3, n_perm=999, seed=1)
print(f"\n3 groups: E={en['statistic']:.2f}  p={en['p_value']:.3f}  sizes={en['group_sizes'].tolist()}")
print("pairwise e-distances (control, higher, spread):")
print(np.round(en["pairwise"], 2))
pdm = fi.permdisp(D3, labels3, n_perm=999, seed=1, kind="median", bias_adjust=True)
print(f"PERMDISP (spatial median, bias-adjusted): F={pdm['statistic']:.1f}  p={pdm['p_value']:.3f}  "
      f"dispersions {np.round(pdm['group_mean_distances'], 3).tolist()}")
print("FDARS_FENCE_OK")
```

The three tests separate the two kinds of difference. A shift in location is detected by PERMANOVA and the energy test, not by PERMDISP. A difference in spread is detected by PERMDISP and the energy test, not by PERMANOVA (here, with equal group sizes, PERMANOVA does not react to the spread). The energy test detects both, but by itself it does not say which kind of difference it found. With three groups, the pairwise e-distances are largest for control against the shifted group (1.0), and the spatial-median PERMDISP finds the larger dispersion of the third group. A practical order: energy test for "is there any difference", then PERMANOVA and PERMDISP for "in location, in spread, or both". If PERMDISP rejects, read a significant PERMANOVA with care, especially with unequal group sizes.

---

## References

1. Ramsay, J. O., and Silverman, B. W. (2005). *Functional Data Analysis*, 2nd ed. Springer. — Chapter 13: statistical inference for functional data; the basis for `t_perm_test` and `f_perm_test`.
2. Degras, D. (2011). "Simultaneous confidence bands for nonparametric regression with functional data." *Statistica Sinica*, 21(4), 1735–1765. — multiplier bootstrap SCB methodology behind `mean_scb` and `scb_two_sample_test`.
3. Zhang, J.-T. (2014). *Analysis of Variance for Functional Data*. CRC Press. — the asymptotic V-statistic for functional ANOVA underlying `oneway_anova_vstat`.
4. Phipson, B., and Smyth, G. K. (2010). "Permutation P-values should never be zero: calculating exact P-values when permutations are randomly drawn." *Statistical Applications in Genetics and Molecular Biology*, 9(1). — justification of the `(#perm ≥ T_obs + 1) / (n_perm + 1)` convention.
5. Anderson, M. J. (2001). "A new method for non-parametric multivariate analysis of variance." *Austral Ecology*, 26(1), 32–46. — the distance-based pseudo-F behind `permanova`.
6. Anderson, M. J. (2006). "Distance-based tests for homogeneity of multivariate dispersions." — the PCoA distances to group centres behind `permdisp`.
7. Rizzo, M. L., and Székely, G. J. (2010). "DISCO analysis: A nonparametric extension of analysis of variance." *The Annals of Applied Statistics*, 4(2), 1034–1055. — the $k$-sample energy statistic behind `energy_test`.
