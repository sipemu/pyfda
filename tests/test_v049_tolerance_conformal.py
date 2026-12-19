"""fdars-core 0.49: band exceedance regions, the pcaTB elastic tolerance region,
multivariate normal tolerance factors and partial-conformal additions.

Correctness checks: exceedance regions against an independent exact
computation for piecewise-linear curves and bands (interpolated crossings,
durations, exact areas, maximal and half-width-standardised deviations,
sides, the flag vs the ``min_duration`` filter); the elastic conformal
anomaly adapter keeps the elastic flag; the closed-form tolerance factors
against R ``tolerance`` 3.0.0 golden values (quoted in the upstream tests)
and against an independent scipy evaluation of the documented formulas;
the KM factor's in-distribution sanity; the elastic PCA region's training
containment, outlier rejection and ``mahalanobis_sq`` / ``contains``
consistency; partial conformal: the residual-standardised simultaneous
bands keep coverage, ``reference_missing`` accepts NaN-coded references
and is bit-identical on complete data, ``n_calibration_used`` and the
prediction's exceedance regions; plus the ValueError paths.
"""

from __future__ import annotations

import numpy as np
import pytest
from scipy import stats

from fdars import alignment as al
from fdars import conformal, tolerance

# ---------------------------------------------------------------------------
# Band exceedance regions
# ---------------------------------------------------------------------------


def reference_regions(y, t, lower, upper):
    """Independent exact regions of a piecewise-linear curve outside a
    piecewise-linear band (one side at a time, merged per side)."""
    out = []
    half = (upper - lower) / 2.0
    for side, excess in (("above", y - upper), ("below", lower - y)):
        j, m = 0, len(t)
        while j < m:
            if excess[j] <= 0:
                j += 1
                continue
            s = j
            while j + 1 < m and excess[j + 1] > 0:
                j += 1
            e = j
            start = t[0] if s == 0 else t[s - 1] + (t[s] - t[s - 1]) * (-excess[s - 1]) / (excess[s] - excess[s - 1])
            end = t[-1] if e == m - 1 else t[e] + (t[e + 1] - t[e]) * excess[e] / (excess[e] - excess[e + 1])
            # exact integral of the positive part of the piecewise-linear excess
            area = 0.0
            if s > 0:
                area += 0.5 * (t[s] - start) * excess[s]
            for k in range(s, e):
                area += 0.5 * (t[k + 1] - t[k]) * (excess[k] + excess[k + 1])
            if e < m - 1:
                area += 0.5 * (end - t[e]) * excess[e]
            k = s + int(np.argmax(excess[s : e + 1]))
            out.append(
                dict(
                    side=side,
                    start=start,
                    end=end,
                    duration=end - start,
                    start_idx=s,
                    end_idx=e,
                    max_deviation=excess[k],
                    max_deviation_t=t[k],
                    max_deviation_bandwidths=np.max(excess[s : e + 1] / half[s : e + 1]),
                    area=area,
                )
            )
            j += 1
    return sorted(out, key=lambda r: r["start"])


class TestBandExceedanceRegions:

    def test_triangle_dip_known_answer(self):
        t = np.arange(5.0)
        res = tolerance.band_exceedance_regions(
            np.array([[0.0, 0.0, -3.0, 0.0, 0.0]]), t, -np.ones(5), np.ones(5)
        )
        assert res["n_flagged"] == 1 and res["n_with_regions"] == 1
        c = res["curves"][0]
        assert c["flagged"] and c["any_exceedance"]
        (r,) = c["regions"]
        assert r["side"] == "below"
        # crossings of y = -1 on 0 -> -3 and -3 -> 0
        assert r["start"] == pytest.approx(4 / 3, abs=1e-12)
        assert r["end"] == pytest.approx(8 / 3, abs=1e-12)
        assert r["duration"] == pytest.approx(4 / 3, abs=1e-12)
        assert (r["start_idx"], r["end_idx"]) == (2, 2)
        assert r["max_deviation"] == pytest.approx(2.0) and r["max_deviation_t"] == 2.0
        assert r["max_deviation_bandwidths"] == pytest.approx(2.0)  # half-width 1
        assert r["area"] == pytest.approx(0.5 * (4 / 3) * 2.0, abs=1e-12)
        assert c["total_time_outside"] == pytest.approx(4 / 3)
        assert c["total_area"] == pytest.approx(4 / 3)
        assert c["max_deviation"] == pytest.approx(2.0)

    def test_matches_independent_exact_computation(self):
        rng = np.random.default_rng(3)
        m = 40
        t = np.sort(rng.uniform(0, 3, m))
        t[0], t[-1] = 0.0, 3.0
        center = np.sin(2 * t)
        half = 0.4 + 0.3 * np.cos(t) ** 2  # non-constant band
        lower, upper = center - half, center + half
        data = center + 0.6 * rng.standard_normal((6, m))
        res = tolerance.band_exceedance_regions(data, t, lower, upper)
        n_flagged = 0
        for i, c in enumerate(res["curves"]):
            want = reference_regions(data[i], t, lower, upper)
            assert len(c["regions"]) == len(want)
            for got, w in zip(c["regions"], want):
                assert got["side"] == w["side"]
                assert (got["start_idx"], got["end_idx"]) == (w["start_idx"], w["end_idx"])
                for key in ("start", "end", "duration", "max_deviation", "max_deviation_t",
                            "max_deviation_bandwidths", "area"):
                    assert got[key] == pytest.approx(w[key], rel=1e-10, abs=1e-12), key
            outside = np.any((data[i] > upper) | (data[i] < lower))
            assert c["flagged"] == outside
            n_flagged += outside
            assert c["total_area"] == pytest.approx(sum(w["area"] for w in want), abs=1e-12)
            assert c["total_time_outside"] == pytest.approx(sum(w["duration"] for w in want), abs=1e-12)
        assert res["n_flagged"] == n_flagged
        assert n_flagged >= 4  # the sample has regions to compare

    def test_whole_band_crossing_gives_two_adjacent_regions(self):
        t = np.array([0.0, 1.0])
        res = tolerance.band_exceedance_regions(np.array([[3.0, -3.0]]), t, -np.ones(2), np.ones(2))
        r = res["curves"][0]["regions"]
        assert [x["side"] for x in r] == ["above", "below"]
        assert r[0]["start"] == 0.0 and r[0]["end"] == pytest.approx(1 / 3)
        assert r[1]["start"] == pytest.approx(2 / 3) and r[1]["end"] == 1.0

    def test_min_duration_filters_regions_not_flag(self):
        t = np.arange(7.0)
        y = np.array([[0.0, 2.0, 0.0, 0.0, 3.0, 3.0, 0.0]])  # spikes lasting 1.0 and 7/3
        full = tolerance.band_exceedance_regions(y, t, -np.ones(7), np.ones(7))["curves"][0]
        assert [r["duration"] for r in full["regions"]] == pytest.approx([1.0, 7 / 3])  # crossings 3 + 1/3 and 5 + 2/3
        f = tolerance.band_exceedance_regions(y, t, -np.ones(7), np.ones(7), min_duration=1.5)
        c = f["curves"][0]
        assert c["flagged"] and len(c["regions"]) == 1 and c["regions"][0]["start_idx"] == 4
        assert c["total_area"] == pytest.approx(full["regions"][1]["area"])
        g = tolerance.band_exceedance_regions(y, t, -np.ones(7), np.ones(7), min_duration=10.0)
        assert g["n_flagged"] == 1 and g["n_with_regions"] == 0
        assert not g["curves"][0]["any_exceedance"] and g["curves"][0]["max_deviation"] == 0.0

    def test_value_equal_to_limit_is_inside(self):
        t = np.arange(3.0)
        res = tolerance.band_exceedance_regions(np.array([[0.0, 1.0, 0.0]]), t, -np.ones(3), np.ones(3))
        assert not res["curves"][0]["flagged"] and res["curves"][0]["regions"] == []

    def test_conformal_band_flag_is_sup_norm_decision(self):
        rng = np.random.default_rng(0)
        t = np.linspace(0, 1, 30)
        data = np.sin(2 * np.pi * t) + 0.3 * rng.standard_normal((60, 30))
        band = tolerance.conformal_prediction_band(data[:40], coverage=0.8)
        res = tolerance.band_exceedance_regions(data[40:], t, band["lower"], band["upper"])
        for c, y in zip(res["curves"], data[40:]):
            assert c["flagged"] == bool(np.any((y > band["upper"]) | (y < band["lower"])))

    def test_errors(self):
        t = np.arange(4.0)
        y = np.zeros((1, 4))
        lo, up = -np.ones(4), np.ones(4)
        with pytest.raises(ValueError):
            tolerance.band_exceedance_regions(y, t, lo[:3], up)
        with pytest.raises(ValueError):
            tolerance.band_exceedance_regions(y, t, up, lo)  # lower > upper
        with pytest.raises(ValueError):
            tolerance.band_exceedance_regions(y, t[::-1].copy(), lo, up)
        with pytest.raises(ValueError):
            tolerance.band_exceedance_regions(np.array([[0.0, np.nan, 0.0, 0.0]]), t, lo, up)
        with pytest.raises(ValueError):
            tolerance.band_exceedance_regions(y, t, lo, up, min_duration=-1.0)


@pytest.fixture(scope="module")
def setup():
    t = np.linspace(0, 1, 30)
    rng = np.random.default_rng(1)

    def curves(k):
        a = 1 + 0.1 * rng.standard_normal(k)
        s = 0.03 * rng.standard_normal(k)
        return np.array([a[i] * np.exp(-((t - 0.5 - s[i]) ** 2) / 0.02) for i in range(k)])

    cal = curves(25)
    test = curves(5)
    test[0] += 1.5 * np.exp(-((t - 0.2) ** 2) / 0.002)  # extra bump: anomalous
    band = tolerance.conformal_prediction_band(cal, coverage=0.9)
    return t, cal, test, band


class TestConformalAnomalyExceedance:

    def test_default_has_no_exceedance(self, setup):
        t, cal, test, _ = setup
        r = tolerance.elastic_conformal_anomaly(cal, test, t)
        assert r["exceedance"] is None

    def test_flag_is_elastic_flag_and_regions_from_band(self, setup):
        t, cal, test, band = setup
        base = tolerance.elastic_conformal_anomaly(cal, test, t)
        r = tolerance.elastic_conformal_anomaly(
            cal, test, t, band_lower=band["lower"], band_upper=band["upper"], min_duration=0.01
        )
        np.testing.assert_array_equal(r["flags"], base["flags"])
        np.testing.assert_array_equal(r["p_values"], base["p_values"])
        e = r["exceedance"]
        assert [c["flagged"] for c in e["curves"]] == list(base["flags"])
        assert e["n_flagged"] == int(base["flags"].sum())
        assert base["flags"][0]
        generic = tolerance.band_exceedance_regions(test, t, band["lower"], band["upper"], min_duration=0.01)
        for c, g in zip(e["curves"], generic["curves"]):
            assert c["regions"] == g["regions"]
        assert e["n_with_regions"] == generic["n_with_regions"]
        # the planted bump at t = 0.2 is localised above the band
        assert any(reg["side"] == "above" and reg["start"] <= 0.2 <= reg["end"] for reg in e["curves"][0]["regions"])

    def test_errors(self, setup):
        t, cal, test, band = setup
        with pytest.raises(ValueError, match="together"):
            tolerance.elastic_conformal_anomaly(cal, test, t, band_lower=band["lower"])
        with pytest.raises(ValueError, match="min_duration"):
            tolerance.elastic_conformal_anomaly(cal, test, t, min_duration=0.1)
        with pytest.raises(ValueError):
            tolerance.elastic_conformal_anomaly(cal, test, t, band_lower=band["upper"] + 1, band_upper=band["upper"])


# ---------------------------------------------------------------------------
# Multivariate normal tolerance factor
# ---------------------------------------------------------------------------

METHODS = ["am", "gm", "hm", "mhm", "v11", "hm_v11"]
# tolerance 3.0.0 mvtol.region(matrix(0, n, p), alpha, c(0.5, P), method = m)[2, 1]
# (golden values quoted in fdars-core 0.49.1 tolerance/elastic_pca_region_tests.rs)
R_GOLDEN = {
    (12, 4, 0.05, 0.99): [21.171210206930159, 29.238557680375013, 41.005950839944703,
                          46.869848519066515, 57.694910307252364, 50.64908452107931],
    (30, 2, 0.1, 0.9): [6.17457185581664, 6.427479312040262, 6.7012743698660069,
                        6.75493900392018, 7.2858997427443652, 6.9091781998946651],
    (50, 3, 0.05, 0.95): [9.7651726655856947, 10.158320436423374, 10.559211838977271,
                          10.633358100531666, 12.10306422522973, 11.075407653082257],
}


class TestMvnormToleranceFactor:

    @pytest.mark.parametrize("case", list(R_GOLDEN))
    def test_closed_forms_match_r(self, case):
        n, p, alpha, cov = case
        for method, want in zip(METHODS, R_GOLDEN[case]):
            k = tolerance.mvnorm_tolerance_factor(n, p, alpha, cov, method=method)
            assert k == pytest.approx(want, rel=1e-9), method

    @pytest.mark.parametrize("case", list(R_GOLDEN))
    def test_closed_forms_match_scipy_formulas(self, case):
        n, p, alpha, P = case
        nc = stats.ncx2.ppf(P, p, p / n)
        am = p * (n - 1) * nc / stats.chi2.ppf(alpha, (n - 1) * p)
        v11 = (n - 1) * nc / stats.chi2.ppf(alpha, n - p)
        hm = p * (n - 1) * nc / stats.chi2.ppf(alpha, (n - 1) * p - p * (p + 1) + 2)
        assert tolerance.mvnorm_tolerance_factor(n, p, alpha, P, method="am") == pytest.approx(am, rel=1e-7)
        assert tolerance.mvnorm_tolerance_factor(n, p, alpha, P, method="v11") == pytest.approx(v11, rel=1e-7)
        assert tolerance.mvnorm_tolerance_factor(n, p, alpha, P, method="hm") == pytest.approx(hm, rel=1e-7)

    def test_km_in_distribution(self):
        # R mean over 20 seeds at B = 1e5 is 67.05 (sd 0.28) for (12, 4, 0.05, 0.99)
        k = tolerance.mvnorm_tolerance_factor(12, 4)
        assert abs(k - 67.05043882575302) < 6 * 0.27921266332899825
        # deterministic for a fixed seed, different across seeds
        assert tolerance.mvnorm_tolerance_factor(12, 4, n_mc=2000, seed=3) == tolerance.mvnorm_tolerance_factor(
            12, 4, n_mc=2000, seed=3
        )
        assert tolerance.mvnorm_tolerance_factor(12, 4, n_mc=2000, seed=3) != tolerance.mvnorm_tolerance_factor(
            12, 4, n_mc=2000, seed=4
        )
        # exceeds the known-parameter chi-square quantile, approaches it as n grows
        chi = stats.chi2.ppf(0.99, 4)
        k_big = tolerance.mvnorm_tolerance_factor(5000, 4, n_mc=4000)
        assert k > chi and chi < k_big < 1.05 * chi

    def test_errors(self):
        with pytest.raises(ValueError):
            tolerance.mvnorm_tolerance_factor(4, 4)  # n <= p
        with pytest.raises(ValueError):
            tolerance.mvnorm_tolerance_factor(10, 0)
        with pytest.raises(ValueError):
            tolerance.mvnorm_tolerance_factor(10, 2, alpha=0.0)
        with pytest.raises(ValueError):
            tolerance.mvnorm_tolerance_factor(10, 2, coverage=1.0)
        with pytest.raises(ValueError):
            tolerance.mvnorm_tolerance_factor(10, 2, n_mc=1)
        with pytest.raises(ValueError):
            tolerance.mvnorm_tolerance_factor(6, 4, method="mhm")
        with pytest.raises(ValueError, match="method"):
            tolerance.mvnorm_tolerance_factor(10, 2, method="KM")


# ---------------------------------------------------------------------------
# Elastic PCA (pcaTB) tolerance region
# ---------------------------------------------------------------------------

M_E = 41
T_E = np.linspace(0, 1, M_E)


def bump_curves(k, seed):
    rng = np.random.default_rng(seed)
    a = 1 + 0.15 * rng.standard_normal(k)
    s = 0.03 * rng.standard_normal(k)
    return np.array([a[i] * np.exp(-((T_E - 0.5 - s[i]) ** 2) / 0.02) for i in range(k)])


@pytest.fixture(scope="module")
def region():
    data = bump_curves(30, 1)
    return data, tolerance.elastic_pca_tolerance_region(data, T_E, ncomp=3, n_mc=5000)


class TestElasticPcaToleranceRegion:

    def test_fields(self, region):
        data, r = region
        assert isinstance(r["model"], tolerance.PyElasticPcaToleranceRegion)
        assert r["ncomp"] == 3 and r["scores"].shape == (30, 3)
        assert r["vert_component"].shape == (3, M_E + 1) and r["horiz_component"].shape == (3, M_E)
        assert r["augmentation_index"] == 19  # R round(41/2) = 20, 1-based
        assert r["method"] == "km" and r["alpha"] == 0.05 and r["coverage"] == 0.99
        # score covariance is diag(eigenvalues), score mean ~ 0
        np.testing.assert_allclose(r["score_cov"], np.diag(r["eigenvalues"]), atol=1e-9 * r["eigenvalues"][0])
        np.testing.assert_allclose(r["score_cov"], np.cov(r["scores"].T), rtol=1e-10, atol=1e-14)
        np.testing.assert_allclose(r["score_cov_inv"] @ r["score_cov"], np.eye(3), atol=1e-9)
        assert np.abs(r["score_mean"]).max() < 1e-8
        # same n, p, alpha, coverage, n_mc, seed -> same factor
        assert r["tolerance_factor"] == tolerance.mvnorm_tolerance_factor(30, 3, n_mc=5000)
        d = r["model"].to_dict()
        assert set(d) == set(r) - {"model"}
        np.testing.assert_array_equal(d["scores"], r["scores"])

    def test_training_curves_contained_and_mahalanobis(self, region):
        data, r = region
        mod = r["model"]
        k = r["tolerance_factor"]
        d2 = r["training_mahalanobis_sq"]
        centred = r["scores"] - r["score_mean"]
        np.testing.assert_allclose(d2, np.einsum("ij,jk,ik->i", centred, r["score_cov_inv"], centred), rtol=1e-10)
        # Mahalanobis^2 of the n training scores sums to p (n - 1)
        assert d2.sum() == pytest.approx(3 * 29, rel=1e-9)
        assert np.mean(d2 <= k) >= 0.99
        for s, want in zip(r["scores"], d2):
            assert mod.mahalanobis_sq(s) == pytest.approx(want, rel=1e-12)
            assert mod.contains_scores(s) == (want <= k)

    def test_new_in_distribution_curves_mostly_contained(self, region):
        _, r = region
        mod = r["model"]
        new = bump_curves(100, 2)
        inside = mod.contains_curves(new)
        assert inside.dtype == bool and inside.mean() >= 0.9
        scores = mod.project(new)
        d2 = np.array([mod.mahalanobis_sq(s) for s in scores])
        np.testing.assert_array_equal(inside, d2 <= mod.tolerance_factor)

    def test_far_outlier_not_contained(self, region):
        _, r = region
        mod = r["model"]
        out = 3.0 * np.exp(-((T_E - 0.2) ** 2) / 0.005)[None, :]
        assert not mod.contains_curves(out)[0]
        assert mod.mahalanobis_sq(mod.project(out)[0]) > mod.tolerance_factor

    def test_from_karcher_round_trip(self, region):
        data, r = region
        k = al.karcher_mean_with_config(data, T_E)  # same Karcher defaults
        r2 = tolerance.elastic_pca_tolerance_region_from_karcher(k, T_E, ncomp=3, n_mc=5000)
        np.testing.assert_array_equal(r2["scores"], r["scores"])
        assert r2["tolerance_factor"] == r["tolerance_factor"]
        np.testing.assert_array_equal(r2["template"], k["mean"])
        # project_aligned on the training alignment reproduces the training scores
        np.testing.assert_allclose(
            r["model"].project_aligned(k["aligned_data"], k["gammas"]), r["scores"], atol=1e-10
        )
        # an explicit balance weight is used as given
        r3 = tolerance.elastic_pca_tolerance_region_from_karcher(k, T_E, ncomp=3, n_mc=5000, balance_c=1.0)
        assert r3["balance_c"] == 1.0

    def test_closed_form_method(self, region):
        data, _ = region
        r = tolerance.elastic_pca_tolerance_region(data, T_E, ncomp=3, method="am")
        assert r["method"] == "am"
        assert r["tolerance_factor"] == pytest.approx(tolerance.mvnorm_tolerance_factor(30, 3, method="am"))

    def test_errors(self, region):
        data, r = region
        with pytest.raises(ValueError):
            tolerance.elastic_pca_tolerance_region(data[:2], T_E, n_mc=100)
        with pytest.raises(ValueError):
            tolerance.elastic_pca_tolerance_region(data, T_E, ncomp=0, n_mc=100)
        with pytest.raises(ValueError, match="method"):
            tolerance.elastic_pca_tolerance_region(data, T_E, method="xx", n_mc=100)
        with pytest.raises(ValueError):
            tolerance.elastic_pca_tolerance_region(data, T_E, augmentation_index=M_E, n_mc=100)
        with pytest.raises(ValueError):
            tolerance.elastic_pca_tolerance_region(data, T_E, balance_c=-1.0, n_mc=100)
        with pytest.raises(ValueError, match="warp_optim"):
            tolerance.elastic_pca_tolerance_region(data, T_E, n_mc=100, warp_optim={"bogus": 1})
        with pytest.raises(ValueError, match="gammas"):
            tolerance.elastic_pca_tolerance_region_from_karcher({"mean": T_E, "aligned_data": data}, T_E)
        with pytest.raises(ValueError):
            tolerance.elastic_pca_tolerance_region_from_karcher(
                {"mean": T_E, "aligned_data": data, "gammas": data[:, :-1]}, T_E, n_mc=100
            )
        with pytest.raises(ValueError):
            r["model"].mahalanobis_sq(np.zeros(2))
        with pytest.raises(ValueError):
            r["model"].contains_curves(data[:, :-1])


# ---------------------------------------------------------------------------
# Partial conformal: band scales, missing references, exceedance regions
# ---------------------------------------------------------------------------

M_P = 31
T_P = np.linspace(0.0, 1.0, M_P)


def partial_curves(n, seed):
    rng = np.random.default_rng(seed)
    return np.array(
        [
            (0.8 + 0.4 * rng.random()) * np.exp(-((T_P - 0.5 - 0.08 * (rng.random() - 0.5)) ** 2) / 0.02)
            + 0.02 * rng.standard_normal(M_P)
            for _ in range(n)
        ]
    )


def aligned_target(model, curve):
    return al.elastic_align_pair(model.template, curve, T_P)["f_aligned"]


class TestPartialConformal049:

    @pytest.mark.parametrize("scale", ["training_residual_sd", "tuning_residual_sd"])
    def test_residual_sd_bands_valid_with_coverage(self, scale):
        alpha = 0.2
        hits = []
        for seed in range(5):
            data = partial_curves(50, seed)
            fit, test = data[:40], data[40:]
            kw = {"tuning_fraction": 0.3} if scale == "tuning_residual_sd" else {}
            model = conformal.partial_conformal_fit(
                fit, T_P, alpha=alpha, seed=seed, band="simultaneous", band_scale=scale, **kw
            )
            for curve in test:
                p = conformal.partial_conformal_predict(model, curve[:15])
                lo, up = p["amplitude_lower"], p["amplitude_upper"]
                assert np.all(np.isfinite(lo)) and np.all(lo <= p["amplitude_center"] + 1e-12)
                assert np.all(p["amplitude_center"] <= up + 1e-12)
                assert p["amplitude_radius"] is not None and p["amplitude_radius"] > 0
                y = aligned_target(model, curve)
                hits.append(np.all((y >= lo - 1e-9) & (y <= up + 1e-9)))
        assert np.mean(hits) >= 1 - alpha - 0.15

    def test_residual_scale_changes_band_shape(self):
        data = partial_curves(40, 0)
        const = conformal.partial_conformal_fit(data, T_P, alpha=0.2, band="simultaneous")
        res = conformal.partial_conformal_fit(
            data, T_P, alpha=0.2, band="simultaneous", band_scale="training_residual_sd"
        )
        a = conformal.partial_conformal_predict(const, data[0][:15])
        b = conformal.partial_conformal_predict(res, data[0][:15])
        np.testing.assert_allclose(a["amplitude_center"], b["amplitude_center"])
        wa = a["amplitude_upper"] - a["amplitude_lower"]
        wb = b["amplitude_upper"] - b["amplitude_lower"]
        assert np.ptp(wa) < 1e-9 and np.ptp(wb) > 1e-3  # constant vs modulated width

    def test_residual_scale_requirements(self):
        data = partial_curves(40, 0)
        tmpl = data[:20].mean(axis=0)
        m = conformal.partial_conformal_fit_with_template(
            data[20:], T_P, tmpl, alpha=0.2, band="simultaneous", band_scale="training_residual_sd"
        )
        with pytest.raises(ValueError):
            conformal.partial_conformal_predict(m, data[0][:15])
        m2 = conformal.partial_conformal_fit(data, T_P, alpha=0.2, band="simultaneous", band_scale="tuning_residual_sd")
        with pytest.raises(ValueError):  # no tuning split
            conformal.partial_conformal_predict(m2, data[0][:15])
        with pytest.raises(ValueError, match="band_scale"):
            conformal.partial_conformal_fit(data, T_P, band_scale="residual_sd")

    def test_training_fields(self):
        data = partial_curves(30, 0)
        model = conformal.partial_conformal_fit(data, T_P, alpha=0.2)
        np.testing.assert_array_equal(model.training_data, data[model.training_indices])
        assert model.training_aligned.shape == (len(model.training_indices), M_P)
        tm = conformal.partial_conformal_fit_with_template(data, T_P, data.mean(axis=0), alpha=0.2)
        assert tm.training_data.shape == (0, M_P) and tm.training_aligned.shape == (0, M_P)

    def test_observed_support_bit_identical_on_complete_data(self):
        data = partial_curves(40, 0)
        a = conformal.partial_conformal_fit(data, T_P, alpha=0.2)
        b = conformal.partial_conformal_fit(data, T_P, alpha=0.2, reference_missing="observed_support")
        np.testing.assert_array_equal(a.template, b.template)
        np.testing.assert_array_equal(a.calibration_aligned, b.calibration_aligned)
        for n_obs in (10, 15, M_P):
            pa = conformal.partial_conformal_predict(a, data[0][:n_obs])
            pb = conformal.partial_conformal_predict(b, data[0][:n_obs])
            for k in ("amplitude_lower", "amplitude_upper", "amplitude_center", "phase_center", "weights",
                      "phase_lower", "phase_upper"):
                np.testing.assert_array_equal(pa[k], pb[k])
            assert pa["n_calibration_used"] == pb["n_calibration_used"] == len(a.calibration_indices)

    def test_nan_rejected_by_default_and_accepted_with_observed_support(self):
        data = partial_curves(40, 0)
        masked = data.copy()
        masked[::3, 20:26] = np.nan
        with pytest.raises(ValueError, match="non-finite"):
            conformal.partial_conformal_fit(masked, T_P, alpha=0.2)
        with pytest.raises(ValueError):
            conformal.partial_conformal_fit_with_template(masked, T_P, data.mean(axis=0), alpha=0.2)
        model = conformal.partial_conformal_fit(masked, T_P, alpha=0.2, reference_missing="observed_support")
        n_cal = len(model.calibration_indices)
        assert np.isnan(model.calibration_data).any()
        assert not np.isnan(model.training_data).any()  # linearly completed
        # prefix 0..14 is observed by every reference curve -> all calibration curves used
        p = conformal.partial_conformal_predict(model, data[0][:15])
        assert p["n_calibration_used"] == n_cal
        assert np.all(np.isfinite(p["amplitude_lower"])) and np.all(np.isfinite(p["amplitude_upper"]))
        # a fragment inside the masked block: only fully observed calibration curves enter
        q = conformal.partial_conformal_predict_observed(
            model, data[0][18:28], observation="fragments", fragments=np.array([[18, 27]])
        )
        observed = ~np.isnan(model.calibration_data[:, 18:28]).any(axis=1)
        assert q["n_calibration_used"] == observed.sum() < n_cal
        np.testing.assert_array_equal(q["weights"] > 0, observed)
        assert q["weights"].sum() == pytest.approx(1.0)

    def test_min_reference_observed(self):
        data = partial_curves(40, 0)
        masked = data.copy()
        masked[::3, 20:26] = np.nan  # 25 of 31 observed
        conformal.partial_conformal_fit(
            masked, T_P, alpha=0.2, reference_missing="observed_support", min_reference_observed=0.8
        )
        with pytest.raises(ValueError, match="min_reference_observed"):
            conformal.partial_conformal_fit(
                masked, T_P, alpha=0.2, reference_missing="observed_support", min_reference_observed=0.9
            )
        with pytest.raises(ValueError):
            conformal.partial_conformal_fit(
                data, T_P, reference_missing="observed_support", min_reference_observed=0.0
            )
        with pytest.raises(ValueError, match="reference_missing"):
            conformal.partial_conformal_fit(data, T_P, reference_missing="ignore")

    def test_prediction_exceedance_regions(self):
        data = partial_curves(40, 0)
        model = conformal.partial_conformal_fit(data, T_P, alpha=0.2, band="simultaneous")
        curve = partial_curves(1, 77)[0]
        p = conformal.partial_conformal_predict(model, curve)
        pred = p["prediction"]
        lo, up = p["amplitude_lower"], p["amplitude_upper"]
        y = p["amplitude_center"].copy()
        y[20] = up[20] + 1.0
        e = pred.exceedance_regions(np.vstack([y, p["amplitude_center"]]), T_P)
        c0, c1 = e["curves"]
        assert c0["flagged"] and not c1["flagged"] and e["n_flagged"] == 1
        (r,) = c0["regions"]
        assert r["side"] == "above" and r["start"] < T_P[20] < r["end"]
        assert r["max_deviation"] == pytest.approx(1.0) and r["max_deviation_t"] == T_P[20]
        # identical to the generic function on the prediction's band
        g = tolerance.band_exceedance_regions(np.vstack([y, p["amplitude_center"]]), T_P, lo, up)
        assert e == g
        # realised aligned target: flag is the simultaneous band decision
        target = p["full_registration"]["f_aligned"]
        f = pred.exceedance_regions(target[None, :], T_P, min_duration=0.05)
        assert f["curves"][0]["flagged"] == bool(np.any((target > up) | (target < lo)))
        with pytest.raises(ValueError):
            pred.exceedance_regions(y[None, :-1], T_P)
