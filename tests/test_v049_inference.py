"""Inference companions of fdars-core 0.49.0 / 0.49.1 (sipemu/fdars#88, #96,
#100, #105): ``inference.energy_test``, ``inference.permdisp``, the ``strata``
option of ``inference.permanova``, the energy / PERMDISP / strata options of
``alignment.elastic_phase_amplitude_test``, the exceedance regions of
``inference.scb_two_sample_band`` and ``init_warp`` of
``alignment.bayesian_align_group``.

Known answers are computed independently in numpy (energy statistic, PCoA
centroid distances, ANOVA F, bias-adjustment factor, exact areas of the
piecewise-linear excess); consistency checks pin defaults bit-identical to
calls without the new keyword arguments.
"""

from __future__ import annotations

import numpy as np
import pytest
from scipy import stats

from fdars import alignment as al
from fdars import inference as I

ENERGY_KEYS = {"statistic", "p_value", "pairwise", "group_sizes", "n_perm"}
PERMDISP_KEYS = {
    "statistic", "p_value", "parametric_p_value", "distances",
    "group_mean_distances", "df_between", "df_within", "n_perm",
}  # fmt: skip


def euclid(x):
    x = np.asarray(x, float)
    if x.ndim == 1:
        x = x[:, None]
    return np.sqrt(((x[:, None, :] - x[None, :, :]) ** 2).sum(-1))


def energy_numpy(d, labels):
    """Székely-Rizzo E and pairwise e(g, h) from a distance matrix (V-statistics)."""
    groups = np.unique(labels)
    idx = [np.flatnonzero(labels == g) for g in groups]
    k = len(groups)
    e = np.zeros((k, k))
    for a in range(k):
        for b in range(a + 1, k):
            ia, ib = idx[a], idx[b]
            na, nb = len(ia), len(ib)
            m_ab = d[np.ix_(ia, ib)].mean()
            m_aa = d[np.ix_(ia, ia)].mean()
            m_bb = d[np.ix_(ib, ib)].mean()
            e[a, b] = e[b, a] = na * nb / (na + nb) * (2 * m_ab - m_aa - m_bb)
    return e[np.triu_indices(k, 1)].sum(), e


def pcoa_centroid_distances(d, labels):
    """Distances to the group centroids in the PCoA embedding of ``d``, with
    negative-eigenvalue axes as imaginary axes: z^2 = real^2 - imag^2, clipped at 0."""
    n = d.shape[0]
    j = np.eye(n) - np.ones((n, n)) / n
    g = -0.5 * j @ (d**2) @ j
    lam, vec = np.linalg.eigh(g)
    keep = np.abs(lam) > np.sqrt(np.finfo(float).eps) * max(1.0, lam.max())
    lam, vec = lam[keep], vec[:, keep]
    x = vec * np.sqrt(np.abs(lam))
    sign = np.sign(lam)
    z = np.zeros(n)
    for lab in np.unique(labels):
        ii = labels == lab
        diff = x[ii] - x[ii].mean(0)
        z[ii] = np.sqrt(np.maximum(0.0, (diff**2 * sign).sum(1)))
    return z


def anova_f(z, labels):
    groups = np.unique(labels)
    grand = z.mean()
    ssb = sum((labels == g).sum() * (z[labels == g].mean() - grand) ** 2 for g in groups)
    ssw = sum(((z[labels == g] - z[labels == g].mean()) ** 2).sum() for g in groups)
    k, n = len(groups), len(z)
    return (ssb / (k - 1)) / (ssw / (n - k))


# ---------------------------------------------------------------------------
# energy_test
# ---------------------------------------------------------------------------


def test_energy_core_doc_example_two_groups():
    x = np.array([-1.0, 0.0, 1.0, -1.0, 0.0, 1.0, -4.0, 0.0, 4.0, -4.0, 0.0, 4.0])
    labels = np.repeat([0, 1], 6)
    r = I.energy_test(euclid(x), labels, n_perm=499, seed=1)
    assert set(r) == ENERGY_KEYS
    assert r["statistic"] > 0.0
    assert r["pairwise"][0, 1] == r["statistic"]  # two groups: E = e(0, 1)
    e, _ = energy_numpy(euclid(x), labels)
    assert r["statistic"] == pytest.approx(e, rel=1e-12)


def test_energy_matches_numpy_three_groups_unsorted_labels():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(13, 3))
    x[4:9] += 0.7
    labels = np.array([7, 7, 7, 7, 2, 2, 2, 2, 2, 5, 5, 5, 5])
    d = euclid(x)
    r = I.energy_test(d, labels, n_perm=99, seed=3)
    e, pairwise = energy_numpy(d, labels)  # groups in increasing label order
    assert r["statistic"] == pytest.approx(e, rel=1e-12)
    np.testing.assert_allclose(r["pairwise"], pairwise, rtol=1e-12, atol=1e-14)
    np.testing.assert_array_equal(r["group_sizes"], [5, 4, 4])
    assert r["n_perm"] == 99
    assert np.all(np.diag(r["pairwise"]) == 0.0)


def test_energy_detects_scale_difference_permanova_does_not():
    """Same mean, sd 1 vs 3: the energy test (consistent against every
    alternative for Euclidean distances) rejects, PERMANOVA (location) does not."""
    rng = np.random.default_rng(11)
    x = np.r_[rng.normal(0, 1, 40), rng.normal(0, 3, 40)]
    x[:40] -= x[:40].mean()
    x[40:] -= x[40:].mean()
    labels = np.repeat([0, 1], 40)
    d = euclid(x)
    assert I.energy_test(d, labels, n_perm=499)["p_value"] < 0.01
    assert I.permanova(d, labels, n_perm=499)["p_value"] > 0.5


def test_energy_null_and_n_perm_zero():
    rng = np.random.default_rng(2)
    d = euclid(rng.normal(size=(30, 2)))
    labels = np.repeat([0, 1, 2], 10)
    assert I.energy_test(d, labels, n_perm=499)["p_value"] > 0.05
    assert I.energy_test(d, labels, n_perm=0)["p_value"] == 1.0


def test_energy_strata_equal_to_labels_gives_p_one():
    """Strata that each hold a single group admit no relabelling: every
    permuted statistic equals the observed one, so p = 1."""
    rng = np.random.default_rng(3)
    x = np.r_[rng.normal(0, 1, 10), rng.normal(5, 1, 10)]
    labels = np.repeat([0, 1], 10)
    d = euclid(x)
    free = I.energy_test(d, labels, n_perm=199)
    blocked = I.energy_test(d, labels, strata=labels, n_perm=199)
    assert free["p_value"] < 0.01 and blocked["p_value"] == 1.0
    assert blocked["statistic"] == free["statistic"]


# ---------------------------------------------------------------------------
# permdisp
# ---------------------------------------------------------------------------


def _dispersion_data(seed=0):
    rng = np.random.default_rng(seed)
    x = np.r_[rng.normal(0, 0.5, (8, 3)), rng.normal(2, 1.5, (12, 3))]
    labels = np.repeat([3, 1], [8, 12])
    return x, labels


def test_permdisp_centroid_matches_pcoa_euclidean():
    x, labels = _dispersion_data()
    d = euclid(x)
    r = I.permdisp(d, labels, n_perm=199, seed=5)
    assert set(r) == PERMDISP_KEYS
    z_pcoa = pcoa_centroid_distances(d, labels)
    z_direct = np.array([np.linalg.norm(x[i] - x[labels == labels[i]].mean(0)) for i in range(len(x))])
    np.testing.assert_allclose(z_pcoa, z_direct, atol=1e-10)  # Euclidean: PCoA is exact
    np.testing.assert_allclose(r["distances"], z_direct, rtol=1e-9, atol=1e-12)
    np.testing.assert_allclose(
        r["group_mean_distances"], [z_direct[labels == 1].mean(), z_direct[labels == 3].mean()], rtol=1e-9
    )
    f = anova_f(z_direct, labels)
    assert r["statistic"] == pytest.approx(f, rel=1e-9)
    assert (r["df_between"], r["df_within"]) == (1, 18)
    assert r["parametric_p_value"] == pytest.approx(stats.f.sf(f, 1, 18), rel=1e-7)
    assert r["p_value"] < 0.05  # sd 0.5 vs 1.5


def test_permdisp_centroid_matches_pcoa_non_euclidean():
    """L1 distances in 4-D are not Euclidean-embeddable (negative eigenvalues);
    the centroid distances follow the real-minus-imaginary PCoA rule."""
    rng = np.random.default_rng(7)
    x = rng.normal(size=(15, 4))
    d = np.abs(x[:, None, :] - x[None, :, :]).sum(-1)
    n = d.shape[0]
    j = np.eye(n) - np.ones((n, n)) / n
    assert np.linalg.eigvalsh(-0.5 * j @ (d**2) @ j).min() < -1e-6
    labels = np.repeat([0, 1, 2], 5)
    r = I.permdisp(d, labels, n_perm=0)
    z = pcoa_centroid_distances(d, labels)
    np.testing.assert_allclose(r["distances"], z, rtol=1e-7, atol=1e-9)
    assert r["statistic"] == pytest.approx(anova_f(z, labels), rel=1e-6)
    assert r["p_value"] == 1.0 and r["n_perm"] == 0


def test_permdisp_bias_adjust_factor():
    x, labels = _dispersion_data(1)
    d = euclid(x)
    for kind in ("centroid", "median"):
        raw = I.permdisp(d, labels, n_perm=99, seed=2, kind=kind)
        adj = I.permdisp(d, labels, n_perm=99, seed=2, kind=kind, bias_adjust=True)
        n_g = np.where(labels == 3, 8, 12)
        z = raw["distances"] * np.sqrt(n_g / (n_g - 1))
        np.testing.assert_allclose(adj["distances"], z, rtol=1e-12)
        np.testing.assert_allclose(
            adj["group_mean_distances"],
            np.array(raw["group_mean_distances"]) * np.sqrt(np.array([12, 8]) / np.array([11, 7])),
            rtol=1e-12,
        )
        assert adj["statistic"] == pytest.approx(anova_f(z, labels), rel=1e-9)


def test_permdisp_median_is_ordinary_median_in_1d():
    """In 1-D the spatial median is the ordinary median (core doc example: one
    far outlier barely moves it, unlike the centroid)."""
    x = np.array([-0.2, -0.1, 0.0, 0.1, 0.2, -0.2, -0.1, 0.0, 0.1, 20.0])
    labels = np.repeat([0, 1], 5)
    med = I.permdisp(euclid(x), labels, n_perm=99, seed=1, kind="median")
    expected = np.abs(x - np.where(labels == 0, np.median(x[:5]), np.median(x[5:])))
    np.testing.assert_allclose(med["distances"], expected, atol=1e-8)
    cen = I.permdisp(euclid(x), labels, n_perm=99, seed=1)
    assert cen["distances"][9] == pytest.approx(20.0 - x[5:].mean(), rel=1e-9)


def test_permdisp_defaults_and_strata():
    x, labels = _dispersion_data(2)
    d = euclid(x)
    r = I.permdisp(d, labels)
    explicit = I.permdisp(d, labels, None, 999, 42, "centroid", False)
    assert r.keys() == explicit.keys()
    for k in r:
        np.testing.assert_array_equal(r[k], explicit[k])
    # PERMDISP permutes the residuals z_i - mean_g(z) (vegan permutest). With
    # strata = labels they only move within their group, so every permuted F
    # is 0 and the observed F > 0 is the unique largest: p = 1 / (n_perm + 1).
    blocked = I.permdisp(d, labels, strata=labels, n_perm=99)
    assert blocked["statistic"] > 0 and blocked["p_value"] == pytest.approx(1 / 100)
    np.testing.assert_array_equal(blocked["distances"], r["distances"])


@pytest.mark.parametrize(
    "kw, match",
    [
        ({"kind": "spatial"}, "kind"),
        ({"strata": np.zeros(5, dtype=int)}, "strata"),
        ({"strata": -np.ones(20, dtype=int)}, "strata"),
    ],
)
def test_permdisp_value_errors(kw, match):
    x, labels = _dispersion_data()
    with pytest.raises(ValueError, match=match):
        I.permdisp(euclid(x), labels, n_perm=9, **kw)


def test_permdisp_bias_adjust_singleton_group_and_bad_inputs():
    x = np.arange(7, dtype=float)
    labels = np.array([0, 0, 0, 1, 1, 1, 2])
    d = euclid(x)
    I.permdisp(d, labels, n_perm=9)  # fine without the adjustment
    with pytest.raises(ValueError, match="bias_adjust"):
        I.permdisp(d, labels, n_perm=9, bias_adjust=True)
    asym = d.copy()
    asym[0, 1] += 1.0
    with pytest.raises(ValueError):
        I.permdisp(asym, labels, n_perm=9)
    with pytest.raises(ValueError):
        I.permdisp(d, np.zeros(7, dtype=int), n_perm=9)
    with pytest.raises(ValueError):
        I.energy_test(asym, labels, n_perm=9)
    with pytest.raises(ValueError):
        I.energy_test(d, labels[:-1], n_perm=9)
    with pytest.raises(ValueError, match="strata"):
        I.energy_test(d, labels, strata=labels[:-1], n_perm=9)


# ---------------------------------------------------------------------------
# permanova(strata=)
# ---------------------------------------------------------------------------


def test_permanova_strata():
    x = np.array([0.0, 0.4, 1.0, 1.3, 5.0, 5.2, 6.1, 6.0])
    d = euclid(x)
    labels = np.array([0, 0, 1, 1, 0, 0, 1, 1])
    strata = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    s = I.permanova(d, labels, n_perm=99, seed=1, strata=strata)
    u = I.permanova(d, labels, n_perm=99, seed=1)
    assert u == I.permanova(d, labels, n_perm=99, seed=1, strata=None)
    for k in ("statistic", "ss_between", "ss_within", "ss_total", "r_squared", "df_between", "df_within"):
        assert s[k] == u[k]  # only the permutations differ
    assert I.permanova(d, labels, n_perm=99, seed=1, strata=labels)["p_value"] == 1.0


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_permanova_strata_removes_nuisance_shift(seed):
    """A large stratum shift inflates the within-group sum of squares; blocked
    permutations recover the within-stratum group effect that free
    permutations miss."""
    rng = np.random.default_rng(seed)
    strata = np.repeat([0, 1, 2, 3], 10)
    labels = np.tile(np.repeat([0, 1], 5), 4)
    x = 10.0 * strata + 0.6 * labels + 0.5 * rng.normal(size=40)
    d = euclid(x)
    free = I.permanova(d, labels, n_perm=999)
    blocked = I.permanova(d, labels, n_perm=999, strata=strata)
    assert free["statistic"] == blocked["statistic"]
    assert blocked["p_value"] < 0.05 and free["p_value"] > 0.5
    with pytest.raises(ValueError, match="strata"):
        I.permanova(d, labels, strata=strata[:-1])
    with pytest.raises(ValueError, match="strata"):
        I.permanova(d, labels, strata=-strata - 1)


# ---------------------------------------------------------------------------
# elastic_phase_amplitude_test: energy / dispersion / strata
# ---------------------------------------------------------------------------

M = 30
T = np.linspace(0.0, 1.0, M)


def _bump(t, c, w, a=1.0):
    return a * np.exp(-((t - c) ** 2) / w)


def _two_bump(t):
    return _bump(t, 0.35, 0.02) + 0.7 * _bump(t, 0.68, 0.016)


def _exp_warp(s, t=T):
    if abs(s) < 1e-12:
        return t.copy()
    return (np.exp(s * t) - 1.0) / (np.exp(s) - 1.0)


def amp_phase_data(amp_effect, phase_effect, n_per=6, seed=0):
    rng = np.random.default_rng(seed)
    labels = np.repeat([0, 1], n_per)
    rows = []
    for g in labels:
        s = rng.normal(0.0, 0.3) + (1.5 if (phase_effect and g == 1) else 0.0)
        a = 1.0 + rng.normal(0.0, 0.05) + (0.5 if (amp_effect and g == 1) else 0.0)
        rows.append(a * _two_bump(_exp_warp(s)))
    return np.array(rows), labels


NEW_KEYS = [f"{p}_{t}" for p in ("amplitude", "phase", "joint") for t in ("energy", "dispersion")]


def _assert_same_core(r1, r2):
    for k in ("amplitude", "phase", "joint"):
        assert r1[k] == r2[k]
    np.testing.assert_array_equal(r1["amplitude_distances"], r2["amplitude_distances"])
    np.testing.assert_array_equal(r1["phase_distances"], r2["phase_distances"])


def test_phase_amplitude_defaults_bit_identical():
    data, labels = amp_phase_data(True, False)
    r = al.elastic_phase_amplitude_test(data, T, labels, n_perm=99, seed=1)
    for k in NEW_KEYS:
        assert r[k] is None
    explicit = al.elastic_phase_amplitude_test(
        data, T, labels, n_perm=99, seed=1, energy=False, dispersion=False, dispersion_type="centroid", strata=None
    )
    _assert_same_core(r, explicit)
    # switching the companions on does not change the PERMANOVA results
    on = al.elastic_phase_amplitude_test(data, T, labels, n_perm=99, seed=1, energy=True, dispersion=True)
    _assert_same_core(r, on)


@pytest.mark.parametrize("dispersion_type", ["centroid", "median"])
def test_phase_amplitude_companions_equal_standalone(dispersion_type):
    data, labels = amp_phase_data(True, False)
    strata = np.array([0, 1, 2] * 4)
    kw = dict(n_perm=99, seed=3)
    r = al.elastic_phase_amplitude_test(
        data, T, labels, energy=True, dispersion=True, dispersion_type=dispersion_type, strata=strata, **kw
    )
    da, dp = r["amplitude_distances"], r["phase_distances"]
    off = ~np.eye(len(labels), dtype=bool)
    dj = np.sqrt(da**2 / (da[off] ** 2).mean() + dp**2 / (dp[off] ** 2).mean())
    for part, d in (("amplitude", da), ("phase", dp), ("joint", dj)):
        assert r[part] == pytest.approx(I.permanova(d, labels, strata=strata, **kw))
        assert set(r[f"{part}_energy"]) == ENERGY_KEYS
        e_ref = I.energy_test(d, labels, strata=strata, **kw)
        p_ref = I.permdisp(d, labels, strata=strata, kind=dispersion_type, **kw)
        if part != "joint":
            assert r[f"{part}_energy"]["statistic"] == e_ref["statistic"]
            assert r[f"{part}_energy"]["p_value"] == e_ref["p_value"]
            np.testing.assert_array_equal(r[f"{part}_dispersion"]["distances"], p_ref["distances"])
            assert r[f"{part}_dispersion"]["p_value"] == p_ref["p_value"]
        else:  # joint distances rebuilt in numpy: equal up to rounding
            assert r["joint_energy"]["statistic"] == pytest.approx(e_ref["statistic"], rel=1e-10)
            np.testing.assert_allclose(r["joint_dispersion"]["distances"], p_ref["distances"], rtol=1e-8, atol=1e-12)


def test_phase_amplitude_joint_off_and_planted_dispersion():
    """Group 1 has a larger amplitude spread (scale factors 0.6..1.4 vs ~1):
    PERMDISP on the amplitude distances flags the dispersion difference."""
    rng = np.random.default_rng(8)
    labels = np.repeat([0, 1], 8)
    amps = np.r_[1.0 + 0.02 * rng.normal(size=8), np.linspace(0.6, 1.4, 8)]
    data = np.array([a * _two_bump(_exp_warp(rng.normal(0, 0.2))) for a in amps])
    r = al.elastic_phase_amplitude_test(data, T, labels, n_perm=199, joint=False, energy=True, dispersion=True)
    assert r["joint"] is None and r["joint_energy"] is None and r["joint_dispersion"] is None
    disp = r["amplitude_dispersion"]
    assert disp["group_mean_distances"][1] > disp["group_mean_distances"][0]
    assert disp["p_value"] < 0.01


def test_phase_amplitude_new_option_errors():
    data, labels = amp_phase_data(True, False, n_per=3)
    with pytest.raises(ValueError, match="dispersion_type"):
        al.elastic_phase_amplitude_test(data, T, labels, n_perm=9, dispersion=True, dispersion_type="spatial")
    with pytest.raises(ValueError, match="strata"):
        al.elastic_phase_amplitude_test(data, T, labels, n_perm=9, strata=np.zeros(4, dtype=int))
    with pytest.raises(ValueError, match="strata"):
        al.elastic_phase_amplitude_test(data, T, labels, n_perm=9, strata=-np.ones(6, dtype=int))


# ---------------------------------------------------------------------------
# scb_two_sample_band(exceedance=True)
# ---------------------------------------------------------------------------

EXC_REGION_KEYS = {
    "side", "start", "end", "duration", "start_idx", "end_idx",
    "max_deviation", "max_deviation_t", "max_deviation_bandwidths", "area",
}  # fmt: skip
EXC_CURVE_KEYS = {"flagged", "regions", "any_exceedance", "total_time_outside", "total_area", "max_deviation"}


def _two_effect_samples(seed=3, n=30):
    """A above B around 0.25, below B around 0.75."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, 60)
    diff = 0.8 * np.exp(-(((t - 0.25) / 0.07) ** 2)) - 0.8 * np.exp(-(((t - 0.75) / 0.07) ** 2))
    a = np.sin(np.pi * t) + diff + 0.3 * rng.normal(size=(n, t.size))
    b = np.sin(np.pi * t) + 0.3 * rng.normal(size=(n, t.size))
    return a, b, t


def positive_part_integral(t, g):
    """Exact integral of max(0, g) for g piecewise linear on the grid t."""
    total = 0.0
    for j in range(len(t) - 1):
        g0, g1, h = g[j], g[j + 1], t[j + 1] - t[j]
        if g0 >= 0 and g1 >= 0:
            total += 0.5 * (g0 + g1) * h
        elif g0 > 0 or g1 > 0:
            p = max(g0, g1)
            total += 0.5 * p * h * p / (abs(g0) + abs(g1))
    return total


def test_scb_exceedance_zero_null_reproduces_regions():
    a, b, t = _two_effect_samples()
    r = I.scb_two_sample_band(a, b, t, 0.05, nb=500, exceedance=True)
    exc = r["exceedance"]
    assert set(exc) == {"curves", "n_flagged", "n_with_regions"}
    assert len(exc["curves"]) == 1
    c = exc["curves"][0]
    assert set(c) == EXC_CURVE_KEYS
    assert c["flagged"] == r["rejected"] is True
    assert exc["n_flagged"] == 1 and exc["n_with_regions"] == 1
    side = {"positive": "above", "negative": "below"}
    assert [(x["start_idx"], x["end_idx"], x["side"]) for x in c["regions"]] == [
        (x["start_idx"], x["end_idx"], side[x["direction"]]) for x in r["regions"]
    ]
    assert {x["side"] for x in c["regions"]} == {"above", "below"}
    est, hw = r["estimate"], r["half_width"]
    for x in c["regions"]:
        assert set(x) == EXC_REGION_KEYS
        i0, i1 = x["start_idx"], x["end_idx"]
        # interpolated crossings lie between the last inside and first outside grid point
        assert (t[i0 - 1] if i0 > 0 else t[0]) <= x["start"] <= t[i0]
        assert t[i1] <= x["end"] <= (t[i1 + 1] if i1 + 1 < t.size else t[-1])
        assert x["duration"] == pytest.approx(x["end"] - x["start"], abs=1e-14)
        excess = (est - hw) if x["side"] == "above" else (-est - hw)
        seg = excess[i0 : i1 + 1]
        assert x["max_deviation"] == pytest.approx(seg.max(), rel=1e-12)
        assert x["max_deviation_t"] == t[i0 + int(np.argmax(seg))]
        ratio = (np.abs(est) / hw - 1.0)[i0 : i1 + 1]
        assert x["max_deviation_bandwidths"] == pytest.approx(ratio.max(), rel=1e-9)
    # the largest standardised excursion is statistic - 1
    assert max(x["max_deviation_bandwidths"] for x in c["regions"]) == pytest.approx(r["statistic"] - 1, rel=1e-9)
    # areas: exact integral of the piecewise-linear excess
    above = sum(x["area"] for x in c["regions"] if x["side"] == "above")
    below = sum(x["area"] for x in c["regions"] if x["side"] == "below")
    assert above == pytest.approx(positive_part_integral(t, est - hw), rel=1e-9)
    assert below == pytest.approx(positive_part_integral(t, -est - hw), rel=1e-9)
    assert c["total_area"] == pytest.approx(above + below, rel=1e-12)
    assert c["total_time_outside"] == pytest.approx(sum(x["duration"] for x in c["regions"]), rel=1e-12)
    assert c["max_deviation"] == max(x["max_deviation"] for x in c["regions"])
    assert c["any_exceedance"]


def test_scb_exceedance_opt_in_keeps_band_and_null_difference():
    a, b, t = _two_effect_samples(5)
    plain = I.scb_two_sample_band(a, b, t, 0.05, nb=300)
    assert plain["exceedance"] is None
    r = I.scb_two_sample_band(a, b, t, 0.05, nb=300, exceedance=True)
    for k in ("estimate", "lower", "upper", "half_width"):
        np.testing.assert_array_equal(r[k], plain[k])
    assert r["regions"] == plain["regions"] and r["statistic"] == plain["statistic"]
    # a constant null: grid points outside are exactly those where the band excludes it
    c0 = 0.3
    rc = I.scb_two_sample_band(a, b, t, 0.05, nb=300, exceedance=True, null_difference=np.full(t.size, c0))
    curve = rc["exceedance"]["curves"][0]
    outside = np.zeros(t.size, bool)
    for x in curve["regions"]:
        outside[x["start_idx"] : x["end_idx"] + 1] = True
        assert x["side"] == ("above" if rc["lower"][x["start_idx"]] > c0 else "below")
    np.testing.assert_array_equal(outside, (rc["lower"] > c0) | (rc["upper"] < c0))
    # the null equal to the estimate itself is never excluded
    re = I.scb_two_sample_band(a, b, t, 0.05, nb=300, exceedance=True, null_difference=r["estimate"])
    ce = re["exceedance"]["curves"][0]
    assert not ce["flagged"] and ce["regions"] == [] and ce["total_area"] == 0.0


def test_scb_exceedance_min_duration_filters_regions_not_flag():
    a, b, t = _two_effect_samples()
    r = I.scb_two_sample_band(a, b, t, 0.05, nb=300, exceedance=True, min_duration=2.0)
    c = r["exceedance"]["curves"][0]
    assert c["flagged"] and r["rejected"]
    assert c["regions"] == [] and not c["any_exceedance"]
    assert c["total_time_outside"] == 0.0 and c["max_deviation"] == 0.0
    assert r["exceedance"]["n_flagged"] == 1 and r["exceedance"]["n_with_regions"] == 0


def test_scb_exceedance_null_no_regions():
    rng = np.random.default_rng(9)
    t = np.linspace(0.0, 1.0, 50)
    a = np.sin(np.pi * t) + 0.3 * rng.normal(size=(25, 50))
    b = np.sin(np.pi * t) + 0.3 * rng.normal(size=(25, 50))
    r = I.scb_two_sample_band(a, b, t, 0.05, nb=500, exceedance=True)
    c = r["exceedance"]["curves"][0]
    assert not r["rejected"] and not c["flagged"] and c["regions"] == []


@pytest.mark.parametrize(
    "kw, match",
    [
        ({"null_difference": np.zeros(60)}, "exceedance=True"),
        ({"min_duration": 0.1}, "exceedance=True"),
        ({"exceedance": True, "null_difference": np.zeros(59)}, "null_difference"),
        ({"exceedance": True, "null_difference": np.r_[np.nan, np.zeros(59)]}, "null_difference"),
        ({"exceedance": True, "min_duration": -1.0}, "min_duration"),
    ],
)
def test_scb_exceedance_value_errors(kw, match):
    a, b, t = _two_effect_samples(n=10)
    with pytest.raises(ValueError, match=match):
        I.scb_two_sample_band(a, b, t, 0.05, nb=50, **kw)


# ---------------------------------------------------------------------------
# bayesian_align_group(init_warp=)
# ---------------------------------------------------------------------------

BAYES_KW = dict(n_iter=200, burn_in=100, n_warp_harmonics=3, n_template_basis=12)
T_B = np.linspace(0.0, 1.0, 31)


@pytest.fixture(scope="module")
def bayes_data():
    return np.array([_bump(T_B, 0.5 + s, 0.02) for s in (-0.06, 0.0, 0.06)])


def test_bayesian_init_warp_default_bit_identical(bayes_data):
    ref = al.bayesian_align_group(bayes_data, T_B, **BAYES_KW)
    for init_warp in ({}, {"nbhd_dim": 10, "dp_cost": "piecewise_linear", "method": "dp"}):
        r = al.bayesian_align_group(bayes_data, T_B, init_warp=init_warp, **BAYES_KW)
        for k in ("gammas", "template_srsf", "aligned_data"):
            np.testing.assert_array_equal(r[k], ref[k])
        assert r["sigma2_mean"] == ref["sigma2_mean"]


def test_bayesian_init_warp_only_used_with_init_dp(bayes_data):
    legacy = {"nbhd_dim": 7, "dp_cost": "piecewise_constant"}
    off = al.bayesian_align_group(bayes_data, T_B, init_dp=False, **BAYES_KW)
    off_legacy = al.bayesian_align_group(bayes_data, T_B, init_dp=False, init_warp=legacy, **BAYES_KW)
    np.testing.assert_array_equal(off["gammas"], off_legacy["gammas"])
    on_legacy = al.bayesian_align_group(bayes_data, T_B, init_warp=legacy, **BAYES_KW)
    g = on_legacy["gammas"]
    assert np.all(np.diff(g, axis=1) >= -1e-12)
    np.testing.assert_allclose(g[:, [0, -1]], [[0.0, 1.0]] * 3, atol=1e-9)


@pytest.mark.parametrize("init_warp", [{"nbhd": 7}, {"dp_cost": "cubic"}, {"method": "newton"}])
def test_bayesian_init_warp_value_errors(bayes_data, init_warp):
    with pytest.raises(ValueError):
        al.bayesian_align_group(bayes_data, T_B, init_warp=init_warp, **BAYES_KW)
