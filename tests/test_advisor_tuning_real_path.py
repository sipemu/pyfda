"""auto_tune / run_tuning_loop through the real registry, runners and diagnostics.

The other tuning tests inject ``_run_method`` / ``_build_diagnostics``; these
call fdars for real, which is where the registry lookup, the evaluation grid
and the runner/diagnostics key mapping are exercised.
"""

import sys

import numpy as np
import pytest

if sys.version_info < (3, 10):
    # The real path runs through the MCP dataset registry; mcp needs 3.10+.
    pytest.skip("mcp requires Python 3.10+", allow_module_level=True)

from fdars.advisor import auto_tune
from fdars.advisor._schema import Advice, Recommendation, TuneProposal
from fdars.advisor._tuning import _PARAM_REGISTRY, run_tuning_loop
from fdars.mcp._registry import registry


class _ProposeOnce:
    """Fake provider: one parameter proposal, then none (parse_failure)."""

    name = "fake"
    model = "fake-model"
    supports_native_structured_output = True

    def __init__(self, param, value):
        self._param, self._value, self._calls = param, value, 0

    def complete_structured(self, model_cls, messages, system):
        self._calls += 1
        delta = (
            TuneProposal(param=self._param, new_value=self._value, rationale="r")
            if self._calls == 1
            else None
        )
        return Advice(
            interpretation="i",
            recommendations=[
                Recommendation(
                    action="adjust",
                    kind="parameter",
                    rationale="r",
                    expected_effect="e",
                    evidence=["the diagnostics indicate an adjustment"],
                    parameter_delta=delta,
                )
            ],
            caveats=[],
        )


@pytest.fixture
def dataset_id():
    rng = np.random.default_rng(0)
    t = np.linspace(0, 1, 51)
    shifts = rng.uniform(-0.1, 0.1, 20)
    data = np.array(
        [np.exp(-((t - 0.3 - s) / 0.08) ** 2) * (1 + (i % 2)) for i, s in enumerate(shifts)]
    ) + rng.normal(0, 0.05, (20, 51))
    ds = registry.store_dataset(data, t)
    yield ds


@pytest.mark.parametrize(
    "method, proposal",
    [("smoothing", 20), ("basis", 10.0), ("fpca", 4), ("clustering", 3)],
)
def test_auto_tune_runs_on_real_path(dataset_id, method, proposal):
    spec = _PARAM_REGISTRY[method]
    result = auto_tune(
        dataset_id, method, max_steps=3, provider=_ProposeOnce(spec["param"], proposal)
    )
    assert result.trace.steps, f"{method}: no tuning step was recorded"
    assert result.trace.steps[0].target_before is not None


def test_basis_diagnostics_read_basis_nbasis_cv_output(dataset_id):
    from fdars.advisor import build_diagnostics
    from fdars.basis import basis_nbasis_cv

    data, t = registry.get_dataset(dataset_id)
    raw = basis_nbasis_cv(data, t, lambda_=1.0)
    diag = build_diagnostics(raw, "basis")
    assert diag["optimal_n_basis"] == raw["optimal_nbasis"]
    assert diag["optimal_gcv"] == pytest.approx(float(np.min(raw["scores"])))


def test_smoothing_guard_sees_the_curve_count(dataset_id, monkeypatch):
    """The edf guard gets the points per curve from the registry."""
    import fdars.advisor._tuning as tuning

    seen = []
    real = tuning._check_guards

    def spy(diag, thresholds, initial, n_obs=None):
        seen.append(n_obs)
        return real(diag, thresholds, initial, n_obs)

    monkeypatch.setattr(tuning, "_check_guards", spy)
    run_tuning_loop(
        dataset_id,
        "smoothing",
        {"n_basis": 15},
        "optimal_gcv",
        lambda params, history: {"n_basis": 20},
        max_steps=1,
        guard_thresholds={"optimal_edf": "upper_fraction"},
    )
    assert seen and all(n == registry.get_dataset(dataset_id)[0].shape[1] for n in seen)


def test_basis_guard_fires_at_upper_boundary():
    from fdars.advisor._tuning import _check_guards

    rule = {"optimal_n_basis": "at_upper_boundary"}
    inside = {"optimal_n_basis": 12, "n_basis_values": list(range(4, 21))}
    edge = {"optimal_n_basis": 20, "n_basis_values": list(range(4, 21))}
    assert _check_guards(inside, rule, inside) == []
    assert len(_check_guards(edge, rule, edge)) == 1


def test_smoothing_guard_compares_with_points_per_curve():
    from fdars.advisor._tuning import _check_guards

    rule = {"optimal_edf": "upper_fraction"}
    assert _check_guards({"optimal_edf": 40.0}, rule, {}, n_obs=51) == []
    assert len(_check_guards({"optimal_edf": 47.0}, rule, {}, n_obs=51)) == 1


@pytest.mark.parametrize("method, param, cap", [("fpca", "n_comp", 10), ("clustering", "k", 6)])
def test_tuned_parameter_capped_by_number_of_curves(dataset_id, method, param, cap):
    """n_comp <= n_curves // 2 and k <= n_curves // 3 (20 curves here)."""
    trace = run_tuning_loop(
        dataset_id,
        method,
        {param: 3},
        _PARAM_REGISTRY[method]["target_metric"],
        lambda params, history: {param: 15},
        max_steps=1,
        guard_thresholds={},
        argvals=registry.get_dataset(dataset_id)[1],
    )
    assert trace.steps[0].param_after == cap


@pytest.mark.parametrize("max_steps", [0, 21])
def test_max_steps_bounds(dataset_id, max_steps):
    with pytest.raises(ValueError, match="between 1 and 20"):
        auto_tune(dataset_id, "fpca", max_steps=max_steps, provider=_ProposeOnce("n_comp", 4))
