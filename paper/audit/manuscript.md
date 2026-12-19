# Introduction

## Statement of need {#statement-of-need .unnumbered}

Functional data analysis (FDA) addresses data where the fundamental observation is a curve, surface, or trajectory evaluated over a continuum---temperature records over a year, spectroscopic absorption profiles, or gait acceleration waveforms. Rather than treating each observed value as an independent scalar, FDA represents entire trajectories as elements of a function space, enabling operations such as depth-based centrality ranking, elastic alignment of phase variation, FPCA-based dimension reduction, and scalar- or function-on-function regression. Practitioners working in Python have relatively few mature options. `scikit-fda` 0.10.1 [@ramoscarreno_scikitfda_2024] is the strongest existing Python peer: it provides representation and basis smoothing, elastic registration, functional depth and outlier detection, dense FPCA, clustering, classification, and scalar-on-function, function-on-scalar, concurrent and historical function-on-function regression. However, as documented in Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}, it does not cover functional time series forecasting, statistical process monitoring, conformal prediction and tolerance bands, density or Fréchet analysis of object-valued data, or sparse PACE FPCA; it offers no grounded parameter advisor and no scientific-provenance layer. `FDApy` 1.0.3 [@golovkine_fdapy_2025] focuses on representation, multivariate FPCA, and simulation, and does not address the remaining families at all. In R, the relevant methods are distributed across multiple packages: `fda` [@r_fda; @ramsay_hooker_graves_2009] covers representation, smoothing, registration, and FPCA; `fda.usc` [@febrerobande_fdausc_2012] adds depth, classification, scalar-on-function regression, and hypothesis tests; `refund` [@r_refund] provides scalar- and function-on-function regression and several FPCA variants; `funData` [@happkurz_fundata_2020] and `tidyfun` [@r_tidyfun], with its companion `tf` [@r_tf], offer data-structure infrastructure, and `tf` adds depth and registration. No single R package spans all the method families listed in Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}, and coordinating across these packages requires converting between their different data classes at each interface boundary. The MATLAB toolkits fdaM [@ramsay_hooker_graves_2009] (last release 2017) and PACE [@yao_muller_wang_2005] (v2.17, 2015; its methods have since been ported in part to the R package `fdapace`) are no longer actively developed and cannot be used in Python workflows without external bridges.

Several individual areas are, however, served well by specialised packages: `fdapace` [@r_fdapace] for sparse FPCA, `ftsa` [@r_ftsa] for functional time series, `funcharts` [@capezza_funcharts_2023] for functional control charts, `frechet` [@r_frechet] for Fréchet regression, `fdasrvf` [@r_fdasrvf] for elastic analysis, and `roahd` and `fdaoutlier` [@r_roahd; @r_fdaoutlier] for depth and outlier detection.

`fdars` does not aim to supersede these tools in their own niches. Its contribution is integration: to our knowledge it is the only Python library that covers all fourteen capability areas of Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"} in one package with a common NumPy-based data model (dense `Fdata`, plus containers for irregular and multivariate functional data) and one API---571 public callables in 30 analysis submodules---with scikit-learn compatibility, a grounded parameter advisor, and a scientific-provenance map. We make no performance claims; the design section (§[2](#sec:design){reference-type="ref" reference="sec:design"}) describes the architecture qualitatively, and §[8](#sec:validation){reference-type="ref" reference="sec:validation"} checks numerical agreement with independent implementations, including several of the packages above.

## Background: functional data analysis {#background-functional-data-analysis .unnumbered}

Functional data analysis treats data as realisations of a random process $X(t)$, $t \in \mathcal{T}$, where each observation is an element of an infinite-dimensional function space rather than a finite-dimensional vector [@ramsay_silverman_2005; @ramsay_dalzell_1991]. In practice, observations are recorded at discrete evaluation points and represented via basis expansions (B-splines, Fourier), kernel smoothing, or directly as dense grids; when observations are sparse and irregular, methods such as PACE [@yao_muller_wang_2005] recover the latent smooth trajectory from noisy longitudinal measurements. Functional principal component analysis (FPCA) reduces dimension by projecting onto a data-adaptive orthonormal basis of eigenfunctions, playing the role that PCA plays in multivariate analysis [@ramsay_silverman_2005]. Elastic registration [@srivastava_klassen_2016; @marron_ramsay_sangalli_srivastava_2015] separates amplitude from phase variation by aligning curves under a group of diffeomorphic reparametrisations before downstream inference. Further families---including regression, depth, clustering, functional time series [@hormann_kokoszka_2010; @hyndman_ullah_2007], and process monitoring---extend classical multivariate techniques to the functional setting; @ramsay_silverman_2005 give a comprehensive treatment of the field, and @ferraty_vieu_2006 cover its nonparametric side.

## Contributions and paper outline {#contributions-and-paper-outline .unnumbered}

The rest of the paper covers: the software design and Rust/PyO3 architecture (§[2](#sec:design){reference-type="ref" reference="sec:design"}); the data-representation model (§[3](#sec:represent){reference-type="ref" reference="sec:represent"}); a capability tour by method family, with executed, script-sourced code snippets (§[4](#sec:capabilities){reference-type="ref" reference="sec:capabilities"}); a comparison with related software (§[5](#sec:comparison){reference-type="ref" reference="sec:comparison"}); the grounded advisor and scientific-provenance map (§[6](#sec:advisor){reference-type="ref" reference="sec:advisor"}); four case studies on real data (§[7](#sec:casestudies){reference-type="ref" reference="sec:casestudies"}); validation, including agreement with independent implementations (§[8](#sec:validation){reference-type="ref" reference="sec:validation"}); limitations (§[9](#sec:limitations){reference-type="ref" reference="sec:limitations"}); and availability (§[10](#sec:availability){reference-type="ref" reference="sec:availability"}).

# Software Design and Architecture {#sec:design}

## Layered Architecture

<figure id="fig:architecture" data-latex-placement="ht">

<figcaption>Three-layer architecture of <code>fdars</code>. <code>PyReadonlyArray</code> wrappers give the Rust side a read-only view of the caller’s NumPy arrays; 2D arrays are then copied once into the column-major layout that <code>FdMatrix</code> expects (<code>src/convert.rs</code>).</figcaption>
</figure>

`fdars` is organised as three cooperating layers (Figure [1](#fig:architecture){reference-type="ref" reference="fig:architecture"}).

**Computation core.** Numerical algorithms live in the external Rust crate `fdars-core`, which provides `FdMatrix`, a column-major matrix container (a flat `Vec<f64>` convertible to `nalgebra`'s `DMatrix` for linear algebra) and data-parallel loops via `rayon`. `fdars-core` 0.49.1 is the minimum required version declared in `Cargo.toml`, compiled with the `parallel` feature to enable rayon-backed parallelism. No Python objects cross into this layer; all communication occurs through the binding layer described next, and `fdars-core` exports no Python-facing symbols.

**PyO3 binding layer.** A set of 27 Rust binding modules (one per functional category; the largest families---alignment, metric and clustering---are split over further source files, 34 in all) exposes `fdars-core` algorithms to Python via [PyO3](https://pyo3.rs) 0.28. Each binding function is annotated `#[pyfunction]` and accepts NumPy arrays through `PyReadonlyArray` wrappers, which hold a read-only view of the caller's array for the duration of the Rust call without an extra data copy; because the bindings keep the GIL held for the duration of each call, Python code cannot mutate the array while Rust reads it. Default parameter values are declared with `#[pyo3(signature = (...))]` at the function level, allowing idiomatic Python keyword-argument syntax at call sites. All modules are registered via a shared macro (`registersubmodule!`) in `src/lib.rs` that creates a `PyModule`, calls the module's `register` function, and attaches the submodule to the parent extension --- so adding a new algorithm family requires a new Rust module (declared and registered in `src/lib.rs`) and an entry in the package initialiser's submodule list. Together with three pure-Python modules (`covariance`, `datasets`, `metrics`), the package exposes 30 public analysis submodules (in addition to the `advisor`, `sklearn` and `mcp` packages and the `plot` and `results` modules).

**Boundary convention.** The PyO3 boundary involves a layout conversion: NumPy stores two-dimensional arrays in C (row-major) order, while `fdars-core`'s `FdMatrix` is column-major. The conversion function `numpy2dtofdmatrix` (see `src/convert.rs`) performs an explicit element-wise transpose: given an $(n_\mathrm{obs} \times
n_\mathrm{points})$ NumPy array in C order it builds the column-major flat vector required by `FdMatrix::fromcolumnmajor`. The reverse function `fdmatrixtonumpy2d` calls `torowmajor()` before allocating the output array. The `PyReadonlyArray` wrapper avoids an extra data copy for the view itself, but a layout conversion is always present at the 2D matrix boundary. Errors from `fdars-core` propagate as Rust `Result<T, FdarError>` values and are converted to Python `ValueError` exceptions by the helper `topyresult` in `src/convert.rs`, so users receive descriptive error messages rather than opaque panics.

**Python API layer.** On top of the native extension, a pure-Python layer provides idiomatic Python-level conveniences: the `Fdata` object-oriented container (Section [3](#sec:represent){reference-type="ref" reference="sec:represent"}), the `clusteroptim` parameter-search orchestrator, the grounded advisor module (Section [6](#sec:advisor){reference-type="ref" reference="sec:advisor"}), plotting utilities (`fdars.plot`), ergonomic dataset loaders (`fdars.datasets`), and the scikit-learn estimator wrappers described in Section [2.4](#subsec:sklearn){reference-type="ref" reference="subsec:sklearn"}. The package initialiser (`python/fdars/init.py`) registers every native submodule in `sys.modules` and injects the pure-Python helpers (e.g. `clusteroptim`) into the matching submodule namespaces, so both `fdars.depth.fraimanmuniz1d` and `from fdars.depth import fraimanmuniz1d` work as users expect.

## Module Map

`fdars` exposes 30 public analysis submodules (in addition to the `advisor`, `sklearn` and `mcp` packages and the `plot` and `results` modules); the capability map bundled with the package catalogues 571 public module callables, organised by method family below (the pure-Python `datasets`, `covariance` and `metrics` helper modules provide dataset loaders, covariance kernels and evaluation metrics):

Representation, basis and smoothing

: `fdata`, `represent`, `basis`, `smoothing` --- functional object construction, derivative estimation, basis expansion, the discrete wavelet transform [@daubechies_1992], GCV-penalised smoothing, interpolation, resampling; `multifdata` --- an opaque container (`PyMultiFunData`) that groups several functional components, each with its own evaluation grid, over the same set of observations; at present it can only be inspected (`nobs`, `ncomponents`), and no analysis routine accepts it as input.

Alignment

: `alignment` --- elastic registration via the square-root slope function (SRSF) framework [@srivastava_et_al_2011], including pairwise warping and Karcher mean under the elastic metric, with a choice of optimiser, warp penalty and band; shift, affine and landmark registration; Ramsay--Li continuous registration [@ramsay_li_1998]; pairwise synchronisation [@tang_muller_2008]; joint registration and generalised FPCA of binary, count and incompletely observed curves [@wrobel_et_al_2019; @wrobel_bauer_2021]; Bayesian group alignment with posterior credible bands [@lu_herbei_kurtek_2017]; elastic shape analysis of curves in $\mathbb{R}^d$ (rotation, scale, closed contours) and of sparsely sampled curves [@steyer_stocker_greven_2023]; elastic box plots [@xie_et_al_2017]; amplitude/phase group tests after label-free alignment; and the amplitude/phase variance decomposition of a registration [@kneip_ramsay_2008].

Depth, outliers and scoring

: `depth`, `outliers` --- Fraiman--Muniz depth [@fraiman_muniz_2001], band depth [@lopez_pintado_romo_2009], an outliergram-style MEI/MBD shape-outlier detector adapted from @arribas_gil_romo_2014 (the parabola is fitted to the data by least squares rather than taken from the published theoretical bound), a Fast-MUOD-style detector adapted from @ojo_fast_muod_2022 (itself a variant of MUOD, [@azcorra_muod_2018]) that uses the pointwise mean rather than the pointwise median as the reference curve, and a magnitude/shape outlyingness decomposition (magnitude $= 1 -$ modified band depth, shape $=$ distance of the normalised centred curve from the mean direction) that returns scores only and is in the spirit of, but not identical to, the MS-plot of @dai_genton_2018; `scoring` --- functional prediction-error metrics (MSE, MAE, MAPE, MSLE, explained variance).

FPCA and sparse/longitudinal PACE

: `regression.fpca` (also available as `Fdata.topc`), `pacefpca` --- dense FPCA and the PACE algorithm for irregularly observed trajectories [@yao_muller_wang_2005], with the optimal-design criteria of @ji_muller_2017 and a greedy search for the most informative sampling times.

Clustering and classification

: `clustering`, `classification`, `shapelet` --- functional $k$-means [@tarpey_kinateder_2003], fuzzy $c$-means, Gaussian mixtures, elastic-alignment clustering, DBSCAN, FunFEM [@bouveyron_et_al_2015], and time-series clustering by $k$-Shape [@paparrizos_gravano_2015] and DTW $k$-means with DTW barycenter averaging [@petitjean_ketterlin_gancarski_2011]; FPCA-based $k$-NN, LDA and QDA, kernel and DD-classifiers, an elastic multinomial classifier, and shapelet discovery and transform [@ye_keogh_2009].

Regression

: `regression`, `scalaronfunction`, `famm` --- scalar-on-function (FPC-based, non-parametric, PEER structured-penalty [@randolph_harezlak_feng_2012; @kundu_harezlak_randolph_2016], and wavelet-domain PCR/PLS and elastic-net [@reiss_et_al_2015; @zhao_ogden_reiss_2012]), function-on-function regression, and functional additive mixed models.

Functional time series and seasonal decomposition

: `fts` --- functional time-series forecasting after the FTSM approach of @hyndman_ullah_2007, in a simplified form (no pre-smoothing, non-robust FPCA): FPCA of the curve sequence followed by an independent univariate autoregression on each score series, with multi-step forecasting; `seasonal` --- period estimation, peak detection, seasonal-strength and seasonality-change measures, and STL/SSA decomposition of functional data.

Statistical process monitoring

: `spm` --- phase-1 baseline estimation and phase-2 monitoring via functional $T^2$ and SPE statistics, functional EWMA and CUSUM charts, run-length (ARL) computation and run rules, and local residual statistics (pointwise supremum and scan window) calibrated in phase 1 to flag short events.

Conformal prediction and tolerance bands

: `conformal`, `tolerance` --- FPCA-based tolerance bands, multivariate-normal tolerance factors [@krishnamoorthy_mondal_2006] and, built on them, a `pcaTB`-compatible elastic tolerance region on joint amplitude/phase FPCA scores [@r_fdasrvf], conformal scalar-on-function prediction intervals, conformal amplitude bands and phase sets for partially observed curves [@wang_kurtek_zhang_2026], and conformal anomaly detection with elastic amplitude/phase scores [@adams_et_al_2025].

Density, Fréchet and metric

: `densityfda`, `frechet`, `metric` --- log-quantile-density FPCA [@petersen_muller_2016], Wasserstein barycenter [@agueh_carlier_2011], Fréchet means and regression [@petersen_muller_2019], $L^p$ distance matrices, and a dynamic time warping (DTW) family: warping paths, Sakoe--Chiba [@sakoe_chiba_1978] and Itakura [@itakura_1975] windows, soft-DTW [@cuturi_blondel_2017], DTW barycenter averaging, lower bounds for exact nearest-neighbour search [@keogh_2002], shape-based distance [@paparrizos_gravano_2015], and further elastic time-series distances (derivative and weighted DTW, ERP, EDR, TWE, MSM, LCSS, shape-DTW).

Inference, explanation and simulation

: `inference`, `explain`, `simulation` --- functional ANOVA, permutation and bootstrap tests, PERMANOVA [@anderson_2001], the PERMDISP test of equal dispersions [@anderson_2006], the $k$-sample energy test of equal distributions [@rizzo_szekely_2010], and *localised* two-sample tests that return the regions of the domain where two mean functions differ, by the interval testing procedure [@pini_vantini_2016] (with an optional label-free choice of the B-spline basis size), or by a simultaneous confidence band [@degras_2011] for the mean of the row-wise curve differences (which uses the first $\min(n_a, n_b)$ curves of each sample); model explanation (FPC-level SHAP, LIME, ALE/PDP, permutation importance, counterfactuals, Sobol indices, influence diagnostics, and elastic permutation importance in the VEESA pipeline [@goode_et_al_2026]); Gaussian-process and Karhunen--Loève (basis-expansion) simulation.

This organisation broadly follows the taxonomy used in the comparison table (Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}); see Section [5](#sec:comparison){reference-type="ref" reference="sec:comparison"} for a side-by-side evaluation of method coverage across peer packages.

## The `Fdata` Container {#subsec:fdata}

At the Python level, dense functional data are held in the `Fdata` container, which bundles the observation matrix with its evaluation grid, identifiers, and sample-level metadata and exposes 27 public methods, most of which delegate to the binding layer. Section [3](#sec:represent){reference-type="ref" reference="sec:represent"} describes it in full.

## Scikit-learn Estimator Layer {#subsec:sklearn}

A pure-Python scikit-learn-compatible layer (`fdars.sklearn`, installed with the `[sklearn]` extra) wraps the most commonly used bindings as estimator classes. 28 estimators pass the full `checkestimator` battery [@pedregosa_sklearn_2011], covering smoothing, interpolation, imputation and basis transformers, FPCA-, PLS- and kernel-based regression, FPCA-, depth- and elastic classifiers, outlier detectors, and functional clustering estimators (e.g., `FPCATransformer`, `FPCRegressor`, `FunctionalKMeans`, `LRTOutlierDetector`).

Conformance with `checkestimator` carries concrete guarantees: the estimator's `getparams`/`setparams` round-trip correctly (enabling hyperparameter grid search), `clone` produces an independent copy, and each estimator is picklable (required for multi-process cross-validation via `GridSearchCV(njobs=-1)`). These estimators therefore integrate without modification into `sklearn.pipeline.Pipeline` and cross-validation utilities, as illustrated in the capability tour (Section [4](#sec:capabilities){reference-type="ref" reference="sec:capabilities"}).

Some methods in `fdars` are deliberately excluded from the estimator layer (13 entries in `fdars.sklearn.EXCLUDEDMETHODS`, each with a recorded reason) because they do not fit the scikit-learn estimator contract: they are sensitive to sample order, take ragged or non-standard inputs, return non-standard outputs, restrict the response domain, are stateful streaming monitors, or are themselves search or testing procedures --- for example, paired elastic alignment (`alignment.elasticalignpair`) and the Karcher mean (`alignment.karchermean`) produce batch-dependent outputs that fail scikit-learn's subset-invariance check, and the PACE FPCA (`pacefpca.pacefpca`) requires ragged per-observation grids rather than a rectangular matrix. This boundary is documented transparently so that users building custom pipelines know which methods to call directly.

# Data Representation {#sec:represent}

Functional data analysis treats each observation as a function --- a curve, surface, or trajectory --- rather than a finite-dimensional vector. `fdars` provides two complementary representations tailored to the two most common sampling regimes: densely observed data on a shared grid, and sparsely or irregularly observed longitudinal data with per-subject grids of differing length.

<figure id="fig:datamodel" data-latex-placement="ht">

<figcaption>The <code>Fdata</code> data model. An <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mo stretchy="false" form="prefix">(</mo><msub><mi>n</mi><mrow><mi mathvariant="normal">o</mi><mi mathvariant="normal">b</mi><mi mathvariant="normal">s</mi></mrow></msub><mo>×</mo><msub><mi>n</mi><mrow><mi mathvariant="normal">p</mi><mi mathvariant="normal">o</mi><mi mathvariant="normal">i</mi><mi mathvariant="normal">n</mi><mi mathvariant="normal">t</mi><mi mathvariant="normal">s</mi></mrow></msub><mo stretchy="false" form="postfix">)</mo></mrow><annotation encoding="application/x-tex">(n_\mathrm{obs} \times
n_\mathrm{points})</annotation></semantics></math> NumPy observation matrix shares a common <code>argvals</code> evaluation grid and domain <code>rangeval</code>, with optional per-observation <code>id</code>, axis <code>names</code>, and sample-level <code>metadata</code>. For irregularly sampled data, <code>PyIrregFdata</code> stores per-observation grids of differing length; it is consumed by PACE FPCA, exponential-family registration and generalised FPCA, and (after conversion) the sparse elastic curve functions.</figcaption>
</figure>

## Dense Data: the `Fdata` Container

For the common case in which all $n_\mathrm{obs}$ functions are observed at the same $n_\mathrm{points}$ grid points, `fdars` uses the `Fdata` class (`python/fdars/fdataclass.py`) (Figure [2](#fig:datamodel){reference-type="ref" reference="fig:datamodel"}). A `Fdata` object bundles:

- **`data`** --- an $(n_\mathrm{obs} \times n_\mathrm{points})$ NumPy array. Observations occupy rows; column index runs over the evaluation grid. The constructor validates shape and raises `ValueError` when dimensions are inconsistent.

- **`argvals`** --- a one-dimensional array of $n_\mathrm{points}$ grid points (the evaluation abscissae). When omitted, the integer index grid $0, 1, \ldots, n_\mathrm{points}-1$ is used (for surfaces supplied as a 3-D array the integer grids are inferred from its shape). For the Berkeley Growth Study [@tuddenham_snyder_1954], for example, `argvals` holds the 31 measurement ages (years $1$--$18$).

- **`rangeval`** --- a two-tuple $(\mathrm{min}, \mathrm{max})$ giving the functional domain. If not supplied it is derived automatically from `argvals`; it is propagated to derived objects and used, e.g., by `resample()` to build a uniform grid over the domain.

- **`id`** --- an optional sequence of string labels identifying each observation (e.g. subject codes).

- **`names`** --- an optional dictionary carrying plot-label metadata with keys `main`, `xlab`, `ylab` (and `zlab` for 2-D data), e.g. `{"xlab": "Age (years)", "ylab": "Height (cm)"}`.

- **`metadata`** --- an optional `pandas.DataFrame` (or dict convertible to one) with one row per observation, storing sample-level covariates such as sex or group membership.

The capability tour (Section [4](#sec:capabilities){reference-type="ref" reference="sec:capabilities"}) opens with an executed snippet that constructs an `Fdata` object from the Growth dataset and prints its `repr`; the output confirms the $(n_\mathrm{obs} \times
n_\mathrm{points})$ shape and the inferred `rangeval`. The read-only properties `nobs`, `npoints` and `shape`, together with the plain attributes `data`, `argvals` and `rangeval`, expose the container fields without copying.

`Fdata` exposes 27 public methods. The most commonly used are `mean()` (cross-sectional pointwise mean), `center()` (subtract the mean to produce a centred `Fdata`), `deriv(nderiv=1)` (numerical differentiation), `norm()` ($L^2$ norm of each curve), `normalize(method=...)` (column centring or scaling, e.g. autoscaling, Pareto or range scaling, or per-curve centring and standardisation), `depth(method=...)` (functional depth via Fraiman--Muniz, band depth, or other methods), `topc(ncomp=...)` (dense FPCA, returning scores, rotation, singular values, and centred data), `tobasis(nbasis, basistype=...)` (B-spline or Fourier basis expansion), `distance(method=...)` (pairwise distance matrix), `cov()` (Bessel-corrected pointwise covariance surface), and `geometricmedian()` (the $L^1$ functional median). Most of these methods delegate to the appropriate PyO3 binding (a few, such as `intsimpson`, `concat` and `copy`, are implemented in NumPy) and return results in a consistent format (NumPy arrays, dicts or new `Fdata` objects).

`Fdata` supports standard arithmetic operators (`+`, `-`, `*`, `/`) enabling functional arithmetic, a `getitem` slice interface for sub-sampling observations, and `len` returning `nobs`. Observations can be concatenated via `concat()`; curves can be resampled onto a coarser uniform grid via `downsample()`, have missing values imputed via `impute()`, and be interpolated onto a new grid via `interpolate()`. All computationally intensive operations delegate to the PyO3 binding layer described in Section [2](#sec:design){reference-type="ref" reference="sec:design"}; the Python class holds no redundant copies of the underlying array.

## Irregular and Sparse Data: `PyIrregFdata` {#subsec:irreg}

Many longitudinal studies produce functional observations sampled at different, subject-specific time points --- a regime sometimes called *sparse functional data* [@yao_muller_wang_2005]. The dense $(n_\mathrm{obs} \times n_\mathrm{points})$ matrix of `Fdata` is not applicable here because the per-subject grids differ in both length and location.

`fdars` represents irregularly sampled functional data through the `fdars.pacefpca.PyIrregFdata` container, constructed with the factory function:

``` {.python language="Python" style="fdarsinput"}
from fdars.pace_fpca import irreg_fdata_from_lists
irreg = irreg_fdata_from_lists(argvals_list, values_list)
```

where `argvalslist` is a Python list of per-observation grid arrays (each of arbitrary length) and `valueslist` is the corresponding list of observed values. The result is a `PyIrregFdata` object that the PACE FPCA algorithm (`fdars.pacefpca.pacefpca`) accepts as its primary input:

``` {.python language="Python" style="fdarsinput"}
result = fdars.pace_fpca.pace_fpca(
    irreg, ncomp=2, bandwidth=1.0,
    work_grid=np.linspace(lo, hi, 51).tolist())
```

PACE (Principal Analysis by Conditional Expectation, @yao_muller_wang_2005) estimates mean and covariance functions by kernel smoothing of the pooled observations and recovers FPCA scores for each subject by conditional expectation, even when individual trajectories are observed at only a handful of time points. `fdars` implements a variant of the published estimator: mean and covariance are estimated with a Gaussian-kernel Nadaraya--Watson (local-constant) smoother rather than local linear smoothing, and the measurement-error variance $\sigma^2$ is a user-specified parameter (`sigma2`, default $0.01$) rather than being estimated from the data; in addition, the diagonal raw covariances, which carry $\sigma^2$, are kept in the covariance smoothing, whereas the published estimator excludes them. The evaluation grid `workgrid` defaults to 51 points on $[0, 1]$, so for data observed on another domain $[\mathit{lo}, \mathit{hi}]$ it must be passed explicitly, as above, together with a bandwidth suited to that scale. The capability tour (Section [4.4](#sec:fpca-snippet){reference-type="ref" reference="sec:fpca-snippet"}) demonstrates this path on the growth data artificially sparsified to 8 of the 31 ages per child, and Table [2](#tab:crossimpl){reference-type="ref" reference="tab:crossimpl"} compares it with `fdapace` on synthetic sparse trajectories.

There is no top-level `fdars.IrregFdata` class; the public container is `PyIrregFdata`, built from user data with `irregfdatafromlists` (exponential-family registration also returns its registered curves in this form). It lives in the `pacefpca` module: PACE FPCA and the exponential-family registration and generalised-FPCA functions (`alignment.registerfpca`, `registerexpfam`, `gfpcavariational`, `gfpcatwostep`) consume it directly, and `alignment.sparsecurvesfromirreg` converts it for the sparse elastic curve functions. The pairwise DTW distance and path functions take series of unequal length as separate arrays.

**Differentiator.** Among Python FDA packages (see Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}), scikit-fda provides dense FPCA but no PACE sparse FPCA; FDApy supports irregular sampling in its FPCA but does not provide the breadth of analysis methods available in `fdars`. The `PyIrregFdata` + PACE path in `fdars` thus extends the library's applicability to longitudinal cohort data without requiring pre-interpolation onto a common grid.

# Capability Tour {#sec:capabilities}

`fdars` exposes 571 public module-level callables across 30 analysis submodules (599 including the 28 `Fdata` entries), covering all fourteen capability areas of Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}. The 33 callables backed by at least one curated peer-reviewed reference are tracked in the machine-readable scientific-provenance layer (Section [6](#sec:advisor){reference-type="ref" reference="sec:advisor"}).

Each method family in `fdars` follows the same boundary convention described in Section [2](#sec:design){reference-type="ref" reference="sec:design"}: the user constructs or passes an `Fdata` object (or a NumPy array directly for lower-level calls), which the PyO3 binding converts to an `FdMatrix`, forwards to `fdars-core`, and converts back to a NumPy result. High-level `Fdata` methods wrap this boundary transparently. The scikit-learn estimator layer (Section [2.4](#subsec:sklearn){reference-type="ref" reference="subsec:sklearn"}) exposes the same methods as `fit`/`transform`/`predict` estimators for pipeline composition.

The following minimal, executable snippets walk one representative per method family; each is sourced from a script that runs against the live `fdars` API and has its output deterministically captured (see `paper/code/gensnippets.py`). The snippets serve as both documentation and regression tests: the CI drift gate (`make paper-check`) verifies that regenerating them produces no diff against the committed sources.

## Data Representation {#data-representation}

The `Fdata` container bundles an $(n_\text{obs} \times n_\text{points})$ observation matrix with a shared evaluation grid (`argvals`), an optional range specification (`rangeval`), per-observation identifiers, and arbitrary metadata. The snippet below constructs an `Fdata` object from the Berkeley growth study [@tuddenham_snyder_1954; @ramsay_silverman_2005] and prints its canonical representation:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
from fdars import Fdata
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
fd = Fdata(X, argvals=ARG,
           names={"xlab": "Age (years)", "ylab": "Height (cm)"})
print(repr(fd))
print("mean shape:", fd.mean().shape)
```

``` {style="fdarsoutput"}
Fdata (1D)  –  93 obs × 31 points  –  range [1.0, 18.0]
mean shape: (31,)
```

The printed representation reports the container's dimensionality, its shape ($n_\text{obs} \times n_\text{points}$) and its evaluation range; the axis names are stored on the object for labelling plots, and `fd.mean()` returns the pointwise average curve. Figure [3](#fig:tour-represent){reference-type="ref" reference="fig:tour-represent"} plots the full sample together with this mean: all curves share a single age grid, the shared-grid convention on which every downstream method in this section builds. Metadata and per-observation identifiers travel with the matrix, so a subset or transformed result stays self-describing.

<figure id="fig:tour-represent" data-latex-placement="H">
<embed src="figures/tour_represent.pdf" />
<figcaption>Berkeley growth study: all height curves (grey) sharing one age grid, with the pointwise sample mean (blue) computed by <code>Fdata.mean()</code>. The <code>Fdata</code> container bundles this matrix, grid, identifiers, and metadata into one object.</figcaption>
</figure>

## Basis Representation and Smoothing

fdars provides B-spline and Fourier basis expansions for functional data via `fdars.basis`. `fdatatobasis1d` returns a `(coefficients, nbasis)` tuple, while `smoothbasisgcv` selects the smoothing penalty via generalised cross-validation and returns a dict including the fitted curves, AIC, BIC, and effective degrees of freedom:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
res = fdars.basis.fdata_to_basis_1d(
    X[:5], ARG, n_basis=8, basis_type="bspline")
coefs, nbasis = res
print("coefficients shape:", coefs.shape, "| n_basis:", nbasis)
sm = fdars.basis.smooth_basis_gcv(
    X[:5], ARG, n_basis=8, basis_type="bspline")
print("smoothing keys:", list(sm.keys()))
print("fitted shape:", sm["fitted"].shape)
```

``` {style="fdarsoutput"}
coefficients shape: (5, 8) | n_basis: 8
smoothing keys: ['fitted', 'coefficients', 'edf', 'gcv', 'aic', 'bic', 'nbasis']
fitted shape: (5, 31)
```

`fdatatobasis1d` projects each curve onto a fixed-size basis and returns the coefficient matrix alongside the basis count, whereas `smoothbasisgcv` additionally *chooses* the smoothing penalty by minimising the generalised cross-validation score, trading data fidelity against roughness. Figure [4](#fig:tour-basis){reference-type="ref" reference="fig:tour-basis"} overlays five raw growth curves with their B-spline reconstructions under the GCV-selected penalty: the fitted curves capture the overall growth trajectory, but with only eight basis functions they partly smooth over the pubertal spurt (residuals of up to about 3.5 cm). The basis dimension bounds how much curvature the GCV-chosen penalty can retain, so it should be chosen generously when sharp features matter. The returned AIC/BIC and effective degrees of freedom quantify this fit--complexity balance for model comparison.

<figure id="fig:tour-basis" data-latex-placement="H">
<embed src="figures/tour_basis.pdf" />
<figcaption>B-spline smoothing of five growth curves: raw observations (points) and their reconstructions (lines) from an 8-function B-spline basis whose roughness penalty is selected by generalised cross-validation.</figcaption>
</figure>

## Depth and Outlier Detection

Functional depth ranks observations by centrality relative to the full sample [@fraiman_muniz_2001]. fdars offers Fraiman--Muniz [@fraiman_muniz_2001], band [@lopez_pintado_romo_2009], modal and random-projection [@cuevas_febrero_fraiman_2007], and random Tukey [@cuesta_albertos_nieto_reyes_2008] depths via the `Fdata.depth()` method, and modified band depth [@lopez_pintado_romo_2009] via `depth.modifiedband1d`. The `fdars.outliers` submodule adds shape-, magnitude-, and amplitude-based outlier detection with a Fast-MUOD-style detector [@ojo_fast_muod_2022] derived from MUOD [@azcorra_muod_2018]. It scores each curve by regressing it on a single reference curve; fdars uses the pointwise mean as that reference, whereas Fast-MUOD as published uses the pointwise or $L^1$ median:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
from fdars import Fdata
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
fd = Fdata(X, argvals=ARG)
depths = fd.depth(method="fraiman_muniz")
print("depths shape:", depths.shape)
print("most central obs:", int(np.argmax(depths)))
out = fdars.outliers.muod(X)
print("shape outliers:", out["shape_outliers"])
print("amplitude outliers:", out["amplitude_outliers"])
```

``` {style="fdarsoutput"}
depths shape: (93,)
most central obs: 43
shape outliers: [41, 55, 70]
amplitude outliers: [0, 28]
```

Depth assigns each curve a centrality score relative to the whole sample; the curve of maximum depth is the functional median. MUOD complements this by decomposing atypicality into three indices---shape, magnitude, and amplitude---so that a curve unusual in *form* is flagged separately from one merely shifted in *level*; each index is flagged at its upper boxplot (IQR) fence. Figure [5](#fig:tour-depth){reference-type="ref" reference="fig:tour-depth"} shades each growth curve by its Fraiman--Muniz depth (deeper curves drawn more opaque), highlights the functional median, and marks the curves flagged by the MUOD detector in red. Read honestly, depth is a sample-relative ordering and the outlier flags are cutoff-dependent *candidates* for inspection rather than definitive verdicts.

<figure id="fig:tour-depth" data-latex-placement="H">
<embed src="figures/tour_depth.pdf" />
<figcaption>Growth curves shaded by Fraiman–Muniz depth (deeper curves more opaque). The deepest curve (orange) is the functional median; curves flagged by the MUOD detector as shape, magnitude, or amplitude outliers are drawn in red.</figcaption>
</figure>

## Functional PCA and Sparse/Irregular FPCA {#sec:fpca-snippet}

Dense FPCA is available via `Fdata.topc()`, which returns scores, rotation, singular values, and centred data. For sparse or irregularly observed longitudinal data fdars provides PACE (principal analysis by conditional expectation) through `fdars.pacefpca.irregfdatafromlists` (the `PyIrregFdata` container) and `fdars.pacefpca.pacefpca` [@yao_muller_wang_2005]. Of the Python peers in Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}, scikit-fda supports FPCA for densely observed curves only, while FDApy also offers PACE scoring for irregularly sampled curves:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
from fdars import Fdata
from fdars.pace_fpca import irreg_fdata_from_lists, pace_fpca
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
pc = Fdata(X, argvals=ARG).to_pc(n_comp=3)
print("FPCA scores shape:", pc["scores"].shape)
print("singular values:", np.round(pc["singular_values"], 2).tolist())
# Sparsify: keep 8 random ages (of 31) per child, then fit PACE.
np.random.seed(42)
idx = [np.sort(np.random.choice(31, 8, replace=False)) for _ in X]
irreg = irreg_fdata_from_lists(
    [ARG[i].tolist() for i in idx],
    [X[k, i].tolist() for k, i in enumerate(idx)])
pace = pace_fpca(irreg, ncomp=2, bandwidth=0.5, sigma2=0.25,
                 work_grid=ARG.tolist())
r = [abs(np.corrcoef(pace["scores"][:, k], pc["scores"][:, k])[0, 1])
     for k in range(2)]
rmse = np.sqrt(np.mean((pace["fitted"] - X) ** 2))
print("PACE vs dense score correlation:", np.round(r, 3).tolist())
print("PACE trajectory RMSE vs full data (cm):", round(float(rmse), 2))
```

``` {style="fdarsoutput"}
FPCA scores shape: (93, 3)
singular values: [227.54, 93.02, 43.73]
PACE vs dense score correlation: [0.983, 0.889]
PACE trajectory RMSE vs full data (cm): 2.72
```

The dense path returns scores, the eigenfunction `rotation` matrix, and singular values. The PACE path returns the analogous quantities (mean, eigenfunctions, eigenvalues, conditional-expectation scores and fitted trajectories with pointwise bands) for curves observed at subject-specific, irregularly spaced times. The snippet illustrates it by artificially sparsifying the growth data to 8 randomly chosen ages (of 31) per child and fitting PACE on the age domain: its scores correlate with the dense-data scores at 0.98 (PC1) and 0.89 (PC2), and its reconstructed trajectories stay within about 2.7 cm (RMSE) of the full observations, although each child contributes only a quarter of the measurements. The measurement-error variance `sigma2` is supplied by the user rather than estimated. The most useful way to read an FPCA fit is through its *modes of variation*: the mean curve perturbed by $\pm 2$ standard deviations along each eigenfunction. Figure [6](#fig:tour-fpca){reference-type="ref" reference="fig:tour-fpca"} shows the first two for the growth data---the dominant component is an overall size/level mode, while the second is a timing contrast that crosses near mid-adolescence, corresponding to *when* the pubertal growth spurt occurs. The percentage in each panel title is that component's share of the *total* variance of the sample, computed live.

<figure id="fig:tour-fpca" data-latex-placement="H">
<embed src="figures/tour_fpca.pdf" />
<figcaption>First two FPCA modes of variation: the mean growth curve (grey) perturbed by <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mi>±</mi><mn>2</mn></mrow><annotation encoding="application/x-tex">\pm 2</annotation></semantics></math> standard deviations along each principal eigenfunction. PC1 is an overall-size mode; PC2 is a growth-timing contrast. Percentages are shares of the total sample variance, computed live from the fit.</figcaption>
</figure>

## Clustering

Functional $k$-means [@tarpey_kinateder_2003] partitions observations by minimising within-cluster $L^2$ distance in the curve space. `fdars.clustering.kmeansfd` accepts a fixed random seed for deterministic results and returns cluster assignments, centroids, total within-cluster sum of squares, and a convergence flag:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
km = fdars.clustering.kmeans_fd(X, ARG, k=3, seed=42)
print("cluster sizes:", np.bincount(km["cluster"]).tolist())
print("converged:", km["converged"])
```

``` {style="fdarsoutput"}
cluster sizes: [56, 22, 15]
converged: True
```

Each iteration assigns every curve to its nearest centroid in $L^2$ and recomputes centroids as within-cluster mean curves, until the assignment stabilises. Figure [7](#fig:tour-clustering){reference-type="ref" reference="fig:tour-clustering"} colours the growth curves by their cluster label and overlays the three centroids: the partition separates primarily by overall growth level and attained final height. As with any $k$-means, the number of clusters $k$ is supplied by the user and the result is a descriptive summary of the sample's dominant variation---not evidence of discrete underlying subpopulations. The fixed `seed` makes the initialisation, and hence the reported partition, reproducible.

<figure id="fig:tour-clustering" data-latex-placement="H">
<embed src="figures/tour_clustering.pdf" />
<figcaption>Functional <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>k</mi><annotation encoding="application/x-tex">k</annotation></semantics></math>-means (<math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mi>k</mi><mo>=</mo><mn>3</mn></mrow><annotation encoding="application/x-tex">k = 3</annotation></semantics></math>, fixed seed): thin curves are cluster members, bold curves the cluster centroids. Cluster sizes are shown in the legend.</figcaption>
</figure>

## Classification

fdars provides functional linear discriminant analysis, functional $k$-nearest neighbours, depth-based (maximum-depth, i.e. DD-plot diagonal-rule) classifiers, an elastic (SRSF-based) multinomial classifier, and $k$-NN and kernel classifiers on any precomputed (e.g. elastic) distance matrix through `fdars.classification`. The FPCA-$k$NN classifier (`fclassifknn`) projects observations onto the leading principal components and applies $k$-NN in the score space:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
ph = pd.read_csv(data_path("phoneme.csv"), index_col=0)
Xp = ph.values.astype(np.float64)
labels_str = ph.index.tolist()
uniq = list(dict.fromkeys(labels_str))
lut = {l: i for i, l in enumerate(uniq)}
y = np.array([lut[l] for l in labels_str], dtype=np.int64)
res = fdars.classification.fclassif_knn(
    Xp[:100], y[:100], ncomp=3, k=5)
print("accuracy:", res["accuracy"])
```

``` {style="fdarsoutput"}
accuracy: 0.9
```

Projecting onto a handful of principal components before applying $k$-NN keeps the classifier robust to the high dimensionality of raw curves while retaining the between-class signal. Figure [8](#fig:tour-classification){reference-type="ref" reference="fig:tour-classification"} shows why this works, and where it struggles, on the phoneme data: the class-mean log-periodogram spectra of *sh*, *iy* and *dcl* are distinct from each other and from the two back vowels, whereas *aa* and *ao* nearly overlap. A low-dimensional FPCA projection therefore separates most classes well, and *aa* versus *ao* is the main source of error. The snippet reports leave-one-out $k$NN accuracy on the first 100 curves (with the unsupervised FPCA projection fitted on all 100); Case Study 1 (Section [7.1](#subsec:cs1-phoneme){reference-type="ref" reference="subsec:cs1-phoneme"}) evaluates a closely related pipeline---FPCA followed by linear discriminant analysis---under full cross-validation.

<figure id="fig:tour-classification" data-latex-placement="H">
<embed src="figures/tour_classification.pdf" />
<figcaption>Class-mean log-periodogram spectra for the five phonemes. Most classes separate across the frequency band; the vowels <em>aa</em> and <em>ao</em> nearly coincide and account for most FPCA-<math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>k</mi><annotation encoding="application/x-tex">k</annotation></semantics></math>NN errors.</figcaption>
</figure>

## Regression

`fdars.regression` covers scalar-on-function (SoF) regression via functional principal component regression (`fregrelm`), functional partial least squares (`fregrepls`) [@reiss_ogden_2007], and robust variants, as well as function-on-function (FoF) regression via `fofregression` [@yao_muller_wang_2005b]. The snippet demonstrates SoF regression on the Tecator near-infrared spectra dataset, predicting fat content from 100-channel absorbance curves:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
from fdars import Fdata
tec = pd.read_csv(data_path("tecator.csv"), index_col=0)
Xt = tec.iloc[:, :100].values.astype(np.float64)
yfat = tec["fat"].values.astype(np.float64)
WAV = np.arange(1, 101, dtype=float)
# 2nd-derivative spectra (standard NIR preprocessing): smooth,
# then differentiate twice to expose the fat absorption bands.
sm = fdars.basis.smooth_basis_gcv(
    Xt, WAV, n_basis=40, basis_type="bspline")
d2 = Fdata(sm["fitted"], argvals=WAV).deriv().deriv().data
sof = fdars.regression.fregre_lm(d2, yfat, n_comp=15)
print("R^2:", round(sof["r_squared"], 4))
```

``` {style="fdarsoutput"}
R^2: 0.9739
```

Following standard near-infrared practice [@rinnan_2009], the snippet first converts the raw absorbance curves to *second-derivative* spectra---smoothing with a B-spline basis and differentiating twice---which removes additive baseline offsets and linear baseline trends (including the additive part of light-scatter effects) and sharpens the fat absorption bands. `fregrelm` then projects these curves onto their leading FPCA components, fits an ordinary linear model in that score space, and returns the fitted values, residuals, the reconstructed coefficient function $\beta(t)$, and the coefficient of determination. Figure [9](#fig:tour-regression){reference-type="ref" reference="fig:tour-regression"} plots fitted against observed fat content: points cluster tightly along the identity line. The $R^2$ shown in the figure is computed live from the fit. With fifteen components the raw spectra already fit well, so the preprocessing adds a small but consistent gain (Case Study 2 (Section [7.2](#subsec:cs2-tecator){reference-type="ref" reference="subsec:cs2-tecator"}) quantifies it under cross-validation). The Huber and $L^1$ robust variants (which downweight outlying responses) take the same arguments; PLS (for collinear predictors) and function-on-function regression additionally take the evaluation grid(s), and all return a result dict.

<figure id="fig:tour-regression" data-latex-placement="H">
<embed src="figures/tour_regression.pdf" />
<figcaption>Scalar-on-function regression of Tecator fat content on the second-derivative absorbance spectra: fitted vs observed values with the live <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><msup><mi>R</mi><mn>2</mn></msup><annotation encoding="application/x-tex">R^2</annotation></semantics></math>. The dashed line marks a perfect fit.</figcaption>
</figure>

## Functional Time Series

The `fdars.fts` submodule implements functional time-series models (FTSM) for data whose observed unit is a curve indexed by time---for example one diurnal air-pollution profile per day. `ftsmforecast` takes the raw data matrix and grid directly and returns multi-step-ahead curve forecasts:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
pm = pd.read_csv(data_path("pm10_graz.csv"), index_col=0)
X = pm.T.values.astype(np.float64)        # 182 days x 48 half-hours
ARG = pm.index.values.astype(np.float64)  # half-hour intervals
fc = fdars.fts.ftsm_forecast(np.sqrt(X), ARG, h=3, ncomp=3)
print("forecast shape:", fc["forecast"].shape, "| h:", fc["h"])
```

``` {style="fdarsoutput"}
forecast shape: (3, 48) | h: 3
```

FTSM [@hyndman_ullah_2007] decomposes the observed curve sequence into functional principal components, fits an independent univariate autoregressive model to each score series (Yule--Walker estimation, order chosen by AIC), and reconstructs the next $h$ curves from the forecast scores. Figure [10](#fig:tour-fts){reference-type="ref" reference="fig:tour-fts"} shows a genuine example: the Graz PM10 dataset [@aue_norinho_hormann_2015] records 48 half-hourly PM10 concentrations per day over 182 consecutive days, so the curves form a real temporal sequence and forecasting the next day's diurnal profile is a substantive task. The three forecast curves---back-transformed from the variance-stabilising square-root scale used for these data by @aue_norinho_hormann_2015---sit within the envelope of observed days and preserve the characteristic diurnal shape. Because the reconstruction is low-rank, the forecasts capture the leading modes of variation rather than fine half-hour-to-half-hour fluctuations. Case Study 3 (Section [7.3](#subsec:cs3-fts){reference-type="ref" reference="subsec:cs3-fts"}) validates such forecasts over 30 rolling forecast origins against simple baselines.

<figure id="fig:tour-fts" data-latex-placement="H">
<embed src="figures/tour_fts.pdf" />
<figcaption>FTSM forecast of the next three daily PM10 curves (bold) over the 182 observed daily curves (grey) from the Graz dataset. Each curve is one day’s diurnal PM10 profile; the next-day forecasts are validated against held-out days in Case Study 3 (Section <a href="#subsec:cs3-fts" data-reference-type="ref" data-reference="subsec:cs3-fts">7.3</a>).</figcaption>
</figure>

## Statistical Process Monitoring

`fdars.spm` implements FPCA-based Hotelling $T^2$ and squared prediction error (SPE) control charts for functional data [e.g. @colosimo_pacella_2010; @capezza_funcharts_2023] by first estimating in-control variation via `spmphase1` and then monitoring new batches with `spmmonitor`. Phase-1 output components (mean, loadings, weights, eigenvalues, and control limits) are passed as explicit positional arguments to the monitoring function:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
p1 = fdars.spm.spm_phase1(X[:46], ARG, ncomp=3, alpha=0.05)
mon = fdars.spm.spm_monitor(
    p1["mean"], p1["loadings"], p1["weights"],
    p1["eigenvalues"], p1["t2_limit"], p1["spe_limit"],
    X[46:], ARG,
)
print("T2 alarms:", int(mon["t2_alarm"].sum()))
print("SPE alarms:", int(mon["spe_alarm"].sum()))
```

``` {style="fdarsoutput"}
T2 alarms: 5
SPE alarms: 2
```

Phase 1 characterises in-control variation from a reference set of curves and derives the $T^2$ and SPE control limits; Phase 2 then scores each new curve on these two statistics and flags any that exceed a limit. Figure [11](#fig:tour-spm){reference-type="ref" reference="fig:tour-spm"} shows the resulting $T^2$ chart, with out-of-control curves marked in red above the upper control limit. For this illustration Phase 1 uses the first 46 growth curves (39 boys and 7 girls; `spmphase1` estimates the FPCA on a random half of them and calibrates the SPE limit on the other half) and Phase 2 the remaining 47 (all girls). The five $T^2$ alarms (nominally about 2.4 at $\alpha = 0.05$, using the asymptotic $\chi^2$ limit) reflect between-subject variability, a shift in sex composition and the small Phase-1 sample rather than a genuine process fault---the figure demonstrates the charting mechanics, not a real monitoring incident.

<figure id="fig:tour-spm" data-latex-placement="H">
<embed src="figures/tour_spm.pdf" />
<figcaption>Phase-2 Hotelling <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><msup><mi>T</mi><mn>2</mn></msup><annotation encoding="application/x-tex">T^2</annotation></semantics></math> control chart: the per-curve <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><msup><mi>T</mi><mn>2</mn></msup><annotation encoding="application/x-tex">T^2</annotation></semantics></math> statistic against the Phase-1 upper control limit (UCL). Curves exceeding the UCL are flagged (red).</figcaption>
</figure>

## Conformal and Tolerance Bands

`fdars.tolerance` constructs tolerance bands for functional data by a parametric bootstrap from an FPCA model. `fpcatoleranceband` returns upper/lower band curves, a centre curve, and the half-width vector; a fixed `seed` argument makes the bootstrap simulation reproducible:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
tol = fdars.tolerance.fpca_tolerance_band(
    X, ncomp=3, nb=200, coverage=0.95, seed=42)
print("tolerance keys:", list(tol.keys()))
print("band half-width shape:", tol["half_width"].shape)
inside = ((X >= tol["lower"]) & (X <= tol["upper"])).all(axis=1)
print("curves fully inside band:", int(inside.sum()), "of", len(X))
```

``` {style="fdarsoutput"}
tolerance keys: ['upper', 'lower', 'center', 'half_width']
band half-width shape: (31,)
curves fully inside band: 93 of 93
```

The band is centred on the pointwise sample mean, and its half-width is a constant multiple of the pointwise sample standard deviation. The multiple is calibrated by a parametric bootstrap: Gaussian FPC scores are simulated from the fitted FPCA model, and the multiple is chosen so that, with probability 0.95, an entire simulated sample of $n$ curves lies inside the band over the whole grid. This makes it a conservative *simultaneous* band rather than one that contains 95% of individual curves. Figure [12](#fig:tour-tolerance){reference-type="ref" reference="fig:tour-tolerance"} draws the band over the growth sample: all 93 curves fall inside it, and apart from a slight narrowing before age 2 the band widens with age, following the growing between-subject spread in height, which is largest at the end of the observation period (age 18). The coverage is a simulation estimate under the Gaussian FPCA model rather than an exact finite-sample guarantee, and the fixed `seed` pins the reported band. `fdars.conformal` adds split-conformal prediction for a curve observed only in part (a prefix, fragments or sparse points): a band for the registered complete curve (amplitude) and a prediction set for its warping function (phase) [@wang_kurtek_zhang_2026], and `fdars.tolerance` a conformal anomaly detector with elastic amplitude and phase nonconformity scores [@adams_et_al_2025].

<figure id="fig:tour-tolerance" data-latex-placement="H">
<embed src="figures/tour_tolerance.pdf" />
<figcaption>95% simultaneous tolerance band from an FPCA parametric bootstrap (shaded) with its centre curve, drawn over the growth sample. The band widens where between-subject variability grows.</figcaption>
</figure>

## Metrics, Density, and Fréchet Analysis

`fdars.metric` provides $L^p$ pairwise distance matrices (`lpself1d`) and dynamic time warping (`dtwself1d`) for functional observations. Beyond pairwise distances, fdars also provides density-FDA methods (LQD FPCA and Wasserstein barycenters) in `fdars.densityfda`, and Fréchet means and regression [@petersen_muller_2019] and Fréchet ANOVA [@dubey_muller_2019] for object-valued data in `fdars.frechet`; see Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"} for the full peer comparison. The snippet illustrates the metric family representative:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
D = fdars.metric.lp_self_1d(X, ARG, p=2.0)
print("L2 distance matrix shape:", D.shape)
Ddtw = fdars.metric.dtw_self_1d(X[:10])
print("DTW[0,1]:", round(float(Ddtw[0, 1]), 2))
```

``` {style="fdarsoutput"}
L2 distance matrix shape: (93, 93)
DTW[0,1]: 1813.09
```

`lpself1d` integrates the pointwise $L^p$ difference between every pair of curves, while `dtwself1d` instead allows elastic time-warping before measuring distance. Figure [13](#fig:tour-metric){reference-type="ref" reference="fig:tour-metric"} renders the $L^2$ distance matrix as a heatmap: the dark diagonal is each curve's zero self-distance, and the off-diagonal block structure exposes groups of mutually similar growth trajectories. Such a distance matrix is the direct input to fdars's distance-based methods, including $k$-medoids and hierarchical clustering (`alignment.kmedoidsfromdistances`, `alignment.hierarchicalfromdistances`), $k$-NN and kernel classification (`classification.knnclassifyfromdistances`), nonparametric regression (`regression.fregrenp`) and silhouette scores, and can equally be passed to external tools such as multidimensional scaling. For discrete time series, possibly of unequal length, the DTW family extends to warping paths under Sakoe--Chiba or Itakura windows, soft-DTW, DTW barycenter averaging, exact nearest-neighbour search pruned by lower bounds, shape-based distance, and further elastic time-series distances; `fdars.clustering` builds $k$-Shape and DTW $k$-means clustering on them. DTW yields an alignment cost rather than a metric (it need not satisfy the triangle inequality), so methods that assume a metric should be used with care.

<figure id="fig:tour-metric" data-latex-placement="H">
<embed src="figures/tour_metric.pdf" />
<figcaption>Pairwise <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><msup><mi>L</mi><mn>2</mn></msup><annotation encoding="application/x-tex">L^2</annotation></semantics></math> distance matrix over the growth curves. The dark diagonal is self-distance; off-diagonal blocks mark groups of similar curves.</figcaption>
</figure>

## Elastic Alignment

`fdars.alignment` implements elastic registration under the square-root slope function (SRSF) framework [@srivastava_et_al_2011]. `karchermean` estimates the Karcher mean curve by iteratively aligning observations and re-estimating the mean; the returned dict includes the aligned data matrix, phase-warping functions ($\gamma$), the iteration count, and a convergence flag (here reached after 73 of at most 200 iterations):

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
from fdars import Fdata
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
girls = growth.values.T[39:].astype(np.float64)   # 54 Berkeley girls
# Smooth to B-spline coefficients, re-evaluate on a DENSE age grid
# (the 31-age grid is too coarse for a stable velocity), then differentiate.
sm = fdars.basis.smooth_basis_gcv(
    girls, ARG, n_basis=12, basis_type="bspline")
dense = np.linspace(ARG.min(), ARG.max(), 120)
fit = fdars.basis.basis_to_fdata_1d(
    sm["coefficients"], dense, 12, "bspline")
vel = Fdata(fit, argvals=dense).deriv().data
# Elastic registration of the velocity curves (aligns the spurt peak).
res = fdars.alignment.karcher_mean(vel, dense, max_iter=200)
print("karcher keys:", list(res.keys()))
print("converged:", res["converged"], "| iterations:", res["n_iter"])
print("aligned shape:", res["aligned_data"].shape)
print("warping gammas:", res["gammas"].shape)
```

``` {style="fdarsoutput"}
karcher keys: ['mean', 'mean_srsf', 'aligned_data', 'gammas', 'n_iter', 'converged']
converged: True | iterations: 73
aligned shape: (54, 120)
warping gammas: (54, 120)
```

Elastic registration separates two kinds of variation that ordinary averaging conflates: *amplitude* (how large a feature is) and *phase* (when it occurs). The classic illustration is the Berkeley growth study: each girl's growth-*velocity* curve---the derivative of her smoothed height curve---has a pubertal growth spurt, but the spurt occurs at a different age for each child. Figure [14](#fig:tour-alignment){reference-type="ref" reference="fig:tour-alignment"} shows the consequence. Before registration the spurt peaks are spread across ages, so the cross-sectional mean (red, left) smears them into a low, rounded bump; after `karchermean` registration the curves tighten and the Karcher mean (red, right) recovers a sharp spurt at its true amplitude. The returned warping functions $\gamma$ record exactly how each curve's age axis was deformed---a first-class output describing the phase variation that was removed, not a nuisance by-product.

<figure id="fig:tour-alignment" data-latex-placement="H">
<embed src="figures/tour_alignment.pdf" />
<figcaption>Elastic SRSF registration of the growth-velocity curves of 20 Berkeley girls (ages 5–18; velocities from a B-spline smooth of all 93 children), before (left) and after (right) <code>karchermean</code> alignment. Registering the pubertal-spurt peak tightens the sample; the Karcher mean (red, right) recovers a sharp spurt that the naive cross-sectional mean (red, left) smears out.</figcaption>
</figure>

Because the warping functions are a first-class output, they can be analysed in their own right. Registering all Berkeley children---boys and girls---to a common growth-velocity template yields one $\gamma$ per child, and colouring them by sex exposes a genuine biological contrast (Figure [15](#fig:tour-warping){reference-type="ref" reference="fig:tour-warping"}). The girls' warping functions lie systematically below the boys': to reach the shared template landmarks---above all the pubertal spurt---a girl's age axis is mapped to *earlier* ages than a boy's. This is the well-documented earlier maturation of girls (peak height velocity roughly two years sooner), isolated here as pure *phase* variation---a timing difference the warping functions make explicit and quantifiable, separate from any difference in spurt amplitude. The identity diagonal marks a child who needs no warping (developmental clock exactly on the template); deviations below it mark earlier development, above it later. For all 93 children the Karcher iteration is capped at 50 steps and the flag reports `converged=False`; the sex contrast is already stable at that point (the mean boys--girls gap between the warping functions is 1.56 years after 50 iterations and 1.59 at convergence, reached after 261 iterations).

<figure id="fig:tour-warping" data-latex-placement="H">
<embed src="figures/tour_warping.pdf" />
<figcaption>SRSF warping functions <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>γ</mi><annotation encoding="application/x-tex">\gamma</annotation></semantics></math> from registering all Berkeley children’s growth-velocity curves to a common Karcher template, coloured by sex (thin curves: individuals; bold: per-sex mean). Girls’ warping functions lie below boys’, mapping the shared spurt landmark to earlier ages—the <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mo>∼</mo><mn>2</mn></mrow><annotation encoding="application/x-tex">{\sim}2</annotation></semantics></math>-year-earlier maturation of girls as phase variation. The dashed diagonal is the no-warp identity.</figcaption>
</figure>

Elastic SRSF registration is one of several registration models in `fdars.alignment`. The others restrict the warps to smaller or differently shaped classes---a shift, an affine map, a monotone interpolation of landmarks, or the smooth Ramsay--Li warps of continuous registration [@ramsay_li_1998]---or change the data model: exponential-family registration for binary and count curves [@wrobel_et_al_2019], Bayesian alignment with credible bands for the warps [@lu_herbei_kurtek_2017], and shape analysis of curves in $\mathbb{R}^d$. A flexible elastic warp fitted to data whose phase variation is really a shift absorbs amplitude noise as phase, so the warp class should match the data; the online documentation gives a decision guide. For group comparisons, all curves are aligned without their labels and then tested: `elasticphaseamplitudetest` runs PERMANOVA [@anderson_2001] on the amplitude and phase distances, and `elasticlocaldifferencetest` localises *where* the groups differ by applying the interval testing procedure [@pini_vantini_2016] or a simultaneous confidence band [@degras_2011] to the aligned curves (amplitude) and, by default, to the warping displacements $\gamma_i(t) - t$ (phase).

## Grounded AI Advisor (LLM-Free Diagnostics)

`fdars.advisor.builddiagnostics` computes method-specific structured diagnostics from the result dicts of sixteen supported method families (alignment, FPCA, smoothing, clustering, depth, outliers, classification, regression, monitoring, and others) in a fully offline, deterministic manner---no LLM provider is required. The LLM-assisted `advise()` function takes these diagnostics and a user-specified task description and queries a configured language model to generate grounded parameter recommendations; it is described further in Section [6](#sec:advisor){reference-type="ref" reference="sec:advisor"}. The snippet demonstrates the offline diagnostic step for FPCA:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
import fdars
from fdars import Fdata
growth = pd.read_csv(data_path("growth.csv"), index_col=0)
ARG = growth.index.values.astype(float)
X = growth.values.T.astype(np.float64)
fd = Fdata(X, argvals=ARG)
pc = fd.to_pc(n_comp=3)
diag = fdars.advisor.build_diagnostics(pc, "fpca", argvals=ARG)
cum = np.round(diag["cumulative_variance_explained"], 3).tolist()
print("cumulative share of total variance:", cum)
print("denominator:", diag["variance_denominator"])
```

``` {style="fdarsoutput"}
cumulative share of total variance: [0.81, 0.945, 0.975]
denominator: total
```

The diagnostic reduces a full result dict to the small set of scalars a practitioner would actually inspect---here, the per-component and cumulative share of the *total* variance captured by the retained components. Figure [16](#fig:tour-advisor){reference-type="ref" reference="fig:tour-advisor"} plots exactly these quantities as a scree chart: the first component alone captures 81% of the total variance, and the three retained components together 97.5%, so the remaining 2.5% is what a larger `ncomp` could still add. Because every number is computed from the data rather than generated by a language model, the resulting guidance is *grounded*: the optional `advise()` step passes these diagnostics to an LLM, which drafts a recommendation whose cited numbers are checked against them; the reasoning itself is not verified (Section [6](#sec:advisor){reference-type="ref" reference="sec:advisor"}).

<figure id="fig:tour-advisor" data-latex-placement="H">
<embed src="figures/tour_advisor.pdf" />
<figcaption>The advisor’s offline FPCA diagnostic: per-component (bars) and cumulative (line) share of the total variance for the three retained components. These are the exact, LLM-free quantities that the optional <code>advise()</code> step receives and against which the numbers it cites are checked.</figcaption>
</figure>

## scikit-learn Compatibility {#sec:sklearn-snippet}

fdars exposes 28 scikit-learn-compatible estimators (all passing `checkestimator`) through `fdars.sklearn`, spanning smoothers, transformers, regressors, classifiers, clusterers, and outlier detectors. Estimators compose with the standard `Pipeline` API, enabling functional preprocessing steps inside any scikit-learn workflow:

``` {.python language="Python" style="fdarsinput"}
import numpy as np, pandas as pd
from fdars.sklearn import FPCATransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import cross_val_score
tec = pd.read_csv(data_path("tecator.csv"), index_col=0)
Xt = tec.iloc[:, :100].values.astype(np.float64)
yfat = tec["fat"].values.astype(np.float64)
pipe = Pipeline([
    ("fpca", FPCATransformer(n_components=5)),
    ("ridge", RidgeCV()),
])
scores = cross_val_score(pipe, Xt, yfat, cv=5, scoring="r2")
print("mean R^2 (5-fold):", round(float(scores.mean()), 3))
```

``` {style="fdarsoutput"}
mean R^2 (5-fold): 0.784
```

Here an `fdars` `FPCATransformer` feeds scikit-learn's own `RidgeCV` inside a standard `Pipeline`, and the pipeline is scored by `crossvalscore` without any adapter code. Case Study 4 (Section [7.4](#subsec:cs4-growth){reference-type="ref" reference="subsec:cs4-growth"}) tunes such a pipeline with `GridSearchCV`.

# Comparison with Related Software {#sec:comparison}

Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"} compares **fdars** with general-purpose functional data analysis software. **fdars** is the broadest of the Python packages compared: it covers the analytical pipeline from representation and alignment through depth, clustering, classification, regression, functional time series, statistical process monitoring, conformal prediction, and density/Fréchet analysis in a single package, with a scikit-learn-compatible estimator layer for its representation, smoothing, depth, FPCA, regression, classification, clustering, and outlier-detection methods. The table deliberately omits single-purpose packages that are strong in one area---`fdapace`, `ftsa`, `funcharts`, `frechet`, `fdasrvf`, `roahd`, and `fdaoutlier` (introduced in Section 1)---several of which match or exceed **fdars** in depth within their niche; three of them (`fdapace`, `fdasrvf`, `roahd`), together with `fda.usc`, serve as references for the agreement checks in Section [8](#sec:validation){reference-type="ref" reference="sec:validation"}. The R column therefore understates the R ecosystem as a whole: what it lacks is a single package spanning all rows. Conversely, the mature peers have strengths the table does not capture, such as scikit-fda's documentation and the mixed-model depth of `refund`. Where capability evidence for peer packages was ambiguous, cells were rated down (partial rather than $\checkmark$, --- rather than partial). Because this favours **fdars**, every non-**fdars** cell is sourced, with the function names or documentation it rests on, in `paper/comparisonevidence.md`, so that readers can check it.

Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"} summarises the capability coverage of **fdars** against the most widely used Python and R functional data analysis packages and the historical MATLAB tools that shaped the field.

::: adjustbox
max width=

  **Capability**                               **fdars**     **scikit-fda**    **FDApy**     **R (fda / fda.usc / refund)**   **funData / tidyfun**   **MATLAB (fdaM / PACE)**
  ------------------------------------------ -------------- ---------------- -------------- -------------------------------- ----------------------- --------------------------
  Representation / basis smoothing            $\checkmark$    $\checkmark$    $\checkmark$            $\checkmark$                $\checkmark$              $\checkmark$
  Registration / alignment                    $\checkmark$    $\checkmark$        ---                 $\checkmark$                $\checkmark$              $\checkmark$
  Depth & outlier detection                   $\checkmark$    $\checkmark$        ---                 $\checkmark$                  *partial*                *partial*
  FPCA / covariance / PACE sparse FPCA        $\checkmark$     *partial*      $\checkmark$            $\checkmark$                  *partial*               $\checkmark$
  Clustering                                  $\checkmark$    $\checkmark$        ---                  *partial*                       ---                   *partial*
  Classification                              $\checkmark$    $\checkmark$        ---                 $\checkmark$                     ---                   *partial*
  Functional regression (SoF / FoF)           $\checkmark$    $\checkmark$        ---                 $\checkmark$                     ---                  $\checkmark$
  Functional time series                      $\checkmark$        ---             ---                     ---                          ---                      ---
  Statistical process monitoring              $\checkmark$        ---             ---                     ---                          ---                      ---
  Inference / hypothesis testing              $\checkmark$     *partial*          ---                 $\checkmark$                     ---                   *partial*
  Conformal prediction & tolerance bands      $\checkmark$        ---             ---                     ---                          ---                      ---
  Density / Fréchet (object-valued data)      $\checkmark$        ---             ---                     ---                          ---                      ---
  Simulation & datasets                       $\checkmark$    $\checkmark$    $\checkmark$            $\checkmark$                $\checkmark$               *partial*
  Grounded advisor + scientific provenance    $\checkmark$        ---             ---                     ---                          ---                      ---
  **sklearn-compatible API**                  $\checkmark$    $\checkmark$        ---                     ---                          ---                      ---
  **Language**                                Rust/Python        Python          Python                    R                            R                      MATLAB

  : Capability comparison of **fdars** 0.14.2 with related functional data analysis software. $\checkmark$ = first-class documented support; *partial* = limited, indirect, or requires glue code; --- = no support found. Where evidence was ambiguous, peer cells were rated down, which favours **fdars** (see text); every peer cell is sourced in `paper/comparisonevidence.md`. Single-purpose packages are discussed in the text. Peer versions (sources accessed 2026-09-08 to 2026-09-24): scikit-fda 0.10.1; FDApy 1.0.3; fda 6.3.0; fda.usc 2.2.0; refund 0.1-40; funData 1.3-9; tidyfun 0.2.0 (with tf 0.5.0); fdaM (fdaM.zip dated 2017-08-08); PACE v2.17. {#tab:comparison}
:::

# Grounded AI Advisor and Scientific Provenance {#sec:advisor}

A recurring challenge in applied functional data analysis is *parameter selection*: bandwidth for kernel smoothing, the number of basis functions, the number of FPCA components, or the number of clusters. While numerical criteria (GCV, AIC, silhouette score) narrow the range, interpreting their output in the context of a specific analytical goal --- and translating that interpretation into a revised parameter setting --- requires domain and methodological knowledge. `fdars` addresses this through a *grounded parameter advisor* paired with a *scientific-provenance layer*, both absent from peer FDA packages (see Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"} and the evidence in `paper/comparisonevidence.md`).

<figure id="fig:advisor" data-latex-placement="ht">

<figcaption>Advisor and scientific-provenance data flow. <code>builddiagnostics</code> is entirely deterministic (no LLM); <code>advise</code> queries a user-configured language-model provider whose only numeric context is the structured diagnostics (plus the user’s task and domain description); <code>autotune</code> iterates both in a bounded closed-loop. The provenance map (<code>referencesmap.json</code>) feeds <code>fdarsmethodreferences</code>, an MCP tool that resolves callable names to their candidate papers (with a <code>curated</code> flag) at query time; this path is independent of the advisor loop.</figcaption>
</figure>

## The Grounded Advisor

The advisor's three core entry points in `fdars.advisor` are listed below; further helpers include `comparemethods` (comparative method selection over several candidate diagnostics) and `pipelinereport`:

**`builddiagnostics` --- the LLM-free grounding step.**

``` {style="fdarsinput"}
build_diagnostics(
    result, method, *, argvals=None, ...
)
```

It accepts the result dictionary returned by an `fdars` analysis function (e.g. the dict returned by `Fdata.topc`) and a method identifier string (e.g. `"fpca"`, `"smoothing"`, `"clustering"`) and returns a structured diagnostics dictionary derived entirely from deterministic computation on the result. The content of the diagnostics dict is method-specific: for `fpca` it includes the eigenvalues, the component count, per-component and cumulative explained-variance ratios expressed as shares of the total variance (computed from the result's centred data and quadrature weights; a `variancedenominator` field records when a result lacks these and the ratios fall back to shares of the retained components), and a phase-leakage indicator (the share of retained variance outside the first component); for `smoothing` it includes the optimal GCV score and effective degrees of freedom with AIC/BIC (and, when the result carries a $\lambda$ sweep, the full GCV curve); for `clustering` it includes $k$, cluster sizes and means, and amplitude and phase separation between clusters. No language model is involved; the diagnostics are fully reproducible given the same result input, and can be inspected, logged, or tested independently of the LLM step. Supported method identifiers include `alignment`, `basis`, `classification`, `clustering`, `depth`, `fpca`, `frechet`, `fts`, `inference`, `outliers`, `regression`, `regressioncv`, `represent`, `scoring`, `smoothing`, and `spm`. The capability tour (Section [4](#sec:capabilities){reference-type="ref" reference="sec:capabilities"}) demonstrates `builddiagnostics` on an FPCA result.

**`advise` --- the provider-agnostic LLM entry point.**

``` {style="fdarsinput"}
advise(
    diagnostics, *, task, domain_context,
    provider=None, model=...,
) -> Advice
```

It is designed to receive the diagnostics dict produced by `builddiagnostics` rather than raw data or a result dict, and calls a user-configured language-model provider (Anthropic, OpenAI or an OpenAI-compatible endpoint, Google Gemini, or a local Ollama server) to generate parameter recommendations framed in terms of the supplied task description and domain context. The provider defaults to Anthropic unless overridden by the `provider` argument or the `FDARSADVISORPROVIDER` environment variable; the model is taken from the `model` argument, else the `FDARSADVISORMODEL` environment variable, else the chosen provider's default (`claude-opus-4-8` for Anthropic). API keys are read from the user's environment and are never embedded in the library. Because the LLM's only numeric context is the structured, deterministic diagnostics (plus the user's free-text task and domain description), its recommendations trace back to computed facts rather than free-form interpretation of raw arrays. This *grounding invariant* is what distinguishes the advisor from a plain LLM chat interface applied to a data summary: the diagnostics constitute an explicit, auditable evidence layer that the language model reasons over, and the same diagnostics can be separately inspected by the user to verify that the LLM's advice is consistent with the numbers. The invariant is also enforced mechanically: before `advise` returns, a grounding check extracts the numeric values cited in the advice's evidence and requires each to equal some diagnostic value at the citation's own precision; otherwise the call fails, with no retry. The check is value-based, not field-based: it rejects numbers that match no diagnostic, but it cannot detect a number attributed to the wrong quantity or a coarse value that coincides with an unrelated diagnostic, and qualitative statements, the reasoning that connects the numbers, and any numbers outside the evidence fields (interpretation, rationale, caveats) pass unchecked.

**`autotune` --- closed-loop parameter search.**

``` {style="fdarsinput"}
auto_tune(
    dataset_id, method, *, target_metric=None,
    max_steps=10, guard=True, ...
)
```

It operates on a dataset stored in the MCP server's handle registry (`fdars.mcp`, Python $\geq$ 3.10 with the `mcp` extra) and tunes one scalar per method: the number of basis functions for smoothing, the penalty $\lambda$ for basis selection, the number of components for FPCA and $k$ for clustering. A closed-loop parameter search that iterates `builddiagnostics` $\to$ `advise` $\to$ re-fit in a bounded loop (at most `maxsteps` iterations). With the default `guard=True`, a method-specific guard re-checks one secondary diagnostic after every re-fit---FPCA tuning stops if the phase-leakage indicator exceeds 0.5, smoothing tuning if the per-curve effective degrees of freedom exceed 0.9 times the number of grid points, basis-penalty tuning if GCV selects the largest number of basis functions searched, and clustering tuning on a cluster of size below 2---so the loop cannot improve its target metric by violating that guarded diagnostic; other quality measures are not checked. The loop stops when the step budget is exhausted, when the guard is violated, when proposed parameters revisit or oscillate, after a run of non-improving steps, or immediately (without retry) if the language model returns no usable parameter proposal; a proposal whose evidence fails the grounding check, or a provider error, aborts the run with an exception rather than a recorded stop. Apart from the proposed parameter value itself (read from a schema-validated field and clamped to a declared range), every number it acts on is computed by `fdars`.

The design separates the deterministic grounding step (`builddiagnostics`) from the probabilistic recommendation step (`advise`), ensuring that the pipeline can be tested and audited at the boundary between the two. In particular, `builddiagnostics` can be unit-tested against known result dicts without any LLM dependency, and the diagnostics dict format is stable across provider changes.

## How the Advisor Is Evaluated---and What Is Not Evaluated

The advisor's deterministic parts are tested offline in CI with a stub language-model provider. An offline evaluation suite checks, on synthetic diagnostics with a known best value, that comparative method selection (`comparemethods`) returns the best-scoring method, and, with injected diagnostics that improve by construction, that the tuning loop accepts improving steps and terminates within its budget; neither test fits real data. A separate regression suite exercises the grounding check on valid citations (rounded values, negative numbers, indices, scientific notation) and on fabricated ones, which must be rejected. A live-provider smoke test exists but runs only when an API key is supplied, so it is not part of CI.

We have *not* measured the quality or usefulness of the recommendations a real language model produces---there is no benchmark against expert choices and no user study---and the advice may vary between providers and model versions. The contribution claimed here is therefore the grounded architecture and its enforced invariant, not demonstrated recommendation quality.

## Scientific-Provenance Layer

`fdars` ships a machine-readable provenance map, `python/fdars/referencesmap.json`, that indexes 341 of the 599 callables (including the `Fdata` entries); 260 of them are linked to at least one identified candidate foundational paper from which their algorithms derive, 4 (the functional spatial depths) only to a record whose source is not yet identified, and the remaining 77 appear only in 9 placeholder records grouping not-yet-attributed callables. The map contains 96 identified candidate papers (87 with DOIs or arXiv identifiers; 6 author-verified) plus that unattributed stub; at present 33 of the 599 callables (571 module callables plus the 28 `Fdata` entries: 27 public methods and the constructor) have at least one author-verified paper entry, so coverage is deliberately partial and honest rather than complete. Paper records carry, where known, the title, authors, year, DOI and/or URL, publication type, the `fdars` callables that implement it, notes, and a `curated` boolean indicating whether the entry has been manually verified against the primary source; where available (53 of the 96 candidate papers) it also carries cross-language implementation pointers (R, Python, occasionally MATLAB) with confidence ratings. Entries marked `curated: false` are present as cross-reference candidates but are explicitly flagged so that downstream tooling can distinguish author-verified citations from unverified suggestions. Uncurated entries may therefore differ from the attributions used in this paper, which were checked against the primary sources.

The provenance map is served at runtime through the `fdarsmethodreferences` tool of the package's Model Context Protocol (MCP) server [@anthropic_mcp_2024], `fdars.mcp`. Given a callable name, the tool returns the associated paper entries, DOIs, and cross-language pointers --- making the provenance queryable by any MCP-compatible development environment (e.g. Claude Desktop, VS Code Copilot) without requiring a network call at query time, since the full map is bundled with the package. The same map is used to generate the References documentation page of the MkDocs site (`docs/references.md`), so the paper-level provenance visible to readers and the provenance served through the MCP server are generated from one source file (the page is regenerated manually and can lag the bundled map).

## Differentiator

The evidence dossiers in `paper/comparisonevidence.md` confirm that none of the peer FDA packages surveyed --- scikit-fda, FDApy, R `fda`, `fda.usc`, `refund`, `funData`/`tidyfun`, or MATLAB `fdaM`/PACE --- provides either a grounded parameter advisor or a machine-readable scientific-provenance layer (see the "Grounded advisor + scientific provenance" row in Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}, which shows only for `fdars`). These two contributions address distinct barriers to adoption: the advisor lowers the methodological cost of parameter selection for applied users, while the provenance layer gives researchers a traceable, explicitly flagged link from many `fdars` callables (260 of 599 to an identified candidate paper, 33 to an author-verified one) back to the literature from which the method derives.

# Case Studies {#sec:casestudies}

The four studies below illustrate `fdars` on real datasets spanning smoothing and functional principal component analysis, elastic registration with scalar-on-function regression, functional time-series forecasting, and composable scikit-learn pipelines with hyperparameter search. Each study is reproduced by a committed `paper/code/casestudyN.py` script that generates the accompanying figures and writes every number quoted in the text to a LaTeX macro file (`paper/sections/csNnumbers.tex`); a CI drift gate recomputes the numbers and fails if a committed macro file is stale. Figure generation is deterministic: re-running a script in the same environment reproduces its figures byte for byte.

## Smoothing, FPCA, and Classification: Phoneme Data {#subsec:cs1-phoneme}

We use a balanced subset of the phoneme log-periodogram data of @hastie_buja_tibshirani_1995: 400 of the 4,509 curves in the file distributed with *The Elements of Statistical Learning*, 80 from each of 5 phoneme classes (*aa*, *ao*, *dcl*, *iy*, *sh*; a fixed random draw whose row indices are recorded in `docs/data/phonemesubsetrows.txt`), each recorded at 256 frequency points. (A related version of these data is analysed by @ferraty_vieu_2006.) Results on this subset are therefore not directly comparable with published results on the full data. Each curve is a digitised acoustic spectrum, and the classification task is to recover the phoneme class from its spectral shape. This study demonstrates three core `fdars` capabilities in sequence: penalised smoothing, functional principal component analysis (FPCA), and cross-validated classification.

#### Smoothing.

Raw log-periodogram curves carry measurement noise. We apply roughness-penalised B-spline smoothing (`fdars.basis.smoothbasisgcv`) with 15 basis functions to a class-balanced subset of 20 curves (the first four of each class), selecting the penalty automatically via generalised cross-validation [@craven_wahba_1979; @ramsay_silverman_2005]. Figure [18](#fig:cs1-smooth){reference-type="ref" reference="fig:cs1-smooth"} shows the raw spectra alongside the fitted smooth curves for each class; the smoothed curves retain the phoneme-specific spectral peaks while suppressing high-frequency noise.

#### FPCA.

FPCA is performed on all 400 curves via `Fdata.topc(ncomp=4)` [@ramsay_silverman_2005]. The first four principal components explain $[55.6, 18.4, 4.4, 1.9]\%$ of the total (quadrature-weighted) variance: 78.4% jointly for the first three and 80.3% for all four. The scores scatter in Figure [19](#fig:cs1-fpca){reference-type="ref" reference="fig:cs1-fpca"} shows that *dcl*, *sh* and, largely, *iy* separate clearly in the PC1--PC2 plane, whereas the acoustically similar vowels *aa* and *ao* overlap substantially: a linear discriminant on the first two scores alone (FPCA fitted once on all curves; LDA 5-fold cross-validated) recovers 77, 79 and 67 of the 80 *dcl*, *sh* and *iy* curves, but confuses *aa* and *ao* with each other in 42 of their 160 curves.

#### Classification.

We evaluate a scikit-learn `Pipeline` that chains an `fdars` `FPCATransformer` (4 components) with scikit-learn's `LinearDiscriminantAnalysis` by 5-fold stratified cross-validation, so that FPCA is fitted once per training fold. The pipeline achieves a mean CV accuracy of 88.3% on held-out data (fold scores: 0.900, 0.875, 0.813, 0.938, 0.888); the one-step `fdars` classifier `FPCLDAClassifier(ncomp=4)`, which performs the FPCA internally, gives the same mean accuracy (88.3%) on the same folds. The remaining errors are concentrated in the *aa*/*ao* pair noted above. The analysis, including every number above, is reproduced by `paper/code/casestudy1.py`, which also generates both figures deterministically.

<figure id="fig:cs1-smooth" data-latex-placement="tbp">
<embed src="figures/cs1_phoneme_smooth.pdf" />
<figcaption>Phoneme log-periodogram spectra (balanced 400-curve subset, 5 classes). Light traces: raw curves (3 per class); bold traces: GCV B-spline smoothed versions of the first four curves of each class (20 in total; 15 basis functions, penalty selected by GCV). Colours identify phoneme classes (<em>aa</em>, <em>ao</em>, <em>dcl</em>, <em>iy</em>, <em>sh</em>).</figcaption>
</figure>

<figure id="fig:cs1-fpca" data-latex-placement="tbp">
<embed src="figures/cs1_phoneme_fpca.pdf" />
<figcaption>FPCA scores scatter for the phoneme data (PC1 vs PC2, colour-coded by class). The first two principal components explain 55.6% and 18.4% of total variance respectively; <em>dcl</em> and <em>sh</em> are well separated in this projection and <em>iy</em> largely so, while <em>aa</em> and <em>ao</em> overlap. The box reports the 88.3% 5-fold CV accuracy of <code>FPCATransformer</code> + <code>LinearDiscriminantAnalysis</code> on 4 components.</figcaption>
</figure>

## Registration and Scalar-on-Function Regression: Tecator Data {#subsec:cs2-tecator}

The tecator dataset consists of 240 near-infrared absorbance spectra of meat samples measured at 100 spectral channels, with fat content (ranging from 0.9% to 58.5%) recorded as a scalar response for each sample [@borggaard_thodberg_1992]. This study pairs two `fdars` capabilities---elastic registration under the square-root slope function (SRSF) framework [@srivastava_klassen_2016] and scalar-on-function functional principal component regression [@reiss_ogden_2007]---and uses the pair to make a methodological point: registration should be applied only when phase variation is a nuisance, and in these near-infrared spectra (for predicting fat content) it is not.

#### Registration.

We estimate an elastic Karcher mean from the first 30 curves (a subset, for speed) using `fdars.alignment.karchermean`, with the Fisher--Rao gradient descent capped at 20 iterations for speed (it had not met its tolerance when stopped), and align all 240 spectra to that mean with `fdars.alignment.aligntotarget`. Figure [20](#fig:cs2-align){reference-type="ref" reference="fig:cs2-align"} shows the effect: the absorption peak is pulled to a common location across samples.

#### Scalar-on-function regression.

Following standard near-infrared practice [@rinnan_2009], we convert the absorbance curves to *second-derivative* spectra---B-spline smoothing followed by double differentiation---which removes additive baseline offsets and linear baseline slopes (the additive part of light-scatter effects; multiplicative scatter is not corrected). Fat content is then modelled as a linear functional of the second-derivative spectrum via FPC regression (`fdars.regression.fregrelm`, 15 components). Fitting on all 240 samples gives a training $R^2 = 0.974$ (Figure [21](#fig:cs2-fit){reference-type="ref" reference="fig:cs2-fit"}); the same model on the raw absorbance spectra gives $R^2 = 0.970$.

#### Cross-validation.

Five-fold cross-validation of `FPCRegressor` (15 components) via `sklearn.modelselection.crossvalscore` gives a mean $R^2 = 0.928$ on second-derivative spectra (folds $[0.934, 0.831, 0.940, 0.971, 0.962]$) against $0.916$ on the raw spectra---a small but consistent gain from the preprocessing.

#### Should the spectra be registered first?

No. Repeating the cross-validation on the *registered* spectra drops the mean $R^2$ to $0.036$ for the absorbance curves and $0.286$ for their second derivatives. The positions and shapes of the absorption bands encode the chemical composition, so the warping that aligns them removes much of the information that predicts fat content. The registration step is therefore shown as an illustration of the alignment interface, not as preprocessing for this regression; in applications where timing is a nuisance (such as the growth-velocity curves in Section [4](#sec:capabilities){reference-type="ref" reference="sec:capabilities"}), the same interface is the right tool. The complete analysis, including every number above, is reproduced by `paper/code/casestudy2.py`.

<figure id="fig:cs2-align" data-latex-placement="tbp">
<embed src="figures/cs2_tecator_align.pdf" />
<figcaption>Tecator near-infrared spectra before and after elastic SRSF registration (30 of 240 curves shown). Grey traces: raw spectra. Coloured traces: spectra aligned to the Karcher mean. Bold trace: the estimated Karcher mean used as the registration target (iterations capped at 20). Aligning the absorption peak destroys most of the predictive signal (see text).</figcaption>
</figure>

<figure id="fig:cs2-fit" data-latex-placement="tbp">
<embed src="figures/cs2_tecator_fit.pdf" />
<figcaption>Scalar-on-function FPC regression on the tecator data: actual versus fitted fat content for all 240 meat samples, using unregistered second-derivative spectra (<code>fdars.regression.fregrelm</code>, 15 components). The dashed line marks perfect prediction (<math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mi>y</mi><mo>=</mo><mi>x</mi></mrow><annotation encoding="application/x-tex">y = x</annotation></semantics></math>). Training <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><msup><mi>R</mi><mn>2</mn></msup><mo>=</mo><mn>0.974</mn></mrow><annotation encoding="application/x-tex">R^2 = 0.974</annotation></semantics></math>; 5-fold CV <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><msup><mi>R</mi><mn>2</mn></msup><mo>=</mo><mn>0.928</mn></mrow><annotation encoding="application/x-tex">R^2 = 0.928</annotation></semantics></math> (raw spectra: <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mn>0.916</mn><annotation encoding="application/x-tex">0.916</annotation></semantics></math>).</figcaption>
</figure>

## Functional Time Series Forecasting: Daily PM10 Air Pollution {#subsec:cs3-fts}

The Graz PM10 dataset (`pmGR`, distributed with the R package `ftsa` [@r_ftsa]; analysed by @aue_norinho_hormann_2015) records the concentration of airborne particulate matter (aerodynamic diameter $<10\,\mu$m, in $\mu$g/m$^3$) at half-hourly resolution at the Graz-Mitte station, from 2010-10-01 to 2011-03-31. Reshaping the record into one curve per day gives a genuine functional time series: 182 consecutive daily curves, each a 48-point diurnal PM10 profile. We use all 182 curves, whereas @aue_norinho_hormann_2015 remove the New-Year week, adjust for weekday effects, and analyse 175. Unlike a cross-sectional collection, the curves are ordered in real calendar time and serially dependent, as the functional autoregressive analysis of these data by @aue_norinho_hormann_2015 shows (see [@hormann_kokoszka_2010] for the theory of weakly dependent functional data), so forecasting *the next day's* pollution profile is a substantive task [@hyndman_ullah_2007; @aue_norinho_hormann_2015]. Following @aue_norinho_hormann_2015, we model the data on the variance-stabilising square-root scale and back-transform forecasts to $\mu$g/m$^3$.

#### Model.

`fdars.fts.ftsm(X, ARG, ncomp=3)` fits the functional principal component decomposition of the curve sequence and an independent univariate autoregressive model to each of the 3 score series (Yule--Walker estimation, order chosen by AIC); `fdars.fts. ftsmforecast` forecasts the scores and reconstructs the curves. Figure [22](#fig:cs3-curves){reference-type="ref" reference="fig:cs3-curves"} shows the 182 daily curves together with the FTS mean, exposing the diurnal structure and the wide day-to-day amplitude variation the model must capture.

#### Rolling-origin validation.

A single train/test split is a fragile basis for judging a forecaster, so we use a rolling origin. For each of the last 30 possible forecast origins (first forecast days 2011-02-24 to 2011-03-25) we fit the model on all days before the origin and forecast 7 days ahead. Each forecast curve is compared to the actual curve by root-mean-square error (RMSE, $\mu$g/m$^3$), against two baselines: *climatology* (the mean curve of the days before the origin) and *persistence* (the day before the origin). At the one-day-ahead horizon the FTS forecast attains a mean RMSE of $17.69$, against $26.18$ for climatology and $20.82$ for persistence; it beats climatology at 26 and persistence at 20 of the 30 origins. Averaged over all 7 horizons the mean RMSE is $21.32$ (FTS), $24.23$ (climatology), and $27.02$ (persistence). Figure [23](#fig:cs3-forecast){reference-type="ref" reference="fig:cs3-forecast"} shows the one-day-ahead forecast at the final origin (left) and the mean RMSE at each horizon with $\pm1$ standard-error bands (right; computed across origins as if independent; because consecutive origins have almost identical training windows and serially correlated forecast errors, the bands understate the uncertainty). The full analysis is reproduced by `paper/code/casestudy3.py`.

#### Honest caveat.

Forecast skill decays with horizon: the advantage over climatology is clear at one day ahead (8.5 $\mu$g/m$^3$) but narrows to 1.1 $\mu$g/m$^3$ at 7 days, where a low-rank curve model cannot anticipate day-specific pollution events. The study demonstrates that `fdars`' FTS interface produces skilful next-day functional forecasts on a real temporal dataset; it is not a claim of state-of-the-art air-quality forecasting.

<figure id="fig:cs3-curves" data-latex-placement="tbp">
<embed src="figures/cs3_pm10_curves.pdf" />
<figcaption>Graz PM10: the 182 daily diurnal curves (grey) and the FTS mean curve (solid; the <code>ftsm</code> mean of the square-root curves, squared back to <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>μ</mi><annotation encoding="application/x-tex">\mu</annotation></semantics></math>g/m<math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><msup><mi></mi><mn>3</mn></msup><annotation encoding="application/x-tex">^3</annotation></semantics></math>, which lies below the arithmetic mean of the curves; 3 components). Each day contributes one 48-point functional observation; the <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>x</mi><annotation encoding="application/x-tex">x</annotation></semantics></math>-axis is the hour of day.</figcaption>
</figure>

<figure id="fig:cs3-forecast" data-latex-placement="tbp">
<embed src="figures/cs3_pm10_forecast.pdf" />
<figcaption>Rolling-origin validation of the FTS PM10 forecast (30 origins). <em>Left:</em> the one-day-ahead forecast at the final origin (2011-03-25) against the actual curve and the climatology baseline. <em>Right:</em> mean RMSE (<math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>μ</mi><annotation encoding="application/x-tex">\mu</annotation></semantics></math>g/m<math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><msup><mi></mi><mn>3</mn></msup><annotation encoding="application/x-tex">^3</annotation></semantics></math>) at each horizon for the FTS model, climatology, and persistence, with <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mi>±</mi><mn>1</mn></mrow><annotation encoding="application/x-tex">\pm1</annotation></semantics></math> standard-error bands (origins treated as independent; correlated errors across origins make these bands too narrow).</figcaption>
</figure>

## Composable scikit-learn Pipelines: Berkeley Growth Data {#subsec:cs4-growth}

This study showcases the *composability* of the `fdars` scikit-learn layer on a genuinely functional problem: predicting a child's sex from their growth curve. The Berkeley growth study [@tuddenham_snyder_1954], in the version distributed with the R `fda` package [@r_fda] and analysed by @ramsay_silverman_2005, records the heights of 93 children (39 boys, 54 girls) at 31 ages between 1 and 18 years. Adult height alone separates the sexes only partly; the timing of the pubertal growth spurt---earlier in girls---carries additional information that a curve-level method can use.

#### Pipeline and search.

The pipeline chains three steps: an optional representation step (either the height curves themselves or growth-velocity curves, obtained by GCV B-spline smoothing and differentiation with `fdars` functions wrapped in a scikit-learn `FunctionTransformer`), an `fdars` `FPCATransformer`, and scikit-learn's own `LinearDiscriminantAnalysis`. `GridSearchCV` treats the representation as an ordinary hyperparameter alongside the number of FPCA components, $\{2, 3, 4, 6\}$, using seeded stratified 5-fold cross-validation. No custom estimator classes are needed: apart from a short user-defined velocity function wrapped in scikit-learn's stock `FunctionTransformer`, every step is an off-the-shelf estimator that obeys the scikit-learn estimator contract.

#### Results.

Height curves score higher than velocity curves at every dimension (Figure [24](#fig:cs4-gridsearch){reference-type="ref" reference="fig:cs4-gridsearch"}; mean inner CV accuracy $0.967$, $0.957$, $0.957$, $0.967$ for $2, 3, 4, 6$ components, against $0.894$, $0.882$, $0.925$, $0.957$ for velocity), and the search selects height curves with two components (tied with six; `GridSearchCV` keeps the first of the tied configurations in grid order, here the smaller model). Because a score used for selection is optimistically biased, we evaluate the *entire* search by nested cross-validation (an outer stratified 5-fold split repeated 10 times). Because the inner search may choose different configurations in different outer folds, this scores the complete selection procedure rather than one fixed pipeline: it attains a mean accuracy of $0.970$ (standard deviation $0.036$ across the 50 outer folds). Under the identical outer splits, a logistic regression on final height alone reaches $0.862$ (s.d. $0.058$), and one on the heights at ages 12 and 18---an expert's hand-picked pair (age 12, when girls are on average temporarily taller than boys, and adult height)---reaches $0.962$ (s.d. $0.043$). The functional pipeline thus matches the expert feature choice without being told which ages matter. Figure [25](#fig:cs4-scores){reference-type="ref" reference="fig:cs4-scores"} shows why two components suffice: the first is an overall size mode and the second a growth-timing mode (compare Figure [6](#fig:tour-fpca){reference-type="ref" reference="fig:tour-fpca"}), and together they separate boys from girls almost linearly. The analysis is reproduced by `paper/code/casestudy4.py`.

<figure id="fig:cs4-gridsearch" data-latex-placement="tbp">
<embed src="figures/cs4_growth_gridsearch.pdf" />
<figcaption><code>GridSearchCV</code> over the functional representation (height or velocity curves) and the number of FPCA components, for the pipeline representation <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mo>→</mo><annotation encoding="application/x-tex">\to</annotation></semantics></math> <code>FPCATransformer</code> <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mo>→</mo><annotation encoding="application/x-tex">\to</annotation></semantics></math> <code>LinearDiscriminantAnalysis</code>. Bars show the mean inner 5-fold CV accuracy of the grid search (one seeded split of the full sample); the dotted line is a logistic regression on final height alone, scored by the repeated (10<math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>×</mi><annotation encoding="application/x-tex">\times</annotation></semantics></math>5-fold) outer CV, so the two are not scored on identical splits.</figcaption>
</figure>

<figure id="fig:cs4-scores" data-latex-placement="tbp">
<embed src="figures/cs4_growth_scores.pdf" />
<figcaption>FPCA scores of the selected model (height curves, two components), coloured by sex, with the LDA decision boundary. The first component reflects overall size and the second the timing of the growth spurt; the box reports the nested cross-validated accuracy of the whole search (mean <math display="inline" xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mi>±</mi><annotation encoding="application/x-tex">\pm</annotation></semantics></math> standard deviation over the 50 outer folds).</figcaption>
</figure>

# Validation and Correctness {#sec:validation}

## Development methodology disclosure {#development-methodology-disclosure .unnumbered}

`fdars` and the underlying `fdars-core` Rust crate were developed with substantial assistance from Anthropic's Claude Code, an AI coding assistant. All algorithms, architecture decisions, and final code were specified, reviewed, and verified by the author; Claude Code served as an implementation accelerator throughout the development lifecycle. Because much of the implementation was produced with AI assistance, independent validation is treated as a first-class design constraint rather than an afterthought: every layer of the stack is guarded by automated checks that run on each commit, results are compared with independent implementations (Section [8.1](#subsec:crossimpl){reference-type="ref" reference="subsec:crossimpl"}), and this manuscript is itself a reproducibility artefact whose code snippets and generated numbers are regenerated and checked against the committed sources in CI, and whose figures are regenerated deterministically.

## Agreement with independent implementations {#subsec:crossimpl}

Unit tests show that code does what its author intended; they cannot show that the author's intent matches the literature. We therefore compare six `fdars` methods with established, independently written R implementations (Table [2](#tab:crossimpl){reference-type="ref" reference="tab:crossimpl"}). The reference outputs were computed once with `fda.usc` [@febrerobande_fdausc_2012], `roahd` [@r_roahd], `fdasrvf` [@r_fdasrvf], and `fdapace` [@r_fdapace] and committed together with their inputs; the `fdars` side is recomputed by CI, against the released `fdars` 0.14.2 sources, whenever the paper, the package sources, or the data change, and a drift gate fails if the table changes. All numbers quoted in this subsection are written by the same script.

  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  **Method (data)**                                                    **fdars vs reference**                                   **Agreement**                                                                       **Remark**
  -------------------------------------------------------------------- -------------------------------------------------------- ----------------------------------------------------------------------------------- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Fraiman--Muniz depth (growth, $n=93$)                                `depth.fraimanmuniz1d` vs fda.usc 2.2.0 `depth.FM`       max $|\Delta|$ $<10^{-12}$; $\rho=1.000$                                            exact; fdars `scale=True` $\equiv$ fda.usc `scale=FALSE`

  Modified band depth (growth)                                         `depth.modifiedband1d` vs roahd 1.4.3 `MBD`              $\rho=0.999$; max $|\Delta|=0.012$                                                  near-identical ranking (same deepest curve; 31 of 93 ranks differ, by at most 4); fdars $=$ exact definition; roahd rank formula with mid-ranks for ties

  Dense FPCA, 4 components (growth)                                    `Fdata.topc` vs fda.usc 2.2.0 `fdata2pc`                 eigenfunction $|\cos|$ 0.972--1.000; PC1 share 81.0% vs 80.4%                       fda.usc uses an unweighted SVD (reproduced by one: min $|\cos|=1.000$); fdars applies quadrature weights on the non-uniform grid

  $L^2$ distance matrix (growth)                                       `metric.lpself1d` vs fda.usc 2.2.0 `metric.lp`           max rel. diff. 7.0%                                                                 reference $=$ trapezoid rule (reproduced to $<10^{-12}$); fdars' rule is exact for quadratics on this grid

  Elastic Karcher mean (20 phase-shifted bumps, amplitudes 0.8--1.2)   `alignment.karchermean` vs fdasrvf 2.5.0 `timewarping`   rel. $L^2$ diff. 1.1%; peak 0.951 vs 0.950                                          cross-sectional mean peak is 0.511; fdars uses the dynamic-programming defaults of fdasrvf 2.6.0 (neighbourhood size 10, piecewise-linear edge cost), the reference that of 2.5.0

  PACE sparse FPCA (120 curves, 4--8 obs. each)                        `pacefpca.pacefpca` vs fdapace 0.6.0 `FPCA`              eigenfunction $|\cos|$ 0.993, 0.992; $\hat\lambda=(3.96, 0.86)$ vs $(3.69, 0.99)$   true $\lambda=(4, 1)$; same Gaussian kernel and bandwidth, but fdars smooths mean and covariance local-constant and keeps the diagonal of the raw covariance, while fdapace smooths local-linear and drops the diagonal (measurement error)
  ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

  : Numerical agreement between `fdars` and independent R implementations. The fdars side is recomputed by a CI drift gate against frozen reference outputs; $\rho$ is Spearman rank correlation. {#tab:crossimpl}

Fraiman--Muniz depth agrees to machine precision. Modified band depth agrees closely but not exactly (Spearman $\rho=0.999$; the same deepest curve; 31 of the 93 curves change rank, none by more than 4 positions; value differences of at most $0.012$). The difference comes from ties in the growth heights, which are recorded to 0.1 cm: `fdars` matches a direct evaluation of the López-Pintado--Romo definition to machine precision, whereas `roahd`'s fast rank-based formula assigns tied values their average rank. The elastic Karcher mean matches `fdasrvf` to within 1.1% in relative $L^2$ norm (with the dynamic-programming defaults of `fdasrvf` 2.6.0 on the `fdars` side and 2.5.0 on the reference side), and both recover the sharp common peak that the cross-sectional mean flattens. The remaining differences trace to documented modelling choices rather than errors. The $L^2$ distances differ by up to 7.0% because `fda.usc` integrates with the trapezoid rule, which we reproduce exactly, whereas `fdars` uses a higher-order composite rule that integrates quadratics exactly on the non-uniform growth grid. The small FPCA differences have a related cause: `fda.usc`'s `fdata2pc` performs an unweighted singular value decomposition that treats all grid points equally, ignoring the non-uniform spacing of the growth ages, whereas `fdars` applies quadrature weights; an unweighted decomposition reproduces the `fda.usc` eigenfunctions (minimum $|\cos| = 1.000$). For PACE, both libraries use a Gaussian kernel with the same bandwidth, but `fdars` smooths both the mean and the covariance surface with local-constant (Nadaraya--Watson) estimators, where `fdapace` uses local-linear smoothing (and, by default, also drops the diagonal raw covariances), and `fdars` uses its fixed default $\sigma^2 = 0.01$ (the simulated noise variance is $0.04$) where `fdapace` estimates $\sigma^2$; the eigenfunctions nevertheless agree closely ($|\cos| \geq 0.99$) and both eigenvalue estimates are close to the true values.

## Rust layer

The numerical algorithms reside in the `fdars-core` crate, which, at version 0.49.1 (the version required by the current `fdars` sources), ships 4,290 Rust unit and integration tests. The PyO3 binding crate (`fdars`, in the `pyfda` repository) contains no Rust unit tests of its own---it is tested from Python---and CI enforces its code quality: `cargo fmt --check` checks formatting, `cargo clippy --all-targets -- -D warnings` promotes warnings to errors, and `cargo test` builds the crate on both the current stable toolchain and the declared minimum supported Rust version (1.83).

## Python test suite

At version 0.14.2 the `tests/` directory holds about 6,300 tests, about 4,300 of which are the parametrised scikit-learn conformance checks in `tests/sklearn/`; CI runs the suite with `pytest` across Python 3.9 through 3.14 (the conformance checks in a separate job with scikit-learn installed). The remaining tests cover the `Fdata` container, numerical operations (smoothing, depth, alignment, regression, monitoring, covariance sampling), the advisor and MCP server (MCP on Python $\geq$ 3.10), and the dataset loaders.

## Known-answer and behavioural unit tests

`tests/testrparity.py` contains example-based unit tests with fixed inputs that check mathematically verifiable properties of the outputs---integrals of known functions, determinism under fixed seeds, correct output shapes, and expected statistical behaviour (for example, that a CUSUM chart detects a known mean shift). Despite the file name, these tests do not compare against R; that comparison is the one reported in Table [2](#tab:crossimpl){reference-type="ref" reference="tab:crossimpl"}. They span a random-projection depth, $L^2$ inner products, Simpson integration, landmark registration, nonparametric regression, functional monitoring (CUSUM and EWMA), elastic changepoint detection, and prediction metrics.

## scikit-learn API compliance

28 estimators in `fdars.sklearn` pass the scikit-learn `checkestimator` conformance suite [@pedregosa_sklearn_2011], run from `tests/sklearn/` in CI across all supported Python versions. Passing `checkestimator` means that the estimators honour scikit-learn's estimator contract (fit/predict/transform semantics, cloning, parameter handling, pickling); separate tests in `tests/sklearn/` exercise them inside `Pipeline` and `GridSearchCV`.

## Reproducibility as validation

This manuscript is itself a validation artefact. Every code snippet in Section [4](#sec:capabilities){reference-type="ref" reference="sec:capabilities"}, every data figure (the three schematic diagrams are drawn directly in TikZ), and every number in Section [7](#sec:casestudies){reference-type="ref" reference="sec:casestudies"} and Table [2](#tab:crossimpl){reference-type="ref" reference="tab:crossimpl"} is produced by a committed `paper/code/` script; the case-study numbers are written by those scripts as LaTeX macro files rather than typed by hand. CI drift gates verify that regenerating the snippets, the coverage macros, the bibliography, the agreement table, and the case-study numbers leaves no diff against the committed sources, and that figure generation is deterministic (two consecutive regenerations on the same CI runner are byte-identical; because PDF bytes depend on font and library versions, the committed figures themselves are not compared). A printed snippet or number therefore cannot silently diverge from the live API without failing CI.

# Limitations {#sec:limitations}

- **No performance claims.** The Rust core is designed for speed, but we report no benchmarks; claims about computational performance would need a separate, carefully controlled study.

- **Partial provenance.** Only 33 of 599 callables (including `Fdata` methods) currently have curated, author-verified paper entries. Of the rest, 308 carry only candidate references flagged `curated: false` (for 81 of these the only candidate is an empty placeholder or stub entry), and 245 have no reference entry yet.

- **Advisor quality is unmeasured.** The advisor's grounding invariant is enforced and tested, but the usefulness of the recommendations a real language model produces has not been evaluated (Section [6](#sec:advisor){reference-type="ref" reference="sec:advisor"}), and the `advise` step requires a language-model backend (a hosted API or a local Ollama server).

- **Scope of irregular data.** Sparse, irregularly sampled data are supported by PACE FPCA, exponential-family registration and generalised FPCA, and sparse elastic curve analysis; partial-curve conformal prediction accepts a new curve observed at sparse times, and the pairwise DTW, soft-DTW, elastic time-series, shape-based-distance and global-alignment-kernel functions, as well as elastic partial matching, accept series of unequal length. Most other methods expect curves on a common grid.

- **Limited external validation.** Six methods are checked against independent implementations (Table [2](#tab:crossimpl){reference-type="ref" reference="tab:crossimpl"}); the remainder rely on known-answer and behavioural unit tests.

- **Development model.** The library was written by a single maintainer with substantial AI assistance (Section [8](#sec:validation){reference-type="ref" reference="sec:validation"}); long-term maintenance depends on community uptake.

# Availability and Installation {#sec:availability}

This paper describes `fdars` 0.14.2. Version 0.14.2, described here, is available from the Python Package Index (PyPI) and can be installed with:

    pip install fdars==0.14.2

Prebuilt binary wheels are provided for Linux (x86 and aarch64), macOS (x86 and aarch64), and Windows (x86). The package targets the CPython stable ABI (`abi3-py39`) and supports Python 3.9 through 3.14.

An optional `plot` extra installs `matplotlib` for the built-in visualisation utilities:

    pip install "fdars[plot]"

An optional `sklearn` extra installs `scikit-learn` and enables the `fdars.sklearn` estimator layer, which exposes 28 estimators compatible with the scikit-learn API:

    pip install "fdars[sklearn]"

The advisor and MCP server are installed with the `advisor` and `mcp` extras; provider-specific extras (`openai`, `gemini`, `ollama`) select the language-model backend (the `mcp` and `gemini` extras require Python 3.10 or later). The paper's reproduction scripts, reference data, and agreement checks live in the `paper/` directory of the repository, and a `CITATION.cff` file gives the preferred citation.

The source code is released under the MIT licence and is hosted at <https://github.com/sipemu/pyfda>. Documentation, including worked examples and API reference, is available at <https://sipemu.github.io/pyfda/>.

# Conclusion

`fdars` is a broad, Rust-backed Python library for functional data analysis. It exposes 571 public callables across 30 analysis submodules---spanning representation, basis smoothing, elastic and classical registration, functional depth and outlier detection, FPCA (dense and sparse PACE), clustering, classification, scalar- and function-on-function regression, functional time series, statistical process monitoring, conformal prediction, density and Fréchet methods, localised group-difference testing, and metric computations including dynamic time warping---together with a scikit-learn-compatible estimator layer of 28 estimators (capability areas compared in Table [1](#tab:comparison){reference-type="ref" reference="tab:comparison"}). Where we could check it against independent implementations, its numerics agree to within numerical precision or within a few per cent; the larger differences (up to 7% for the $L^2$ distance and 13% for the second PACE eigenvalue) trace to documented differences in quadrature and smoothing (Table [2](#tab:crossimpl){reference-type="ref" reference="tab:crossimpl"}). Two components were not found in any of the packages we compared: a grounded parameter-advisor module that structures method diagnostics into an LLM-interpretable representation for context-aware guidance, and a machine-readable scientific-provenance layer linking 96 documented papers (six of them author-verified so far; the rest are candidate references) to the callables they underpin (33 callables curated) via a queryable MCP tool. The library is under active development; the `fdars` codebase, issue tracker, and documentation are maintained at <https://github.com/sipemu/pyfda>.
