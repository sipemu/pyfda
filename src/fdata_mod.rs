//! Functional data operations: mean, center, derivatives, norms, median.

use crate::convert::*;
use fdars_core::fdata::{DerivDomain, DerivResult};
use fdars_core::Dim;
use numpy::{PyArray1, PyArray2, PyReadonlyArray1, PyReadonlyArray2};
use pyo3::prelude::*;

/// Compute the pointwise mean of 1D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length n_points.
#[pyfunction]
pub fn mean_1d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = fdars_core::fdata::mean(&mat, Dim::One);
    Ok(vec_to_numpy1d(py, result))
}

/// Compute the pointwise mean of 2D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, m1*m2). Each row is a surface flattened
///     column-major (s varies fastest): column ``i + j*m1`` holds
///     ``X(s_i, t_j)``, i.e. ``surfaces.reshape(n_obs, m1*m2, order="F")``.
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length m1*m2, same column-major layout.
#[pyfunction]
pub fn mean_2d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = fdars_core::fdata::mean(&mat, Dim::Two);
    Ok(vec_to_numpy1d(py, result))
}

/// Center functional data by subtracting the pointwise mean.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
///
/// Returns
/// -------
/// numpy.ndarray
///     Centered data of shape (n_obs, n_points).
#[pyfunction]
pub fn center_1d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = fdars_core::fdata::center(&mat, Dim::One);
    Ok(fdmatrix_to_numpy2d(py, &result))
}

/// Compute numerical derivatives of 1D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
/// argvals : numpy.ndarray
///     1D array of evaluation points.
/// nderiv : int, optional
///     Number of derivatives to compute (default 1).
///
/// Returns
/// -------
/// numpy.ndarray
///     Derivative data of shape (n_obs, n_points).
#[pyfunction]
#[pyo3(signature = (data, argvals, nderiv=1))]
pub fn deriv_1d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    nderiv: usize,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let domain = DerivDomain::OneD {
        argvals: &av,
        nderiv,
    };
    match fdars_core::fdata::deriv(&mat, domain) {
        DerivResult::OneD(result) => Ok(fdmatrix_to_numpy2d(py, &result)),
        _ => Err(pyo3::exceptions::PyValueError::new_err(
            "deriv_1d failed: unexpected derivative result",
        )),
    }
}

/// Compute numerical derivatives of 2D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, m1*m2). Each row is a surface flattened
///     column-major (s varies fastest): column ``i + j*m1`` holds
///     ``X(s_i, t_j)``, i.e. ``surfaces.reshape(n_obs, m1*m2, order="F")``.
/// argvals_s : numpy.ndarray
///     Grid points in first dimension (length m1).
/// argvals_t : numpy.ndarray
///     Grid points in second dimension (length m2).
///
/// Returns
/// -------
/// tuple
///     (ds, dt, dsdt) -- partial derivatives w.r.t. s, t, and mixed, each
///     shape (n_obs, m1*m2) in the same column-major layout as ``data``.
#[pyfunction]
pub fn deriv_2d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals_s: PyReadonlyArray1<'py, f64>,
    argvals_t: PyReadonlyArray1<'py, f64>,
) -> PyResult<(
    Bound<'py, PyArray2<f64>>,
    Bound<'py, PyArray2<f64>>,
    Bound<'py, PyArray2<f64>>,
)> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let avs = numpy1d_to_vec(argvals_s.clone());
    let avt = numpy1d_to_vec(argvals_t.clone());
    let m1 = avs.len();
    let m2 = avt.len();
    let domain = DerivDomain::TwoD {
        argvals_s: &avs,
        argvals_t: &avt,
        m1,
        m2,
    };
    let result = match fdars_core::fdata::deriv(&mat, domain) {
        DerivResult::TwoD(result) => result,
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "deriv_2d failed: check that data columns == m1*m2 and grid sizes >= 2",
            ))
        }
    };
    Ok((
        fdmatrix_to_numpy2d(py, &result.ds),
        fdmatrix_to_numpy2d(py, &result.dt),
        fdmatrix_to_numpy2d(py, &result.dsdt),
    ))
}

/// Compute Lp norms of 1D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
/// argvals : numpy.ndarray
///     1D array of evaluation points for integration.
/// p : float, optional
///     Order of the norm > 0 (default 2.0 for L2). ``float('inf')`` gives
///     the sup norm ``max_k |x(t_k)|``. ``p <= 0`` or NaN raises
///     ``ValueError``.
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of Lp norms, length n_obs.
#[pyfunction]
#[pyo3(signature = (data, argvals, p=2.0))]
pub fn norm_lp_1d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    p: f64,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    crate::metric_mod::check_lp_exponent(p)?;
    // Workaround for fdars-core 0.49.1 norm_lp_1d returning 1.0 for p=inf
    // (upstream sipemu/fdars, fdata.rs norm_lp_1d generic branch); remove
    // once upstream handles p=inf.
    if p == f64::INFINITY {
        let arr = data.as_array();
        if argvals.as_array().len() != arr.ncols() {
            return Err(pyo3::exceptions::PyValueError::new_err(format!(
                "argvals has length {} but data has {} columns",
                argvals.as_array().len(),
                arr.ncols()
            )));
        }
        let result: Vec<f64> = (0..arr.nrows())
            .map(|i| {
                arr.row(i).iter().fold(0.0f64, |m, &x| {
                    let ax = x.abs();
                    if ax.is_nan() || m.is_nan() {
                        f64::NAN
                    } else {
                        ax.max(m)
                    }
                })
            })
            .collect();
        return Ok(vec_to_numpy1d(py, result));
    }
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let result = fdars_core::fdata::norm_lp(&mat, &av, p, Dim::One);
    Ok(vec_to_numpy1d(py, result))
}

/// Compute the geometric (L1) median of 1D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
/// argvals : numpy.ndarray
///     1D array of evaluation points for integration.
/// max_iter : int, optional
///     Maximum iterations (default 100).
/// tol : float, optional
///     Convergence tolerance (default 1e-8).
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length n_points.
#[pyfunction]
#[pyo3(signature = (data, argvals, max_iter=100, tol=1e-8))]
pub fn geometric_median_1d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    max_iter: usize,
    tol: f64,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let result = fdars_core::fdata::geometric_median(&mat, &av, None, max_iter, tol, Dim::One);
    Ok(vec_to_numpy1d(py, result))
}

/// Compute the geometric (L1) median of 2D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, m1*m2). Each row is a surface flattened
///     column-major (s varies fastest): column ``i + j*m1`` holds
///     ``X(s_i, t_j)``, i.e. ``surfaces.reshape(n_obs, m1*m2, order="F")``.
/// argvals_s : numpy.ndarray
///     Grid points in first dimension.
/// argvals_t : numpy.ndarray
///     Grid points in second dimension.
/// max_iter : int, optional
///     Maximum iterations (default 100).
/// tol : float, optional
///     Convergence tolerance (default 1e-8).
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length m1*m2, same column-major layout.
#[pyfunction]
#[pyo3(signature = (data, argvals_s, argvals_t, max_iter=100, tol=1e-8))]
pub fn geometric_median_2d<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals_s: PyReadonlyArray1<'py, f64>,
    argvals_t: PyReadonlyArray1<'py, f64>,
    max_iter: usize,
    tol: f64,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let avs = numpy1d_to_vec(argvals_s);
    let avt = numpy1d_to_vec(argvals_t);
    let result =
        fdars_core::fdata::geometric_median(&mat, &avs, Some(&avt), max_iter, tol, Dim::Two);
    Ok(vec_to_numpy1d(py, result))
}

/// Normalize functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
/// method : str
///     One of "center", "autoscale", "pareto", "range",
///     "curve_center", "curve_standardize", "curve_range".
///
/// Returns
/// -------
/// numpy.ndarray
///     Normalized data of shape (n_obs, n_points).
#[pyfunction]
#[pyo3(signature = (data, method="center"))]
pub fn normalize<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    method: &str,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let norm_method = match method {
        "center" => fdars_core::fdata::NormalizationMethod::Center,
        "autoscale" => fdars_core::fdata::NormalizationMethod::Autoscale,
        "pareto" => fdars_core::fdata::NormalizationMethod::Pareto,
        "range" => fdars_core::fdata::NormalizationMethod::Range,
        "curve_center" => fdars_core::fdata::NormalizationMethod::CurveCenter,
        "curve_standardize" => fdars_core::fdata::NormalizationMethod::CurveStandardize,
        "curve_range" => fdars_core::fdata::NormalizationMethod::CurveRange,
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "method must be one of: 'center', 'autoscale', 'pareto', 'range', \
                 'curve_center', 'curve_standardize', 'curve_range'",
            ))
        }
    };
    let result = fdars_core::fdata::normalize(&mat, norm_method);
    Ok(fdmatrix_to_numpy2d(py, &result))
}

/// Normalize functional data (with argvals for Lp normalization).
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
/// argvals : numpy.ndarray
///     1D array of evaluation points.
/// method : str
///     One of "center", "autoscale", "pareto", "range",
///     "curve_center", "curve_standardize", "curve_range", "curve_lp".
/// p : float, optional
///     Lp norm order, only used when method="curve_lp" (default 2.0).
///
/// Returns
/// -------
/// numpy.ndarray
///     Normalized data of shape (n_obs, n_points).
#[pyfunction]
#[pyo3(signature = (data, argvals, method="center", p=2.0))]
pub fn normalize_with_argvals<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    method: &str,
    p: f64,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let norm_method = match method {
        "center" => fdars_core::fdata::NormalizationMethod::Center,
        "autoscale" => fdars_core::fdata::NormalizationMethod::Autoscale,
        "pareto" => fdars_core::fdata::NormalizationMethod::Pareto,
        "range" => fdars_core::fdata::NormalizationMethod::Range,
        "curve_center" => fdars_core::fdata::NormalizationMethod::CurveCenter,
        "curve_standardize" => fdars_core::fdata::NormalizationMethod::CurveStandardize,
        "curve_range" => fdars_core::fdata::NormalizationMethod::CurveRange,
        "curve_lp" => fdars_core::fdata::NormalizationMethod::CurveLp(p),
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "method must be one of: 'center', 'autoscale', 'pareto', 'range', \
                 'curve_center', 'curve_standardize', 'curve_range', 'curve_lp'",
            ))
        }
    };
    let result = fdars_core::fdata::normalize_with_argvals(&mat, &av, norm_method);
    Ok(fdmatrix_to_numpy2d(py, &result))
}

/// Compute the Bessel-corrected pointwise variance of 1D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).  Requires n_obs >= 2.
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length n_points (pointwise variance across observations).
///
/// Raises
/// ------
/// ValueError
///     If n_obs < 2 (not enough observations to compute variance).
#[pyfunction]
pub fn functional_variance<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = to_pyresult(fdars_core::fdata::functional_variance(&mat))?;
    Ok(vec_to_numpy1d(py, result))
}

/// Compute the Bessel-corrected pointwise standard deviation of 1D functional data.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).  Requires n_obs >= 2.
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length n_points (pointwise std across observations).
///
/// Raises
/// ------
/// ValueError
///     If n_obs < 2 (not enough observations to compute std).
#[pyfunction]
pub fn functional_std<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = to_pyresult(fdars_core::fdata::functional_std(&mat))?;
    Ok(vec_to_numpy1d(py, result))
}

/// Compute the Bessel-corrected m×m covariance surface of 1D functional data.
///
/// Returns the full m×m pointwise covariance matrix, where entry (j1, j2)
/// is the Bessel-corrected sample covariance between grid point j1 and j2.
/// The diagonal equals the pointwise variance returned by `functional_variance`.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).  Requires n_obs >= 2.
///
/// Returns
/// -------
/// numpy.ndarray
///     2D array of shape (n_points, n_points) — the covariance surface.
///
/// Raises
/// ------
/// ValueError
///     If n_obs < 2.
#[pyfunction]
pub fn functional_covariance<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = to_pyresult(fdars_core::fdata::functional_covariance(&mat))?;
    Ok(fdmatrix_to_numpy2d(py, &result))
}

/// Return the depth-based median curve of 1D functional data.
///
/// Finds the observation with the highest Fraiman-Muniz depth and returns
/// that curve as a 1-D array of length n_points.  The upstream usize index
/// is resolved to the actual curve row — a bare integer is never returned.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length n_points — the median curve (deepest observation).
///
/// Raises
/// ------
/// ValueError
///     Propagated from fdars-core if the computation fails.
#[pyfunction]
pub fn depth_based_median<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let idx = to_pyresult(fdars_core::fdata::depth_based_median(&mat))?;
    // Resolve the index to the actual curve row (never return the bare usize).
    // mat is column-major with shape (n_obs, n_points); row(idx) yields n_points values.
    let row_vec: Vec<f64> = mat.row(idx);
    Ok(vec_to_numpy1d(py, row_vec))
}

/// Compute the depth-trimmed mean of 1D functional data.
///
/// Trims the fraction `alpha` of the least-central observations (by
/// Fraiman-Muniz depth) and returns the pointwise mean of the remainder.
/// At alpha=0.0 this equals the plain pointwise mean exactly.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     2D array of shape (n_obs, n_points).
/// alpha : float, optional
///     Trimming fraction in [0, 1).  Default 0.0 (no trimming = plain mean).
///
/// Returns
/// -------
/// numpy.ndarray
///     1D array of length n_points.
///
/// Raises
/// ------
/// ValueError
///     If alpha is not in [0, 1).
#[pyfunction]
#[pyo3(signature = (data, alpha=0.0))]
pub fn trim_mean<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    alpha: f64,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = to_pyresult(fdars_core::fdata::trim_mean(&mat, alpha))?;
    Ok(vec_to_numpy1d(py, result))
}

/// Register fdata functions on the module.
pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(mean_1d, m)?)?;
    m.add_function(wrap_pyfunction!(mean_2d, m)?)?;
    m.add_function(wrap_pyfunction!(center_1d, m)?)?;
    m.add_function(wrap_pyfunction!(deriv_1d, m)?)?;
    m.add_function(wrap_pyfunction!(deriv_2d, m)?)?;
    m.add_function(wrap_pyfunction!(norm_lp_1d, m)?)?;
    m.add_function(wrap_pyfunction!(geometric_median_1d, m)?)?;
    m.add_function(wrap_pyfunction!(geometric_median_2d, m)?)?;
    m.add_function(wrap_pyfunction!(normalize, m)?)?;
    m.add_function(wrap_pyfunction!(normalize_with_argvals, m)?)?;
    m.add_function(wrap_pyfunction!(functional_variance, m)?)?;
    m.add_function(wrap_pyfunction!(functional_std, m)?)?;
    m.add_function(wrap_pyfunction!(functional_covariance, m)?)?;
    m.add_function(wrap_pyfunction!(depth_based_median, m)?)?;
    m.add_function(wrap_pyfunction!(trim_mean, m)?)?;
    Ok(())
}
