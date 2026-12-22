---
quick_id: 261222-ptp
type: quick
mode: quick
---

# Fix docs/align pages from the figure review

Findings: REVIEW-align.md (this directory). Dark-mode item X1 already fixed (extra.css).
Library state (fdars 0.15.1): elastic_align_pair_constrained/_penalized raise ValueError on length
mismatch (strict=False used to panic; plain elastic_align_pair still panics upstream, #114).
Upstream issues: karcher/shape mean drift, phase_amplitude_ratio = phase/total, naming:
https://github.com/sipemu/fdars/issues/114 ; phase_tolerance_band: https://github.com/sipemu/fdars/issues/109

Per page: fix ERRORs, IMPRECISE, COSMETIC; asserts for every numeric claim (keep FDARS_FENCE_OK);
verify with scripts/run_page_fences.py (with and without DOCS_FAST); SVGs rsvg-convert + SVGO gate.

Tasks (parallel, disjoint files):
- A: alignment-comparison, choosing-a-method, curve-shapes
- B: elastic-alignment, elastic-optimisers, sparse-elastic, landmark-registration
- C: banded-alignment, bayesian-alignment, tsrvf
- D: advanced-alignment, shape-analysis, alignment-inference (+ minor items on the OK pages)

Gate: full mkdocs build --strict.
