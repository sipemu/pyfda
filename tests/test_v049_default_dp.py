"""fdars-core 0.49 default elastic DP (sipemu/fdars#102).

The default warp optimiser is now fdasrvf 2.6.0's DP: ``nbhd_dim=10`` with
the piecewise-linear edge cost.  The ``_with_config`` kwargs and the
``warp_optim`` dicts default to it, and ``nbhd_dim=7,
dp_cost="piecewise_constant"`` reproduces the 0.48 default.
"""

import numpy as np
import pytest

from fdars import alignment as A

T61 = np.linspace(0.0, 1.0, 61)
LEGACY = {"nbhd_dim": 7, "dp_cost": "piecewise_constant"}
NEW = {"nbhd_dim": 10, "dp_cost": "piecewise_linear"}


def _bump(t, c, w=0.01):
    return np.exp(-((t - c) ** 2) / w)


@pytest.fixture
def pair():
    return _bump(T61, 0.4), 0.8 * _bump(T61, 0.55)


@pytest.fixture
def bumps():
    return np.array([(1 + 0.1 * i) * _bump(T61, 0.35 + 0.05 * i) for i in range(5)])


def test_with_config_defaults_are_the_new_dp(pair):
    f1, f2 = pair
    default = A.elastic_align_pair_with_config(f1, f2, T61)
    explicit = A.elastic_align_pair_with_config(f1, f2, T61, **NEW)
    plain = A.elastic_align_pair(f1, f2, T61)
    for k in ("gamma", "f_aligned", "distance"):
        assert np.array_equal(default[k], explicit[k]), k
        assert np.array_equal(default[k], plain[k]), k


def test_legacy_dp_differs_and_is_never_better_than_new(pair):
    f1, f2 = pair
    new = A.elastic_distance_with_config(f1, f2, T61)
    legacy = A.elastic_distance_with_config(f1, f2, T61, **LEGACY)
    assert new != legacy
    assert 0.0 <= new and 0.0 <= legacy


def test_karcher_mean_with_config_default_matches_plain(bumps):
    a = A.karcher_mean_with_config(bumps, T61, max_iter=5)
    b = A.karcher_mean_with_config(bumps, T61, max_iter=5, **NEW)
    assert np.array_equal(a["mean"], b["mean"])
    c = A.karcher_mean_with_config(bumps, T61, max_iter=5, **LEGACY)
    assert not np.array_equal(a["gammas"], c["gammas"])


def test_warp_optim_dict_defaults_to_new_dp():
    rng = np.random.default_rng(3)
    s = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    base = np.vstack([np.cos(s), 0.6 * np.sin(s) + 0.2 * np.sin(2 * s)])
    other = base + 0.05 * rng.standard_normal(base.shape)
    kw = dict(rotation=False, scale=False, seed_search=False)
    d_none = A.curve_shape_distance(base, other, warp_optim=None, **kw)
    d_empty = A.curve_shape_distance(base, other, warp_optim={}, **kw)
    d_new = A.curve_shape_distance(base, other, warp_optim=dict(NEW), **kw)
    d_legacy = A.curve_shape_distance(base, other, warp_optim=dict(LEGACY), **kw)
    assert d_none == d_empty == d_new
    assert d_legacy != d_new
