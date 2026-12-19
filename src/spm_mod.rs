//! Statistical Process Monitoring for functional data.

use crate::convert::*;
use fdars_core::spm::{LocalResidualChart, LocalResidualConfig, ScanDirection};
use numpy::{PyArray1, PyArray2, PyReadonlyArray1, PyReadonlyArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};

/// SPM Phase I estimation.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     In-control data, shape (n, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp : int, optional
///     Number of FPC components (default 3).
/// alpha : float, optional
///     Significance level (default 0.05).
///
/// Returns
/// -------
/// dict
///     t2 (n,), spe (n,), t2_limit, spe_limit,
///     mean (m,), loadings (m, ncomp), eigenvalues (ncomp,).
#[pyfunction]
#[pyo3(signature = (data, argvals, ncomp=3, alpha=0.05))]
pub fn spm_phase1<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    alpha: f64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let mut config = fdars_core::spm::SpmConfig::default();
    config.ncomp = ncomp;
    config.alpha = alpha;
    let result = to_pyresult(fdars_core::spm::spm_phase1(&mat, &av, &config))?;

    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("t2", vec_to_numpy1d(py, result.t2_phase1))?;
    dict.set_item("spe", vec_to_numpy1d(py, result.spe_phase1))?;
    dict.set_item("t2_limit", result.t2_limit.ucl)?;
    dict.set_item("spe_limit", result.spe_limit.ucl)?;
    dict.set_item("mean", vec_to_numpy1d(py, result.fpca.mean.clone()))?;
    dict.set_item("loadings", fdmatrix_to_numpy2d(py, &result.fpca.rotation))?;
    dict.set_item("weights", vec_to_numpy1d(py, result.fpca.weights.clone()))?;
    dict.set_item(
        "eigenvalues",
        vec_to_numpy1d(py, result.eigenvalues.clone()),
    )?;
    Ok(dict)
}

/// SPM Phase II monitoring.
///
/// Parameters
/// ----------
/// mean : numpy.ndarray
///     FPCA mean function, length m.
/// loadings : numpy.ndarray
///     FPCA rotation matrix, shape (m, ncomp).
/// weights : numpy.ndarray
///     FPCA integration weights, length m.
/// eigenvalues : numpy.ndarray
///     Eigenvalues, length ncomp.
/// t2_limit : float
///     T-squared upper control limit.
/// spe_limit : float
///     SPE upper control limit.
/// new_data : numpy.ndarray
///     New observations, shape (n_new, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
///
/// Returns
/// -------
/// dict
///     t2 (n_new,), spe (n_new,),
///     t2_alarm (bool array), spe_alarm (bool array).
#[pyfunction]
pub fn spm_monitor<'py>(
    py: Python<'py>,
    mean: PyReadonlyArray1<'py, f64>,
    loadings: PyReadonlyArray2<'py, f64>,
    weights: PyReadonlyArray1<'py, f64>,
    eigenvalues: PyReadonlyArray1<'py, f64>,
    t2_limit: f64,
    spe_limit: f64,
    new_data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mn = numpy1d_to_vec(mean);
    let ld = numpy2d_to_fdmatrix(loadings)?;
    let wt = numpy1d_to_vec(weights);
    let ev = numpy1d_to_vec(eigenvalues);
    let nd = numpy2d_to_fdmatrix(new_data)?;
    let av = numpy1d_to_vec(argvals);

    let result = to_pyresult(fdars_core::spm::spm_monitor_from_fields(
        &mn, &ld, &wt, &ev, t2_limit, spe_limit, &nd, &av,
    ))?;

    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("t2", vec_to_numpy1d(py, result.t2))?;
    dict.set_item("spe", vec_to_numpy1d(py, result.spe))?;
    dict.set_item("t2_alarm", bool_vec_to_numpy1d(py, result.t2_alarm))?;
    dict.set_item("spe_alarm", bool_vec_to_numpy1d(py, result.spe_alarm))?;
    Ok(dict)
}

/// Hotelling T^2 statistic.
///
/// Parameters
/// ----------
/// scores : numpy.ndarray
///     FPC scores, shape (n, p).
/// eigenvalues : numpy.ndarray
///     Eigenvalues, length p.
///
/// Returns
/// -------
/// numpy.ndarray
///     T^2 statistics, length n.
#[pyfunction]
pub fn hotelling_t2<'py>(
    py: Python<'py>,
    scores: PyReadonlyArray2<'py, f64>,
    eigenvalues: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let sc = numpy2d_to_fdmatrix(scores)?;
    let ev = numpy1d_to_vec(eigenvalues);
    let result = to_pyresult(fdars_core::spm::hotelling_t2(&sc, &ev))?;
    Ok(vec_to_numpy1d(py, result))
}

/// Hotelling T^2 with eigenvalue regularization.
///
/// Parameters
/// ----------
/// scores : numpy.ndarray
///     FPC scores, shape (n, p).
/// eigenvalues : numpy.ndarray
///     Eigenvalues, length p.
/// epsilon : float
///     Minimum eigenvalue floor.
///
/// Returns
/// -------
/// numpy.ndarray
///     T^2 statistics, length n.
#[pyfunction]
pub fn hotelling_t2_regularized<'py>(
    py: Python<'py>,
    scores: PyReadonlyArray2<'py, f64>,
    eigenvalues: PyReadonlyArray1<'py, f64>,
    epsilon: f64,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let sc = numpy2d_to_fdmatrix(scores)?;
    let ev = numpy1d_to_vec(eigenvalues);
    let result = to_pyresult(fdars_core::spm::hotelling_t2_regularized(&sc, &ev, epsilon))?;
    Ok(vec_to_numpy1d(py, result))
}

/// Compute T-squared control limit from chi-squared distribution.
///
/// Parameters
/// ----------
/// ncomp : int
///     Number of principal components.
/// alpha : float
///     Significance level.
///
/// Returns
/// -------
/// dict
///     ucl, alpha, description.
#[pyfunction]
pub fn t2_control_limit<'py>(
    py: Python<'py>,
    ncomp: usize,
    alpha: f64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let result = to_pyresult(fdars_core::spm::t2_control_limit(ncomp, alpha))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("ucl", result.ucl)?;
    dict.set_item("alpha", result.alpha)?;
    dict.set_item("description", result.description)?;
    Ok(dict)
}

/// Compute SPE control limit using moment-matched chi-squared approximation.
///
/// Parameters
/// ----------
/// spe_values : numpy.ndarray
///     In-control SPE values, length n.
/// alpha : float
///     Significance level.
///
/// Returns
/// -------
/// dict
///     ucl, alpha, description.
#[pyfunction]
pub fn spe_control_limit<'py>(
    py: Python<'py>,
    spe_values: PyReadonlyArray1<'py, f64>,
    alpha: f64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let sv = numpy1d_to_vec(spe_values);
    let result = to_pyresult(fdars_core::spm::spe_control_limit(&sv, alpha))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("ucl", result.ucl)?;
    dict.set_item("alpha", result.alpha)?;
    dict.set_item("description", result.description)?;
    Ok(dict)
}

/// Diagnostic for SPE moment-match chi-squared approximation.
///
/// Parameters
/// ----------
/// spe_values : numpy.ndarray
///     In-control SPE values.
///
/// Returns
/// -------
/// dict
///     excess_kurtosis, theoretical_kurtosis, is_adequate.
#[pyfunction]
pub fn spe_moment_match_diagnostic<'py>(
    py: Python<'py>,
    spe_values: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let sv = numpy1d_to_vec(spe_values);
    let (excess_kurtosis, theoretical_kurtosis, is_adequate) =
        to_pyresult(fdars_core::spm::spe_moment_match_diagnostic(&sv))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("excess_kurtosis", excess_kurtosis)?;
    dict.set_item("theoretical_kurtosis", theoretical_kurtosis)?;
    dict.set_item("is_adequate", is_adequate)?;
    Ok(dict)
}

/// Select the number of principal components.
///
/// Parameters
/// ----------
/// eigenvalues : numpy.ndarray
///     Eigenvalues in decreasing order.
/// method : str
///     "cumulative_variance", "elbow", "kaiser", or "fixed".
/// threshold : float, optional
///     Threshold for cumulative_variance (default 0.95) or fixed count.
///
/// Returns
/// -------
/// int
///     Selected number of components.
#[pyfunction]
#[pyo3(signature = (eigenvalues, method="cumulative_variance", threshold=0.95))]
pub fn select_ncomp(
    _py: Python<'_>,
    eigenvalues: PyReadonlyArray1<'_, f64>,
    method: &str,
    threshold: f64,
) -> PyResult<usize> {
    let ev = numpy1d_to_vec(eigenvalues);
    let m = match method {
        "cumulative_variance" => fdars_core::spm::NcompMethod::CumulativeVariance(threshold),
        "elbow" => fdars_core::spm::NcompMethod::Elbow,
        "kaiser" => fdars_core::spm::NcompMethod::Kaiser,
        "fixed" => fdars_core::spm::NcompMethod::Fixed(threshold as usize),
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "method must be 'cumulative_variance', 'elbow', 'kaiser', or 'fixed'",
            ))
        }
    };
    to_pyresult(fdars_core::spm::select_ncomp(&ev, &m))
}

/// EWMA smoothing of FPC scores.
///
/// Parameters
/// ----------
/// scores : numpy.ndarray
///     Score matrix, shape (n, ncomp).
/// lambda_ : float
///     Smoothing parameter in (0, 1].
///
/// Returns
/// -------
/// numpy.ndarray
///     Smoothed scores, shape (n, ncomp).
#[pyfunction]
pub fn ewma_scores<'py>(
    py: Python<'py>,
    scores: PyReadonlyArray2<'py, f64>,
    lambda_: f64,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let sc = numpy2d_to_fdmatrix(scores)?;
    let result = to_pyresult(fdars_core::spm::ewma_scores(&sc, lambda_))?;
    Ok(fdmatrix_to_numpy2d(py, &result))
}

/// Per-PC T-squared contributions.
///
/// Parameters
/// ----------
/// scores : numpy.ndarray
///     Score matrix, shape (n, ncomp).
/// eigenvalues : numpy.ndarray
///     Eigenvalues, length ncomp.
///
/// Returns
/// -------
/// numpy.ndarray
///     Contributions, shape (n, ncomp).
#[pyfunction]
pub fn t2_pc_contributions<'py>(
    py: Python<'py>,
    scores: PyReadonlyArray2<'py, f64>,
    eigenvalues: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let sc = numpy2d_to_fdmatrix(scores)?;
    let ev = numpy1d_to_vec(eigenvalues);
    let result = to_pyresult(fdars_core::spm::t2_pc_contributions(&sc, &ev))?;
    Ok(fdmatrix_to_numpy2d(py, &result))
}

/// Test per-PC T-squared contributions for Bonferroni-adjusted significance.
///
/// Parameters
/// ----------
/// contributions : numpy.ndarray
///     Per-PC contributions, shape (n, ncomp).
/// alpha : float
///     Family-wise significance level.
///
/// Returns
/// -------
/// numpy.ndarray
///     Significance flags (0.0/1.0), shape (n, ncomp).
#[pyfunction]
pub fn t2_pc_significance<'py>(
    py: Python<'py>,
    contributions: PyReadonlyArray2<'py, f64>,
    alpha: f64,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let ct = numpy2d_to_fdmatrix(contributions)?;
    let result = to_pyresult(fdars_core::spm::t2_pc_significance(&ct, alpha))?;
    Ok(fdmatrix_to_numpy2d(py, &result))
}

/// In-control ARL for T-squared chart (ARL0).
///
/// Parameters
/// ----------
/// eigenvalues : numpy.ndarray
///     Eigenvalues, length ncomp.
/// ucl : float
///     Upper control limit.
/// n_simulations : int, optional
///     Number of simulations (default 10000).
/// max_run_length : int, optional
///     Max run length before truncation (default 5000).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     arl, std_dev, median_rl.
#[pyfunction]
#[pyo3(signature = (eigenvalues, ucl, n_simulations=10000, max_run_length=5000, seed=42))]
pub fn arl0_t2<'py>(
    py: Python<'py>,
    eigenvalues: PyReadonlyArray1<'py, f64>,
    ucl: f64,
    n_simulations: usize,
    max_run_length: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let ev = numpy1d_to_vec(eigenvalues);
    let mut config = fdars_core::spm::ArlConfig::default();
    config.n_simulations = n_simulations;
    config.max_run_length = max_run_length;
    config.seed = seed;
    let result = to_pyresult(fdars_core::spm::arl0_t2(&ev, ucl, &config))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("arl", result.arl)?;
    dict.set_item("std_dev", result.std_dev)?;
    dict.set_item("median_rl", result.median_rl)?;
    Ok(dict)
}

/// Out-of-control ARL for T-squared chart (ARL1).
///
/// Parameters
/// ----------
/// eigenvalues : numpy.ndarray
///     Eigenvalues, length ncomp.
/// ucl : float
///     Upper control limit.
/// shift : numpy.ndarray
///     Mean shift vector, length ncomp.
/// n_simulations : int, optional
///     Number of simulations (default 10000).
/// max_run_length : int, optional
///     Max run length (default 5000).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     arl, std_dev, median_rl.
#[pyfunction]
#[pyo3(signature = (eigenvalues, ucl, shift, n_simulations=10000, max_run_length=5000, seed=42))]
pub fn arl1_t2<'py>(
    py: Python<'py>,
    eigenvalues: PyReadonlyArray1<'py, f64>,
    ucl: f64,
    shift: PyReadonlyArray1<'py, f64>,
    n_simulations: usize,
    max_run_length: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let ev = numpy1d_to_vec(eigenvalues);
    let sh = numpy1d_to_vec(shift);
    let mut config = fdars_core::spm::ArlConfig::default();
    config.n_simulations = n_simulations;
    config.max_run_length = max_run_length;
    config.seed = seed;
    let result = to_pyresult(fdars_core::spm::arl1_t2(&ev, ucl, &sh, &config))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("arl", result.arl)?;
    dict.set_item("std_dev", result.std_dev)?;
    dict.set_item("median_rl", result.median_rl)?;
    Ok(dict)
}

/// In-control ARL for EWMA T-squared chart.
///
/// Parameters
/// ----------
/// eigenvalues : numpy.ndarray
///     Eigenvalues, length ncomp.
/// ucl : float
///     Upper control limit.
/// lambda_ : float
///     EWMA smoothing parameter in (0, 1].
/// n_simulations : int, optional
///     Number of simulations (default 10000).
/// max_run_length : int, optional
///     Max run length (default 5000).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     arl, std_dev, median_rl.
#[pyfunction]
#[pyo3(signature = (eigenvalues, ucl, lambda_, n_simulations=10000, max_run_length=5000, seed=42))]
pub fn arl0_ewma_t2<'py>(
    py: Python<'py>,
    eigenvalues: PyReadonlyArray1<'py, f64>,
    ucl: f64,
    lambda_: f64,
    n_simulations: usize,
    max_run_length: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let ev = numpy1d_to_vec(eigenvalues);
    let mut config = fdars_core::spm::ArlConfig::default();
    config.n_simulations = n_simulations;
    config.max_run_length = max_run_length;
    config.seed = seed;
    let result = to_pyresult(fdars_core::spm::arl0_ewma_t2(&ev, ucl, lambda_, &config))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("arl", result.arl)?;
    dict.set_item("std_dev", result.std_dev)?;
    dict.set_item("median_rl", result.median_rl)?;
    Ok(dict)
}

/// In-control ARL for SPE chart.
///
/// Parameters
/// ----------
/// spe_df : float
///     Degrees of freedom for SPE distribution.
/// spe_scale : float
///     Scale for SPE distribution.
/// ucl : float
///     Upper control limit.
/// n_simulations : int, optional
///     Number of simulations (default 10000).
/// max_run_length : int, optional
///     Max run length (default 5000).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     arl, std_dev, median_rl.
#[pyfunction]
#[pyo3(signature = (spe_df, spe_scale, ucl, n_simulations=10000, max_run_length=5000, seed=42))]
pub fn arl0_spe<'py>(
    py: Python<'py>,
    spe_df: f64,
    spe_scale: f64,
    ucl: f64,
    n_simulations: usize,
    max_run_length: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mut config = fdars_core::spm::ArlConfig::default();
    config.n_simulations = n_simulations;
    config.max_run_length = max_run_length;
    config.seed = seed;
    let result = to_pyresult(fdars_core::spm::arl0_spe(spe_df, spe_scale, ucl, &config))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("arl", result.arl)?;
    dict.set_item("std_dev", result.std_dev)?;
    dict.set_item("median_rl", result.median_rl)?;
    Ok(dict)
}

/// Apply Western Electric rules to monitoring data.
///
/// Parameters
/// ----------
/// values : numpy.ndarray
///     Monitoring statistic values.
/// center : float
///     Center line value.
/// sigma : float
///     Standard deviation estimate.
///
/// Returns
/// -------
/// list[dict]
///     List of violations, each with 'rule' and 'indices'.
#[pyfunction]
pub fn western_electric_rules<'py>(
    py: Python<'py>,
    values: PyReadonlyArray1<'py, f64>,
    center: f64,
    sigma: f64,
) -> PyResult<Bound<'py, pyo3::types::PyList>> {
    let vals = numpy1d_to_vec(values);
    let violations = to_pyresult(fdars_core::spm::western_electric_rules(
        &vals, center, sigma,
    ))?;
    let list = pyo3::types::PyList::empty(py);
    for v in violations {
        let dict = pyo3::types::PyDict::new(py);
        dict.set_item("rule", format!("{:?}", v.rule))?;
        dict.set_item(
            "indices",
            v.indices.into_iter().map(|i| i as i64).collect::<Vec<_>>(),
        )?;
        list.append(dict)?;
    }
    Ok(list)
}

/// Apply Nelson rules to monitoring data.
///
/// Parameters
/// ----------
/// values : numpy.ndarray
///     Monitoring statistic values.
/// center : float
///     Center line value.
/// sigma : float
///     Standard deviation estimate.
///
/// Returns
/// -------
/// list[dict]
///     List of violations, each with 'rule' and 'indices'.
#[pyfunction]
pub fn nelson_rules<'py>(
    py: Python<'py>,
    values: PyReadonlyArray1<'py, f64>,
    center: f64,
    sigma: f64,
) -> PyResult<Bound<'py, pyo3::types::PyList>> {
    let vals = numpy1d_to_vec(values);
    let violations = to_pyresult(fdars_core::spm::nelson_rules(&vals, center, sigma))?;
    let list = pyo3::types::PyList::empty(py);
    for v in violations {
        let dict = pyo3::types::PyDict::new(py);
        dict.set_item("rule", format!("{:?}", v.rule))?;
        dict.set_item(
            "indices",
            v.indices.into_iter().map(|i| i as i64).collect::<Vec<_>>(),
        )?;
        list.append(dict)?;
    }
    Ok(list)
}

fn parse_control_limit_method(s: &str) -> PyResult<fdars_core::spm::ControlLimitMethod> {
    use fdars_core::spm::ControlLimitMethod::*;
    match s.to_ascii_lowercase().as_str() {
        "parametric" => Ok(Parametric),
        "empirical" => Ok(Empirical),
        other => Err(pyo3::exceptions::PyValueError::new_err(format!(
            "unknown control-limit method '{other}' (expected parametric or empirical)"
        ))),
    }
}

/// Functional CUSUM control chart (fit Phase I + monitor).
///
/// Matches R `spm.cusum`. Fits an FPCA-based Phase-I chart on `train_data`, then
/// runs a CUSUM monitor on `sequential_data`.
///
/// Parameters
/// ----------
/// train_data : numpy.ndarray
///     In-control training curves, shape (n_train, m).
/// sequential_data : numpy.ndarray
///     Curves to monitor, shape (n_seq, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp : int, optional
///     Number of principal components (default 5).
/// alpha : float, optional
///     Significance level (default 0.05).
/// k : float, optional
///     CUSUM reference/allowance value (default 0.5).
/// h : float, optional
///     CUSUM decision interval (default 5.0).
/// multivariate : bool, optional
///     Use the multivariate MCUSUM statistic (default False).
///
/// Returns
/// -------
/// dict
///     ``cusum_statistic``, ``ucl``, ``alarm``, ``scores``, ``spe``,
///     ``spe_limit``, ``spe_alarm`` (plus ``cusum_plus``/``cusum_minus`` for the
///     univariate chart).
#[pyfunction]
#[pyo3(signature = (train_data, sequential_data, argvals, ncomp=5, alpha=0.05, k=0.5, h=5.0, multivariate=false))]
#[allow(clippy::too_many_arguments)]
pub fn spm_cusum<'py>(
    py: Python<'py>,
    train_data: PyReadonlyArray2<'py, f64>,
    sequential_data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    alpha: f64,
    k: f64,
    h: f64,
    multivariate: bool,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let train = numpy2d_to_fdmatrix(train_data)?;
    let seq = numpy2d_to_fdmatrix(sequential_data)?;
    let av = numpy1d_to_vec(argvals);
    let mut sc = fdars_core::spm::SpmConfig::default();
    sc.ncomp = ncomp;
    sc.alpha = alpha;
    let chart = to_pyresult(fdars_core::spm::spm_phase1(&train, &av, &sc))?;
    let mut cc = fdars_core::spm::CusumConfig::default();
    cc.k = k;
    cc.h = h;
    cc.ncomp = ncomp;
    cc.alpha = alpha;
    cc.multivariate = multivariate;
    let res = to_pyresult(fdars_core::spm::spm_cusum_monitor(&chart, &seq, &av, &cc))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("cusum_statistic", vec_to_numpy1d(py, res.cusum_statistic))?;
    dict.set_item("ucl", res.ucl)?;
    dict.set_item("alarm", bool_vec_to_numpy1d(py, res.alarm))?;
    dict.set_item("scores", fdmatrix_to_numpy2d(py, &res.scores))?;
    dict.set_item("spe", vec_to_numpy1d(py, res.spe))?;
    dict.set_item("spe_limit", res.spe_limit)?;
    dict.set_item("spe_alarm", bool_vec_to_numpy1d(py, res.spe_alarm))?;
    match res.cusum_plus {
        Some(m) => dict.set_item("cusum_plus", fdmatrix_to_numpy2d(py, &m))?,
        None => dict.set_item("cusum_plus", py.None())?,
    }
    match res.cusum_minus {
        Some(m) => dict.set_item("cusum_minus", fdmatrix_to_numpy2d(py, &m))?,
        None => dict.set_item("cusum_minus", py.None())?,
    }
    Ok(dict)
}

/// Functional EWMA control chart (fit Phase I + monitor).
///
/// Matches R `spm.ewma`. Fits an FPCA-based Phase-I chart on `train_data`, then
/// runs an EWMA monitor (T^2 and SPE) on `sequential_data`.
///
/// Parameters
/// ----------
/// train_data : numpy.ndarray
///     In-control training curves, shape (n_train, m).
/// sequential_data : numpy.ndarray
///     Curves to monitor, shape (n_seq, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp : int, optional
///     Number of principal components (default 5).
/// alpha : float, optional
///     Significance level (default 0.05).
/// lam : float, optional
///     EWMA smoothing parameter in (0, 1] (default 0.2).
///
/// Returns
/// -------
/// dict
///     ``smoothed_scores``, ``t2``, ``spe``, ``t2_limit``, ``spe_limit``,
///     ``t2_alarm``, ``spe_alarm``.
#[pyfunction]
#[pyo3(signature = (train_data, sequential_data, argvals, ncomp=5, alpha=0.05, lam=0.2))]
pub fn spm_ewma<'py>(
    py: Python<'py>,
    train_data: PyReadonlyArray2<'py, f64>,
    sequential_data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    alpha: f64,
    lam: f64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let train = numpy2d_to_fdmatrix(train_data)?;
    let seq = numpy2d_to_fdmatrix(sequential_data)?;
    let av = numpy1d_to_vec(argvals);
    let mut sc = fdars_core::spm::SpmConfig::default();
    sc.ncomp = ncomp;
    sc.alpha = alpha;
    let chart = to_pyresult(fdars_core::spm::spm_phase1(&train, &av, &sc))?;
    let mut ec = fdars_core::spm::EwmaConfig::default();
    ec.lambda = lam;
    ec.ncomp = ncomp;
    ec.alpha = alpha;
    let res = to_pyresult(fdars_core::spm::spm_ewma_monitor(&chart, &seq, &av, &ec))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item(
        "smoothed_scores",
        fdmatrix_to_numpy2d(py, &res.smoothed_scores),
    )?;
    dict.set_item("t2", vec_to_numpy1d(py, res.t2))?;
    dict.set_item("spe", vec_to_numpy1d(py, res.spe))?;
    dict.set_item("t2_limit", res.t2_limit)?;
    dict.set_item("spe_limit", res.spe_limit)?;
    dict.set_item("t2_alarm", bool_vec_to_numpy1d(py, res.t2_alarm))?;
    dict.set_item("spe_alarm", bool_vec_to_numpy1d(py, res.spe_alarm))?;
    Ok(dict)
}

/// Robust Hotelling T^2 control limit.
///
/// Matches R `spm.limit.robust` (T^2). Estimates the upper control limit from
/// in-control T^2 values using a parametric or empirical method.
///
/// Parameters
/// ----------
/// t2_values : numpy.ndarray
///     In-control T^2 statistics.
/// ncomp : int
///     Number of principal components used for the T^2 statistic.
/// alpha : float, optional
///     Significance level (default 0.05).
/// method : str, optional
///     ``parametric`` or ``empirical`` (default ``empirical``).
///
/// Returns
/// -------
/// dict
///     ``ucl``, ``alpha``, ``description``.
#[pyfunction]
#[pyo3(signature = (t2_values, ncomp, alpha=0.05, method="empirical"))]
pub fn t2_limit_robust<'py>(
    py: Python<'py>,
    t2_values: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    alpha: f64,
    method: &str,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let vals = numpy1d_to_vec(t2_values);
    let m = parse_control_limit_method(method)?;
    let cl = to_pyresult(fdars_core::spm::t2_limit_robust(&vals, ncomp, alpha, &m))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("ucl", cl.ucl)?;
    dict.set_item("alpha", cl.alpha)?;
    dict.set_item("description", cl.description)?;
    Ok(dict)
}

/// Robust SPE (squared prediction error) control limit.
///
/// Matches R `spm.limit.robust` (SPE). Estimates the SPE upper control limit
/// from in-control SPE values using a parametric or empirical method.
///
/// Parameters
/// ----------
/// spe_values : numpy.ndarray
///     In-control SPE statistics.
/// alpha : float, optional
///     Significance level (default 0.05).
/// method : str, optional
///     ``parametric`` or ``empirical`` (default ``empirical``).
///
/// Returns
/// -------
/// dict
///     ``ucl``, ``alpha``, ``description``.
#[pyfunction]
#[pyo3(signature = (spe_values, alpha=0.05, method="empirical"))]
pub fn spe_limit_robust<'py>(
    py: Python<'py>,
    spe_values: PyReadonlyArray1<'py, f64>,
    alpha: f64,
    method: &str,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let vals = numpy1d_to_vec(spe_values);
    let m = parse_control_limit_method(method)?;
    let cl = to_pyresult(fdars_core::spm::spe_limit_robust(&vals, alpha, &m))?;
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("ucl", cl.ucl)?;
    dict.set_item("alpha", cl.alpha)?;
    dict.set_item("description", cl.description)?;
    Ok(dict)
}

/// Multivariate Functional Principal Component Analysis (MFPCA).
///
/// Performs joint FPCA across multiple functional variables (domains), returning
/// shared multivariate scores and per-variable eigenfunctions.
///
/// Parameters
/// ----------
/// variables : list of numpy.ndarray
///     One 2-D array per variable, each shape (n_obs, n_points_p).  Variables
///     may have different numbers of evaluation points (non-square fixtures
///     supported).
/// ncomp : int, optional
///     Number of multivariate principal components (default 5).
/// weighted : bool, optional
///     If True (default), weight each variable by 1/std-dev before the joint
///     SVD to equalize scale contributions.
///
/// Returns
/// -------
/// dict
///     ``scores`` (n, ncomp), ``eigenfunctions`` (list of P arrays each
///     (m_p, ncomp)), ``eigenvalues`` (ncomp,), ``means`` (list of P arrays
///     each (m_p,)), ``scales`` (P,), ``grid_sizes`` (list of P ints).
///
/// Raises
/// ------
/// ValueError
///     If any element of `variables` is not a 2-D float64 numpy array, or if
///     the fdars-core MFPCA computation fails (e.g. mismatched n_obs).
#[pyfunction]
#[pyo3(signature = (variables, ncomp=5, weighted=true))]
pub fn mfpca<'py>(
    py: Python<'py>,
    variables: &Bound<'py, PyList>,
    ncomp: usize,
    weighted: bool,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    // Convert each Python 2-D array to an FdMatrix (column-major).
    let mats: Vec<fdars_core::matrix::FdMatrix> = variables
        .iter()
        .enumerate()
        .map(|(i, item)| {
            let arr = item.extract::<PyReadonlyArray2<f64>>().map_err(|_| {
                pyo3::exceptions::PyValueError::new_err(format!(
                    "mfpca: variables[{i}] must be a 2-D numpy array of dtype float64"
                ))
            })?;
            numpy2d_to_fdmatrix(arr)
        })
        .collect::<PyResult<Vec<_>>>()?;

    // Build &[&FdMatrix] slice (mats must outlive refs).
    let refs: Vec<&fdars_core::matrix::FdMatrix> = mats.iter().collect();

    let mut config = fdars_core::spm::mfpca::MfpcaConfig::default();
    config.ncomp = ncomp;
    config.weighted = weighted;

    let result = to_pyresult(fdars_core::spm::mfpca::mfpca(&refs, &config))?;

    let dict = pyo3::types::PyDict::new(py);

    // scores: (n, ncomp)
    dict.set_item("scores", fdmatrix_to_numpy2d(py, &result.scores))?;

    // eigenfunctions: list of P arrays, each (m_p, ncomp)
    let eigenfunctions_list = PyList::empty(py);
    for ef in &result.eigenfunctions {
        eigenfunctions_list.append(fdmatrix_to_numpy2d(py, ef))?;
    }
    dict.set_item("eigenfunctions", eigenfunctions_list)?;

    // eigenvalues: (ncomp,)
    dict.set_item("eigenvalues", vec_to_numpy1d(py, result.eigenvalues))?;

    // means: list of P arrays, each (m_p,)
    let means_list = PyList::empty(py);
    for m in result.means {
        means_list.append(vec_to_numpy1d(py, m))?;
    }
    dict.set_item("means", means_list)?;

    // scales: (P,) — per-variable std-devs
    dict.set_item("scales", vec_to_numpy1d(py, result.scales))?;

    // grid_sizes: list of P ints
    let grid_sizes_list = PyList::empty(py);
    for &gs in &result.grid_sizes {
        grid_sizes_list.append(gs)?;
    }
    dict.set_item("grid_sizes", grid_sizes_list)?;

    Ok(dict)
}

/// Multivariate Squared Prediction Error (SPE) monitoring statistic.
///
/// Computes per-observation multivariate SPE statistics by integrating the
/// squared residuals between standardized functional data and their MFPCA
/// reconstructions over each variable's evaluation grid.
///
/// Parameters
/// ----------
/// standardized_vars : list of numpy.ndarray
///     P arrays, each shape (n_obs, n_points_p) — centered and scaled
///     functional data (as produced by MFPCA standardization).
/// reconstructed_vars : list of numpy.ndarray
///     P arrays, each shape (n_obs, n_points_p) — MFPCA reconstructions.
/// argvals_list : list of numpy.ndarray
///     P 1-D arrays, each the evaluation grid for variable p.
///
/// Returns
/// -------
/// numpy.ndarray
///     Per-observation multivariate SPE statistics, shape (n_obs,).
///
/// Raises
/// ------
/// ValueError
///     If any input is not the expected numpy array type, or if the
///     fdars-core SPE computation fails.
#[pyfunction]
pub fn spe_multivariate<'py>(
    py: Python<'py>,
    standardized_vars: &Bound<'py, PyList>,
    reconstructed_vars: &Bound<'py, PyList>,
    argvals_list: &Bound<'py, PyList>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    // Convert standardized_vars: list of 2-D arrays → Vec<FdMatrix> → Vec<&FdMatrix>
    let std_mats: Vec<fdars_core::matrix::FdMatrix> = standardized_vars
        .iter()
        .enumerate()
        .map(|(i, item)| {
            let arr = item.extract::<PyReadonlyArray2<f64>>().map_err(|_| {
                pyo3::exceptions::PyValueError::new_err(format!(
                    "spe_multivariate: standardized_vars[{i}] must be a 2-D float64 numpy array"
                ))
            })?;
            numpy2d_to_fdmatrix(arr)
        })
        .collect::<PyResult<Vec<_>>>()?;
    let std_refs: Vec<&fdars_core::matrix::FdMatrix> = std_mats.iter().collect();

    // Convert reconstructed_vars: list of 2-D arrays → Vec<FdMatrix> → Vec<&FdMatrix>
    let rec_mats: Vec<fdars_core::matrix::FdMatrix> = reconstructed_vars
        .iter()
        .enumerate()
        .map(|(i, item)| {
            let arr = item.extract::<PyReadonlyArray2<f64>>().map_err(|_| {
                pyo3::exceptions::PyValueError::new_err(format!(
                    "spe_multivariate: reconstructed_vars[{i}] must be a 2-D float64 numpy array"
                ))
            })?;
            numpy2d_to_fdmatrix(arr)
        })
        .collect::<PyResult<Vec<_>>>()?;
    let rec_refs: Vec<&fdars_core::matrix::FdMatrix> = rec_mats.iter().collect();

    // Convert argvals_list: list of 1-D arrays → Vec<Vec<f64>>
    // av_vecs MUST be declared before av_refs so it outlives the references (Pitfall 4).
    let av_vecs: Vec<Vec<f64>> = argvals_list
        .iter()
        .enumerate()
        .map(|(i, item)| {
            let arr = item.extract::<PyReadonlyArray1<f64>>().map_err(|_| {
                pyo3::exceptions::PyValueError::new_err(format!(
                    "spe_multivariate: argvals_list[{i}] must be a 1-D float64 numpy array"
                ))
            })?;
            Ok(numpy1d_to_vec(arr))
        })
        .collect::<PyResult<Vec<_>>>()?;

    // Build &[&[f64]] from references to the owned Vec<Vec<f64>>.
    let av_refs: Vec<&[f64]> = av_vecs.iter().map(|v| v.as_slice()).collect();

    let result = to_pyresult(fdars_core::spm::stats::spe_multivariate(
        &std_refs, &rec_refs, &av_refs,
    ))?;

    // Return naked 1-D numpy array (not a dict).
    Ok(vec_to_numpy1d(py, result))
}

// ---------------------------------------------------------------------------
// Local residual (sup / scan) monitoring for short events (GH #101)
// ---------------------------------------------------------------------------

fn scan_direction(direction: &str) -> PyResult<ScanDirection> {
    match direction {
        "two_sided" => Ok(ScanDirection::TwoSided),
        "lower" | "dips" => Ok(ScanDirection::Lower),
        "upper" | "spikes" => Ok(ScanDirection::Upper),
        _ => Err(PyValueError::new_err(format!(
            "direction must be one of 'two_sided', 'lower' ('dips'), 'upper' ('spikes'), \
             got '{direction}'"
        ))),
    }
}

fn scan_direction_name(direction: ScanDirection) -> &'static str {
    match direction {
        ScanDirection::Lower => "lower",
        ScanDirection::Upper => "upper",
        _ => "two_sided",
    }
}

fn local_chart_dict<'py>(py: Python<'py>, c: &LocalResidualChart) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    // Embedded SPE / T² chart: the keys of `spm_phase1` (feed them to `spm_monitor`).
    d.set_item("t2", vec_to_numpy1d(py, c.spm.t2_phase1.clone()))?;
    d.set_item("spe", vec_to_numpy1d(py, c.spm.spe_phase1.clone()))?;
    d.set_item("t2_limit", c.spm.t2_limit.ucl)?;
    d.set_item("spe_limit", c.spm.spe_limit.ucl)?;
    d.set_item("mean", vec_to_numpy1d(py, c.spm.fpca.mean.clone()))?;
    d.set_item("loadings", fdmatrix_to_numpy2d(py, &c.spm.fpca.rotation))?;
    d.set_item("weights", vec_to_numpy1d(py, c.spm.fpca.weights.clone()))?;
    d.set_item("eigenvalues", vec_to_numpy1d(py, c.spm.eigenvalues.clone()))?;
    // Local statistics.
    d.set_item("widths", usize_vec_to_numpy1d(py, c.widths.clone()))?;
    d.set_item("direction", scan_direction_name(c.config.direction))?;
    d.set_item("local_alpha", c.config.alpha)?;
    d.set_item("residual_mean", vec_to_numpy1d(py, c.residual_mean.clone()))?;
    d.set_item("residual_sd", vec_to_numpy1d(py, c.residual_sd.clone()))?;
    d.set_item("sup_phase1", vec_to_numpy1d(py, c.sup_phase1.clone()))?;
    d.set_item(
        "scan_by_width_phase1",
        fdmatrix_to_numpy2d(py, &c.scan_by_width_phase1),
    )?;
    d.set_item("scan_phase1", vec_to_numpy1d(py, c.scan_phase1.clone()))?;
    d.set_item("sup_limit", c.sup_limit.ucl)?;
    d.set_item("scan_limit", c.scan_limit.ucl)?;
    d.set_item(
        "scan_width_mean",
        vec_to_numpy1d(py, c.scan_width_mean.clone()),
    )?;
    d.set_item("scan_width_sd", vec_to_numpy1d(py, c.scan_width_sd.clone()))?;
    d.set_item("false_alarm_rate", c.false_alarm_rate)?;
    d.set_item("arl0", c.arl0)?;
    Ok(d)
}

/// Phase I chart for local residual monitoring (LocalResidualChart).
///
/// Returned as ``"chart"`` by ``spm_local_phase1``; pass it to
/// ``spm_local_monitor``.
#[pyclass(name = "PyLocalResidualChart")]
pub struct PyLocalResidualChart {
    pub inner: LocalResidualChart,
}

#[pymethods]
impl PyLocalResidualChart {
    /// Resolved window widths (grid points).
    #[getter]
    pub fn widths<'py>(&self, py: Python<'py>) -> Bound<'py, PyArray1<i64>> {
        usize_vec_to_numpy1d(py, self.inner.widths.clone())
    }

    /// Sup statistic control limit.
    #[getter]
    pub fn sup_limit(&self) -> f64 {
        self.inner.sup_limit.ucl
    }

    /// Combined scan statistic control limit.
    #[getter]
    pub fn scan_limit(&self) -> f64 {
        self.inner.scan_limit.ucl
    }

    /// Stated per-curve false-alarm rate of both local charts.
    #[getter]
    pub fn false_alarm_rate(&self) -> f64 {
        self.inner.false_alarm_rate
    }

    /// The fields of the chart as a dict (as returned by ``spm_local_phase1``).
    pub fn to_dict<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        local_chart_dict(py, &self.inner)
    }
}

/// SPM Phase I with local residual (sup / scan-window) statistics for short events.
///
/// Builds the SPE / T² chart exactly as ``spm_phase1`` (same keys, identical
/// values for the same ``ncomp`` / ``alpha`` and default split) and
/// calibrates two local statistics of the FPCA reconstruction residual on
/// the chart's out-of-sample calibration curves: the sup statistic
/// ``max_t |z(t)|`` of the pointwise-standardised residual and the scan
/// statistic ``max_w (S_w - a_w) / b_w`` with ``S_w`` the most extreme
/// standardised window mean of width ``w``. Standardisation and limits use
/// leave-one-out calibration moments; both limits are the conformal order
/// statistic ``k = ceil((n_cal + 1)(1 - local_alpha))`` with stated
/// false-alarm rate ``(n_cal + 1 - k) / (n_cal + 1) <= local_alpha`` and
/// ``ARL0 = 1 / rate``. fdars-core ``spm_local_phase1``.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     In-control curves, shape (n, m), finite.
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp : int, optional
///     FPC components of the SPE / T² chart (default 3, as ``spm_phase1``).
/// alpha : float, optional
///     Significance level of the SPE / T² limits (default 0.05).
/// tuning_fraction : float, optional
///     Share of the curves used for the FPCA (default 0.5); the rest
///     calibrate the limits.
/// seed : int, optional
///     Seed of the tuning / calibration split (default 42).
/// widths : sequence of int or None, optional
///     Scan window widths in grid points, each in 1..=m (default None =
///     1, 2, 4, ... up to max(1, m // 4)).
/// direction : str, optional
///     ``"two_sided"`` (default, dips and spikes), ``"lower"`` (alias
///     ``"dips"``) or ``"upper"`` (alias ``"spikes"``).
/// local_alpha : float, optional
///     Nominal per-curve false-alarm rate of both local charts, in (0, 1)
///     (default 0.05).
///
/// Returns
/// -------
/// dict
///     The ``spm_phase1`` keys (``t2``, ``spe`` of the calibration curves,
///     ``t2_limit``, ``spe_limit``, ``mean``, ``loadings``, ``weights``,
///     ``eigenvalues``), ``widths``, ``direction``, ``local_alpha``,
///     ``residual_mean`` / ``residual_sd`` (m,), leave-one-out calibration
///     ``sup_phase1`` (n_cal,), ``scan_by_width_phase1`` (n_cal, n_widths),
///     ``scan_phase1`` (n_cal,), ``sup_limit``, ``scan_limit``,
///     ``scan_width_mean`` / ``scan_width_sd`` (n_widths,),
///     ``false_alarm_rate``, ``arl0`` and ``chart``
///     (``PyLocalResidualChart`` for ``spm_local_monitor``).
///
/// Raises
/// ------
/// ValueError
///     For non-finite data, ``local_alpha`` outside (0, 1), a width outside
///     1..=m, an unknown ``direction``, a calibration set smaller than
///     ``max(3, ceil((n_cal + 1)(1 - local_alpha)))``, all-zero calibration
///     residuals, or the errors of ``spm_phase1``.
#[pyfunction]
#[pyo3(signature = (data, argvals, ncomp=3, alpha=0.05, tuning_fraction=0.5, seed=42, widths=None, direction="two_sided", local_alpha=0.05))]
pub fn spm_local_phase1<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    alpha: f64,
    tuning_fraction: f64,
    seed: u64,
    widths: Option<Vec<usize>>,
    direction: &str,
    local_alpha: f64,
) -> PyResult<Bound<'py, PyDict>> {
    let mut local = LocalResidualConfig::default();
    local.widths = widths.unwrap_or_default();
    local.direction = scan_direction(direction)?;
    local.alpha = local_alpha;
    let mut config = fdars_core::spm::SpmConfig::default();
    config.ncomp = ncomp;
    config.alpha = alpha;
    config.tuning_fraction = tuning_fraction;
    config.seed = seed;
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let chart = to_pyresult(fdars_core::spm::spm_local_phase1(
        &mat, &av, &config, &local,
    ))?;
    let d = local_chart_dict(py, &chart)?;
    d.set_item("chart", Py::new(py, PyLocalResidualChart { inner: chart })?)?;
    Ok(d)
}

/// Monitor new curves with the local residual (sup / scan) statistics.
///
/// Also runs ``spm_monitor`` on the embedded SPE / T² chart (identical
/// ``t2`` / ``spe`` / alarms). fdars-core ``spm_local_monitor``.
///
/// Parameters
/// ----------
/// chart : PyLocalResidualChart
///     The ``"chart"`` of ``spm_local_phase1``.
/// new_data : numpy.ndarray
///     New curves, shape (n_new, m), finite.
/// argvals : numpy.ndarray
///     Evaluation points, length m.
///
/// Returns
/// -------
/// dict
///     ``t2``, ``spe``, ``t2_alarm``, ``spe_alarm`` (as ``spm_monitor``),
///     ``scores`` (n_new, ncomp), ``standardized_residuals`` (n_new, m),
///     ``sup_stat``, ``sup_limit``, ``sup_alarm`` (``sup_stat >
///     sup_limit``), ``sup_argmax`` (grid index), ``scan_stat``,
///     ``scan_limit``, ``scan_alarm``, ``scan_width``, ``scan_start``,
///     ``scan_end`` (inclusive grid indices of the most extreme window) and
///     ``scan_by_width`` (n_new, n_widths) raw per-width ``S_w``.
///
/// Raises
/// ------
/// ValueError
///     When ``new_data`` / ``argvals`` do not match the chart's grid or
///     ``new_data`` is not finite.
#[pyfunction]
pub fn spm_local_monitor<'py>(
    py: Python<'py>,
    chart: &PyLocalResidualChart,
    new_data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyDict>> {
    let nd = numpy2d_to_fdmatrix(new_data)?;
    let av = numpy1d_to_vec(argvals);
    let r = to_pyresult(fdars_core::spm::spm_local_monitor(&chart.inner, &nd, &av))?;
    let d = PyDict::new(py);
    d.set_item("t2", vec_to_numpy1d(py, r.spm.t2))?;
    d.set_item("spe", vec_to_numpy1d(py, r.spm.spe))?;
    d.set_item("t2_alarm", bool_vec_to_numpy1d(py, r.spm.t2_alarm))?;
    d.set_item("spe_alarm", bool_vec_to_numpy1d(py, r.spm.spe_alarm))?;
    d.set_item("scores", fdmatrix_to_numpy2d(py, &r.spm.scores))?;
    d.set_item(
        "standardized_residuals",
        fdmatrix_to_numpy2d(py, &r.standardized_residuals),
    )?;
    d.set_item("sup_stat", vec_to_numpy1d(py, r.sup_stat))?;
    d.set_item("sup_limit", r.sup_limit)?;
    d.set_item("sup_alarm", bool_vec_to_numpy1d(py, r.sup_alarm))?;
    d.set_item("sup_argmax", usize_vec_to_numpy1d(py, r.sup_argmax))?;
    d.set_item("scan_stat", vec_to_numpy1d(py, r.scan_stat))?;
    d.set_item("scan_limit", r.scan_limit)?;
    d.set_item("scan_alarm", bool_vec_to_numpy1d(py, r.scan_alarm))?;
    d.set_item("scan_width", usize_vec_to_numpy1d(py, r.scan_width))?;
    d.set_item("scan_start", usize_vec_to_numpy1d(py, r.scan_start))?;
    d.set_item("scan_end", usize_vec_to_numpy1d(py, r.scan_end))?;
    d.set_item("scan_by_width", fdmatrix_to_numpy2d(py, &r.scan_by_width))?;
    Ok(d)
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(spm_cusum, m)?)?;
    m.add_function(wrap_pyfunction!(spm_ewma, m)?)?;
    m.add_function(wrap_pyfunction!(t2_limit_robust, m)?)?;
    m.add_function(wrap_pyfunction!(spe_limit_robust, m)?)?;
    m.add_function(wrap_pyfunction!(spm_phase1, m)?)?;
    m.add_function(wrap_pyfunction!(spm_monitor, m)?)?;
    m.add_function(wrap_pyfunction!(spm_local_phase1, m)?)?;
    m.add_function(wrap_pyfunction!(spm_local_monitor, m)?)?;
    m.add_class::<PyLocalResidualChart>()?;
    m.add_function(wrap_pyfunction!(hotelling_t2, m)?)?;
    m.add_function(wrap_pyfunction!(hotelling_t2_regularized, m)?)?;
    m.add_function(wrap_pyfunction!(t2_control_limit, m)?)?;
    m.add_function(wrap_pyfunction!(spe_control_limit, m)?)?;
    m.add_function(wrap_pyfunction!(spe_moment_match_diagnostic, m)?)?;
    m.add_function(wrap_pyfunction!(select_ncomp, m)?)?;
    m.add_function(wrap_pyfunction!(ewma_scores, m)?)?;
    m.add_function(wrap_pyfunction!(t2_pc_contributions, m)?)?;
    m.add_function(wrap_pyfunction!(t2_pc_significance, m)?)?;
    m.add_function(wrap_pyfunction!(arl0_t2, m)?)?;
    m.add_function(wrap_pyfunction!(arl1_t2, m)?)?;
    m.add_function(wrap_pyfunction!(arl0_ewma_t2, m)?)?;
    m.add_function(wrap_pyfunction!(arl0_spe, m)?)?;
    m.add_function(wrap_pyfunction!(western_electric_rules, m)?)?;
    m.add_function(wrap_pyfunction!(nelson_rules, m)?)?;
    m.add_function(wrap_pyfunction!(mfpca, m)?)?;
    m.add_function(wrap_pyfunction!(spe_multivariate, m)?)?;
    Ok(())
}
