# Tecator Spectra: Inline Quality Monitoring

**Dataset:** Tecator — near-infrared absorbance spectra (100 channels,
850–1050 nm) of 240 finely minced meat samples, each with a lab-measured fat
content.

A meat processor wants to run its near-infrared (NIR) spectrometer *inline*:
every sample that comes off the line is scanned, and the operator needs an
automatic flag whenever a spectrum drifts away from on-spec product. Because each
measurement is a whole absorbance **curve**, this is a
[functional statistical-process-monitoring](../monitoring/spm.md) problem. We
treat samples with **fat below 25 %** as in-specification (normal production),
learn their curve distribution in Phase I, then monitor the out-of-spec
(high-fat) samples in Phase II — using several detection strategies (Shewhart,
run rules, an EWMA chart) and finally a diagnostic decomposition that points back
to the spectral region responsible.

The two groups overlap heavily in raw spectral space, but subtle shape
differences — particularly in the 930–1000 nm fat-absorption region —
distinguish them, and the monitor learns those differences from in-spec data
alone.

![Tecator Spectra Inline Quality Monitoring — SPM Phase I FPCA baseline, Phase II T2 and SPE control charts, EWMA, per-PC contributions](../assets/diagrams/ex-tecator-monitoring.svg){ .fdars-diagram }

## The data

We work on the **raw absorbance** spectra (as the R reference does), splitting on
fat content: `fat < 25 %` is in-spec, the rest out-of-spec.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render
from docs_data import load_tecator

wl, X, meta = load_tecator()
fat = meta["fat"].to_numpy()
in_spec = fat < 25
assert int(in_spec.sum()) == 166 and int((~in_spec).sum()) == 74, (
    int(in_spec.sum()), int((~in_spec).sum()))

f, ax = fig()
ax.plot(wl, X[in_spec].T, color="#3f51b5", lw=0.4, alpha=0.35)
ax.plot(wl, X[~in_spec].T, color="#e8710a", lw=0.4, alpha=0.5)
ax.plot([], [], color="#3f51b5", label=f"in-spec, fat < 25 % ({int(in_spec.sum())})")
ax.plot([], [], color="#e8710a", label=f"out-of-spec ({int((~in_spec).sum())})")
ax.axvspan(930, 1000, color="#dc3545", alpha=0.06)
ax.set(title="Tecator NIR absorbance spectra",
       xlabel="wavelength (nm)", ylabel="absorbance")
ax.legend(loc="upper left")
print(render(f))
print("FDARS_FENCE_OK")
```

The out-of-spec spectra (orange) sit slightly higher, especially in the shaded
930–1000 nm fat band, but the overlap with the in-spec cloud is substantial —
which is exactly why a shape-aware control chart earns its keep.

## Phase I — calibration and component selection

Phase I builds an FPCA control chart from in-spec samples only. We first fit a
generous model to get the eigenvalue spectrum, then let
`fdars.spm.select_ncomp` pick the number of components by the cumulative-variance
rule (≥ 90 %), and refit the chart at $\alpha = 0.01$.

```python exec="1" html="1" source="above"
import numpy as np
from docs_fig import fig, render, plt
from docs_data import load_tecator
from fdars.spm import spm_phase1, select_ncomp

wl, X, meta = load_tecator()
fat = meta["fat"].to_numpy()
wl = np.ascontiguousarray(wl, dtype=np.float64)
in_spec = fat < 25
Xtr = np.ascontiguousarray(X[in_spec], dtype=np.float64)

prelim = spm_phase1(Xtr, wl, ncomp=10, alpha=0.01)
eig = np.asarray(prelim["eigenvalues"])
cum = np.cumsum(eig) / eig.sum()
ncomp = int(select_ncomp(np.ascontiguousarray(eig),
                         method="cumulative_variance", threshold=0.90))

pcs = np.arange(1, len(eig) + 1)
f, (a1, a2) = plt.subplots(1, 2, figsize=(9.0, 3.6))
a1.bar(pcs, eig, color="#3f51b5", width=0.6)
a1.axvline(ncomp + 0.5, color="#e8710a", ls="--")
a1.set(title="Scree plot", xlabel="component", ylabel="eigenvalue", yscale="log")
a2.plot(pcs, cum, "o-", color="#3f51b5")
a2.axhline(0.90, color="#e8710a", ls="--")
a2.axvline(ncomp + 0.5, color="#e8710a", ls="--", alpha=0.5)
a2.set(title="Cumulative variance", xlabel="component",
       ylabel="variance explained", ylim=(0, 1.02))
f.suptitle(f"Component selection: variance-90 % rule picks {ncomp} PC", y=1.02)
assert ncomp == 1, ncomp
print(render(f))
print("FDARS_FENCE_OK")
```

PC1 alone explains almost all the variance in the raw spectra, so the rule
selects a **single component**. That is characteristic of NIR data: one dominant
mode (broadly, an overall absorbance level/tilt) carries the bulk of the between-
sample variation, with the fat signal riding on it.

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render
from docs_data import load_tecator
from fdars.spm import spm_phase1, select_ncomp

wl, X, meta = load_tecator()
fat = meta["fat"].to_numpy()
wl = np.ascontiguousarray(wl, dtype=np.float64)
in_spec = fat < 25
Xtr = np.ascontiguousarray(X[in_spec], dtype=np.float64)

eig = np.asarray(spm_phase1(Xtr, wl, ncomp=10, alpha=0.01)["eigenvalues"])
ncomp = int(select_ncomp(np.ascontiguousarray(eig),
                         method="cumulative_variance", threshold=0.90))
chart = spm_phase1(Xtr, wl, ncomp=ncomp, alpha=0.01)
p1t2 = np.asarray(chart["t2"])

assert len(p1t2) == 83 and len(Xtr) == 166, (len(p1t2), len(Xtr))

obs = np.arange(1, len(p1t2) + 1)
f, ax = fig()
ax.vlines(obs, 0, p1t2, color="#c7cbe0", lw=0.8)
ax.scatter(obs, p1t2, s=14, color="#3f51b5", zorder=3)
ax.axhline(chart["t2_limit"], color="#e8710a", ls="--", lw=1.3, label="T² UCL")
ax.set(title=f"Phase I control chart ({len(p1t2)} calibration samples of "
             f"{len(Xtr)} in-spec, ncomp = {ncomp})",
       xlabel="calibration sample", ylabel="Hotelling $T^2$")
ax.legend(loc="upper right")
print(f"T2 limit : {chart['t2_limit']:.3f}")
print(f"SPE limit: {chart['spe_limit']:.3f}")
print(render(f))
print("FDARS_FENCE_OK")
```

Almost every calibration point sits below its UCL, confirming a clean
calibration split. Note the asymmetry in the title: `spm_phase1` holds out
half of the 166 in-spec spectra to independently estimate the control limits,
then returns `t2` only for the 83-curve calibration half it actually used —
its docstring says `t2 (n,)`, so the shorter length is a documented-vs-actual
mismatch worth keeping in mind rather than a different sample. The Phase I
chart returns the mean function, FPCA `loadings`, integration `weights`,
`eigenvalues`, and the two limits `t2_limit`/`spe_limit`.

## Phase II — monitoring the out-of-spec stream

`spm_monitor` projects each out-of-spec spectrum onto the Phase I model and
returns its Hotelling $T^2$ and SPE (Q) statistics with alarm flags. Writing
$\xi_k = \langle x-\mu,\,\phi_k\rangle$ for the score of a centred spectrum on
the $k$-th eigenfunction, $T^2$ watches for shifts *inside* the retained FPC
subspace while SPE watches the reconstruction residual *outside* it:

$$
T^2 = \sum_{k=1}^{K}\frac{\xi_k^2}{\lambda_k},
\qquad
\text{SPE} = \Bigl\lVert (x-\mu) - \sum_{k=1}^{K}\xi_k\,\phi_k \Bigr\rVert^2 .
$$

A sample alarms when either statistic exceeds its Phase I control limit,
$T^2 > \text{UCL}_{T^2}$ or $\text{SPE} > \text{UCL}_{\text{SPE}}$; $T^2$ catches
faults *along* the retained modes, SPE catches structure the $K$-component model
cannot represent.

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render, plt
from docs_data import load_tecator
from fdars.spm import spm_phase1, spm_monitor, select_ncomp

wl, X, meta = load_tecator()
fat = meta["fat"].to_numpy()
wl = np.ascontiguousarray(wl, dtype=np.float64)
in_spec = fat < 25
Xtr = np.ascontiguousarray(X[in_spec], dtype=np.float64)
Xte = np.ascontiguousarray(X[~in_spec], dtype=np.float64)

eig = np.asarray(spm_phase1(Xtr, wl, ncomp=10, alpha=0.01)["eigenvalues"])
ncomp = int(select_ncomp(np.ascontiguousarray(eig),
                         method="cumulative_variance", threshold=0.90))
chart = spm_phase1(Xtr, wl, ncomp=ncomp, alpha=0.01)
mon = spm_monitor(mean=chart["mean"], loadings=chart["loadings"],
                  weights=chart["weights"], eigenvalues=chart["eigenvalues"],
                  t2_limit=chart["t2_limit"], spe_limit=chart["spe_limit"],
                  new_data=Xte, argvals=wl)

t2, spe = np.asarray(mon["t2"]), np.asarray(mon["spe"])
t2a, spea = np.asarray(mon["t2_alarm"]), np.asarray(mon["spe_alarm"])
obs = np.arange(1, len(t2) + 1)

f, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.8, 5.2), sharex=True)
for ax, stat, al, lim, name in [
    (ax1, t2, t2a, chart["t2_limit"], "Hotelling $T^2$"),
    (ax2, spe, spea, chart["spe_limit"], "SPE (Q)"),
]:
    ax.plot(obs, stat, color="#3f51b5", lw=0.8)
    ax.scatter(obs[al], stat[al], s=20, color="#dc3545", zorder=3)
    ax.axhline(lim, color="#e8710a", ls="--", lw=1.2)
    ax.set_ylabel(name)
ax2.set_xlabel("out-of-spec observation")
f.suptitle("Phase II monitoring of the out-of-spec stream", y=0.99)
n_either = int((t2a | spea).sum())
assert int(t2a.sum()) == 6 and int(spea.sum()) == 0 and n_either == 6, (
    int(t2a.sum()), int(spea.sum()), n_either)
near_miss = int(np.argmin(chart["spe_limit"] - spe))
assert near_miss == 6 and spe[near_miss] < chart["spe_limit"], (
    near_miss, spe[near_miss], chart["spe_limit"])
print(f"T2 alarms : {int(t2a.sum())} of {len(t2)}")
print(f"SPE alarms: {int(spea.sum())} of {len(t2)}")
print(f"either    : {n_either} of {len(t2)}")
print(render(f))
print("FDARS_FENCE_OK")
```

Only 6 of the 74 out-of-spec spectra (8 %) breach a control limit, and every
alarm is on $T^2$ — none trips SPE, though observation 7 sits just under its
SPE limit. The low detection rate is expected: the 25 % fat cutoff is a
threshold on a continuum, so the in-spec and out-of-spec curve clouds overlap
heavily in shape space, and the chart never sees the fat value. Which
statistic fires depends on how the fault manifests: a departure *along* the
dominant mode inflates $T^2$, while structure *orthogonal* to it inflates SPE.

!!! note "In-spec threshold is illustrative"
    The 25 % fat cutoff is a stand-in for a real quality band. Tecator ships fat
    labels so we can define "in-spec" and check the monitor against a known
    truth; on a live line the labels are unavailable and the chart's whole job is
    to reproduce that judgement from the spectrum alone.

## Western Electric and Nelson run rules

A single UCL crossing is the crudest alarm. **Run rules** catch subtler
non-random patterns — sustained one-sided runs, near-limit clustering,
oscillation — that also signal an out-of-control process.
`fdars.spm.western_electric_rules` and `nelson_rules` scan a statistic against a
center and sigma (here estimated from the Phase I $T^2$ values) and return the
list of violated patterns.

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render
from docs_data import load_tecator
from fdars.spm import (spm_phase1, spm_monitor, select_ncomp,
                       western_electric_rules, nelson_rules)

wl, X, meta = load_tecator()
fat = meta["fat"].to_numpy()
wl = np.ascontiguousarray(wl, dtype=np.float64)
in_spec = fat < 25
Xtr = np.ascontiguousarray(X[in_spec], dtype=np.float64)
Xte = np.ascontiguousarray(X[~in_spec], dtype=np.float64)

eig = np.asarray(spm_phase1(Xtr, wl, ncomp=10, alpha=0.01)["eigenvalues"])
ncomp = int(select_ncomp(np.ascontiguousarray(eig),
                         method="cumulative_variance", threshold=0.90))
chart = spm_phase1(Xtr, wl, ncomp=ncomp, alpha=0.01)
mon = spm_monitor(mean=chart["mean"], loadings=chart["loadings"],
                  weights=chart["weights"], eigenvalues=chart["eigenvalues"],
                  t2_limit=chart["t2_limit"], spe_limit=chart["spe_limit"],
                  new_data=Xte, argvals=wl)
t2 = np.ascontiguousarray(np.asarray(mon["t2"]))
p1t2 = np.asarray(chart["t2"])
center, sigma = float(p1t2.mean()), float(p1t2.std(ddof=1))

we = western_electric_rules(t2, center, sigma)
nel = nelson_rules(t2, center, sigma)

def flagged_obs(viol):
    s = set()
    for d in viol:
        s.update(d["indices"])
    return s

we_obs, nel_obs = flagged_obs(we), flagged_obs(nel)
print(f"Western Electric: {len(we)} violations, {len(we_obs)}/{len(t2)} obs flagged")
print(f"Nelson         : {len(nel)} violations, {len(nel_obs)}/{len(t2)} obs flagged")

# which rule types fired, and how often
from collections import Counter
we_counts = Counter(d["rule"] for d in we)
nel_counts = Counter(d["rule"] for d in nel)
assert we_counts["WE1"] == 5, we_counts
assert len(we_obs) == 14 and len(nel_obs) == 20, (len(we_obs), len(nel_obs))
assert nel_counts["Nelson5"] == 1, nel_counts
nelson5_idx = sorted(
    {i for d in nel if d["rule"] == "Nelson5" for i in d["indices"]})
assert nelson5_idx == [38, 39, 40, 41, 42, 43], nelson5_idx
assert np.all(np.diff(t2[nelson5_idx]) > 0), t2[nelson5_idx]  # monotone, not oscillating

rules = sorted(set(we_counts) | set(nel_counts))
x = np.arange(len(rules)); w = 0.4
f, ax = fig()
ax.bar(x - w / 2, [we_counts.get(r, 0) for r in rules], w,
       color="#3f51b5", label="Western Electric")
ax.bar(x + w / 2, [nel_counts.get(r, 0) for r in rules], w,
       color="#e8710a", label="Nelson")
ax.set_xticks(x); ax.set_xticklabels(rules, rotation=0)
ax.set(title="Run-rule violations on the Phase II $T^2$ sequence",
       xlabel="rule", ylabel="number of violations")
ax.legend()
print(render(f))
print("FDARS_FENCE_OK")
```

Counting distinct observations, Western Electric flags 14 of 74 (9
violations) and Nelson flags 20 of 74 (10 violations) — more than the 6 plain
UCL crossings, but not because its dominant rule, single points beyond 3σ
(WE1), outpaces them: WE1 fires on only 5 of the 6 UCL-alarm observations, one
*fewer* than a plain UCL crossing, and is exactly the **signature of large
individual excursions** rather than a slow drift. The extra flagged
observations come from WE4 (8 points running on one side of the centre),
which marks observations 19–27 where $T^2 \approx 0$–0.4 — an artefact of the
right-skewed, χ²-like $T^2$ statistic spending long stretches below its mean,
not an out-of-control signal. WE2 (2-of-3 beyond 2σ) reports the same pair of
points, [14, 15], twice and adds no new observations. Nelson's larger rule
set contributes one more violation, Nelson5, over observations 38–43 — a
monotone 6-point *increasing trend* in $T^2$ (0.09 → 2.98), not the
oscillation its name might suggest.
<!-- UPSTREAM:naming-docs -->
Standard Western Electric/Nelson numbering calls the 6-point-trend rule
"Nelson rule 3"; this binding's "Nelson5" label for the same pattern is worth
flagging upstream as a naming mismatch.

## An EWMA chart for sustained small shifts

The R reference compares a CUSUM and an MEWMA chart here. `fdars`'s Python
binding does not expose CUSUM or a packaged MEWMA, but it does provide
`fdars.spm.ewma_scores`, which exponentially smooths the FPC-score vectors. We
build the MEWMA statistic transparently on top of it: an EWMA of the scores,
scored by a Hotelling-type quadratic form with the standard MEWMA variance factor
$\lambda/(2-\lambda)$. Small $\lambda$ means long memory — high sensitivity to a
persistent moderate shift, at the cost of slower response ($\lambda = 1$ recovers
the Shewhart chart).

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render
from docs_data import load_tecator
from fdars.spm import (spm_phase1, select_ncomp, ewma_scores, t2_control_limit)

wl, X, meta = load_tecator()
fat = meta["fat"].to_numpy()
wl = np.ascontiguousarray(wl, dtype=np.float64)
in_spec = fat < 25
Xtr = np.ascontiguousarray(X[in_spec], dtype=np.float64)
Xte = np.ascontiguousarray(X[~in_spec], dtype=np.float64)

eig = np.asarray(spm_phase1(Xtr, wl, ncomp=10, alpha=0.01)["eigenvalues"])
ncomp = int(select_ncomp(np.ascontiguousarray(eig),
                         method="cumulative_variance", threshold=0.90))
chart = spm_phase1(Xtr, wl, ncomp=ncomp, alpha=0.01)
ev = np.asarray(chart["eigenvalues"])

# reproduce the FPC scores the monitor uses: (Xc * weights) @ loadings
scores = ((Xte - np.asarray(chart["mean"])) * np.asarray(chart["weights"])) \
    @ np.asarray(chart["loadings"])
scores = np.ascontiguousarray(scores)

lam = 0.2
z = np.asarray(ewma_scores(scores, lam))
factor = lam / (2 - lam)
mewma = (z ** 2 / (factor * ev)).sum(axis=1)        # Hotelling-type on EWMA scores
ucl = t2_control_limit(ncomp, 0.01)["ucl"]

obs = np.arange(1, len(mewma) + 1)
alarm = mewma > ucl
assert int(alarm.sum()) == 37 and len(mewma) == 74, (int(alarm.sum()), len(mewma))
assert abs(alarm.mean() - 0.5) < 1e-9, alarm.mean()
assert int(np.argmax(mewma)) + 1 == 16, int(np.argmax(mewma)) + 1
f, ax = fig()
ax.plot(obs, mewma, color="#3f51b5", lw=1.0)
ax.scatter(obs[alarm], mewma[alarm], s=20, color="#dc3545", zorder=3)
ax.axhline(ucl, color="#e8710a", ls="--", lw=1.3, label="UCL")
ax.set(title=f"EWMA control chart on FPC scores (λ = {lam})",
       xlabel="out-of-spec observation", ylabel="MEWMA-type statistic")
ax.legend(loc="upper left")
print(f"EWMA alarms: {int(alarm.sum())} of {len(mewma)}")
print(render(f))
print("FDARS_FENCE_OK")
```

The out-of-spec stream is not a single clean shift but a mixture of
severities, so the smoothed statistic is spiky rather than monotone: it
surges well above the UCL near observation 16 — where the dataset happens to
place several adjacent high-fat spectra, though the stream order is just the
file's row order, not a real time sequence, so "consecutive" carries no
physical meaning here — then relaxes back toward zero over calmer stretches
(observations ~22–28 and ~62–68). Over the whole run it spends exactly half
the observations above the limit (37 of 74), catching clustered departures
that individual $T^2$ points may not flag on their own. The UCL used is the
Shewhart $\chi^2$ limit for a single-shot $T^2$ ($\alpha = 0.01$), not a limit
calibrated for the EWMA statistic's own (much smaller) in-control variance,
so read the 50 % alarm rate as illustrative of the method rather than a
calibrated false-alarm rate.

!!! note "fdars.spm now covers CUSUM, MEWMA, and robust limits"
    `fdars.spm` ships `spm_cusum`, `spm_ewma`, `t2_limit_robust`,
    `spe_limit_robust`, and `arl0_ewma_t2` — the R `spm.cusum` / `spm.mewma` /
    `spm.limit.robust` gap this note used to describe is closed. The MEWMA
    statistic is still built step by step from `ewma_scores` above so the
    mechanics stay visible; `spm_ewma(Xtr, Xte, wl, ncomp=ncomp, alpha=0.01,
    lam=0.2)` reproduces the identical `t2` values and alarm count in one
    call, and `arl0_ewma_t2` reports the chart's actual in-control average
    run length for a chosen UCL and λ.

## Fault diagnosis: per-PC contributions

When a sample alarms, the operator wants to know *why*. Because $T^2$ is a sum
over principal components, each term is an interpretable **contribution** $c_k$
whose share of the total isolates the mode responsible:

$$
T^2 = \sum_{k=1}^{K} c_k,
\qquad
c_k = \frac{\xi_k^2}{\lambda_k},
\qquad
\text{share}_k = \frac{c_k}{\sum_{j=1}^{K} c_j} .
$$

`t2_pc_contributions` returns the per-PC breakdown $c_k$ for every monitored
sample; we show the worst sample as a bar and the whole stream as a heatmap.

```python exec="1" html="1"
import numpy as np
from docs_fig import fig, render, plt
from docs_data import load_tecator
from fdars.spm import spm_phase1, select_ncomp, t2_pc_contributions

wl, X, meta = load_tecator()
fat = meta["fat"].to_numpy()
wl = np.ascontiguousarray(wl, dtype=np.float64)
in_spec = fat < 25
Xtr = np.ascontiguousarray(X[in_spec], dtype=np.float64)
Xte = np.ascontiguousarray(X[~in_spec], dtype=np.float64)

eig = np.asarray(spm_phase1(Xtr, wl, ncomp=10, alpha=0.01)["eigenvalues"])
# retain a few PCs here so the diagnosis has something to decompose
ncomp = max(3, int(select_ncomp(np.ascontiguousarray(eig),
                                method="cumulative_variance", threshold=0.90)))
chart = spm_phase1(Xtr, wl, ncomp=ncomp, alpha=0.01)
ev = np.asarray(chart["eigenvalues"])
scores = np.ascontiguousarray(
    ((Xte - np.asarray(chart["mean"])) * np.asarray(chart["weights"]))
    @ np.asarray(chart["loadings"]))
contrib = np.asarray(t2_pc_contributions(scores, ev))     # (n, ncomp)
assert ncomp == 3, ncomp     # a different, wider model than the ncomp=1 monitor above

worst = int(np.argmax(contrib.sum(axis=1)))
worst_fat = float(fat[~in_spec][worst])
assert worst == 5 and abs(worst_fat - 25.1) < 0.05, (worst, worst_fat)
assert abs(contrib[worst, 2] - 40.1) < 0.5, contrib[worst]   # PC3
assert abs(contrib[worst, 1] - 26.3) < 0.5, contrib[worst]   # PC2
assert abs(contrib[worst, 0] - 1.9) < 0.3, contrib[worst]    # PC1

pcs = np.arange(1, ncomp + 1)
f, (a1, a2) = plt.subplots(1, 2, figsize=(9.2, 3.8),
                           gridspec_kw={"width_ratios": [1, 1.5]})
a1.bar(pcs, contrib[worst], color="#3f51b5", width=0.6)
a1.set(title=f"worst sample (fat = {worst_fat:.1f} %)",
       xlabel="principal component", ylabel=r"contribution $\xi_k^2/\lambda_k$")
a1.set_xticks(pcs)
im = a2.imshow(contrib.T, aspect="auto", origin="lower", cmap="Oranges",
               extent=[0.5, len(contrib) + 0.5, 0.5, ncomp + 0.5])
a2.set(title="contribution heatmap (all out-of-spec obs)",
       xlabel="observation", ylabel="principal component")
a2.set_yticks(pcs)
f.colorbar(im, ax=a2, label=r"$T^2$ contribution")
print(render(f))
print("FDARS_FENCE_OK")
```

This decomposition needs more shape resolution than the Phase II monitor
above, so it refits Phase I with `ncomp = max(3, select_ncomp(...)) = 3` — a
different, wider model from the `ncomp = 1` chart the monitor used, not a
re-use of its statistics. Under this 3-PC model the $T^2$ mass for the worst
sample is carried by the **higher-order shape modes, not PC1**: PC3 dominates
(≈ 40), PC2 is next (≈ 26), and the leading absorbance-level mode PC1
contributes barely 2. That makes sense — PC1 captures the overall absorbance
level that in-spec and out-of-spec spectra largely share, whereas the fault
lives in the subtler PC2/PC3 shape modes. The worst sample has fat = 25.1 %,
right at the 25 % in/out-of-spec boundary rather than a dramatically
high-fat spectrum, so its large PC2/PC3 contribution is a shape anomaly, not
simply "very high fat." The heatmap confirms the pattern across the stream
(PC3 is the darkest row overall). Each eigenfunction is a weighted
combination of wavelengths, so a high PC2/PC3 contribution does tell the
engineer the fault is a shape (not absorbance-level) effect — but the
loadings themselves are not simple band-pass filters on one region: PC2 is
mostly a contrast between the low- and high-wavelength ends of the spectrum,
and PC3's sharpest swing sits near the domain edge (~1050 nm) as well as
inside the 930–1000 nm fat band. Pinning the fault to a specific wavelength
range for root-cause work would need the loading curves themselves, not just
the PC index.

## Conclusion

- **Phase I** learned the in-spec spectral variation and set control limits, with
  `select_ncomp` reducing NIR spectra to a single dominant component.
- **Shewhart $T^2$/SPE** flagged out-of-spec spectra from shape alone.
- **Run rules** mostly echoed the plain UCL crossings (WE1); the extra
  flagged observations came from a one-sided run artefact (WE4) and one
  genuine 6-point increasing trend (Nelson5, mislabeled as oscillation).
- An **EWMA chart** on the FPC scores accumulated evidence over clustered
  departures, spiking above the UCL and relaxing over calmer stretches,
  though with an uncalibrated UCL.
- **Per-PC contributions** separated the alarm from a simple absorbance-level
  shift, isolating it to the PC2/PC3 shape modes rather than one wavelength
  band.

## Parameters

| Function | Key parameters | Description |
|----------|----------------|-------------|
| `spm_phase1(data, argvals, ncomp, alpha)` | `ncomp`, `alpha` | Fit the in-control FPCA model and control limits |
| `select_ncomp(eigenvalues, method, threshold)` | `method`, `threshold` | Choose the number of components (e.g. cumulative-variance ≥ 0.90) |
| `spm_monitor(mean, loadings, weights, eigenvalues, t2_limit, spe_limit, new_data, argvals)` | `new_data` | Project and flag incoming curves |
| `western_electric_rules(values, center, sigma)` / `nelson_rules(...)` | `center`, `sigma` | Run-rule violations on a statistic sequence |
| `ewma_scores(scores, lambda_)` | `lambda_` | Exponentially smooth FPC-score vectors (basis for an EWMA chart) |
| `t2_pc_contributions(scores, eigenvalues)` | — | Per-PC breakdown of $T^2$ |

## See also

- [Statistical Process Monitoring](../monitoring/spm.md) — the Phase I / Phase II
  workflow and the two control statistics.
- [Advanced Statistical Process Monitoring](../monitoring/advanced-spm.md) —
  EWMA charts, run rules, ARL, and fault diagnosis in depth.
- [Predicting fat from NIR spectra](tecator-regression.md) — the same dataset
  as a scalar-on-function regression problem.

## References

- Borggaard, C., Thodberg, H.H. (1992). *Optimal minimal neural interpretation of spectra.* Analytical Chemistry 64(5):545-551.
- Colosimo, B.M., Pacella, M. (2010). *A comparison study of control charts for functional data.* Quality and Reliability Engineering International 26(4):327-342.
- Kourti, T., MacGregor, J.F. (1996). *Multivariate SPC methods for process and product monitoring.* Journal of Quality Technology 28(4):409-428.
