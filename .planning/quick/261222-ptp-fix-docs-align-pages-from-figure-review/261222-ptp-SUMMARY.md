---
quick_id: 261222-ptp
status: complete
---

# docs/align fixes from the figure review

- alignment-comparison: constrained warps shown with landmark_register (piecewise-linear vs monotone cubic stated correctly) and RBFGS-constrained; bending energies measured; hybrid-mean artefact explained; phase/amplitude bars visible.
- choosing-a-method, curve-shapes: residual floors (0.03-0.06 default DP, 0.02 RBFGS); passes consistent with alignment-inference.
- elastic-alignment: mean_variance_reduction is the pointwise post/pre ratio; gamma' > 1 compresses; warp_statistics band is the mean warp's CI.
- elastic-optimisers, banded-alignment, bayesian-alignment: load-dependent timing ranges; band edges and diagram warp path; Bayesian example rescaled so the likelihood moves the warp.
- sparse-elastic, landmark-registration: mean ranking; landmark detection failure mode.
- tsrvf: shape-variation example (amplitude is normalised away), cumulative variance claim corrected.
- advanced-alignment, shape-analysis, alignment-inference: geodesic pinch spike explained, partial-match floor, timings, shape-analysis subtitle (no scale invariance by default), block-mean distances.
- FDARS_FENCE_OK added to every exec fence in docs/align.
Not reproduced: elastic-optimisers band_frac "quarter of the time" holds (22-27 %); pCN vs infHMC 2-3x holds.
