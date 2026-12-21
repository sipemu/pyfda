---
phase: quick-261221-l2a
plan: 01
subsystem: fdars-bindings
tags: [metric, fdata, depth, alignment, smoothing, regression, test-first]
status: complete
dependency-graph:
  requires: []
  provides:
    - "sup distance/norm for p=inf in lp_self_1d, lp_cross_1d, lp_self_2d, lp_cross_2d, norm_lp_1d (QFIX-LPINF)"
    - "p<=0/NaN rejection in the same five bindings plus Fdata.norm (QFIX-LPINF)"
    - "Fdata.depth grid-aware dispatch for functional_spatial/kernel_functional_spatial/random_projection_deriv (QFIX-DEPTH)"
    - "Fdata.distance grid vs grid-free dispatch for 1-D and 2-D (QFIX-DIST)"
    - "column-major (order=\"F\") 2-D surface storage end-to-end in Fdata (QFIX-LAYOUT)"
    - "layout docstrings on all 13 native *_2d functions (QFIX-LAYOUT)"
    - "ValueError instead of PanicException on elastic pair length mismatch, strict=False (QFIX-ELASTIC)"
    - "optim_bandwidth h_min/h_max pairing + range validation (QFIX-BW)"
    - "fosr intercept docstring (QFIX-FOSR)"
  affects:
    - "docs/learn/derivatives.md, docs/reference/depth.md, docs/reference/fdata.md, docs/reference/metric.md, docs/represent/distance-metrics.md (output changes with this fix; not edited, follow-up)"
tech-stack:
  added: []
  patterns:
    - "Rust: pyfunction input validation raises PyValueError before dispatching to an infallible fdars-core call, rather than letting a Rust panic escape as PanicException"
    - "Python: frozenset dispatch tables (_DEPTH_ARGVALS_1D, _DIST_GRID, _DIST_GRID_FREE) drive Fdata.depth/distance method routing instead of blind getattr + positional-arg forwarding"
key-files:
  created:
    - tests/test_v0151_fixes.py
  modified:
    - python/fdars/fdata_class.py
    - src/metric_mod.rs
    - src/fdata_mod.rs
    - src/depth_mod.rs
    - src/alignment_mod.rs
    - src/smoothing_mod.rs
    - src/regression_mod.rs
decisions:
  - "Kept the approved extra optim_bandwidth range check (0 < h_min < h_max, not just 'both or neither') per orchestrator note — no docs caller passes an inverted/non-positive range, and it closes the same class of silently-wrong-input gap as the one-sided case"
  - "sup_distance_matrix computes directly from the numpy view (no FdMatrix round trip) and uses explicit NaN-preserving comparisons instead of f64::max, which would silently drop NaN"
  - "Test file tests/test_v0151_fixes.py was written in full before Task 1's implementation (all 8 classes) instead of incrementally appended per task; RED was still confirmed per task by running pytest -k against the relevant classes before each fix, so the red-green discipline held even though the file-level diff doesn't split cleanly across the three commits"
metrics:
  duration: ~45min
  tasks: 3
  files: 8
  commits: 3
  plan_head_before: 9dd2b5ea2a1b70a851407fcb59b4c5d1c5a75a9c
  plan_head_after: ce8be7a4650b5151b4d3073b44c9ea20182bd6b9
actuals:
  tokens: 13589
  tasks: 3
  commits: 3
---

# Quick Task 261221-l2a: Fix pyfda-side bugs from docs review (fda) Summary

Test-first fixes for seven pyfda-side bugs found in the 2026-12-21 docs review: p=inf Lp distances/norms silently returning 1.0, `Fdata.depth`/`Fdata.distance` ignoring or mis-binding the evaluation grid, 2-D surfaces stored in the wrong (C, not column-major) order, elastic alignment panicking instead of raising on a length mismatch, `optim_bandwidth` silently ignoring a one-sided `h_min`/`h_max`, and an undocumented internal intercept in `fosr`.

## What Was Built

Three atomic commits, each test-first (RED confirmed via a filtered `pytest -k` run against the current `.so` before implementing, GREEN confirmed after rebuilding with `maturin develop --release`):

1. **`6e197a9` fix(metric): sup distance/norm for p=inf in Lp bindings, reject p<=0/NaN** (QFIX-LPINF)
   - `check_lp_exponent` and `sup_distance_matrix` helpers added to `metric_mod.rs`.
   - `lp_self_1d`, `lp_cross_1d`, `lp_self_2d`, `lp_cross_2d` (metric_mod.rs) and `norm_lp_1d` (fdata_mod.rs) now compute the true sup distance/norm for `p = inf` directly from the numpy view, and reject `p <= 0` or NaN with `ValueError`.
   - `Fdata._norm_2d` (fdata_class.py) validates `p` the same way for 2-D data (the existing inf branch there was already correct and untouched).

2. **`4d52dd4` fix(fdata): grid-aware depth/distance dispatch, column-major 2-D surface layout** (QFIX-DEPTH, QFIX-DIST, QFIX-LAYOUT)
   - `Fdata.depth` now passes `self.argvals` (overridable by an explicit kwarg) to `functional_spatial`, `kernel_functional_spatial` and `random_projection_deriv` on 1-D data, and raises `ValueError` (not `AttributeError`) for a method with no variant for the data's dimensionality.
   - `Fdata.distance` dispatches `lp`/`hausdorff`/`hshift` with the grid unpacked per dimension, and `dtw`/`soft_dtw`/`soft_dtw_div`/`fourier` (1-D only) without a grid argument; unsupported method/dimension combinations raise `ValueError`.
   - `Fdata.__init__` now flattens `(n, m1, m2)` surfaces column-major (`order="F"`), matching fdars-core's internal layout; a new `_as_surfaces()` helper replaces the two C-order reshapes in `_norm_2d` and `int_simpson`.
   - All 13 native `*_2d` functions across `fdata_mod.rs`, `depth_mod.rs` and `metric_mod.rs` now document the column-major layout ("s varies fastest") in their docstrings.

3. **`ce8be7a` fix(bindings): elastic pair length guard, optim_bandwidth h_min/h_max pairing, fosr intercept docstring** (QFIX-ELASTIC, QFIX-BW, QFIX-FOSR)
   - `alignment_mod.rs`: `check_pair_lengths` validates curve/argvals lengths before the infallible core call in `elastic_align_pair_penalized` and `elastic_align_pair_constrained`'s non-strict path, turning a `PanicException` into `ValueError`. The strict path's `try_*` validation is untouched.
   - `smoothing_mod.rs`: `optim_bandwidth` now requires `h_min`/`h_max` together (or neither) and rejects a non-positive or inverted range (`0 < h_min < h_max`) — the latter is the orchestrator-approved extra beyond the originally scoped one-sided check.
   - `regression_mod.rs`: `fosr`'s docstring now states that an intercept function `mu(t)` is added internally and that `predictors` must not include a column of ones.

## Verification

- `tests/test_v0151_fixes.py` (new, 8 classes, 52 tests): all pass. Each class was confirmed RED against the pre-fix `.so` before its fix landed (10/11/8 failures respectively across the three commits; see the `TestLpInfinity` / `TestDepthDispatch`+`TestDistanceDispatch`+`TestSurfaceLayout`+`TestTwoDLayoutDocs` / `TestElasticLengthGuard`+`TestOptimBandwidthRange`+`TestFosrDocstring` groupings).
- Full suite: `pytest tests/ -q` → **6442 passed, 94 skipped, 2 xfailed**, no failures. No pre-existing unrelated failures to document.
- `cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`: clean after every commit.
- Gate baselines (per Task 2's `<done>`): C-order surface reshape (`reshape(self.n_obs, m1, m2)` with no `order="F"`) count went from 2 to 0; `"s varies fastest"` doc count went from 0 to 13 (exactly the 13 native `*_2d` functions). Task 3's stale constrained-docstring clause (`"mismatched lengths misalign"`) count went from 1 to 0.

## Deviations from Plan

### Auto-fixed Issues

None — no Rule 1/2/3 auto-fixes beyond what the plan specified (the extra `optim_bandwidth` range check was pre-approved by the orchestrator, not a Rule 2 addition made unilaterally).

### Process Deviation (documented, not a Rule 1-4 case)

**Test file written in full upfront instead of incrementally per task.** The plan's per-task `<action>` text describes creating `tests/test_v0151_fixes.py` with only `TestLpInfinity` in Task 1, then appending further classes in Tasks 2 and 3. All 8 test classes were instead written in a single `Write` call before Task 1's implementation began, so the file was fully present after commit `6e197a9` and Task 2/3 commits show no diff to the test file itself. The RED-before-GREEN discipline was still followed at the test-class level: before each task's fix, the relevant classes were run with `pytest -k <ClassName or group>` against the pre-fix `.so` and confirmed failing (documented per-task above and in the verification section), then re-run after the fix to confirm GREEN. This is a file-organization deviation, not a testing-rigor one.

## Known Stubs

None.

## Follow-up for the docs pass (not edited here, per plan's explicit "do NOT edit" instruction)

Read-only grep found 5 docs pages whose example output changes with the QFIX-LAYOUT fix (they either build a 2-D `Fdata`/manually flatten a surface, or call a native `*_2d` function directly):

- `docs/learn/derivatives.md` — manually flattens a surface array before calling `deriv_2d`; worth checking it already uses column-major order (if not, its example output was already silently wrong and is now a visible discrepancy against `Fdata.deriv()`).
- `docs/reference/depth.md`
- `docs/reference/fdata.md`
- `docs/reference/metric.md`
- `docs/represent/distance-metrics.md`

Also pending (per the plan's upstream findings, not actioned here): report the fdars-core 0.49.1 p=inf Lp bug and the elastic-alignment infallible-variant panics to `sipemu/fdars` upstream.

## Self-Check: PASSED

All created/modified files exist on disk (`tests/test_v0151_fixes.py`, `python/fdars/fdata_class.py`, `src/metric_mod.rs`, `src/fdata_mod.rs`, `src/depth_mod.rs`, `src/alignment_mod.rs`, `src/smoothing_mod.rs`, `src/regression_mod.rs`). All three commit hashes (`6e197a9`, `4d52dd4`, `ce8be7a`) are ancestors of HEAD.
