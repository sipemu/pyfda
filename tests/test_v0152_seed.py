"""Seeded random-projection and random-Tukey depth (0.15.2)."""
import numpy as np
import pytest

from fdars import Fdata
from fdars import depth

FNS_1D = [depth.random_projection_1d, depth.random_tukey_1d]
FNS_2D = [depth.random_projection_2d, depth.random_tukey_2d]


@pytest.fixture
def curves():
    rng = np.random.default_rng(0)
    return rng.standard_normal((25, 30))


@pytest.mark.parametrize("fn", FNS_1D + FNS_2D)
def test_same_seed_same_depth(fn, curves):
    a = fn(curves, curves, n_proj=20, seed=7)
    b = fn(curves, curves, n_proj=20, seed=7)
    np.testing.assert_array_equal(a, b)


@pytest.mark.parametrize("fn", FNS_1D + FNS_2D)
def test_different_seed_different_depth(fn, curves):
    a = fn(curves, curves, n_proj=5, seed=1)
    b = fn(curves, curves, n_proj=5, seed=2)
    assert not np.array_equal(a, b)


@pytest.mark.parametrize("fn", FNS_1D + FNS_2D)
def test_seed_defaults_to_none(fn, curves):
    d = fn(curves, curves, n_proj=20)
    assert d.shape == (25,)
    assert np.all((d >= 0) & (d <= 1))


@pytest.mark.parametrize("method", ["random_projection", "random_tukey"])
def test_fdata_depth_forwards_seed(method, curves):
    fd = Fdata(curves, argvals=np.linspace(0, 1, 30))
    a = fd.depth(method, n_proj=20, seed=3)
    b = fd.depth(method, n_proj=20, seed=3)
    np.testing.assert_array_equal(a, b)
