"""Data-driven ITP ``nbasis`` of fdars-core 0.49 (sipemu/fdars#86):
``inference.itp_select_nbasis``, ``inference.itp_two_pop_regions_ladder`` and the
``nbasis_selection`` / ``nbasis_candidates`` options of
``inference.itp_two_pop_regions`` and ``alignment.elastic_local_difference_test``.
"""

import numpy as np
import pytest

from fdars import alignment as A
from fdars import basis as B
from fdars import inference as I

DEFAULT_LADDER = [8, 10, 12, 15, 20, 25, 30, 40, 50]
CHOICE_KEYS = {"candidates", "n_basis", "effective_df", "gcv", "gcv_selected", "finest_supported", "selected"}


def _spike_samples(m=101, n=10):
    """The core's ``itp_select_nbasis`` doc example: a sharp spike shared by both
    groups plus deterministic noise."""
    t = np.linspace(0.0, 1.0, m)
    i = np.arange(n)[:, None]
    j = np.arange(m)[None, :]

    def noise(s):
        return 0.02 * (((i * 31 + j * 17 + s) % 13) / 6.0 - 1.0)

    spike = np.exp(-(((t - 0.5) / 0.03) ** 2))
    return spike + noise(0), spike + noise(5), t


def _bump_samples(seed, n=20, m=60, effect=0.8):
    """Group A gets a Gaussian bump (width 0.06) at 0.5 on top of iid noise."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, m)
    base = np.sin(2 * np.pi * t)
    a = base + effect * np.exp(-(((t - 0.5) / 0.06) ** 2)) + 0.3 * rng.normal(size=(n, m))
    b = base + 0.3 * rng.normal(size=(n, m))
    return a, b, t


def _gcv_numpy(curve, t, cand):
    """GCV ``m RSS / (m - df)^2`` of the least-squares cubic B-spline fit with
    the basis ``fdata_to_basis(.., nbasis=cand)`` builds (``cand - 4`` interior
    knots), ``df`` = basis functions not vanishing on the grid."""
    bm = B.bspline_basis(t, max(cand - 4, 2), 4)
    df = int((np.abs(bm).sum(axis=0) > 0).sum())
    coef, *_ = np.linalg.lstsq(bm, curve, rcond=None)
    rss = float(((curve - bm @ coef) ** 2).sum())
    m = t.size
    return bm.shape[1], df, m * rss / (m - df) ** 2


# ---------------------------------------------------------------------------
# itp_select_nbasis
# ---------------------------------------------------------------------------


def test_select_nbasis_core_doc_example():
    a, b, t = _spike_samples()
    c = I.itp_select_nbasis(a, b, t, [8, 15, 25, 40, 60])
    assert set(c) == CHOICE_KEYS
    np.testing.assert_array_equal(c["candidates"], [8, 15, 25, 40, 60])
    assert c["gcv_selected"] >= 25  # a sharp feature needs a fine basis
    assert c["finest_supported"] == 40  # 2 * df <= 101
    assert c["selected"] == max(c["gcv_selected"], 40)


def test_select_nbasis_gcv_matches_independent_numpy():
    a, b, t = _spike_samples()
    c = I.itp_select_nbasis(a, b, t, [8, 15, 25, 40, 60])
    pooled = np.vstack([a, b]).mean(axis=0)
    for k, cand in enumerate(c["candidates"]):
        nb, df, gcv = _gcv_numpy(pooled, t, int(cand))
        assert c["n_basis"][k] == nb
        assert c["effective_df"][k] == df
        assert c["gcv"][k] == pytest.approx(gcv, rel=1e-9)
    # the documented rule, recomputed from the reported pieces
    k_best = int(np.argmin(c["gcv"]))  # first minimiser = smaller nbasis on ties
    assert c["gcv_selected"] == c["candidates"][k_best]
    ok = [int(cd) for cd, df in zip(c["candidates"], c["effective_df"]) if 2 * df <= t.size]
    assert c["finest_supported"] == max(ok)
    assert c["selected"] == max(c["gcv_selected"], c["finest_supported"])


def test_select_nbasis_candidates_sorted_deduplicated_and_filtered():
    a, b, t = _bump_samples(0)
    c = I.itp_select_nbasis(a, b, t, [40, 4, 8, 8, 15, 200])
    # < 6 basis functions and more non-vanishing functions than points (m = 60) are skipped
    np.testing.assert_array_equal(c["candidates"], [8, 15, 40])
    default = I.itp_select_nbasis(a, b, t)
    np.testing.assert_array_equal(default["candidates"], DEFAULT_LADDER)
    np.testing.assert_array_equal(I.itp_select_nbasis(a, b, t, DEFAULT_LADDER)["gcv"], default["gcv"])


def test_select_nbasis_is_label_free():
    """The choice depends on the pooled curves only: any relabelling (with valid
    group sizes) and swapping the groups give the same choice."""
    a, b, t = _bump_samples(1)
    ref = I.itp_select_nbasis(a, b, t)
    pooled = np.vstack([a, b])
    perm = np.random.default_rng(5).permutation(pooled.shape[0])
    for c in (
        I.itp_select_nbasis(b, a, t),
        I.itp_select_nbasis(pooled[perm[:7]], pooled[perm[7:]], t),
    ):
        assert c["selected"] == ref["selected"] and c["gcv_selected"] == ref["gcv_selected"]
        np.testing.assert_allclose(c["gcv"], ref["gcv"], rtol=1e-12)


def test_select_nbasis_errors():
    a, b, t = _bump_samples(0)
    with pytest.raises(ValueError, match="nbasis_candidates"):
        I.itp_select_nbasis(a, b, t, [2, 3, 5])
    with pytest.raises(ValueError):
        I.itp_select_nbasis(a, b[:, :-1], t)
    with pytest.raises(ValueError):
        I.itp_select_nbasis(a[:1], b, t)
    bad = a.copy()
    bad[0, 5] = np.inf
    with pytest.raises(ValueError):
        I.itp_select_nbasis(bad, b, t)


# ---------------------------------------------------------------------------
# itp_two_pop_regions with nbasis_selection, and the ladder
# ---------------------------------------------------------------------------


def _assert_regions_equal(r1, r2):
    np.testing.assert_array_equal(r1["itp"]["adjusted_pvalues"], r2["itp"]["adjusted_pvalues"])
    np.testing.assert_array_equal(r1["itp"]["raw_pvalues"], r2["itp"]["raw_pvalues"])
    assert r1["itp"]["n_basis"] == r2["itp"]["n_basis"]
    np.testing.assert_array_equal(r1["pointwise_adjusted_pvalues"], r2["pointwise_adjusted_pvalues"])
    np.testing.assert_array_equal(r1["mean_difference"], r2["mean_difference"])
    assert r1["regions"] == r2["regions"]


def test_regions_fixed_is_default_and_bit_identical():
    a, b, t = _bump_samples(2)
    omitted = I.itp_two_pop_regions(a, b, t, n_perm=199)
    fixed = I.itp_two_pop_regions(a, b, t, n_perm=199, nbasis_selection="fixed", nbasis_candidates=[8, 40])
    assert omitted["nbasis_selection"] is None and fixed["nbasis_selection"] is None
    assert omitted["itp"]["n_basis"] == 15
    _assert_regions_equal(omitted, fixed)


def test_regions_auto_equals_fixed_at_selected_nbasis():
    a, b, t = _bump_samples(2)
    auto = I.itp_two_pop_regions(a, b, t, n_perm=199, nbasis=11, nbasis_selection="auto")
    sel = auto["nbasis_selection"]
    assert set(sel) == CHOICE_KEYS
    choice = I.itp_select_nbasis(a, b, t)
    for k in CHOICE_KEYS:
        np.testing.assert_array_equal(sel[k], choice[k])
    k = list(sel["candidates"]).index(sel["selected"])
    assert auto["itp"]["n_basis"] == sel["n_basis"][k]
    _assert_regions_equal(auto, I.itp_two_pop_regions(a, b, t, n_perm=199, nbasis=sel["selected"]))


def test_ladder_consistent_with_regions_and_auto():
    a, b, t = _bump_samples(3)
    ladder = I.itp_two_pop_regions_ladder(a, b, t, n_perm=199, seed=7)
    assert [e["nbasis"] for e in ladder] == DEFAULT_LADDER
    for e in ladder:
        assert set(e) == {"itp", "pointwise_adjusted_pvalues", "mean_difference", "regions", "nbasis_selection", "nbasis"}
        assert e["nbasis_selection"] is None
        _assert_regions_equal(e, I.itp_two_pop_regions(a, b, t, nbasis=e["nbasis"], n_perm=199, seed=7))
    auto = I.itp_two_pop_regions(a, b, t, n_perm=199, seed=7, nbasis_selection="auto")
    entry = next(e for e in ladder if e["nbasis"] == auto["nbasis_selection"]["selected"])
    _assert_regions_equal(entry, auto)
    # custom, unsorted candidates come back ascending, unsupported ones skipped
    sub = I.itp_two_pop_regions_ladder(a, b, t, nbasis_candidates=[25, 4, 8], n_perm=49)
    assert [e["nbasis"] for e in sub] == [8, 25]


def _issue86_two_regions(seed):
    """GH #86 scenario 1 (core test ``issue86_two_regions``, numpy RNG): 30
    curves per group around sin(2 pi t), noise sd 0.15, m = 101; A is higher on
    (0.25, 0.5) and lower on (0.65, 0.9)."""
    rng = np.random.default_rng(seed)
    n, m = 30, 101
    t = np.linspace(0.0, 1.0, m)

    def bump(lo, hi):
        return np.where((t > lo) & (t < hi), np.sin(np.pi * (t - lo) / (hi - lo)), 0.0)

    base = np.sin(2 * np.pi * t)
    effect = 0.5 * bump(0.25, 0.5) - 0.4 * bump(0.65, 0.9)
    a = base + effect + 0.15 * rng.normal(size=(n, m))
    b = base + 0.15 * rng.normal(size=(n, m))
    return a, b, t


def _issue86_moderate_bump(seed):
    """GH #86 scenario 2 (core test ``issue86_moderate_bump``, numpy RNG): bump
    0.5 exp(-((t - 0.7)/0.1)^2) in A, m = 50, noise sd 0.1, 30 curves per group."""
    rng = np.random.default_rng(seed)
    n, m = 30, 50
    t = np.linspace(0.0, 1.0, m)
    a = 0.5 * np.exp(-(((t - 0.7) / 0.1) ** 2)) + 0.1 * rng.normal(size=(n, m))
    b = 0.1 * rng.normal(size=(n, m))
    return a, b, t


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_gh86_scenario1_fixed_smears_auto_recovers_two_regions(seed):
    a, b, t = _issue86_two_regions(seed)
    fixed = I.itp_two_pop_regions(a, b, t)
    assert len(fixed["regions"]) >= 10  # smeared into many alternating regions
    assert {r["direction"] for r in fixed["regions"]} == {"positive", "negative"}
    auto = I.itp_two_pop_regions(a, b, t, nbasis_selection="auto")
    sel = auto["nbasis_selection"]
    assert sel["finest_supported"] == 50 and sel["selected"] == 50 and auto["itp"]["n_basis"] == 50
    assert sel["gcv_selected"] >= 20
    assert len(auto["regions"]) == 2
    up, down = auto["regions"]
    assert up["direction"] == "positive" and 0.25 <= up["t_start"] <= 0.375 <= up["t_end"] <= 0.5
    assert down["direction"] == "negative" and 0.65 <= down["t_start"] <= 0.775 <= down["t_end"] <= 0.9


@pytest.mark.parametrize("seed", [0, 5])
def test_gh86_scenario2_moderate_bump_missed_by_fixed_found_by_auto(seed):
    """For these seeds the fixed 15 loses the bump in the closure (smallest
    adjusted p > 0.05) and Auto (25 on m = 50) detects it in place. This is not
    universal: with numpy seed 2 both rules miss it."""
    a, b, t = _issue86_moderate_bump(seed)
    fixed = I.itp_two_pop_regions(a, b, t)
    assert min(fixed["itp"]["adjusted_pvalues"]) > 0.05 and fixed["regions"] == []
    auto = I.itp_two_pop_regions(a, b, t, nbasis_selection="auto")
    assert auto["nbasis_selection"]["finest_supported"] == 25 and auto["nbasis_selection"]["selected"] == 25
    assert auto["regions"]
    assert any(r["t_start"] <= 0.7 <= r["t_end"] for r in auto["regions"])
    for r in auto["regions"]:
        assert r["direction"] == "positive" and 0.5 <= r["t_start"] <= r["t_end"] <= 0.9
        assert r["min_adjusted_pvalue"] < 0.05


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_auto_no_regions_under_h0(seed):
    rng = np.random.default_rng(100 + seed)
    t = np.linspace(0.0, 1.0, 101)
    base = np.sin(2 * np.pi * t)
    a = base + 0.15 * rng.normal(size=(30, t.size))
    b = base + 0.15 * rng.normal(size=(30, t.size))
    assert I.itp_two_pop_regions(a, b, t, nbasis_selection="auto")["regions"] == []


def test_regions_and_ladder_value_errors():
    a, b, t = _bump_samples(0, n=6)
    with pytest.raises(ValueError, match="nbasis_selection"):
        I.itp_two_pop_regions(a, b, t, nbasis_selection="gcv")
    with pytest.raises(ValueError, match="nbasis_candidates"):
        I.itp_two_pop_regions(a, b, t, n_perm=19, nbasis_selection="auto", nbasis_candidates=[3])
    with pytest.raises(ValueError, match="nbasis_candidates"):
        I.itp_two_pop_regions_ladder(a, b, t, nbasis_candidates=[2, 1000], n_perm=19)
    with pytest.raises(ValueError):
        I.itp_two_pop_regions_ladder(a, b, t, alpha=0.0, n_perm=19)
    with pytest.raises(ValueError):
        I.itp_two_pop_regions_ladder(a, b, t, mapping="nearest", n_perm=19)
    with pytest.raises(ValueError):
        I.itp_two_pop_regions_ladder(a, b[:, :-1], t, n_perm=19)


# ---------------------------------------------------------------------------
# elastic_local_difference_test: the GH #86 scenarios on the 0.49 default DP
# ---------------------------------------------------------------------------

T = np.linspace(0.0, 1.0, 60)


def _groups(seed, n=15, h_a=1.0, d_a=0.0, d_b=0.0):
    """Same fixture as test_v0481_local_difference.py: bumps at 0.3 and 0.7;
    group A (label 0) gets height ``h_a`` and offset ``d_a`` on the second bump,
    group B offset ``d_b``."""
    rng = np.random.default_rng(seed)
    X, labels = [], []
    for g, (h, d) in enumerate([(h_a, d_a), (1.0, d_b)]):
        for _ in range(n):
            s = 0.02 * rng.normal()
            f = np.exp(-(((T - 0.3 - s) / 0.1) ** 2)) * (1 + 0.05 * rng.normal())
            f = f + h * (1 + 0.05 * rng.normal()) * np.exp(-(((T - 0.7 - d - s) / 0.1) ** 2))
            X.append(f + 0.01 * rng.normal(size=T.size))
            labels.append(g)
    return np.array(X), np.array(labels)


def _ldt(X, labels, **kw):
    """Default (0.49) DP; only the cost knobs are reduced."""
    kw.setdefault("n_perm", 199)
    kw.setdefault("scb_nb", 199)
    kw.setdefault("max_iter", 5)
    return A.elastic_local_difference_test(X, T, labels, **kw)


def _covers(region, t):
    return region["t_start"] <= t <= region["t_end"]


def _assert_local_equal(r1, r2):
    for part in ("amplitude", "phase"):
        p1, p2 = r1[part], r2[part]
        assert p1["regions"] == p2["regions"]
        np.testing.assert_array_equal(p1["pointwise_adjusted_pvalues"], p2["pointwise_adjusted_pvalues"])
        np.testing.assert_array_equal(p1["effect"], p2["effect"])


def test_local_difference_fixed_default_bit_identical_and_keys():
    X, labels = _groups(1, h_a=1.5)
    omitted = _ldt(X, labels)
    fixed = _ldt(X, labels, nbasis_selection="fixed", nbasis_candidates=[8, 40])
    _assert_local_equal(omitted, fixed)
    for part in ("amplitude", "phase"):
        assert omitted[part]["nbasis_selection"] is None
        assert omitted[part]["itp"]["n_basis"] == 15
    scb = _ldt(X, labels, test="scb", nbasis_selection="auto")
    assert scb["amplitude"]["nbasis_selection"] is None and scb["phase"]["nbasis_selection"] is None


def test_local_difference_auto_choice_per_test():
    """Auto chooses separately for amplitude (aligned curves) and phase (phase
    data), each with itp_select_nbasis on that test's two groups."""
    X, labels = _groups(1, h_a=1.5)
    r = _ldt(X, labels, nbasis_selection="auto")
    aligned = r["alignment"]["aligned_data"]
    for part, data in (("amplitude", aligned), ("phase", r["phase_data"])):
        sel = r[part]["nbasis_selection"]
        ref = I.itp_select_nbasis(data[labels == 0], data[labels == 1], T)
        assert sel["selected"] == ref["selected"]
        np.testing.assert_allclose(sel["gcv"], ref["gcv"], rtol=1e-12)
        k = list(sel["candidates"]).index(sel["selected"])
        assert r[part]["itp"]["n_basis"] == sel["n_basis"][k]
    # the amplitude ITP is itp_two_pop_regions(auto) on the aligned curves (seed 42)
    amp = I.itp_two_pop_regions(aligned[labels == 0], aligned[labels == 1], T, n_perm=199, nbasis_selection="auto")
    assert amp["regions"] == r["amplitude"]["regions"]


def test_gh86_strong_effect_smeared_by_fixed_resolved_by_auto():
    """h_a = 1.5 (A's second bump higher): with the default DP and the fixed
    nbasis = 15 the effect is smeared (positive region from 0.56 to 0.97 plus a
    spurious negative region at the boundary); Auto returns only positive
    regions around the bump."""
    X, labels = _groups(1, h_a=1.5)
    fixed = _ldt(X, labels)["amplitude"]["regions"]
    assert any(reg["direction"] == "negative" for reg in fixed) or any(reg["t_end"] > 0.95 for reg in fixed)
    r = _ldt(X, labels, nbasis_selection="auto")
    regions = r["amplitude"]["regions"]
    assert regions
    for reg in regions:
        assert reg["direction"] == "positive" and 0.5 <= reg["t_start"] <= reg["t_end"] <= 0.95
        assert reg["min_adjusted_pvalue"] < 0.05
    assert any(_covers(reg, 0.7) for reg in regions)
    assert r["phase"]["regions"] == []


def test_gh86_moderate_effect_missed_by_fixed_found_by_auto():
    """h_a = 0.6 (A's second bump lower): fixed nbasis = 15 finds nothing on the
    default DP; Auto finds the negative amplitude region at the bump."""
    X, labels = _groups(1, h_a=0.6)
    assert _ldt(X, labels)["amplitude"]["regions"] == []
    r = _ldt(X, labels, nbasis_selection="auto")
    regions = r["amplitude"]["regions"]
    assert regions
    for reg in regions:
        assert reg["direction"] == "negative" and 0.5 <= reg["t_start"] <= reg["t_end"] <= 0.95
    assert any(_covers(reg, 0.7) for reg in regions)
    assert r["phase"]["regions"] == []


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_gh86_auto_no_regions_under_h0(seed):
    X, labels = _groups(seed)
    r = _ldt(X, labels, nbasis_selection="auto")
    assert r["amplitude"]["regions"] == [] and r["phase"]["regions"] == []


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Known limitation (fdars-core 0.49.1): Auto picks fine bases (30-40) for the "
        "broad, smooth phase displacement, where the ITP closure loses power; the timing "
        "effect is found only at nbasis 10-15 (see the ladder test), and the default-DP "
        "amplitude artefact between the bumps for d_a=-0.04 is not an nbasis problem."
    ),
)
@pytest.mark.parametrize("d_a, d_b, direction", [(0.04, -0.04, "positive"), (-0.04, 0.04, "negative")])
def test_gh86_auto_flags_timing_as_phase(d_a, d_b, direction):
    X, labels = _groups(1, d_a=d_a, d_b=d_b)
    r = _ldt(X, labels, nbasis_selection="auto")
    assert r["amplitude"]["regions"] == []
    assert any(reg["direction"] == direction and _covers(reg, 0.7) for reg in r["phase"]["regions"])


def test_gh86_timing_ladder_shows_phase_only_at_coarse_nbasis():
    """Diagnostic behind the xfail above: on the phase data of the d_a = +0.04
    case the ladder detects the positive (A later) phase region at nbasis 10-15
    and nothing from 20 on, so Auto (which selects >= 30 here) misses it; the
    ladder entry at 15 reproduces the fixed-15 phase test exactly."""
    X, labels = _groups(1, d_a=0.04, d_b=-0.04)
    r = _ldt(X, labels)
    P = r["phase_data"]
    ladder = I.itp_two_pop_regions_ladder(P[labels == 0], P[labels == 1], T, n_perm=199, seed=43)
    by_nb = {e["nbasis"]: e["regions"] for e in ladder}
    for nb in (10, 12, 15):
        assert any(reg["direction"] == "positive" and _covers(reg, 0.8) for reg in by_nb[nb])
    for nb in (20, 25, 30, 40, 50):
        assert by_nb[nb] == []
    phase_regions = [{k: v for k, v in reg.items() if k != "timing"} for reg in r["phase"]["regions"]]
    assert by_nb[15] == phase_regions
    assert all(reg["timing"] == "a_later" for reg in r["phase"]["regions"])
    auto = _ldt(X, labels, nbasis_selection="auto")
    assert auto["phase"]["nbasis_selection"]["selected"] >= 30


def test_local_difference_nbasis_selection_errors():
    X, labels = _groups(1)
    with pytest.raises(ValueError, match="nbasis_selection"):
        _ldt(X, labels, nbasis_selection="gcv")
    with pytest.raises(ValueError):
        _ldt(X, labels, nbasis_selection="auto", nbasis_candidates=[2, 4])
