---
quick_id: 261221-uc9
status: complete
---

# docs/represent fixes from the figure review

All review findings re-checked under fdars 0.15.1; reproduced except: imputation.svg footer overlap, basis-representation "extrapolates" claim (page makes none).
- A interpolation: order=2 + warning linking sipemu/fdars#110 (cubic blows up to ~5e5 on growth grid), "exact interpolation" claims removed. basis-representation: legend, CV example, lambda sweep narrative, Fourier n_basis parity, sentinels. imputation: irregular-grid claim. optimal-design: label clipping.
- B distance-metrics: p=inf note (pyfda >= 0.15.1, #113), soft-DTW, amplitude/phase correlation, self-distance matrix narrative, sentinels. dtw-toolkit: DBA vs soft-DTW. elastic-ts-distances: metric row set. andrews-transformation: native andrews_transform binding, PVE, cluster colours.
- C depth-functions: half_region / ERL descriptions, outlier claims per method, bandwidth sweep non-monotone, 2-D variants (6 of 10), RPD section, sentinels. streaming-depth: scaled FM formula, alarm counts, EWMA run lengths.
- D fpca: PC2 interpretation (high = late maturer), PVE vs total variance, scree. pace-fpca: score formula, bandwidth example. elastic-fpca: amplitude modes via fpca on aligned data, tangent space at Karcher mean warp, PVE.
- scripts/run_page_fences.py dedents fences inside admonitions.

Open (code, later patch): basis_nbasis_cv docstring says lambda_=1.0 default but signature is 0.0; random_tukey_1d / random_projection_1d have no seed parameter (non-deterministic docs output).
