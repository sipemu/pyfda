# Task A summary (andrews-wine*, biopharma-monitoring, inline-monitoring)

All review findings for the 6 pages reproduced under fdars 0.15.1 and were fixed.
- andrews-wine: upper-tail magnitude-shape score (wine 81 no longer a false shape outlier; real one is 158); outliergram, wine 121 and Mahalanobis prose match the data.
- andrews-wine-clustering: cluster -> cultivar colour mapping; fanova p = 0.001 (permutation floor); low-harmonic claim dropped.
- andrews-wine-intro: legend proxies via Line2D; n_obs / n_points as properties.
- andrews-wine-qc: pooled-fence and calibration-split (29 of 59) claims, trimmed mean after trimming drawn, tolerance-band coverage computed, wine 146 diagnostic text fixed.
- biopharma-monitoring: EWMA carry-over explained, detection time tied to the checkpoint grid, ncomp = 2, legends moved.
- inline-monitoring: T2 / SPE / EWMA panels split; FPR framed as OR of two 1 % tests (~2 %); EWMA "~1 sigma".
Asserts on every numeric prose claim; run_page_fences passes on all 6; SVGs rendered and SVGO-idempotent.
Open: none.
