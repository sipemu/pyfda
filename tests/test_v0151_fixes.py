"""Regression tests for the pyfda-side bugs found in the 2026-12-21 docs
review (patch 0.15.1).

Each test class maps to one fix ID from
``.planning/quick/261221-l2a-fix-pyfda-side-bugs-from-docs-review-fda/``:

- TestLpInfinity: QFIX-LPINF
- TestDepthDispatch: QFIX-DEPTH
- TestDistanceDispatch: QFIX-DIST
- TestSurfaceLayout / TestTwoDLayoutDocs: QFIX-LAYOUT
- TestElasticLengthGuard: QFIX-ELASTIC
- TestOptimBandwidthRange: QFIX-BW
- TestFosrDocstring: QFIX-FOSR
"""

import numpy as np
import pytest

from fdars import Fdata, _native


class TestLpInfinity:
    """QFIX-LPINF: p=inf gives the sup distance/norm; p<=0/NaN raises."""

    @staticmethod
    def _fixture_1d():
        t = np.linspace(0, 1, 51)
        X = np.stack(
            [
                np.zeros_like(t),
                np.full_like(t, 3.0),
                0.5 * np.sin(2 * np.pi * t),
                3.0 - 0.25 * t,
            ]
        )
        return t, X

    def test_lp_self_1d_inf(self):
        t, X = self._fixture_1d()
        got = _native.metric.lp_self_1d(X, t, p=np.inf)
        expected = np.abs(X[:, None, :] - X[None, :, :]).max(-1)
        np.testing.assert_allclose(got, expected)
        # zero curve vs itself must be 0, not 1.0
        assert got[0, 0] == 0.0

    def test_lp_cross_1d_inf(self):
        t, X = self._fixture_1d()
        got = _native.metric.lp_cross_1d(X, X[:2], t, p=np.inf)
        expected = np.abs(X[:, None, :] - X[:2][None, :, :]).max(-1)
        np.testing.assert_allclose(got, expected)

    @staticmethod
    def _fixture_2d():
        rng = np.random.default_rng(2)
        s = np.linspace(0, 1, 5)
        t = np.linspace(0, 1, 7)
        surf = rng.normal(size=(3, 5, 7))
        flat = surf.reshape(3, 35, order="F")
        return s, t, surf, flat

    def test_lp_self_2d_inf(self):
        s, t, surf, flat = self._fixture_2d()
        got = _native.metric.lp_self_2d(flat, s, t, p=np.inf)
        expected = np.abs(
            surf.reshape(3, -1)[:, None, :] - surf.reshape(3, -1)[None, :, :]
        ).max(-1)
        np.testing.assert_allclose(got, expected)

    def test_lp_cross_2d_inf(self):
        s, t, surf, flat = self._fixture_2d()
        flat2 = flat[:2]
        got = _native.metric.lp_cross_2d(flat, flat2, s, t, p=np.inf)
        expected = np.abs(
            surf.reshape(3, -1)[:, None, :] - surf.reshape(3, -1)[:2][None, :, :]
        ).max(-1)
        np.testing.assert_allclose(got, expected)

    def test_norm_lp_1d_inf(self):
        t, X = self._fixture_1d()
        got = _native.fdata.norm_lp_1d(X, t, np.inf)
        expected = np.abs(X).max(axis=1)
        np.testing.assert_allclose(got, expected)
        assert got[0] == 0.0  # zero curve -> 0.0, not 1.0

    def test_fdata_norm_and_distance_inf_1d(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        np.testing.assert_allclose(fd.norm(np.inf), np.abs(X).max(axis=1))
        expected = np.abs(X[:, None, :] - X[None, :, :]).max(-1)
        np.testing.assert_allclose(fd.distance(method="lp", p=np.inf), expected)

    @pytest.mark.parametrize("bad_p", [0.0, -1.0, np.nan, -np.inf])
    def test_invalid_p_rejected(self, bad_p):
        t, X = self._fixture_1d()
        s, u, surf, flat = self._fixture_2d()

        with pytest.raises(ValueError, match="p must be"):
            _native.metric.lp_self_1d(X, t, p=bad_p)
        with pytest.raises(ValueError, match="p must be"):
            _native.metric.lp_cross_1d(X, X[:2], t, p=bad_p)
        with pytest.raises(ValueError, match="p must be"):
            _native.metric.lp_self_2d(flat, s, u, p=bad_p)
        with pytest.raises(ValueError, match="p must be"):
            _native.metric.lp_cross_2d(flat, flat[:2], s, u, p=bad_p)
        with pytest.raises(ValueError, match="p must be"):
            _native.fdata.norm_lp_1d(X, t, bad_p)

        fd_1d = Fdata(X, argvals=t)
        with pytest.raises(ValueError, match="p must be"):
            fd_1d.norm(bad_p)

        fd_2d = Fdata(surf, argvals=(s, u))
        with pytest.raises(ValueError, match="p must be"):
            fd_2d.norm(bad_p)

    def test_finite_p_unchanged(self):
        t, X = self._fixture_1d()
        got_default = _native.metric.lp_self_1d(X, t)
        got_explicit = _native.metric.lp_self_1d(X, t, p=2.0)
        np.testing.assert_allclose(got_default, got_explicit)
        np.testing.assert_allclose(got_explicit, got_explicit.T)
        np.testing.assert_allclose(np.diag(got_explicit), 0.0, atol=1e-12)


class TestDepthDispatch:
    """QFIX-DEPTH: Fdata.depth passes the real grid to grid-aware methods."""

    @staticmethod
    def _fixture_1d():
        rng = np.random.default_rng(1)
        t = np.linspace(0, 1, 60) ** 3
        X = (
            np.sin(6 * t)[None]
            + rng.normal(0, 0.3, (10, 1)) * np.sin(20 * t)[None]
            + rng.normal(0, 0.05, (10, 60))
        )
        return t, X

    def test_functional_spatial_uses_grid(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        got = fd.depth("functional_spatial")
        native = _native.depth.functional_spatial_1d(X, X, t)
        np.testing.assert_allclose(got, native)

        uniform = _native.depth.functional_spatial_1d(X, X)
        assert not np.allclose(uniform, native)

    def test_random_projection_deriv_uses_grid(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        got = fd.depth("random_projection_deriv", seed=1)
        native = _native.depth.random_projection_deriv_1d(X, X, t, seed=1)
        np.testing.assert_allclose(got, native)

    def test_kernel_functional_spatial_no_type_error(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        got = fd.depth("kernel_functional_spatial")
        native = _native.depth.kernel_functional_spatial_1d(X, X, t)
        np.testing.assert_allclose(got, native)

    def test_explicit_argvals_overrides(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        alt_grid = np.linspace(0, 1, 60)
        got = fd.depth("functional_spatial", argvals=alt_grid)
        native = _native.depth.functional_spatial_1d(X, X, alt_grid)
        np.testing.assert_allclose(got, native)

    def test_fraiman_muniz_unchanged(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        np.testing.assert_allclose(
            fd.depth("fraiman_muniz"), _native.depth.fraiman_muniz_1d(X, X)
        )

    def test_unknown_method_raises_value_error(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        with pytest.raises(ValueError):
            fd.depth("not_a_real_method")

    @staticmethod
    def _fixture_2d():
        rng = np.random.default_rng(1)
        s = np.linspace(0, 1, 6)
        u = np.linspace(0, 1, 7)
        surf = rng.normal(size=(5, 6, 7))
        return s, u, surf

    @pytest.mark.parametrize(
        "method",
        ["band", "modified_band", "modified_epigraph_index", "random_projection_deriv"],
    )
    def test_2d_unsupported_methods_raise(self, method):
        s, u, surf = self._fixture_2d()
        fs = Fdata(surf, argvals=(s, u))
        with pytest.raises(ValueError, match="2-D"):
            fs.depth(method)

    def test_2d_fraiman_muniz_still_works(self):
        s, u, surf = self._fixture_2d()
        fs = Fdata(surf, argvals=(s, u))
        result = fs.depth("fraiman_muniz")
        assert result.shape == (5,)


class TestDistanceDispatch:
    """QFIX-DIST: Fdata.distance dispatches grid vs grid-free methods."""

    @staticmethod
    def _fixture_1d():
        rng = np.random.default_rng(0)
        t = np.linspace(0, 1, 50)
        X = (
            np.sin(2 * np.pi * t)[None]
            + rng.normal(0, 0.3, (8, 1)) * t[None]
            + rng.normal(0, 0.05, (8, 50))
        )
        return t, X

    @pytest.mark.parametrize("method", ["dtw", "soft_dtw", "soft_dtw_div", "fourier"])
    def test_grid_free_self_and_cross(self, method):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        self_native = getattr(_native.metric, f"{method}_self_1d")(X)
        np.testing.assert_allclose(fd.distance(method=method), self_native)

        cross_native = getattr(_native.metric, f"{method}_cross_1d")(X, X[:3])
        np.testing.assert_allclose(fd.distance(fd[0:3], method=method), cross_native)

    def test_kwargs_pass_through(self):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        got = fd.distance(method="dtw", p=1.0)
        native = _native.metric.dtw_self_1d(X, p=1.0)
        np.testing.assert_allclose(got, native)

    @pytest.mark.parametrize("method", ["lp", "hausdorff", "hshift"])
    def test_grid_methods_self_and_cross(self, method):
        t, X = self._fixture_1d()
        fd = Fdata(X, argvals=t)
        self_native = getattr(_native.metric, f"{method}_self_1d")(X, t)
        np.testing.assert_allclose(fd.distance(method=method), self_native)

        cross_native = getattr(_native.metric, f"{method}_cross_1d")(X, X[:3], t)
        np.testing.assert_allclose(fd.distance(fd[0:3], method=method), cross_native)

    @staticmethod
    def _fixture_2d():
        rng = np.random.default_rng(1)
        s = np.linspace(0, 1, 6)
        u = np.linspace(0, 1, 7)
        surf = rng.normal(size=(5, 6, 7))
        return s, u, surf

    def test_2d_lp(self):
        s, u, surf = self._fixture_2d()
        fs = Fdata(surf, argvals=(s, u))
        got = fs.distance(method="lp")
        native = _native.metric.lp_self_2d(fs.data, s, u)
        np.testing.assert_allclose(got, native)

    def test_2d_hausdorff_cross(self):
        s, u, surf = self._fixture_2d()
        fs = Fdata(surf, argvals=(s, u))
        sub = fs[0:2]
        got = fs.distance(sub, method="hausdorff")
        native = _native.metric.hausdorff_cross_2d(fs.data, sub.data, s, u)
        np.testing.assert_allclose(got, native)

    def test_2d_dtw_raises(self):
        s, u, surf = self._fixture_2d()
        fs = Fdata(surf, argvals=(s, u))
        with pytest.raises(ValueError, match="2-D"):
            fs.distance(method="dtw")


class TestSurfaceLayout:
    """QFIX-LAYOUT: 2-D surfaces are stored column-major (s varies fastest)."""

    def test_deriv_ds_dt(self):
        s = np.linspace(0, 1, 5)
        t = np.linspace(0, 2, 7)
        S, T = np.meshgrid(s, t, indexing="ij")

        fd = Fdata(np.stack([3 * S, 3 * S + 1.0]), argvals=(s, t))
        ds, dt, _ = fd.deriv()
        np.testing.assert_allclose(ds.data, 3.0, atol=1e-10)
        np.testing.assert_allclose(dt.data, 0.0, atol=1e-10)

        fd2 = Fdata(np.stack([2 * T]), argvals=(s, t))
        ds2, dt2, _ = fd2.deriv()
        np.testing.assert_allclose(ds2.data, 0.0, atol=1e-10)
        np.testing.assert_allclose(dt2.data, 2.0, atol=1e-10)

    def test_fortran_order_round_trip(self):
        s = np.linspace(0, 1, 5)
        t = np.linspace(0, 2, 7)
        S, T = np.meshgrid(s, t, indexing="ij")
        stacked = np.stack([3 * S, 3 * S + 1.0])

        fd = Fdata(stacked, argvals=(s, t))
        np.testing.assert_allclose(fd.data, stacked.reshape(2, 35, order="F"))
        np.testing.assert_allclose(
            fd.data.reshape(2, 5, 7, order="F"), stacked
        )

    def test_int_simpson_flat_vs_3d(self):
        s = np.linspace(0, 1, 5)
        t = np.linspace(0, 2, 7)
        S, T = np.meshgrid(s, t, indexing="ij")
        surf = S * T**2

        fd_3d = Fdata(surf[None], argvals=(s, t))
        fd_flat = Fdata(surf.reshape(1, 35, order="F"), argvals=(s, t))

        np.testing.assert_allclose(fd_3d.int_simpson(), 4.0 / 3.0, atol=1e-12)
        np.testing.assert_allclose(fd_flat.int_simpson(), 4.0 / 3.0, atol=1e-12)

    def test_norm_matches_independent_trapezoid(self):
        s = np.linspace(0, 1, 5)
        t = np.linspace(0, 2, 7)
        S, T = np.meshgrid(s, t, indexing="ij")
        surf = S * T

        fd = Fdata(surf[None], argvals=(s, t))
        trapz = getattr(np, "trapezoid", None) or np.trapz
        expected = np.sqrt(trapz(trapz(surf**2, t, axis=1), s, axis=0))
        np.testing.assert_allclose(fd.norm(2.0), [expected])

    def test_lp_distance_simpson_truth(self):
        s = np.linspace(0, 1, 5)
        t = np.linspace(0, 10, 7)
        S, _ = np.meshgrid(s, t, indexing="ij")
        surf0 = np.zeros_like(S)
        surf1 = (S < 0.3) * 1.0

        fd = Fdata(np.stack([surf0, surf1]), argvals=(s, t))
        d = fd.distance(method="lp")
        np.testing.assert_allclose(d[0, 1], np.sqrt(12.5 / 3.0), atol=1e-4)


class TestTwoDLayoutDocs:
    def test_all_13_2d_functions_document_layout(self):
        names = []
        for mod in (_native.fdata, _native.depth, _native.metric):
            names.extend(n for n in dir(mod) if n.endswith("_2d"))
        assert len(names) == 13, sorted(names)
        for mod in (_native.fdata, _native.depth, _native.metric):
            for n in dir(mod):
                if n.endswith("_2d"):
                    doc = getattr(mod, n).__doc__ or ""
                    assert "s varies fastest" in doc, f"{n} missing layout docs"


class TestElasticLengthGuard:
    """QFIX-ELASTIC: strict=False raises ValueError, not PanicException."""

    @staticmethod
    def _fixture():
        t = np.linspace(0, 1, 81)
        f1 = np.sin(6 * t)
        f2 = np.sin(6 * (t + 0.1))
        return t, f1, f2

    def test_penalized_curve_length_mismatch(self):
        t, f1, f2 = self._fixture()
        with pytest.raises(ValueError, match="argvals"):
            _native.alignment.elastic_align_pair_penalized(f1[:80], f2, t)

    def test_penalized_argvals_length_mismatch(self):
        t, f1, f2 = self._fixture()
        with pytest.raises(ValueError, match="argvals"):
            _native.alignment.elastic_align_pair_penalized(f1, f2, t[:80])

    def test_constrained_curve_length_mismatch(self):
        t, f1, f2 = self._fixture()
        with pytest.raises(ValueError, match="argvals"):
            _native.alignment.elastic_align_pair_constrained(
                f1[:80], f2, t, [0.3], [0.4]
            )

    def test_constrained_argvals_length_mismatch(self):
        t, f1, f2 = self._fixture()
        with pytest.raises(ValueError, match="argvals"):
            _native.alignment.elastic_align_pair_constrained(
                f1, f2, t[:80], [0.3], [0.4]
            )

    def test_valid_input_still_works(self):
        t, f1, f2 = self._fixture()
        result = _native.alignment.elastic_align_pair_penalized(f1, f2, t)
        assert np.isfinite(result["distance"])
        result2 = _native.alignment.elastic_align_pair_constrained(
            f1, f2, t, [0.3], [0.4]
        )
        assert np.isfinite(result2["distance"])


class TestOptimBandwidthRange:
    """QFIX-BW: h_min/h_max must be given together."""

    @staticmethod
    def _fixture():
        rng = np.random.default_rng(0)
        x = np.sort(rng.uniform(0, 1, 50))
        y = np.sin(6 * x) + 0.1 * rng.normal(size=50)
        return x, y

    def test_h_min_only_raises(self):
        x, y = self._fixture()
        with pytest.raises(ValueError, match="together"):
            _native.smoothing.optim_bandwidth(x, y, h_min=0.05)

    def test_h_max_only_raises(self):
        x, y = self._fixture()
        with pytest.raises(ValueError, match="together"):
            _native.smoothing.optim_bandwidth(x, y, h_max=0.5)

    def test_inverted_range_raises(self):
        x, y = self._fixture()
        with pytest.raises(ValueError):
            _native.smoothing.optim_bandwidth(x, y, h_min=0.5, h_max=0.05)

    def test_valid_range_works(self):
        x, y = self._fixture()
        result = _native.smoothing.optim_bandwidth(x, y, h_min=0.05, h_max=0.5)
        assert 0.05 <= result["h_opt"] <= 0.5

    def test_neither_bound_works(self):
        x, y = self._fixture()
        result = _native.smoothing.optim_bandwidth(x, y)
        assert np.isfinite(result["h_opt"])


class TestFosrDocstring:
    """QFIX-FOSR: fosr adds the intercept internally; document it."""

    def test_docstring_mentions_intercept(self):
        doc = _native.regression.fosr.__doc__ or ""
        assert "intercept" in doc
        assert "column of ones" in doc

    def test_ones_column_raises(self):
        rng = np.random.default_rng(0)
        n, m = 30, 40
        t = np.linspace(0, 1, m)
        x = rng.normal(size=(n, 1))
        Y = np.sin(2 * np.pi * t) + x * t + 0.1 * rng.normal(size=(n, m))
        with pytest.raises(ValueError):
            _native.regression.fosr(Y, np.hstack([np.ones((n, 1)), x]))

    def test_valid_input_beta_shape(self):
        rng = np.random.default_rng(0)
        n, m = 30, 40
        t = np.linspace(0, 1, m)
        x = rng.normal(size=(n, 1))
        Y = np.sin(2 * np.pi * t) + x * t + 0.1 * rng.normal(size=(n, m))
        result = _native.regression.fosr(Y, x)
        assert result["beta"].shape == (1, m)
