---
title: fdars - Functional Data Analysis for Python
hide:
  - navigation
  - toc
---

<div class="fdars-hero" markdown>
<div class="fdars-hero__text" markdown>
<div class="fdars-hero__eyebrow">Functional data analysis · v0.15</div>
<h1 class="fdars-hero__title">fdars<span aria-hidden="true">.</span></h1>
<p class="fdars-hero__tagline">
Treat curves, spectra and trajectories as single observations &mdash;
then smooth, register, test, model and monitor them. A Rust core
(<code>fdars-core</code>) behind a NumPy interface.
</p>
<div class="fdars-hero__install">pip install fdars</div>
<div class="fdars-hero__cta" markdown>
[Get started](learn/introduction.md){ .md-button .md-button--primary }
[Worked examples](examples/index.md){ .md-button }
[GitHub](https://github.com/sipemu/pyfda){ .md-button }
</div>
<dl class="fdars-hero__stats">
<div><dt>30</dt><dd>analysis submodules</dd></div>
<div><dt>571</dt><dd>public callables</dd></div>
<div><dt>28</dt><dd>scikit-learn estimators</dd></div>
<div><dt>0.49.1</dt><dd>fdars-core (Rust)</dd></div>
</dl>
</div>
</div>

<div class="fdars-features" markdown>
<div class="fdars-feature" markdown>
<div class="fdars-feature__title">Rust core, Python surface</div>
<p class="fdars-feature__desc">Every numerical method runs in compiled <code>fdars-core</code> via PyO3, the engine behind the <a href="https://github.com/sipemu/fdars">fdars R package</a>. Arrays in, arrays out.</p>
</div>
<div class="fdars-feature" markdown>
<div class="fdars-feature__title">The whole FDA workflow</div>
<p class="fdars-feature__desc">Smoothing, FPCA, elastic alignment, depth and outliers, functional regression, permutation inference, conformal prediction, process monitoring.</p>
</div>
<div class="fdars-feature" markdown>
<div class="fdars-feature__title">Fits your stack</div>
<p class="fdars-feature__desc">28 estimators in <code>fdars.sklearn</code> pass scikit-learn's full <code>check_estimator</code> suite, so they drop into <code>Pipeline</code> and <code>GridSearchCV</code>.</p>
</div>
<div class="fdars-feature" markdown>
<div class="fdars-feature__title">Traceable methods</div>
<p class="fdars-feature__desc">Method pages explain the estimator and cite its sources; the <a href="references/">references map</a> links methods to their literature.</p>
</div>
</div>

## Twenty-five curves, one shape { #quick-example }

Each curve is the same two-peak template, run on its own clock and rescaled.
The cross-sectional mean blurs the peaks; the elastic (Fisher–Rao) Karcher mean
separates timing (phase) from height (amplitude) and recovers the shape.

```python exec="1" source="above" result="text" session="home"
import numpy as np
from fdars import Fdata
from fdars.alignment import karcher_mean

rng = np.random.default_rng(7)
t = np.linspace(0, 1, 150)

def bump(centre, width):
    return np.exp(-((t - centre) / width) ** 2)

template = (bump(0.35, 0.08)
            + 0.6 * bump(0.7, 0.06))

curves = []
for _ in range(25):
    amp = rng.uniform(0.8, 1.2)         # own height
    clock = t ** rng.uniform(0.6, 1.6)  # own clock
    warped = np.interp(clock, t, template)
    curves.append(amp * warped)
fd = Fdata(np.array(curves), argvals=t)
print(fd)

res = karcher_mean(fd.data, t, max_iter=60)
aligned = res["aligned_data"]
print("converged:", res["converged"])
var_raw = fd.data.var(0).mean()
var_aligned = aligned.var(0).mean()
print(f"mean variance raw     {var_raw:.4f}")
print(f"mean variance aligned {var_aligned:.4f}")
print("FDARS_FENCE_OK")
```

```python exec="1" html="1" session="home"
from docs_fig import fig, render

f, (a1, a2) = fig(ncols=2, figsize=(8.2, 3.4), sharey=True)
a1.plot(t, fd.data.T, color="#3f51b5", lw=0.9, alpha=0.45)
a1.plot(t, fd.data.mean(0), color="#dc3545", lw=2.6, label="cross-sectional mean")
a1.set(title="Observed", xlabel="t", ylabel="f(t)")
a1.legend(loc="upper right", fontsize=8.5)
a2.plot(t, aligned.T, color="#198754", lw=0.9, alpha=0.45)
a2.plot(t, res["mean"], color="#e8710a", lw=2.6, label="Karcher mean")
a2.set(title="Elastically aligned", xlabel="t")
a2.legend(loc="upper right", fontsize=8.5)
print(render(f))
print("FDARS_FENCE_OK")
```

Next: [how elastic alignment works](align/elastic-alignment.md) ·
[which registration method to use](align/choosing-a-method.md)

## What you can do

<div class="fdars-areas">
<a class="fdars-area" style="--area:#198754" href="represent/">
<img aria-hidden="true" src="assets/thumb/fpca.svg" alt="">
<span class="fdars-area__title">Represent</span>
<span class="fdars-area__desc">Basis expansions, FPCA (classic, elastic, PACE for sparse curves), depth, distances and DTW.</span>
</a>
<a class="fdars-area" style="--area:#fd7e14" href="align/">
<img aria-hidden="true" src="assets/thumb/elastic-alignment.svg" alt="">
<span class="fdars-area__title">Align</span>
<span class="fdars-area__desc">Shift, affine, landmark, continuous and elastic registration; shapes of curves in R<sup>d</sup>.</span>
</a>
<a class="fdars-area" style="--area:#6f42c1" href="analyze/">
<img aria-hidden="true" src="assets/thumb/clustering.svg" alt="">
<span class="fdars-area__title">Analyze</span>
<span class="fdars-area__desc">Clustering, outlier detection, tolerance bands, functional time series, seasonality.</span>
</a>
<a class="fdars-area" style="--area:#dc3545" href="regression/">
<img aria-hidden="true" src="assets/thumb/scalar-on-function.svg" alt="">
<span class="fdars-area__title">Regression</span>
<span class="fdars-area__desc">Scalar-on-function, function-on-scalar and function-on-function models, classification, conformal prediction.</span>
</a>
<a class="fdars-area" style="--area:#0f8b8d" href="inference/functional-inference/">
<img aria-hidden="true" src="assets/thumb/inference.svg" alt="">
<span class="fdars-area__title">Inference</span>
<span class="fdars-area__desc">Two-sample tests, simultaneous bands, FANOVA, PERMANOVA, interval-wise testing.</span>
</a>
<a class="fdars-area" style="--area:#6610f2" href="monitoring/">
<img aria-hidden="true" src="assets/thumb/process-monitoring.svg" alt="">
<span class="fdars-area__title">Monitoring</span>
<span class="fdars-area__desc">Phase I/II control charts for profiles: T², SPE, EWMA, run rules, local residual charts.</span>
</a>
<a class="fdars-area" style="--area:#d63384" href="advisor/">
<img aria-hidden="true" src="assets/thumb/advisor.svg" alt="">
<span class="fdars-area__title">AI Advisor</span>
<span class="fdars-area__desc">Diagnostics computed by fdars, interpreted by an LLM that may only cite those numbers.</span>
</a>
<a class="fdars-area" style="--area:#3f51b5" href="sklearn/">
<img aria-hidden="true" src="assets/thumb/sklearn.svg" alt="">
<span class="fdars-area__title">scikit-learn</span>
<span class="fdars-area__desc">Smoothers, FPCA transformers, regressors, classifiers and clusterers as estimators.</span>
</a>
</div>

## New in 0.15

<div class="fdars-news">
<a href="align/elastic-optimisers/#dynamic-programming-methoddp">
<strong>fdasrvf 2.6.0 default DP</strong>
<span>Elastic alignment now defaults to <code>nbhd_dim=10</code> with a piecewise-linear edge cost; the earlier default is one keyword away.</span>
</a>
<a href="inference/interval-inference/#choosing-nbasis-automatically">
<strong>ITP chooses <code>nbasis</code></strong>
<span><code>nbasis_selection="auto"</code> (GCV floor, finest supported basis) and a ladder over all candidates as a sensitivity check.</span>
</a>
<a href="inference/functional-inference/#energy-test-any-difference-in-distribution">
<strong>Energy test &amp; PERMDISP</strong>
<span>Test any difference in distribution, or in dispersion alone; PERMANOVA gains blocked permutations via <code>strata</code>.</span>
</a>
<a href="align/alignment-comparison/#kneipramsay-decomposition-amplitude_phase_decomposition">
<strong>Kneip–Ramsay decomposition</strong>
<span><code>amplitude_phase_decomposition</code> splits the variance into amplitude and phase parts after registration.</span>
</a>
<a href="analyze/tolerance-bands/#elastic-pca-tolerance-region-fdasrvf-pcatb">
<strong>Elastic PCA tolerance region</strong>
<span>The region of fdasrvf's <code>pcaTB</code>, in joint amplitude and phase principal components.</span>
</a>
<a href="monitoring/advanced-spm/#local-residual-charts-for-short-events">
<strong>Local SPM charts</strong>
<span>Sup and scan statistics of the standardised residual catch short events that SPE averages away.</span>
</a>
</div>

## Worked examples on real data

<div class="fdars-gallery fdars-gallery--compact fdars-sec-examples">
<a class="fdars-gallery-item" href="examples/growth-alignment/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="assets/thumb/ex-growth-alignment.svg" alt="">
<div class="fdars-gallery-title">Berkeley growth</div>
<div class="fdars-gallery-desc">Aligning the pubertal growth spurt across 93 children.</div>
</a>
<a class="fdars-gallery-item" href="examples/tecator-regression/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="assets/thumb/ex-tecator-regression.svg" alt="">
<div class="fdars-gallery-title">Tecator spectra</div>
<div class="fdars-gallery-desc">Predicting fat content from absorbance spectra.</div>
</a>
<a class="fdars-gallery-item" href="examples/canadian-weather/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="assets/thumb/ex-canadian-weather.svg" alt="">
<div class="fdars-gallery-title">Canadian weather</div>
<div class="fdars-gallery-desc">FPCA and clustering of temperature curves.</div>
</a>
<a class="fdars-gallery-item" href="examples/biopharma-monitoring/">
<img class="fdars-gallery-thumb" aria-hidden="true" src="assets/thumb/ex-biopharma-monitoring.svg" alt="">
<div class="fdars-gallery-title">Penicillin batches</div>
<div class="fdars-gallery-desc">Control charts for simulated fed-batch fermentation runs.</div>
</a>
</div>

[All 24 worked examples](examples/index.md){ .md-button }

## Install

=== "pip"

    ```bash
    pip install fdars
    ```

=== "with extras"

    ```bash
    pip install "fdars[plot,sklearn]"   # matplotlib plotting, scikit-learn estimators
    pip install "fdars[advisor]"        # AI advisor (Anthropic; also [openai], [gemini], [ollama])
    ```

=== "from source"

    ```bash
    git clone https://github.com/sipemu/pyfda.git
    cd pyfda
    pip install maturin
    maturin develop --release   # needs a Rust toolchain
    ```

Pre-built abi3 wheels for Linux, macOS and Windows cover Python 3.9 and later;
the runtime dependencies are NumPy and pandas.

<div class="fdars-next" markdown>
<div markdown>
**New to FDA?** Start with the [introduction](learn/introduction.md):
curves as observations, the `Fdata` container, first plots.
</div>
<div markdown>
**Registering curves?** The [method chooser](align/choosing-a-method.md)
picks between shift, landmark, continuous and elastic registration.
</div>
<div markdown>
**Looking for a function?** Browse the [API reference](reference/index.md)
or the [capability map](ai-capability-map.md) of all 571 callables.
</div>
</div>

## Cite fdars

If fdars contributes to your work, please cite the software paper
(metadata in [`CITATION.cff`](https://github.com/sipemu/pyfda/blob/main/CITATION.cff)):

```bibtex
@article{mueller2026fdars,
  title   = {fdars: Functional Data Analysis in Rust with Python Bindings},
  author  = {M{\"u}ller, Simon},
  journal = {arXiv preprint},
  year    = {2026}
}
```
