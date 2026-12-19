"""fdars-core 0.49: SPM local residual (sup / scan-window) statistics (GH #101).

Correctness checks: the embedded SPE / T² chart and monitoring results are
bit-identical to ``spm_phase1`` / ``spm_monitor``; the stated false-alarm
rate is the conformal order-statistic rate; the standardised residuals,
sup and per-width scan statistics recomputed independently from the chart
fields; on a fixed-seed simulation the scan statistic detects short planted
dips (2 sigma over 5 of 100 grid points) far more often than the SPE chart
and localises them, while clean curves alarm at roughly the stated rate;
one-sided directions; and the ValueError paths.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fdars import spm

M = 100
T = np.linspace(0.0, 1.0, M)
BASIS = np.array([np.sin(2 * np.pi * T), np.cos(2 * np.pi * T), np.sin(4 * np.pi * T)])
NOISE = 0.2


def simulate(n, seed):
    rng = np.random.default_rng(seed)
    scores = rng.standard_normal((n, 3)) * np.array([1.0, 0.5, 0.25])
    return scores @ BASIS + NOISE * rng.standard_normal((n, M))


@pytest.fixture(scope="module")
def phase1():
    data = simulate(200, 7)
    return data, spm.spm_local_phase1(data, T, ncomp=3)


@pytest.fixture(scope="module")
def clean():
    return simulate(400, 8)


SPM_KEYS = ["t2", "spe", "t2_limit", "spe_limit", "mean", "loadings", "weights", "eigenvalues"]


class TestPhase1:

    def test_embedded_chart_bit_identical_to_spm_phase1(self, phase1):
        data, ph = phase1
        ref = spm.spm_phase1(data, T, ncomp=3)
        for k in SPM_KEYS:
            np.testing.assert_array_equal(np.asarray(ph[k]), np.asarray(ref[k]), err_msg=k)

    def test_limits_and_rates(self, phase1):
        data, ph = phase1
        assert isinstance(ph["chart"], spm.PyLocalResidualChart)
        np.testing.assert_array_equal(ph["widths"], [1, 2, 4, 8, 16])  # 1, 2, 4, ... <= m // 4
        assert ph["direction"] == "two_sided" and ph["local_alpha"] == 0.05
        n_cal = len(ph["sup_phase1"])
        assert n_cal == 100 and ph["scan_by_width_phase1"].shape == (n_cal, 5)
        k = math.ceil((n_cal + 1) * (1 - 0.05))
        assert ph["false_alarm_rate"] == pytest.approx((n_cal + 1 - k) / (n_cal + 1))
        assert ph["false_alarm_rate"] <= 0.05 and ph["arl0"] == pytest.approx(1 / ph["false_alarm_rate"])
        # conformal order statistic of the leave-one-out calibration statistics
        assert ph["sup_limit"] == np.sort(ph["sup_phase1"])[k - 1]
        assert ph["scan_limit"] == np.sort(ph["scan_phase1"])[k - 1]
        np.testing.assert_allclose(ph["scan_width_mean"], ph["scan_by_width_phase1"].mean(axis=0), rtol=1e-12)
        np.testing.assert_allclose(ph["scan_width_sd"], ph["scan_by_width_phase1"].std(axis=0, ddof=1), rtol=1e-12)
        chart = ph["chart"]
        assert chart.sup_limit == ph["sup_limit"] and chart.scan_limit == ph["scan_limit"]
        np.testing.assert_array_equal(chart.widths, ph["widths"])
        d = chart.to_dict()
        assert set(d) == set(ph) - {"chart"}

    def test_custom_widths_sorted_and_deduplicated(self, phase1):
        data, _ = phase1
        ph = spm.spm_local_phase1(data, T, ncomp=3, widths=[5, 1, 5, 3])
        np.testing.assert_array_equal(ph["widths"], [1, 3, 5])


class TestMonitor:

    def test_embedded_monitoring_bit_identical_to_spm_monitor(self, phase1, clean):
        _, ph = phase1
        r = spm.spm_local_monitor(ph["chart"], clean, T)
        ref = spm.spm_monitor(
            ph["mean"], ph["loadings"], ph["weights"], ph["eigenvalues"], ph["t2_limit"], ph["spe_limit"], clean, T
        )
        for k in ("t2", "spe", "t2_alarm", "spe_alarm"):
            np.testing.assert_array_equal(r[k], ref[k], err_msg=k)
        assert r["scores"].shape == (400, 3)

    def test_statistics_recomputed_from_chart_fields(self, phase1, clean):
        _, ph = phase1
        new = clean[:20]
        r = spm.spm_local_monitor(ph["chart"], new, T)
        # FPCA reconstruction residual, standardised pointwise
        centred = new - ph["mean"]
        scores = r["scores"]
        recon = scores @ ph["loadings"].T
        z = (centred - recon - ph["residual_mean"]) / ph["residual_sd"]
        np.testing.assert_allclose(r["standardized_residuals"], z, atol=1e-8)
        z = r["standardized_residuals"]
        np.testing.assert_allclose(r["sup_stat"], np.abs(z).max(axis=1), rtol=1e-12)
        np.testing.assert_array_equal(r["sup_argmax"], np.abs(z).argmax(axis=1))
        for j, w in enumerate(ph["widths"]):
            sums = np.array([np.convolve(row, np.ones(w), "valid") for row in z])
            np.testing.assert_allclose(r["scan_by_width"][:, j], np.abs(sums).max(axis=1) / np.sqrt(w), rtol=1e-9)
        u = (r["scan_by_width"] - ph["scan_width_mean"]) / ph["scan_width_sd"]
        np.testing.assert_allclose(r["scan_stat"], u.max(axis=1), rtol=1e-12)
        np.testing.assert_array_equal(r["scan_width"], np.asarray(ph["widths"])[u.argmax(axis=1)])
        np.testing.assert_array_equal(r["scan_end"] - r["scan_start"] + 1, r["scan_width"])
        np.testing.assert_array_equal(r["sup_alarm"], r["sup_stat"] > ph["sup_limit"])
        np.testing.assert_array_equal(r["scan_alarm"], r["scan_stat"] > ph["scan_limit"])

    def test_clean_curves_alarm_at_stated_rate(self, phase1, clean):
        _, ph = phase1
        r = spm.spm_local_monitor(ph["chart"], clean, T)
        rate = ph["false_alarm_rate"]
        se = math.sqrt(rate * (1 - rate) / len(clean))
        assert abs(r["scan_alarm"].mean() - rate) < 4 * se + 0.02
        assert abs(r["sup_alarm"].mean() - rate) < 4 * se + 0.04

    def test_scan_detects_short_dip_that_spe_misses(self, phase1, clean):
        _, ph = phase1
        dip = clean.copy()
        dip[:, 40:45] -= 2 * NOISE  # 2 sigma over 5 of 100 grid points
        r = spm.spm_local_monitor(ph["chart"], dip, T)
        scan_power, spe_power = r["scan_alarm"].mean(), r["spe_alarm"].mean()
        assert scan_power > 0.45 and scan_power > spe_power + 0.15
        # a concrete curve: missed by SPE, caught by the scan statistic
        caught = np.flatnonzero(r["scan_alarm"] & ~r["spe_alarm"])
        assert len(caught) >= 0.1 * len(dip)
        i = caught[0]
        assert r["scan_stat"][i] > r["scan_limit"] and r["spe"][i] <= ph["spe_limit"]
        # alarmed windows overlap the planted dip
        hit = r["scan_alarm"]
        overlap = (r["scan_start"][hit] <= 44) & (r["scan_end"][hit] >= 40)
        assert overlap.mean() > 0.9

    def test_one_sided_directions(self, phase1, clean):
        data, _ = phase1
        lower = spm.spm_local_phase1(data, T, ncomp=3, direction="dips")
        upper = spm.spm_local_phase1(data, T, ncomp=3, direction="upper")
        assert lower["direction"] == "lower" and upper["direction"] == "upper"
        dip = clean[:100].copy()
        dip[:, 40:45] -= 3 * NOISE
        rl = spm.spm_local_monitor(lower["chart"], dip, T)
        ru = spm.spm_local_monitor(upper["chart"], dip, T)
        # spikes-only chart: the dip itself is invisible; the few alarms come from
        # the positive residual the FPCA projection of the dip leaves elsewhere
        assert rl["scan_alarm"].mean() > 0.9 and ru["scan_alarm"].mean() < 0.3
        hit = rl["scan_alarm"]
        assert np.mean((rl["scan_start"][hit] <= 44) & (rl["scan_end"][hit] >= 40)) > 0.95
        up_hit = ru["scan_alarm"]
        assert not np.any((ru["scan_start"][up_hit] >= 40) & (ru["scan_end"][up_hit] <= 44))
        z = rl["standardized_residuals"]
        np.testing.assert_allclose(rl["sup_stat"], (-z).max(axis=1), rtol=1e-12)


class TestErrors:

    def test_phase1_errors(self, phase1):
        data, _ = phase1
        with pytest.raises(ValueError, match="direction"):
            spm.spm_local_phase1(data, T, direction="both")
        with pytest.raises(ValueError, match="alpha"):
            spm.spm_local_phase1(data, T, local_alpha=1.0)
        with pytest.raises(ValueError, match="widths"):
            spm.spm_local_phase1(data, T, widths=[0, 2])
        with pytest.raises(ValueError, match="widths"):
            spm.spm_local_phase1(data, T, widths=[M + 1])
        bad = data.copy()
        bad[3, 5] = np.nan
        with pytest.raises(ValueError, match="non-finite"):
            spm.spm_local_phase1(bad, T)
        with pytest.raises(ValueError):  # calibration set too small for alpha
            spm.spm_local_phase1(data[:20], T, local_alpha=0.01)

    def test_monitor_errors(self, phase1, clean):
        _, ph = phase1
        with pytest.raises(ValueError):
            spm.spm_local_monitor(ph["chart"], clean[:, :-1], T)
        with pytest.raises(ValueError):
            spm.spm_local_monitor(ph["chart"], clean, T[:-1])
        bad = clean[:2].copy()
        bad[0, 0] = np.inf
        with pytest.raises(ValueError, match="non-finite"):
            spm.spm_local_monitor(ph["chart"], bad, T)
