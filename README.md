# fdars – Functional Data Analysis for Python

[![CI](https://github.com/sipemu/pyfda/actions/workflows/ci.yml/badge.svg)](https://github.com/sipemu/pyfda/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/fdars)](https://pypi.org/project/fdars/)
[![MIT licensed](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)
[![Claude Code Plugin](https://img.shields.io/badge/Claude_Code-AI_skills_plugin-8A2BE2)](#claude-code-plugin-agent-skills)
![Status: Experimental](https://img.shields.io/badge/status-experimental-orange)

Functional Data Analysis for Python, powered by a Rust backend ([fdars-core](https://github.com/sipemu/fdars)).

## The `Fdata` Class

The central object in fdars is `Fdata` — a functional data container that bundles
observation data, evaluation grid, identifiers, and metadata into a single object
(mirroring the R package's `fdata` class).

```python
import numpy as np
import pandas as pd
from fdars import Fdata

# Create functional data: 30 sine curves on [0, 1]
t = np.linspace(0, 1, 100)
X = np.array([np.sin(2 * np.pi * t + p) + np.random.normal(0, 0.1, 100)
              for p in np.random.uniform(0, np.pi, 30)])

# Attach metadata as a pandas DataFrame
meta = pd.DataFrame({"group": ["A"] * 15 + ["B"] * 15,
                      "score": np.random.randn(30)})
fd = Fdata(X, argvals=t, metadata=meta)
fd
# Fdata (1D)  –  30 obs × 100 points  –  range [0.0, 1.0]  –  metadata: group, score

# Subset — metadata DataFrame and IDs are preserved
fd_sub = fd[0:10]
fd_sub.metadata  # DataFrame with 10 rows

# Methods delegate to the Rust backend
mu = fd.mean()                    # pointwise mean
fd_c = fd.center()                # centered Fdata
d1 = fd.deriv(nderiv=1)           # first derivative (returns Fdata)
norms = fd.norm(p=2.0)            # L2 norms per curve
depths = fd.depth("fraiman_muniz") # depth values
D = fd.distance(method="lp")      # self-distance matrix

# 2D surfaces work the same way
surfaces = np.random.randn(5, 8, 10)       # 5 surfaces on 8×10 grid
fd2d = Fdata(surfaces, argvals=(np.arange(8), np.arange(10)))
```

You can still call low-level functions directly with raw NumPy arrays:

```python
from fdars.depth import fraiman_muniz_1d
from fdars.metric import lp_self_1d
from fdars.clustering import kmeans_fd

depths = fraiman_muniz_1d(X, X)
D = lp_self_1d(X, t, p=2.0)
result = kmeans_fd(X, t, k=3, seed=42)
```

## Modules

Selected modules (30 in total; see the [documentation](https://sipemu.github.io/pyfda/) for the full list):

| Module | Description |
|---|---|
| `fdars.Fdata` | Functional data container (1D curves, 2D surfaces) with metadata |
| `fdars.fdata` | Low-level functional data operations (mean, derivatives, norms, centering) |
| `fdars.depth` | Depth functions (Fraiman-Muniz, modal, band, random projection, …) |
| `fdars.metric` | Distance metrics (Lp, Hausdorff, DTW, soft-DTW, Fourier, h-shift) |
| `fdars.basis` | Basis representations (B-splines, P-splines, Fourier) |
| `fdars.smoothing` | Nonparametric smoothing (Nadaraya-Watson, local polynomial, k-NN) |
| `fdars.clustering` | Clustering (k-means, fuzzy c-means, GMM) |
| `fdars.regression` | Regression (FPC linear, PLS, nonparametric, robust, FOSR, FANOVA) |
| `fdars.alignment` | Registration: elastic (SRSF, Karcher mean), shift, affine, landmark, continuous, exponential-family, Bayesian; curve shapes in R^d |
| `fdars.outliers` | Outlier detection (LRT, outliergram, magnitude-shape) |
| `fdars.seasonal` | Seasonal analysis (SAZED, autoperiod, STL, peak detection) |
| `fdars.spm` | Statistical process monitoring (Phase I/II, EWMA, CUSUM) |
| `fdars.classification` | Classification (LDA, QDA, k-NN, kernel with cross-validation) |
| `fdars.tolerance` | Tolerance bands (FPCA, conformal, Degras SCB) |
| `fdars.conformal` | Split-conformal prediction (regression, classification, elastic models, partially observed curves) |
| `fdars.simulation` | Simulation (Karhunen-Loève, Gaussian processes) |
| `fdars.explain` | Explainability (SHAP, PDP, permutation importance, significant regions) |

## Quick Start

```sh
git clone https://github.com/sipemu/pyfda.git
cd pyfda
python -m venv .venv && source .venv/bin/activate
pip install maturin numpy
maturin develop --release
```

The package exposes 30 analysis submodules with 558 public callables (plus the `Fdata` class and the scikit-learn, advisor, plotting and MCP layers), with zero-copy NumPy conversion. Requires Python >= 3.9.

**[Documentation](https://sipemu.github.io/pyfda/)**

## Optional extras

The base package imports with zero optional dependencies. Feature layers install as extras:

```sh
pip install "fdars[sklearn]"   # scikit-learn estimator layer (fit/transform/predict)
pip install "fdars[advisor]"   # grounded parameter advisor (pydantic + Anthropic)
pip install "fdars[plot]"      # matplotlib plotting helpers
```

- **`[sklearn]`** installs scikit-learn (`>=1.3,<1.7` on Python 3.9, `>=1.3` on 3.10+) and
  enables the `fdars.sklearn` layer: 28 estimators that pass the full `check_estimator`
  battery and plug into `Pipeline` / `GridSearchCV` / `cross_val_score`. The base package
  still imports with zero scikit-learn installed. See the
  [scikit-learn API docs](https://sipemu.github.io/pyfda/sklearn/).
- **`[advisor]`** enables the offline diagnostics + grounded `advise()` layer; provider
  extras (`[openai]`, `[gemini]`, `[ollama]`) swap the LLM backend.

## Claude Code plugin (Agent Skills)

This repo doubles as a [Claude Code](https://claude.com/claude-code) plugin
marketplace. Two Agent Skills ship with it:

- **`fdars-capabilities`** — discover the full API surface: list modules and callables,
  get a call signature and one-line purpose, and find the right method for a task.
- **`fdars-advisor`** — grounded parameter tuning and before/after diagnostics
  (clustering, smoothing, FPCA, alignment, depth, outliers, classification, regression, SPM).

Install them from the built-in marketplace:

```text
/plugin marketplace add sipemu/pyfda
/plugin install fdars@pyfda
```

They then appear as `/fdars:fdars-capabilities` and `/fdars:fdars-advisor` and are
auto-invoked from their descriptions. `fdars-advisor` needs the `fdars` package
installed in the skill's execution environment (see **Optional extras** above and the
skill's `SKILL.md`).

## Development

```sh
# Install dev dependencies
pip install maturin numpy pytest matplotlib

# Build in development mode
maturin develop

# Run tests
pytest tests/

# Build documentation
pip install mkdocs-material
mkdocs serve
```

## MSRV

The minimum supported Rust version is **1.83**.

## License

MIT — see [LICENSE](LICENSE).
