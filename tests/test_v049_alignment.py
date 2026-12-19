"""fdars-core 0.49.0 / 0.49.1 alignment additions.

* ``alignment.amplitude_phase_decomposition`` (GH #87)
* 1-D closed alignment ``seed_refine`` + ``rotation_offset(s)`` (GH #95)
* curve-shape ``seed_refine`` + ``seed_offset(s)`` (GH #92)
* exact PL (a, b) distance options ``rotation`` / ``closed`` / ``prune`` ...
  + ``rotation`` / ``start1`` / ``start2`` (GH #91, #97)
* ``strict=True`` routing to the fallible ``try_*`` siblings (GH #90, #94, #105)
"""

import numpy as np
import pytest

from fdars import alignment as al

TAU = 2.0 * np.pi


def _simpson_weights(t):
    """Composite Simpson weights for a uniform grid with an odd number of points."""
    m = len(t)
    assert m % 2 == 1
    h = t[1] - t[0]
    w = np.ones(m)
    w[1:-1:2] = 4.0
    w[2:-1:2] = 2.0
    return w * h / 3.0


def _kneip_ramsay(x, y, t):
    """scikit-fda ``AmplitudePhaseDecomposition`` estimand, written out in numpy."""
    w = _simpson_weights(t)
    c_r = (x**2 @ w).sum() / (y**2 @ w).sum()
    mse_amp = c_r * (((y - y.mean(0)) ** 2) @ w).mean()
    mse_phase = c_r * (y.mean(0) ** 2 @ w) - x.mean(0) ** 2 @ w
    mse_total = (((x - x.mean(0)) ** 2) @ w).mean()
    return c_r, mse_amp, mse_phase, mse_total


# ---------------------------------------------------------------------------
# amplitude_phase_decomposition
# ---------------------------------------------------------------------------


class TestAmplitudePhaseDecomposition:
    t = np.linspace(0.0, 1.0, 41)

    def _bumps(self, seed=1, n=8):
        rng = np.random.default_rng(seed)
        centres = rng.uniform(0.35, 0.65, n)
        amps = 1.0 + 0.3 * rng.standard_normal(n)
        return np.array(
            [a * np.exp(-((self.t - c) ** 2) / 0.01) for a, c in zip(amps, centres)]
        )

    def test_matches_independent_numpy(self):
        x = self._bumps()
        y = al.karcher_mean(x, self.t)["aligned_data"]
        d = al.amplitude_phase_decomposition(x, y, self.t)
        assert set(d) == {"r_squared", "mse_amplitude", "mse_phase", "mse_total", "c_r"}
        c_r, mse_amp, mse_phase, mse_total = _kneip_ramsay(x, y, self.t)
        assert d["c_r"] == pytest.approx(c_r, rel=1e-12)
        assert d["mse_amplitude"] == pytest.approx(mse_amp, rel=1e-12)
        assert d["mse_phase"] == pytest.approx(mse_phase, rel=1e-12)
        # MSE_amp + MSE_phase is the total spread of the unregistered curves
        assert d["mse_total"] == pytest.approx(mse_total, rel=1e-12)
        assert d["mse_amplitude"] + d["mse_phase"] == pytest.approx(d["mse_total"], rel=1e-12)
        assert d["r_squared"] == pytest.approx(mse_phase / mse_total, rel=1e-12)
        # stretching warps: C_R != 1 here (the case alignment_quality differs)
        assert abs(d["c_r"] - 1.0) > 1e-3

    def test_pure_phase_known_answer(self):
        # registered = the same bump n times: no amplitude variation, R^2 = 1
        x = np.array([np.exp(-((self.t - c) ** 2) / 0.02) for c in (0.4, 0.5, 0.6)])
        y = np.tile(np.exp(-((self.t - 0.5) ** 2) / 0.02), (3, 1))
        d = al.amplitude_phase_decomposition(x, y, self.t)
        assert abs(d["mse_amplitude"]) < 1e-12
        assert d["r_squared"] == pytest.approx(1.0, abs=1e-12)
        c_r, _, mse_phase, mse_total = _kneip_ramsay(x, y, self.t)
        assert d["c_r"] == pytest.approx(c_r, rel=1e-12)
        assert d["mse_phase"] == pytest.approx(mse_total, rel=1e-12)

    def test_identity_registration_is_pure_amplitude(self):
        # y = x: C_R = 1, MSE_phase = 0, R^2 = 0
        x = self._bumps(seed=3)
        d = al.amplitude_phase_decomposition(x, x, self.t)
        assert d["c_r"] == pytest.approx(1.0, abs=1e-14)
        assert abs(d["mse_phase"]) < 1e-14
        assert abs(d["r_squared"]) < 1e-12

    def test_relation_to_alignment_quality(self):
        x = self._bumps()
        y = al.karcher_mean(x, self.t)["aligned_data"]
        d = al.amplitude_phase_decomposition(x, y, self.t)
        q = al.alignment_quality(x, self.t)
        # same Karcher alignment underneath (alignment_quality's defaults)
        assert q["total_variance"] == pytest.approx(d["mse_total"], rel=1e-12)
        assert q["amplitude_variance"] == pytest.approx(d["mse_amplitude"] / d["c_r"], rel=1e-12)
        phase = max(q["total_variance"] - q["amplitude_variance"], 0.0)
        assert q["phase_variance"] == pytest.approx(phase, rel=1e-12)
        # the ratios coincide only when C_R = 1; here C_R != 1 and they differ
        assert q["phase_amplitude_ratio"] == pytest.approx(phase / q["total_variance"], rel=1e-12)
        assert abs(q["phase_amplitude_ratio"] - d["r_squared"]) > 1e-4

    @pytest.mark.parametrize(
        "make",
        [
            lambda x, t: (x, x[:-1], t),  # registered shape mismatch
            lambda x, t: (x, x, t[:-1]),  # argvals length
            lambda x, t: (x, np.zeros_like(x), t),  # zero registered energy
            lambda x, t: (x[:, :1], x[:, :1], t[:1]),  # m < 2
        ],
    )
    def test_errors(self, make):
        x = self._bumps()
        with pytest.raises(ValueError):
            al.amplitude_phase_decomposition(*make(x, self.t))


# ---------------------------------------------------------------------------
# 1-D closed alignment: seed_refine
# ---------------------------------------------------------------------------


def _periodic(m, shift):
    """Curve periodic in the sample index (period m), started `shift` samples later."""
    x = (np.arange(m) - shift) / m
    return np.sin(TAU * x) + 0.6 * np.cos(2 * TAU * x)


class TestClosedSeedRefine:
    m = 40
    t = np.linspace(0.0, 1.0, 40)

    @pytest.mark.parametrize("shift", [0.4, -0.4, 5.4, 3.6])
    def test_recovers_fractional_shift(self, shift):
        f1, f2 = _periodic(self.m, 0.0), _periodic(self.m, shift)
        base = al.elastic_align_pair_closed(f1, f2, self.t)
        ref = al.elastic_align_pair_closed(f1, f2, self.t, seed_refine=True)
        assert base["rotation_offset"] == 0.0
        total = ref["optimal_rotation"] + ref["rotation_offset"]
        assert total == pytest.approx(shift, abs=0.05)
        assert -1.0 < ref["rotation_offset"] < 1.0
        assert np.sign(ref["rotation_offset"]) == np.sign(shift - round(shift))
        assert ref["distance"] <= base["distance"]
        assert ref["distance"] < 0.1 * base["distance"]

    def test_distance_never_worse(self):
        rng = np.random.default_rng(7)
        f1 = _periodic(self.m, 0.0)
        for _ in range(4):
            f2 = _periodic(self.m, rng.uniform(0, self.m)) + 0.05 * rng.standard_normal(self.m)
            for lam in (0.0, 0.05):
                d0 = al.elastic_distance_closed(f1, f2, self.t, lambda_=lam)
                d1 = al.elastic_distance_closed(f1, f2, self.t, lambda_=lam, seed_refine=True)
                assert d1 <= d0

    def test_defaults_bit_identical_and_with_config_routing(self):
        f1, f2 = _periodic(self.m, 0.0), _periodic(self.m, 5.4)
        a = al.elastic_align_pair_closed(f1, f2, self.t, lambda_=0.01)
        b = al.elastic_align_pair_closed_with_config(f1, f2, self.t, lambda_=0.01)
        c = al.elastic_align_pair_closed_with_config(f1, f2, self.t, lambda_=0.01, seed_refine=False)
        for r in (a, b, c):
            assert r["rotation_offset"] == 0.0
        for k in ("f_aligned", "gamma"):
            np.testing.assert_array_equal(a[k], b[k])
            np.testing.assert_array_equal(b[k], c[k])
        assert a["distance"] == b["distance"] == c["distance"]
        assert al.elastic_distance_closed(f1, f2, self.t, lambda_=0.01) == a["distance"]
        assert al.elastic_distance_closed_with_config(f1, f2, self.t, lambda_=0.01) == a["distance"]

    def test_plain_and_config_refinement_agree(self):
        f1, f2 = _periodic(self.m, 0.0), _periodic(self.m, 3.6)
        a = al.elastic_align_pair_closed(f1, f2, self.t, seed_refine=True)
        b = al.elastic_align_pair_closed_with_config(f1, f2, self.t, seed_refine=True)
        assert a["optimal_rotation"] == b["optimal_rotation"]
        assert a["rotation_offset"] == b["rotation_offset"]
        np.testing.assert_array_equal(a["gamma"], b["gamma"])
        assert al.elastic_distance_closed_with_config(f1, f2, self.t, seed_refine=True) == b["distance"]

    def test_karcher_mean_closed(self):
        shifts = np.array([0.0, 2.37, 4.74])
        data = np.array([_periodic(self.m, s) for s in shifts])
        for fn in (al.karcher_mean_closed, al.karcher_mean_closed_with_config):
            base = fn(data, self.t, max_iter=3, tol=1e-3)
            np.testing.assert_array_equal(base["rotation_offsets"], np.zeros(3))
            ref = fn(data, self.t, max_iter=3, tol=1e-3, seed_refine=True)
            offs = ref["rotation_offsets"]
            assert offs.shape == (3,)
            assert np.all(np.abs(offs) < 1.0)
            total = ref["rotations"] + offs
            # shifts relative to the mean: pairwise differences are the planted ones
            np.testing.assert_allclose(np.diff(total), np.diff(shifts), atol=0.05)
        a = al.karcher_mean_closed(data, self.t, max_iter=3, tol=1e-3)
        b = al.karcher_mean_closed_with_config(data, self.t, max_iter=3, tol=1e-3)
        np.testing.assert_array_equal(a["mean"], b["mean"])
        np.testing.assert_array_equal(a["rotations"], b["rotations"])


# ---------------------------------------------------------------------------
# Curve-shape seed_refine
# ---------------------------------------------------------------------------


def _contour(m, shift):
    a = TAU * (np.arange(m) + shift) / (m - 1)
    r = 1.0 + 0.3 * np.cos(a) + 0.12 * np.sin(2 * a)
    return np.vstack([r * np.cos(a), r * np.sin(a)])


class TestCurveShapeSeedRefine:
    m = 40

    @pytest.mark.parametrize("reparam", [False, True])
    def test_pair_never_worse_and_recovers_offset(self, reparam):
        b1, b2 = _contour(self.m, 0.0), _contour(self.m, 5.37)
        i = al.curve_shape_align_pair(b1, b2, closed=True, reparam=reparam)
        f = al.curve_shape_align_pair(b1, b2, closed=True, reparam=reparam, seed_refine=True)
        assert i["seed_offset"] == 0.0
        assert f["distance"] <= i["distance"]
        assert f["distance"] < 0.1 * i["distance"]
        assert f["seed"] + f["seed_offset"] == pytest.approx(5.37, abs=0.01)
        d = al.curve_shape_distance(b1, b2, closed=True, reparam=reparam, seed_refine=True)
        assert d == f["distance"]

    def test_open_curves_ignore_seed_refine(self):
        b1, b2 = _contour(self.m, 0.0), _contour(self.m, 5.37)
        a = al.curve_shape_align_pair(b1, b2, reparam=False)
        b = al.curve_shape_align_pair(b1, b2, reparam=False, seed_refine=True)
        assert a["distance"] == b["distance"] and b["seed_offset"] == 0.0

    def test_distance_matrix_never_worse(self):
        curves = np.stack([_contour(self.m, s) for s in (0.0, 1.3, 2.6, 4.1)])
        d0 = al.curve_shape_self_distance_matrix(curves, closed=True, reparam=False)
        d1 = al.curve_shape_self_distance_matrix(curves, closed=True, reparam=False, seed_refine=True)
        assert np.all(d1 <= d0 + 1e-15)
        assert d1.max() < 0.1 * d0.max()

    def test_karcher_and_tsrvf_offsets(self):
        shifts = np.array([0.0, 1.3, 2.6, 4.1])
        curves = np.stack([_contour(self.m, s) for s in shifts])
        km0 = al.curve_shape_karcher_mean(curves, closed=True, max_iter=5)
        np.testing.assert_array_equal(km0["seed_offsets"], np.zeros(4))
        km = al.curve_shape_karcher_mean(curves, closed=True, max_iter=5, seed_refine=True)
        offs = km["seed_offsets"]
        assert np.all(np.abs(offs) < 1.0)
        np.testing.assert_allclose(np.diff(km["seeds"] + offs), np.diff(shifts), atol=0.02)
        assert "seed_offsets" in km["model"].to_dict()
        ts = al.curve_shape_tsrvf(km["model"], curves)
        assert ts["seed_offsets"].shape == (4,)
        ts0 = al.curve_shape_tsrvf(km0["model"], curves)
        np.testing.assert_array_equal(ts0["seed_offsets"], np.zeros(4))


# ---------------------------------------------------------------------------
# Exact PL (a, b) distance options
# ---------------------------------------------------------------------------


def _rot(theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s], [s, c]])


POLY = np.array([[0.0, 0.0], [2.0, 0.0], [2.3, 0.9], [0.5, 1.4], [-0.3, 0.6]]).T


class TestAbPl:
    def test_closed_form_one_segment_target(self):
        # c1 one unit segment; c2 two unit segments at +-0.3 rad (upstream doc example)
        c1 = np.array([[0.0, 1.0], [0.0, 0.0]])
        s, c = np.sin(0.3), np.cos(0.3)
        c2 = np.array([[0.0, c, 2 * c], [0.0, s, 0.0]])
        a, b = 1.0, 1.0
        k = np.cos(0.5 * 0.3)
        s_exact = np.sqrt(1.0 * 2.0 * k * k)
        d_exact = 2.0 * b * np.sqrt(1.0 + 2.0 - 2.0 * s_exact)
        r = al.ab_elastic_match_pl(c1, c2, a, b)
        assert r["distance"] == pytest.approx(d_exact, abs=1e-12)
        np.testing.assert_array_equal(r["rotation"], np.eye(2))
        assert r["start1"] == 0 and r["start2"] == 0

    @pytest.mark.parametrize("theta", [0.7, -1.9, 3.0])
    def test_rotation_recovers_planted_angle(self, theta):
        c2 = _rot(theta) @ POLY
        plain = al.ab_elastic_distance_pl(POLY, c2, 1.0, 0.5)
        r = al.ab_elastic_match_pl(POLY, c2, 1.0, 0.5, rotation=True)
        assert plain > 0.1
        assert r["distance"] < 1e-6
        # R is applied as R @ c2, so it undoes the planted rotation: R = Rot(-theta)
        np.testing.assert_allclose(r["rotation"], _rot(-theta), atol=1e-6)
        np.testing.assert_allclose(r["rotation"] @ c2, POLY, atol=1e-6)
        assert al.ab_elastic_distance_pl(POLY, c2, 1.0, 0.5, rotation=True) == r["distance"]

    def test_closed_independent_of_starting_vertex(self):
        rng = np.random.default_rng(3)
        other = POLY + 0.2 * rng.standard_normal(POLY.shape)
        n = POLY.shape[1]
        ref = al.ab_elastic_distance_pl(POLY, other, 1.0, 0.5, closed=True)
        for k in range(1, n):
            d2 = al.ab_elastic_distance_pl(POLY, np.roll(other, -k, axis=1), 1.0, 0.5, closed=True)
            d1 = al.ab_elastic_distance_pl(np.roll(POLY, -k, axis=1), other, 1.0, 0.5, closed=True)
            assert d2 == pytest.approx(ref, abs=1e-10)
            assert d1 == pytest.approx(ref, abs=1e-10)
        # the open distance does depend on the labelling
        opens = [al.ab_elastic_distance_pl(POLY, np.roll(other, -k, axis=1), 1.0, 0.5) for k in range(n)]
        assert max(opens) - min(opens) > 1e-3

    def test_rotation_and_closed_relabelled(self):
        theta = 0.7
        c2 = np.roll(_rot(theta) @ POLY, -1, axis=1)  # vertex k of c2 = image of vertex k+1
        r = al.ab_elastic_match_pl(POLY, c2, 1.0, 0.5, rotation=True, closed=True)
        assert r["distance"] < 1e-6
        np.testing.assert_allclose(r["rotation"], _rot(-theta), atol=1e-6)
        assert r["start1"] == (r["start2"] + 1) % POLY.shape[1]

    @pytest.mark.parametrize(
        "kw", [{}, {"closed": True}, {"rotation": True}, {"rotation": True, "closed": True}]
    )
    def test_prune_false_bit_identical(self, kw):
        rng = np.random.default_rng(11)
        c1 = rng.standard_normal((2, 7))
        c2 = rng.standard_normal((2, 6))
        a = al.ab_elastic_match_pl(c1, c2, 1.0, 0.5, **kw)
        b = al.ab_elastic_match_pl(c1, c2, 1.0, 0.5, prune=False, **kw)
        assert a["distance"] == b["distance"]
        assert a["similarity"] == b["similarity"]
        np.testing.assert_array_equal(a["path"], b["path"])
        np.testing.assert_array_equal(a["rotation"], b["rotation"])
        assert (a["start1"], a["start2"]) == (b["start1"], b["start2"])

    def test_defaults_equal_explicit_defaults(self):
        rng = np.random.default_rng(5)
        c1 = rng.standard_normal((3, 6))
        c2 = rng.standard_normal((3, 5))
        a = al.ab_elastic_match_pl(c1, c2, 1.0, 0.5)
        b = al.ab_elastic_match_pl(
            c1, c2, 1.0, 0.5, rotation=False, closed=False, rotation_grid=36,
            rotation_tol=1e-8, max_iter=20, prune=True,
        )
        assert set(a) == {
            "distance", "similarity", "length1", "length2", "path", "rotation", "start1", "start2",
        }
        assert a["distance"] == b["distance"]
        np.testing.assert_array_equal(a["path"], b["path"])
        np.testing.assert_array_equal(a["rotation"], np.eye(3))
        assert al.ab_elastic_distance_pl(c1, c2, 1.0, 0.5) == a["distance"]

    @pytest.mark.parametrize(
        "kw", [{"rotation_grid": 3}, {"rotation_tol": 0.0}, {"rotation_tol": np.nan}, {"max_iter": 0}]
    )
    def test_invalid_options(self, kw):
        with pytest.raises(ValueError):
            al.ab_elastic_distance_pl(POLY, POLY, 1.0, 0.5, **kw)


# ---------------------------------------------------------------------------
# strict=True -> fallible try_* siblings
# ---------------------------------------------------------------------------


def _assert_same_dict(a, b):
    assert set(a) == set(b)
    for k in a:
        if isinstance(a[k], np.ndarray):
            np.testing.assert_array_equal(a[k], b[k])
        elif isinstance(a[k], list):
            assert a[k] == b[k]
        else:
            assert a[k] == b[k]


_T51 = np.linspace(0.0, 1.0, 51)
_T101 = np.linspace(0.0, 1.0, 101)


class TestStrictLandmarkRegister:
    t = _T51
    data = np.array([np.exp(-(((_T51 - c) / 0.1) ** 2)) for c in (0.4, 0.6)])

    def test_valid_bit_identical(self):
        for target in (None, [0.5]):
            a = al.landmark_register(self.data, self.t, [[0.4], [0.6]], target=target)
            b = al.landmark_register(self.data, self.t, [[0.4], [0.6]], target=target, strict=True)
            _assert_same_dict(a, b)

    @pytest.mark.parametrize(
        "args, match",
        [
            (dict(landmarks=[[0.4]]), "landmarks"),  # len != n
            (dict(argvals=_T51[:50]), "argvals"),  # wrong length
            (dict(argvals=_T51[::-1].copy()), "argvals"),  # not increasing
            (dict(landmarks=[[0.4], [0.5, 0.6]]), "landmarks"),  # different counts
            (dict(landmarks=[[0.4], [1.5]]), "landmarks"),  # outside domain
            (dict(landmarks=[[np.nan], [0.6]]), "landmarks"),  # non-finite
            (dict(landmarks=[[0.5, 0.4], [0.5, 0.6]]), "landmarks"),  # not increasing
            (dict(target=[0.5, 0.6]), "target"),  # wrong length
            (dict(target=[2.0]), "target"),  # outside domain
        ],
    )
    def test_strict_rejects(self, args, match):
        kw = dict(data=self.data, argvals=self.t, landmarks=[[0.4], [0.6]], target=None)
        kw.update(args)
        with pytest.raises(ValueError, match=match):
            al.landmark_register(**kw, strict=True)

    def test_non_strict_keeps_identity_answer(self):
        # len(landmarks) != n: curves returned unchanged with identity warps
        r = al.landmark_register(self.data, self.t, [[0.4]])
        np.testing.assert_array_equal(r["registered"], self.data)
        np.testing.assert_allclose(r["gammas"], np.tile(self.t, (2, 1)))
        # out-of-domain landmark: silently accepted
        al.landmark_register(self.data, self.t, [[0.4], [1.5]])


class TestStrictDetectAndRegister:
    t = _T101
    data = np.array([np.exp(-(((_T101 - c) / 0.1) ** 2)) for c in (0.4, 0.5, 0.6)])

    def test_valid_bit_identical(self):
        a = al.landmark_detect_and_register(self.data, self.t, min_prominence=0.1)
        b = al.landmark_detect_and_register(self.data, self.t, min_prominence=0.1, strict=True)
        _assert_same_dict(a, b)

    def test_strict_rejects(self):
        with pytest.raises(ValueError, match="argvals"):
            al.landmark_detect_and_register(self.data, self.t[:50], strict=True)
        with pytest.raises(ValueError, match="argvals"):
            al.landmark_detect_and_register(self.data, self.t[::-1].copy(), strict=True)
        with pytest.raises(ValueError, match="min_prominence"):
            al.landmark_detect_and_register(self.data, self.t, min_prominence=np.nan, strict=True)
        with pytest.raises(ValueError, match="data"):
            al.landmark_detect_and_register(np.zeros((0, 101)), self.t, strict=True)

    def test_non_strict_keeps_identity_answer(self):
        r = al.landmark_detect_and_register(self.data, self.t[:50])
        np.testing.assert_array_equal(r["registered"], self.data)
        r = al.landmark_detect_and_register(np.zeros((0, 101)), self.t)
        assert r["registered"].shape == (0, 101)


class TestStrictConstrained:
    t = np.linspace(0.0, 1.0, 81)
    f1 = np.exp(-((t - 0.3) ** 2) / 0.005)
    f2 = np.exp(-((t - 0.4) ** 2) / 0.005)

    BAD_PAIRS = [
        ([0.5, 0.3], [0.6, 0.4], "not strictly after"),
        ([1.3], [0.4], "outside the domain"),
        ([np.nan], [0.4], "not finite"),
        ([0.0], [0.4], "boundary"),
        ([0.3, 0.301], [0.4, 0.5], "too coarse"),
    ]

    @pytest.mark.parametrize("fn", ["elastic_align_pair_constrained", "elastic_align_pair_constrained_with_config"])
    def test_valid_bit_identical(self, fn):
        f = getattr(al, fn)
        a = f(self.f1, self.f2, self.t, [0.3, 0.6], [0.4, 0.7])
        b = f(self.f1, self.f2, self.t, [0.3, 0.6], [0.4, 0.7], strict=True)
        _assert_same_dict(a, b)

    @pytest.mark.parametrize("lt, ls, match", BAD_PAIRS)
    def test_bad_pairs(self, lt, ls, match):
        for fn in (al.elastic_align_pair_constrained, al.elastic_align_pair_constrained_with_config):
            with pytest.raises(ValueError, match=match):
                fn(self.f1, self.f2, self.t, lt, ls, strict=True)

    def test_non_strict_drops_silently(self):
        # out-of-order second pair: dropped without an error
        r = al.elastic_align_pair_constrained_with_config(self.f1, self.f2, self.t, [0.5, 0.3], [0.6, 0.4])
        np.testing.assert_allclose(r["enforced_landmarks"], [[0.5, 0.6]], atol=1e-14)
        r = al.elastic_align_pair_constrained(self.f1, self.f2, self.t, [0.5, 0.3], [0.6, 0.4])
        assert np.isfinite(r["distance"])

    def test_bad_curves_and_lambda(self):
        nan_f1 = self.f1.copy()
        nan_f1[5] = np.nan
        f = al.elastic_align_pair_constrained
        with pytest.raises(ValueError, match="f1"):
            f(self.f1[:80], self.f2, self.t, [0.3], [0.4], strict=True)
        with pytest.raises(ValueError, match="f1"):
            f(nan_f1, self.f2, self.t, [0.3], [0.4], strict=True)
        with pytest.raises(ValueError, match="lambda"):
            f(self.f1, self.f2, self.t, [0.3], [0.4], lambda_=-1.0, strict=True)
        with pytest.raises(ValueError, match="argvals"):
            f(self.f1, self.f2, self.t[::-1].copy(), [0.3], [0.4], strict=True)
        with pytest.raises(ValueError, match="landmark_sources"):
            f(self.f1, self.f2, self.t, [0.3, 0.5], [0.4], strict=True)
        g = al.elastic_align_pair_constrained_with_config
        with pytest.raises(ValueError, match="f1"):
            g(nan_f1, self.f2, self.t, [0.3], [0.4], strict=True)
        with pytest.raises(ValueError, match="landmark_sources"):
            g(self.f1, self.f2, self.t, [0.3, 0.5], [0.4], strict=True)
        # non-strict: a NaN curve value is not rejected
        f(nan_f1, self.f2, self.t, [0.3], [0.4])


class TestStrictPenalized:
    t = np.linspace(0.0, 1.0, 81)
    f1 = np.sin(6 * t)
    f2 = np.sin(6 * (t + 0.1))

    @pytest.mark.parametrize(
        "kw",
        [
            {},
            {"lambda_": 0.1, "penalty_type": "second_order"},
            {"lambda_": 0.05, "penalty_type": "combined", "second_order_weight": 0.2},
        ],
    )
    def test_valid_bit_identical(self, kw):
        a = al.elastic_align_pair_penalized(self.f1, self.f2, self.t, **kw)
        b = al.elastic_align_pair_penalized(self.f1, self.f2, self.t, strict=True, **kw)
        _assert_same_dict(a, b)

    def test_strict_rejects(self):
        f = al.elastic_align_pair_penalized
        nan_f2 = self.f2.copy()
        nan_f2[3] = np.inf
        with pytest.raises(ValueError, match="f1"):
            f(self.f1[:80], self.f2, self.t, strict=True)
        with pytest.raises(ValueError, match="f2"):
            f(self.f1, nan_f2, self.t, strict=True)
        with pytest.raises(ValueError, match="argvals"):
            f(self.f1, self.f2, self.t[::-1].copy(), strict=True)
        with pytest.raises(ValueError, match="lambda"):
            f(self.f1, self.f2, self.t, lambda_=np.inf, strict=True)
        with pytest.raises(ValueError, match="second_order_weight"):
            f(self.f1, self.f2, self.t, penalty_type="combined", second_order_weight=-1.0, strict=True)

    def test_non_strict_accepts_bad_weights(self):
        f = al.elastic_align_pair_penalized
        f(self.f1, self.f2, self.t, lambda_=np.inf)
        f(self.f1, self.f2, self.t, penalty_type="combined", second_order_weight=-1.0)
