---
quick_id: 261222-br1
status: complete
---

# docs/learn fixes from the figure review

- smoothing: knn_gcv k=1 shown with note (sipemu/fdars#112); optim_bandwidth with explicit h_min/h_max and note (#111); EDF/GCV numbers; AIC vs GCV; lambda sweep; fdata_to_basis_1d tuple; diagram title.
- derivatives: acceleration sign in diagram; noise range; boundary artefact out of the triptych; pubertal-window features and clustering; 2-D partial derivatives via Fdata (column-major), checked against the analytic truth.
- irregular-sampling: basis evaluation stretches, not extrapolates (#114); domain edges in each sample; explicit h range; diagram dots on the curve.
- introduction, custom-plotting, simulation: stale shapes, fd.distance dtw/soft_dtw/fourier (0.15.1), fdars.plot exists, wiener/KL smoothness claims, noise levels, diagram captions.
- Landing page thumbnails: elastic-alignment, growth, Canadian weather, scalar-on-function; dark-mode label contrast.
- references.md (+ generator): "33 of 599 callables" (571 are public).
Not reproduced: fd.distance 500x500 timing (milliseconds holds); fdata_class 3-D reshape (fixed in 0.15.1).
