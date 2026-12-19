//! Tolerance bands and confidence regions.

use crate::convert::*;
use crate::options::warp_optim_from_dict;
use fdars_core::tolerance::{ElasticPcaToleranceConfig, ElasticPcaToleranceRegion, MvTolMethod};
use numpy::{PyArray1, PyArray2, PyReadonlyArray1, PyReadonlyArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;

/// FPCA-based tolerance band.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// ncomp : int, optional
///     Number of FPC components (default 3).
/// nb : int, optional
///     Number of bootstrap replicates (default 1000).
/// coverage : float, optional
///     Coverage level (default 0.95).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     upper (m,), lower (m,), center (m,), half_width (m,).
#[pyfunction]
#[pyo3(signature = (data, ncomp=3, nb=1000, coverage=0.95, seed=42))]
pub fn fpca_tolerance_band<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    ncomp: usize,
    nb: usize,
    coverage: f64,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = to_pyresult(fdars_core::tolerance::fpca_tolerance_band(
        &mat,
        ncomp,
        nb,
        coverage,
        fdars_core::tolerance::BandType::Simultaneous,
        seed,
    ))?;

    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("upper", vec_to_numpy1d(py, result.upper))?;
    dict.set_item("lower", vec_to_numpy1d(py, result.lower))?;
    dict.set_item("center", vec_to_numpy1d(py, result.center))?;
    dict.set_item("half_width", vec_to_numpy1d(py, result.half_width))?;
    Ok(dict)
}

/// Conformal prediction band.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// coverage : float, optional
///     Coverage level (default 0.95).
/// cal_fraction : float, optional
///     Calibration fraction (default 0.25).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     upper (m,), lower (m,), center (m,), half_width (m,).
#[pyfunction]
#[pyo3(signature = (data, coverage=0.95, cal_fraction=0.25, seed=42))]
pub fn conformal_prediction_band<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    coverage: f64,
    cal_fraction: f64,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let result = fdars_core::tolerance::conformal_prediction_band(
        &mat,
        cal_fraction,
        coverage,
        fdars_core::tolerance::NonConformityScore::SupNorm,
        seed,
    );

    match result {
        Some(band) => {
            let dict = pyo3::types::PyDict::new(py);
            dict.set_item("upper", vec_to_numpy1d(py, band.upper))?;
            dict.set_item("lower", vec_to_numpy1d(py, band.lower))?;
            dict.set_item("center", vec_to_numpy1d(py, band.center))?;
            dict.set_item("half_width", vec_to_numpy1d(py, band.half_width))?;
            Ok(dict)
        }
        None => Err(pyo3::exceptions::PyValueError::new_err(
            "conformal_prediction_band returned None (invalid input)",
        )),
    }
}

/// Simultaneous confidence band (Degras method).
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// bandwidth : float, optional
///     Bandwidth for kernel smoothing (default 0.0 for auto).
/// nb : int, optional
///     Number of bootstrap samples (default 1000).
/// confidence : float, optional
///     Confidence level (default 0.95).
///
/// Returns
/// -------
/// dict
///     upper (m,), lower (m,), center (m,), half_width (m,).
#[pyfunction]
#[pyo3(signature = (data, argvals, bandwidth=0.0, nb=1000, confidence=0.95))]
pub fn scb_mean_degras<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    bandwidth: f64,
    nb: usize,
    confidence: f64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    // bandwidth <= 0.0 => auto: pick a Silverman-style rule-of-thumb
    // bandwidth over the argvals span. The core requires bandwidth > 0.
    let bw = if bandwidth > 0.0 {
        bandwidth
    } else {
        let (n, _m) = mat.shape();
        let span = match (av.first(), av.last()) {
            (Some(first), Some(last)) => last - first,
            _ => 1.0,
        };
        0.9 * span * (n as f64).powf(-1.0 / 5.0)
    };
    // Use Gaussian multiplier distribution by default
    let result = to_pyresult(fdars_core::tolerance::scb_mean_degras(
        &mat,
        &av,
        bw,
        nb,
        confidence,
        fdars_core::tolerance::MultiplierDistribution::Gaussian,
    ))?;

    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("upper", vec_to_numpy1d(py, result.upper))?;
    dict.set_item("lower", vec_to_numpy1d(py, result.lower))?;
    dict.set_item("center", vec_to_numpy1d(py, result.center))?;
    dict.set_item("half_width", vec_to_numpy1d(py, result.half_width))?;
    Ok(dict)
}

/// Functional equivalence test (TOST).
///
/// Parameters
/// ----------
/// data1 : numpy.ndarray
///     First group, shape (n1, m).
/// data2 : numpy.ndarray
///     Second group, shape (n2, m).
/// delta : float
///     Equivalence margin.
/// alpha : float, optional
///     Significance level (default 0.05).
/// nb : int, optional
///     Number of bootstrap replicates (default 1000).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     equivalent (bool), p_value, test_statistic.
#[pyfunction]
#[pyo3(signature = (data1, data2, delta, alpha=0.05, nb=1000, seed=42))]
pub fn equivalence_test<'py>(
    py: Python<'py>,
    data1: PyReadonlyArray2<'py, f64>,
    data2: PyReadonlyArray2<'py, f64>,
    delta: f64,
    alpha: f64,
    nb: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let m1 = numpy2d_to_fdmatrix(data1)?;
    let m2 = numpy2d_to_fdmatrix(data2)?;
    let result = fdars_core::tolerance::equivalence_test(
        &m1,
        &m2,
        delta,
        alpha,
        nb,
        fdars_core::tolerance::EquivalenceBootstrap::Multiplier(
            fdars_core::tolerance::MultiplierDistribution::Gaussian,
        ),
        seed,
    );

    match result {
        Some(res) => {
            let dict = pyo3::types::PyDict::new(py);
            dict.set_item("equivalent", res.equivalent)?;
            dict.set_item("p_value", res.p_value)?;
            dict.set_item("test_statistic", res.test_statistic)?;
            Ok(dict)
        }
        None => Err(pyo3::exceptions::PyValueError::new_err(
            "equivalence_test returned None (invalid input)",
        )),
    }
}

/// Elastic tolerance band (amplitude only, after alignment).
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp : int, optional
///     Number of FPC components (default 3).
/// nb : int, optional
///     Number of bootstrap replicates (default 200).
/// coverage : float, optional
///     Coverage level (default 0.95).
/// band_type : str, optional
///     "simultaneous" (default) or "pointwise".
/// max_iter : int, optional
///     Maximum Karcher mean iterations (default 20).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     upper (m,), lower (m,), center (m,), half_width (m,).
#[pyfunction]
#[pyo3(signature = (data, argvals, ncomp=3, nb=200, coverage=0.95, band_type="simultaneous", max_iter=20, seed=42))]
pub fn elastic_tolerance_band<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    nb: usize,
    coverage: f64,
    band_type: &str,
    max_iter: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let bt = match band_type {
        "simultaneous" => fdars_core::tolerance::BandType::Simultaneous,
        "pointwise" => fdars_core::tolerance::BandType::Pointwise,
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "band_type must be 'simultaneous' or 'pointwise'",
            ))
        }
    };
    let result = to_pyresult(fdars_core::tolerance::elastic_tolerance_band(
        &mat, &av, ncomp, nb, coverage, bt, max_iter, seed,
    ))?;

    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("upper", vec_to_numpy1d(py, result.upper))?;
    dict.set_item("lower", vec_to_numpy1d(py, result.lower))?;
    dict.set_item("center", vec_to_numpy1d(py, result.center))?;
    dict.set_item("half_width", vec_to_numpy1d(py, result.half_width))?;
    Ok(dict)
}

/// Phase tolerance band on warping functions.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp : int, optional
///     Number of FPC components (default 3).
/// nb : int, optional
///     Number of bootstrap replicates (default 200).
/// coverage : float, optional
///     Coverage level (default 0.95).
/// band_type : str, optional
///     "simultaneous" (default) or "pointwise".
/// max_iter : int, optional
///     Maximum Karcher mean iterations (default 20).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     gamma_lower (m,), gamma_upper (m,), gamma_center (m,),
///     tangent_band dict with upper, lower, center, half_width.
#[pyfunction]
#[pyo3(signature = (data, argvals, ncomp=3, nb=200, coverage=0.95, band_type="simultaneous", max_iter=20, seed=42))]
pub fn phase_tolerance_band<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    nb: usize,
    coverage: f64,
    band_type: &str,
    max_iter: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let bt = match band_type {
        "simultaneous" => fdars_core::tolerance::BandType::Simultaneous,
        "pointwise" => fdars_core::tolerance::BandType::Pointwise,
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "band_type must be 'simultaneous' or 'pointwise'",
            ))
        }
    };
    let result = to_pyresult(fdars_core::tolerance::phase_tolerance_band(
        &mat, &av, ncomp, nb, coverage, bt, max_iter, seed,
    ))?;

    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("gamma_lower", vec_to_numpy1d(py, result.gamma_lower))?;
    dict.set_item("gamma_upper", vec_to_numpy1d(py, result.gamma_upper))?;
    dict.set_item("gamma_center", vec_to_numpy1d(py, result.gamma_center))?;
    let tangent = pyo3::types::PyDict::new(py);
    tangent.set_item("upper", vec_to_numpy1d(py, result.tangent_band.upper))?;
    tangent.set_item("lower", vec_to_numpy1d(py, result.tangent_band.lower))?;
    tangent.set_item("center", vec_to_numpy1d(py, result.tangent_band.center))?;
    tangent.set_item(
        "half_width",
        vec_to_numpy1d(py, result.tangent_band.half_width),
    )?;
    dict.set_item("tangent_band", tangent)?;
    Ok(dict)
}

/// Joint amplitude and phase elastic tolerance bands.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp_amplitude : int, optional
///     Number of FPC components for amplitude (default 3).
/// ncomp_phase : int, optional
///     Number of FPC components for phase (default 3).
/// nb : int, optional
///     Number of bootstrap replicates (default 200).
/// coverage : float, optional
///     Coverage level (default 0.95).
/// band_type : str, optional
///     "pointwise" (default) or "simultaneous".
/// max_iter : int, optional
///     Maximum Karcher mean iterations (default 20).
/// tol : float, optional
///     Convergence tolerance (default 1e-4).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     amplitude (dict with upper, lower, center, half_width),
///     phase (dict with gamma_lower, gamma_upper, gamma_center, tangent_band).
#[pyfunction]
#[pyo3(signature = (data, argvals, ncomp_amplitude=3, ncomp_phase=3, nb=200, coverage=0.95, band_type="pointwise", max_iter=20, tol=1e-4, seed=42))]
pub fn elastic_tolerance_band_with_config<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp_amplitude: usize,
    ncomp_phase: usize,
    nb: usize,
    coverage: f64,
    band_type: &str,
    max_iter: usize,
    tol: f64,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let bt = match band_type {
        "simultaneous" => fdars_core::tolerance::BandType::Simultaneous,
        "pointwise" => fdars_core::tolerance::BandType::Pointwise,
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "band_type must be 'simultaneous' or 'pointwise'",
            ))
        }
    };
    let mut config = fdars_core::tolerance::ElasticToleranceConfig::default();
    config.ncomp_amplitude = ncomp_amplitude;
    config.ncomp_phase = ncomp_phase;
    config.nb = nb;
    config.coverage = coverage;
    config.band_type = bt;
    config.max_iter = max_iter;
    config.tol = tol;
    config.seed = seed;
    let result = to_pyresult(fdars_core::tolerance::elastic_tolerance_band_with_config(
        &mat, &av, &config,
    ))?;

    let dict = pyo3::types::PyDict::new(py);

    // Amplitude band
    let amp = pyo3::types::PyDict::new(py);
    amp.set_item("upper", vec_to_numpy1d(py, result.amplitude.upper))?;
    amp.set_item("lower", vec_to_numpy1d(py, result.amplitude.lower))?;
    amp.set_item("center", vec_to_numpy1d(py, result.amplitude.center))?;
    amp.set_item(
        "half_width",
        vec_to_numpy1d(py, result.amplitude.half_width),
    )?;
    dict.set_item("amplitude", amp)?;

    // Phase band
    let phase = pyo3::types::PyDict::new(py);
    phase.set_item("gamma_lower", vec_to_numpy1d(py, result.phase.gamma_lower))?;
    phase.set_item("gamma_upper", vec_to_numpy1d(py, result.phase.gamma_upper))?;
    phase.set_item(
        "gamma_center",
        vec_to_numpy1d(py, result.phase.gamma_center),
    )?;
    let tangent = pyo3::types::PyDict::new(py);
    tangent.set_item("upper", vec_to_numpy1d(py, result.phase.tangent_band.upper))?;
    tangent.set_item("lower", vec_to_numpy1d(py, result.phase.tangent_band.lower))?;
    tangent.set_item(
        "center",
        vec_to_numpy1d(py, result.phase.tangent_band.center),
    )?;
    tangent.set_item(
        "half_width",
        vec_to_numpy1d(py, result.phase.tangent_band.half_width),
    )?;
    phase.set_item("tangent_band", tangent)?;
    dict.set_item("phase", phase)?;

    Ok(dict)
}

/// One-sample equivalence test.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// mu0 : numpy.ndarray
///     Reference function, length m.
/// delta : float
///     Equivalence margin.
/// alpha : float, optional
///     Significance level (default 0.05).
/// nb : int, optional
///     Number of bootstrap replicates (default 1000).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     equivalent (bool), p_value, test_statistic.
#[pyfunction]
#[pyo3(signature = (data, mu0, delta, alpha=0.05, nb=1000, seed=42))]
pub fn equivalence_test_one_sample<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    mu0: PyReadonlyArray1<'py, f64>,
    delta: f64,
    alpha: f64,
    nb: usize,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let mu0_vec = numpy1d_to_vec(mu0);
    let result = fdars_core::tolerance::equivalence_test_one_sample(
        &mat,
        &mu0_vec,
        delta,
        alpha,
        nb,
        fdars_core::tolerance::EquivalenceBootstrap::Multiplier(
            fdars_core::tolerance::MultiplierDistribution::Gaussian,
        ),
        seed,
    );

    match result {
        Some(res) => {
            let dict = pyo3::types::PyDict::new(py);
            dict.set_item("equivalent", res.equivalent)?;
            dict.set_item("p_value", res.p_value)?;
            dict.set_item("test_statistic", res.test_statistic)?;
            Ok(dict)
        }
        None => Err(pyo3::exceptions::PyValueError::new_err(
            "equivalence_test_one_sample returned None (invalid input)",
        )),
    }
}

/// Exponential family tolerance band.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Data, shape (n, m).
/// family : str
///     "gaussian", "binomial", or "poisson".
/// ncomp : int, optional
///     Number of FPC components (default 3).
/// nb : int, optional
///     Number of bootstrap replicates (default 200).
/// coverage : float, optional
///     Coverage level (default 0.95).
/// seed : int, optional
///     Random seed (default 42).
///
/// Returns
/// -------
/// dict
///     upper (m,), lower (m,), center (m,), half_width (m,).
#[pyfunction]
#[pyo3(signature = (data, family="gaussian", ncomp=3, nb=200, coverage=0.95, seed=42))]
pub fn exponential_family_tolerance_band<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    family: &str,
    ncomp: usize,
    nb: usize,
    coverage: f64,
    seed: u64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let fam = match family {
        "gaussian" => fdars_core::tolerance::ExponentialFamily::Gaussian,
        "binomial" => fdars_core::tolerance::ExponentialFamily::Binomial,
        "poisson" => fdars_core::tolerance::ExponentialFamily::Poisson,
        _ => {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "family must be 'gaussian', 'binomial', or 'poisson'",
            ))
        }
    };
    let result = to_pyresult(fdars_core::tolerance::exponential_family_tolerance_band(
        &mat, fam, ncomp, nb, coverage, seed,
    ))?;

    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("upper", vec_to_numpy1d(py, result.upper))?;
    dict.set_item("lower", vec_to_numpy1d(py, result.lower))?;
    dict.set_item("center", vec_to_numpy1d(py, result.center))?;
    dict.set_item("half_width", vec_to_numpy1d(py, result.half_width))?;
    Ok(dict)
}

fn elastic_score_variant(variant: &str) -> PyResult<fdars_core::tolerance::NonConformityScore> {
    use fdars_core::tolerance::NonConformityScore;
    match variant {
        "amplitude" => Ok(NonConformityScore::AmplitudeElastic),
        "phase" => Ok(NonConformityScore::PhaseElastic),
        "combined" => Ok(NonConformityScore::CombinedElastic),
        _ => Err(pyo3::exceptions::PyValueError::new_err(format!(
            "variant must be 'amplitude', 'phase' or 'combined', got '{variant}'"
        ))),
    }
}

/// Elastic nonconformity score of one curve against a template.
///
/// ``"amplitude"``: elastic amplitude distance; ``"phase"``: geodesic
/// distance of the optimal warp from the identity; ``"combined"``:
/// sqrt(amplitude^2 + phase^2). Zero for a curve identical to the template.
///
/// Parameters
/// ----------
/// curve, template : numpy.ndarray
///     Query curve and reference template, length m.
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// lambda_ : float, optional
///     Warp penalty (default 0.0).
/// variant : str, optional
///     ``"amplitude"``, ``"phase"`` or ``"combined"`` (default).
///
/// Returns
/// -------
/// float
#[pyfunction]
#[pyo3(signature = (curve, template, argvals, lambda_=0.0, variant="combined"))]
pub fn elastic_nonconformity(
    curve: PyReadonlyArray1<'_, f64>,
    template: PyReadonlyArray1<'_, f64>,
    argvals: PyReadonlyArray1<'_, f64>,
    lambda_: f64,
    variant: &str,
) -> PyResult<f64> {
    let c = numpy1d_to_vec(curve);
    let t = numpy1d_to_vec(template);
    let av = numpy1d_to_vec(argvals);
    let m = av.len();
    if c.len() != m || t.len() != m {
        return Err(pyo3::exceptions::PyValueError::new_err(format!(
            "curve ({}) and template ({}) must have length len(argvals) = {m}",
            c.len(),
            t.len()
        )));
    }
    to_pyresult(fdars_core::tolerance::elastic_nonconformity(
        &c,
        &t,
        &av,
        lambda_,
        elastic_score_variant(variant)?,
    ))
}

/// Inductive conformal anomaly detection with elastic amplitude / phase nonconformity scores.
///
/// Calibration curves are scored against a template (default: their
/// Karcher mean); each test curve gets the conformal p-value
/// (1 + #{calibration score >= test score}) / (n_calib + 1) and is flagged
/// when p <= alpha.
///
/// Parameters
/// ----------
/// calibration : numpy.ndarray
///     Reference curves, shape (n_calib, m).
/// test : numpy.ndarray
///     Curves to score, shape (n_test, m).
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// variant : str, optional
///     ``"amplitude"``, ``"phase"`` or ``"combined"`` (default).
/// alpha : float, optional
///     Significance level in (0, 1) (default 0.1).
/// lambda_ : float, optional
///     Warp penalty (default 0.0).
/// max_iter, tol : optional
///     Karcher mean iterations (default 20) and tolerance (default 1e-4).
/// template : numpy.ndarray or None, optional
///     Fixed template of length m (default: Karcher mean of ``calibration``).
///
/// band_lower, band_upper : numpy.ndarray or None, optional
///     A pointwise band (length m, e.g. ``lower`` / ``upper`` of
///     ``conformal_prediction_band`` fitted on ``calibration``) in which to
///     localise the test curves (default None = off; both or neither).
///     fdars-core ``ConformalAnomalyResult::exceedance_regions``: the elastic
///     score has no pointwise interpretation, so the regions come from the
///     band while each curve's ``flagged`` is the elastic conformal flag.
/// min_duration : float, optional
///     Drop exceedance regions shorter than this (``argvals`` units; default
///     0.0 keeps all; ``flagged`` is not affected). Requires the band when
///     non-zero.
///
/// Returns
/// -------
/// dict
///     ``p_values``, ``scores`` (n_test,), ``flags`` (bool, n_test),
///     ``threshold`` (calibrated (1 - alpha) score quantile) and
///     ``exceedance``: None unless a band is given, then the dict of
///     ``band_exceedance_regions`` for ``test`` with ``flagged`` = ``flags``
///     and ``n_flagged`` = ``flags.sum()``.
///
/// Raises
/// ------
/// ValueError
///     For invalid inputs; when only one of ``band_lower`` / ``band_upper``
///     is given or a non-zero ``min_duration`` comes without a band; for an
///     invalid band (as ``band_exceedance_regions``).
#[pyfunction]
#[pyo3(signature = (calibration, test, argvals, variant="combined", alpha=0.1, lambda_=0.0, max_iter=20, tol=1e-4, template=None, band_lower=None, band_upper=None, min_duration=0.0))]
pub fn elastic_conformal_anomaly<'py>(
    py: Python<'py>,
    calibration: PyReadonlyArray2<'py, f64>,
    test: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    variant: &str,
    alpha: f64,
    lambda_: f64,
    max_iter: usize,
    tol: f64,
    template: Option<PyReadonlyArray1<'py, f64>>,
    band_lower: Option<PyReadonlyArray1<'py, f64>>,
    band_upper: Option<PyReadonlyArray1<'py, f64>>,
    min_duration: f64,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let band = match (band_lower, band_upper) {
        (Some(l), Some(u)) => Some((numpy1d_to_vec(l), numpy1d_to_vec(u))),
        (None, None) => {
            if min_duration != 0.0 {
                return Err(PyValueError::new_err(
                    "min_duration applies to the exceedance regions; pass band_lower and band_upper",
                ));
            }
            None
        }
        _ => {
            return Err(PyValueError::new_err(
                "band_lower and band_upper must be given together",
            ))
        }
    };
    let cal = numpy2d_to_fdmatrix(calibration)?;
    let tst = numpy2d_to_fdmatrix(test)?;
    let av = numpy1d_to_vec(argvals);
    let mut cfg = fdars_core::tolerance::ConformalAnomalyConfig::default();
    cfg.variant = elastic_score_variant(variant)?;
    cfg.alpha = alpha;
    cfg.lambda = lambda_;
    cfg.max_iter = max_iter;
    cfg.tol = tol;
    cfg.template = template.map(numpy1d_to_vec);
    let r = to_pyresult(fdars_core::tolerance::elastic_conformal_anomaly(
        &cal, &tst, &av, &cfg,
    ))?;
    let exceedance = match band {
        Some((lower, upper)) => {
            let e = to_pyresult(r.exceedance_regions(
                &tst,
                &av,
                &lower,
                &upper,
                &exceedance_config(min_duration),
            ))?;
            Some(exceedance_to_dict(py, &e)?)
        }
        None => None,
    };
    let dict = pyo3::types::PyDict::new(py);
    dict.set_item("p_values", vec_to_numpy1d(py, r.p_values))?;
    dict.set_item("scores", vec_to_numpy1d(py, r.scores))?;
    dict.set_item("flags", bool_vec_to_numpy1d(py, r.flags))?;
    dict.set_item("threshold", r.threshold)?;
    dict.set_item("exceedance", exceedance)?;
    Ok(dict)
}

// ---------------------------------------------------------------------------
// Band exceedance regions (fdars-core 0.49, GH #100)
// ---------------------------------------------------------------------------

/// `ExceedanceConfig` with the given minimal duration.
fn exceedance_config(min_duration: f64) -> fdars_core::tolerance::ExceedanceConfig {
    let mut cfg = fdars_core::tolerance::ExceedanceConfig::default();
    cfg.min_duration = min_duration;
    cfg
}

/// Maximal intervals where each curve lies strictly outside a pointwise band.
///
/// For every curve: the intervals where it is above ``upper`` or below
/// ``lower``, with linearly interpolated crossing points (curve and band
/// limits are treated as piecewise linear in t), duration, side, maximal
/// deviation (absolute and in band half-widths ``(upper - lower) / 2``) and
/// the exact area outside. A value equal to a band limit counts as inside.
/// ``flagged`` (outside at at least one grid point, unaffected by
/// ``min_duration``) is the band's calibrated decision: for a sup-norm
/// conformal band it is exactly the conformal flag; the regions are
/// descriptive. Works for the ``lower`` / ``upper`` of every band of this
/// module (fdars-core ``ToleranceBand::exceedance_regions``; for
/// ``elastic_tolerance_band`` pass aligned curves). To localise the curves
/// of ``elastic_conformal_anomaly``, pass ``band_lower`` / ``band_upper``
/// to that function.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Curves, shape (n, m).
/// argvals : numpy.ndarray
///     Strictly increasing evaluation points, length m.
/// lower, upper : numpy.ndarray
///     Band limits, length m, ``lower <= upper``.
/// min_duration : float, optional
///     Drop regions with ``duration < min_duration`` (``argvals`` units,
///     default 0.0 keeps all). ``flagged`` is not affected.
///
/// Returns
/// -------
/// dict
///     ``curves`` (one dict per curve: ``flagged``, ``regions``,
///     ``any_exceedance``, ``total_time_outside``, ``total_area``,
///     ``max_deviation``; each region ``{side ("above"/"below"), start, end,
///     duration, start_idx, end_idx, max_deviation, max_deviation_t,
///     max_deviation_bandwidths, area}``), ``n_flagged`` and
///     ``n_with_regions``.
///
/// Raises
/// ------
/// ValueError
///     For mismatched lengths, non-finite values, non-increasing ``argvals``,
///     ``lower > upper`` somewhere or a negative / non-finite ``min_duration``.
#[pyfunction]
#[pyo3(signature = (data, argvals, lower, upper, min_duration=0.0))]
pub fn band_exceedance_regions<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    lower: PyReadonlyArray1<'py, f64>,
    upper: PyReadonlyArray1<'py, f64>,
    min_duration: f64,
) -> PyResult<Bound<'py, PyDict>> {
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let lo = numpy1d_to_vec(lower);
    let up = numpy1d_to_vec(upper);
    let r = to_pyresult(fdars_core::tolerance::band_exceedance_regions(
        &mat,
        &av,
        &lo,
        &up,
        &exceedance_config(min_duration),
    ))?;
    exceedance_to_dict(py, &r)
}

// ---------------------------------------------------------------------------
// Multivariate normal tolerance factor and the pcaTB region (GH #98)
// ---------------------------------------------------------------------------

/// Parse an R ``mvtol.region`` method name.
fn mvtol_method(method: &str) -> PyResult<MvTolMethod> {
    match method {
        "km" => Ok(MvTolMethod::KrishnamoorthyMondal),
        "am" => Ok(MvTolMethod::ArithmeticMean),
        "gm" => Ok(MvTolMethod::GeometricMean),
        "hm" => Ok(MvTolMethod::HarmonicMean),
        "mhm" => Ok(MvTolMethod::ModifiedHarmonicMean),
        "v11" => Ok(MvTolMethod::V11),
        "hm_v11" => Ok(MvTolMethod::HarmonicMeanV11),
        _ => Err(PyValueError::new_err(format!(
            "method must be one of 'km', 'am', 'gm', 'hm', 'mhm', 'v11', 'hm_v11', got '{method}'"
        ))),
    }
}

fn mvtol_method_name(method: MvTolMethod) -> &'static str {
    match method {
        MvTolMethod::KrishnamoorthyMondal => "km",
        MvTolMethod::ArithmeticMean => "am",
        MvTolMethod::GeometricMean => "gm",
        MvTolMethod::HarmonicMean => "hm",
        MvTolMethod::ModifiedHarmonicMean => "mhm",
        MvTolMethod::V11 => "v11",
        MvTolMethod::HarmonicMeanV11 => "hm_v11",
        _ => "unknown",
    }
}

/// Factor ``k`` of the multivariate normal (P, 1 - alpha) tolerance region.
///
/// The region is ``{x : (x - xbar)' S^-1 (x - xbar) <= k}`` (``S`` the sample
/// covariance, divisor n - 1); with confidence ``1 - alpha`` it contains at
/// least a fraction ``coverage`` of a p-variate normal population. ``k``
/// depends on ``(n, p, alpha, coverage)`` only. Port of R ``tolerance``
/// 3.0.0 ``mvtol.region`` (fdars-core ``mvnorm_tolerance_factor``).
///
/// Parameters
/// ----------
/// n : int
///     Sample size (> p).
/// p : int
///     Dimension (>= 1).
/// alpha : float, optional
///     ``1 - alpha`` is the confidence level (default 0.05, as fdasrvf
///     ``pcaTB``).
/// coverage : float, optional
///     Population proportion ``P`` in (0, 1) (default 0.99).
/// method : str, optional
///     ``"km"`` (default, Krishnamoorthy-Mondal Monte Carlo, the ``tolerance``
///     default) or a closed-form approximation: ``"am"``, ``"gm"``,
///     ``"hm"``, ``"mhm"`` (needs n > p + 2), ``"v11"``, ``"hm_v11"`` (R
///     ``"HM.V11"``, needs n > p + 2).
/// n_mc : int, optional
///     Monte Carlo draws for ``"km"`` (R ``B``, default 100000, >= 2).
/// seed : int, optional
///     Seed of the ``"km"`` draws (default 42). The draws are fdars' own, so
///     ``"km"`` agrees with R in distribution only; the closed forms ignore
///     ``n_mc`` and ``seed`` and match R to ~1e-9.
///
/// Returns
/// -------
/// float
///
/// Raises
/// ------
/// ValueError
///     For ``p == 0``, ``n <= p``, ``alpha`` / ``coverage`` outside (0, 1),
///     ``n_mc < 2`` with ``"km"``, non-positive degrees of freedom of a
///     closed form or an unknown ``method``.
#[pyfunction]
#[pyo3(signature = (n, p, alpha=0.05, coverage=0.99, method="km", n_mc=100_000, seed=42))]
pub fn mvnorm_tolerance_factor(
    n: usize,
    p: usize,
    alpha: f64,
    coverage: f64,
    method: &str,
    n_mc: usize,
    seed: u64,
) -> PyResult<f64> {
    let m = mvtol_method(method)?;
    to_pyresult(fdars_core::tolerance::mvnorm_tolerance_factor(
        n, p, alpha, coverage, m, n_mc, seed,
    ))
}

/// Build an `ElasticPcaToleranceConfig` from the shared kwargs.
fn elastic_pca_config(
    ncomp: usize,
    alpha: f64,
    coverage: f64,
    method: &str,
    n_mc: usize,
    balance_c: Option<f64>,
    augmentation_index: Option<usize>,
    max_iter: usize,
    tol: f64,
    warp_optim: Option<&Bound<'_, PyDict>>,
    seed: u64,
) -> PyResult<ElasticPcaToleranceConfig> {
    let mut cfg = ElasticPcaToleranceConfig::default();
    cfg.ncomp = ncomp;
    cfg.alpha = alpha;
    cfg.coverage = coverage;
    cfg.method = mvtol_method(method)?;
    cfg.n_mc = n_mc;
    cfg.balance_c = balance_c;
    cfg.augmentation_index = augmentation_index;
    cfg.max_iter = max_iter;
    cfg.tol = tol;
    if warp_optim.is_some() {
        cfg.warp = warp_optim_from_dict(warp_optim)?;
    }
    cfg.seed = seed;
    Ok(cfg)
}

fn elastic_pca_region_dict<'py>(
    py: Python<'py>,
    r: &ElasticPcaToleranceRegion,
) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    d.set_item("tolerance_factor", r.tolerance_factor)?;
    d.set_item("method", mvtol_method_name(r.method))?;
    d.set_item("alpha", r.alpha)?;
    d.set_item("coverage", r.coverage)?;
    d.set_item("ncomp", r.ncomp())?;
    d.set_item("scores", fdmatrix_to_numpy2d(py, &r.joint.scores))?;
    d.set_item(
        "eigenvalues",
        vec_to_numpy1d(py, r.joint.eigenvalues.clone()),
    )?;
    d.set_item(
        "cumulative_variance",
        vec_to_numpy1d(py, r.joint.cumulative_variance.clone()),
    )?;
    d.set_item("balance_c", r.joint.balance_c)?;
    d.set_item(
        "vert_component",
        fdmatrix_to_numpy2d(py, &r.joint.vert_component),
    )?;
    d.set_item(
        "horiz_component",
        fdmatrix_to_numpy2d(py, &r.joint.horiz_component),
    )?;
    d.set_item("score_mean", vec_to_numpy1d(py, r.score_mean.clone()))?;
    d.set_item("score_cov", fdmatrix_to_numpy2d(py, &r.score_cov))?;
    d.set_item("score_cov_inv", fdmatrix_to_numpy2d(py, &r.score_cov_inv))?;
    d.set_item(
        "training_mahalanobis_sq",
        vec_to_numpy1d(py, r.training_mahalanobis_sq.clone()),
    )?;
    d.set_item("template", vec_to_numpy1d(py, r.template.clone()))?;
    d.set_item("mean_q", vec_to_numpy1d(py, r.mean_q.clone()))?;
    d.set_item("mean_psi", vec_to_numpy1d(py, r.mean_psi.clone()))?;
    d.set_item("augmentation_index", r.augmentation_index)?;
    d.set_item("argvals", vec_to_numpy1d(py, r.argvals.clone()))?;
    Ok(d)
}

fn elastic_pca_region_dict_with_model<'py>(
    py: Python<'py>,
    r: ElasticPcaToleranceRegion,
) -> PyResult<Bound<'py, PyDict>> {
    let d = elastic_pca_region_dict(py, &r)?;
    d.set_item(
        "model",
        Py::new(py, PyElasticPcaToleranceRegion { inner: r })?,
    )?;
    Ok(d)
}

/// Fitted fdasrvf ``pcaTB`` elastic tolerance region (ElasticPcaToleranceRegion).
///
/// Returned as ``"model"`` by ``elastic_pca_tolerance_region`` /
/// ``elastic_pca_tolerance_region_from_karcher``. The region is
/// ``{x : (x - score_mean)' score_cov^-1 (x - score_mean) <= tolerance_factor}``
/// on the joint (amplitude + phase) FPCA scores; the methods score and test
/// new curves without refitting.
#[pyclass(name = "PyElasticPcaToleranceRegion")]
pub struct PyElasticPcaToleranceRegion {
    pub inner: ElasticPcaToleranceRegion,
}

#[pymethods]
impl PyElasticPcaToleranceRegion {
    /// Tolerance factor ``k``.
    #[getter]
    pub fn tolerance_factor(&self) -> f64 {
        self.inner.tolerance_factor
    }

    /// Number of score dimensions ``p``.
    #[getter]
    pub fn ncomp(&self) -> usize {
        self.inner.ncomp()
    }

    /// Alignment template for new curves (Karcher mean), length m.
    #[getter]
    pub fn template<'py>(&self, py: Python<'py>) -> Bound<'py, PyArray1<f64>> {
        vec_to_numpy1d(py, self.inner.template.clone())
    }

    /// Evaluation grid, length m.
    #[getter]
    pub fn argvals<'py>(&self, py: Python<'py>) -> Bound<'py, PyArray1<f64>> {
        vec_to_numpy1d(py, self.inner.argvals.clone())
    }

    /// Squared Mahalanobis distance of one score vector (length p).
    pub fn mahalanobis_sq(&self, scores: PyReadonlyArray1<'_, f64>) -> PyResult<f64> {
        to_pyresult(self.inner.mahalanobis_sq(scores.as_slice()?))
    }

    /// Whether one score vector (length p) lies in the region (``mahalanobis_sq <= k``).
    pub fn contains_scores(&self, scores: PyReadonlyArray1<'_, f64>) -> PyResult<bool> {
        to_pyresult(self.inner.contains_scores(scores.as_slice()?))
    }

    /// Joint FPCA scores of curves already aligned to ``template``.
    ///
    /// Parameters
    /// ----------
    /// aligned : numpy.ndarray
    ///     Aligned curves, shape (k, m).
    /// gammas : numpy.ndarray
    ///     Their warps on the ``argvals`` domain, shape (k, m).
    ///
    /// Returns
    /// -------
    /// numpy.ndarray
    ///     Scores, shape (k, p). On the training alignment this reproduces
    ///     the training ``scores``.
    pub fn project_aligned<'py>(
        &self,
        py: Python<'py>,
        aligned: PyReadonlyArray2<'py, f64>,
        gammas: PyReadonlyArray2<'py, f64>,
    ) -> PyResult<Bound<'py, PyArray2<f64>>> {
        let a = numpy2d_to_fdmatrix(aligned)?;
        let g = numpy2d_to_fdmatrix(gammas)?;
        let s = to_pyresult(self.inner.project_aligned(&a, &g))?;
        Ok(fdmatrix_to_numpy2d(py, &s))
    }

    /// Joint FPCA scores of new curves (aligned to ``template`` first).
    ///
    /// Parameters
    /// ----------
    /// data : numpy.ndarray
    ///     Curves on the training grid, shape (k, m).
    ///
    /// Returns
    /// -------
    /// numpy.ndarray
    ///     Scores, shape (k, p).
    pub fn project<'py>(
        &self,
        py: Python<'py>,
        data: PyReadonlyArray2<'py, f64>,
    ) -> PyResult<Bound<'py, PyArray2<f64>>> {
        let mat = numpy2d_to_fdmatrix(data)?;
        let s = to_pyresult(self.inner.project(&mat))?;
        Ok(fdmatrix_to_numpy2d(py, &s))
    }

    /// Membership of new curves in the region, one bool per row.
    ///
    /// Parameters
    /// ----------
    /// data : numpy.ndarray
    ///     Curves on the training grid, shape (k, m).
    ///
    /// Returns
    /// -------
    /// numpy.ndarray
    ///     Bool array, length k.
    pub fn contains_curves<'py>(
        &self,
        py: Python<'py>,
        data: PyReadonlyArray2<'py, f64>,
    ) -> PyResult<Bound<'py, PyArray1<bool>>> {
        let mat = numpy2d_to_fdmatrix(data)?;
        let c = to_pyresult(self.inner.contains_curves(&mat))?;
        Ok(bool_vec_to_numpy1d(py, c))
    }

    /// The fields of the fitted region as a dict (as returned by the fit).
    pub fn to_dict<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        elastic_pca_region_dict(py, &self.inner)
    }
}

/// fdasrvf ``pcaTB``-compatible elastic tolerance region on joint FPCA scores.
///
/// Karcher alignment (default DP = fdasrvf 2.6.0's) -> joint amplitude +
/// phase FPCA with fdasrvf's augmentation index ``round(m/2)`` -> the
/// multivariate normal tolerance region ``(x - xbar)' S^-1 (x - xbar) <= k``
/// on the ``n x p`` scores (``k`` from ``mvnorm_tolerance_factor``). Unlike
/// ``elastic_tolerance_band`` (an amplitude-only band over t) this is one
/// ellipsoid over amplitude and phase scores; it only constrains the ``p``
/// retained score directions.
///
/// Parameters
/// ----------
/// data : numpy.ndarray
///     Curves, shape (n, m), n >= 3.
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp : int, optional
///     Joint FPCA components ``p`` (pcaTB ``m``, default 4; clamped to n - 1).
/// alpha : float, optional
///     ``1 - alpha`` is the confidence level (pcaTB ``a``, default 0.05).
/// coverage : float, optional
///     Population proportion covered (pcaTB ``p``, default 0.99).
/// method : str, optional
///     Tolerance-factor method (default ``"km"``; see
///     ``mvnorm_tolerance_factor``).
/// n_mc : int, optional
///     Monte Carlo draws of the KM factor (pcaTB ``B``, default 100000).
/// balance_c : float or None, optional
///     Phase/amplitude balance ``C`` (default None = automatic, rank-ncomp
///     reconstruction error as fdasrsf ``find_C``); pass R's ``C`` to
///     reproduce an fdasrvf run.
/// augmentation_index : int or None, optional
///     0-based grid index of the augmentation coordinate (default None =
///     fdasrvf's ``round(m/2)``, 1-based).
/// max_iter, tol : optional
///     Karcher mean iterations (default 20) and tolerance (default 1e-4).
/// warp_optim : dict or None, optional
///     Warp optimiser for the Karcher mean and for aligning new curves, with
///     the keys of ``karcher_mean_with_config`` (default None = the default
///     DP, ``nbhd_dim=10``, piecewise-linear cost = fdasrvf 2.6.0's).
/// seed : int, optional
///     Seed of the KM Monte Carlo (default 42).
///
/// Returns
/// -------
/// dict
///     ``tolerance_factor``, ``method``, ``alpha``, ``coverage``, ``ncomp``,
///     joint FPCA ``scores`` (n, p), ``eigenvalues``,
///     ``cumulative_variance``, ``balance_c``, ``vert_component`` (p, m + 1),
///     ``horiz_component`` (p, m), ``score_mean`` (p,), ``score_cov`` /
///     ``score_cov_inv`` (p, p), ``training_mahalanobis_sq`` (n,),
///     ``template`` (m,), ``mean_q`` (m + 1,), ``mean_psi`` (m,),
///     ``augmentation_index``, ``argvals`` and ``model``
///     (``PyElasticPcaToleranceRegion`` with ``project``,
///     ``project_aligned``, ``contains_curves``, ``contains_scores``,
///     ``mahalanobis_sq``, ``to_dict``).
///
/// Raises
/// ------
/// ValueError
///     For fewer than 3 curves, a mismatched grid, an invalid configuration
///     or a degenerate score covariance (reduce ``ncomp``).
#[pyfunction]
#[pyo3(signature = (data, argvals, ncomp=4, alpha=0.05, coverage=0.99, method="km", n_mc=100_000, balance_c=None, augmentation_index=None, max_iter=20, tol=1e-4, warp_optim=None, seed=42))]
pub fn elastic_pca_tolerance_region<'py>(
    py: Python<'py>,
    data: PyReadonlyArray2<'py, f64>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    alpha: f64,
    coverage: f64,
    method: &str,
    n_mc: usize,
    balance_c: Option<f64>,
    augmentation_index: Option<usize>,
    max_iter: usize,
    tol: f64,
    warp_optim: Option<&Bound<'py, PyDict>>,
    seed: u64,
) -> PyResult<Bound<'py, PyDict>> {
    let cfg = elastic_pca_config(
        ncomp,
        alpha,
        coverage,
        method,
        n_mc,
        balance_c,
        augmentation_index,
        max_iter,
        tol,
        warp_optim,
        seed,
    )?;
    let mat = numpy2d_to_fdmatrix(data)?;
    let av = numpy1d_to_vec(argvals);
    let r = to_pyresult(fdars_core::tolerance::elastic_pca_tolerance_region(
        &mat, &av, &cfg,
    ))?;
    elastic_pca_region_dict_with_model(py, r)
}

/// ``elastic_pca_tolerance_region`` from an existing alignment.
///
/// Skips the Karcher stage: uses the ``aligned_data``, ``gammas``,
/// ``aligned_srsfs`` (recomputed from the aligned curves when absent) and
/// ``mean`` (template for new curves) of ``karcher``. Any alignment can be
/// supplied, e.g. fdasrvf ``time_warping`` output; then the joint FPCA and
/// the factor reproduce fdasrvf ``jointFPCA`` + ``mvtol.region`` (given the
/// same ``balance_c``).
///
/// Parameters
/// ----------
/// karcher : dict
///     Result of ``alignment.karcher_mean`` / ``karcher_mean_with_config``,
///     or any dict with ``mean`` (m,), ``aligned_data`` (n, m), ``gammas``
///     (n, m, on the ``argvals`` domain) and optionally ``aligned_srsfs``
///     (n, m). Other keys are ignored.
/// argvals : numpy.ndarray
///     Evaluation points, length m.
/// ncomp, alpha, coverage, method, n_mc, balance_c, augmentation_index, warp_optim, seed : optional
///     As ``elastic_pca_tolerance_region`` (``warp_optim`` only aligns new
///     curves here).
///
/// Returns
/// -------
/// dict
///     As ``elastic_pca_tolerance_region``.
///
/// Raises
/// ------
/// ValueError
///     As ``elastic_pca_tolerance_region``; also for a missing key or shapes
///     that disagree with each other or with ``argvals``.
#[pyfunction]
#[pyo3(signature = (karcher, argvals, ncomp=4, alpha=0.05, coverage=0.99, method="km", n_mc=100_000, balance_c=None, augmentation_index=None, warp_optim=None, seed=42))]
pub fn elastic_pca_tolerance_region_from_karcher<'py>(
    py: Python<'py>,
    karcher: &Bound<'py, PyDict>,
    argvals: PyReadonlyArray1<'py, f64>,
    ncomp: usize,
    alpha: f64,
    coverage: f64,
    method: &str,
    n_mc: usize,
    balance_c: Option<f64>,
    augmentation_index: Option<usize>,
    warp_optim: Option<&Bound<'py, PyDict>>,
    seed: u64,
) -> PyResult<Bound<'py, PyDict>> {
    let defaults = ElasticPcaToleranceConfig::default();
    let cfg = elastic_pca_config(
        ncomp,
        alpha,
        coverage,
        method,
        n_mc,
        balance_c,
        augmentation_index,
        defaults.max_iter,
        defaults.tol,
        warp_optim,
        seed,
    )?;
    let get = |key: &str| -> PyResult<Bound<'py, PyAny>> {
        karcher
            .get_item(key)?
            .ok_or_else(|| PyValueError::new_err(format!("karcher has no '{key}' entry")))
    };
    let mean: Vec<f64> = get("mean")?
        .extract::<PyReadonlyArray1<'py, f64>>()?
        .as_array()
        .to_vec();
    let aligned = numpy2d_to_fdmatrix(get("aligned_data")?.extract()?)?;
    let gammas = numpy2d_to_fdmatrix(get("gammas")?.extract()?)?;
    let srsfs = match karcher.get_item("aligned_srsfs")? {
        Some(v) if !v.is_none() => Some(numpy2d_to_fdmatrix(v.extract()?)?),
        _ => None,
    };
    let av = numpy1d_to_vec(argvals);
    // `mean_srsf`, `n_iter` and `converged` are not used by the region.
    let k = fdars_core::alignment::KarcherMeanResult::new(
        mean,
        Vec::new(),
        gammas,
        aligned,
        0,
        true,
        srsfs,
    );
    let r = to_pyresult(
        fdars_core::tolerance::elastic_pca_tolerance_region_from_karcher(&k, &av, &cfg),
    )?;
    elastic_pca_region_dict_with_model(py, r)
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(fpca_tolerance_band, m)?)?;
    m.add_function(wrap_pyfunction!(conformal_prediction_band, m)?)?;
    m.add_function(wrap_pyfunction!(scb_mean_degras, m)?)?;
    m.add_function(wrap_pyfunction!(equivalence_test, m)?)?;
    m.add_function(wrap_pyfunction!(elastic_tolerance_band, m)?)?;
    m.add_function(wrap_pyfunction!(phase_tolerance_band, m)?)?;
    m.add_function(wrap_pyfunction!(elastic_tolerance_band_with_config, m)?)?;
    m.add_function(wrap_pyfunction!(equivalence_test_one_sample, m)?)?;
    m.add_function(wrap_pyfunction!(exponential_family_tolerance_band, m)?)?;
    m.add_function(wrap_pyfunction!(elastic_nonconformity, m)?)?;
    m.add_function(wrap_pyfunction!(elastic_conformal_anomaly, m)?)?;
    m.add_function(wrap_pyfunction!(band_exceedance_regions, m)?)?;
    m.add_function(wrap_pyfunction!(mvnorm_tolerance_factor, m)?)?;
    m.add_function(wrap_pyfunction!(elastic_pca_tolerance_region, m)?)?;
    m.add_function(wrap_pyfunction!(
        elastic_pca_tolerance_region_from_karcher,
        m
    )?)?;
    m.add_class::<PyElasticPcaToleranceRegion>()?;
    Ok(())
}
