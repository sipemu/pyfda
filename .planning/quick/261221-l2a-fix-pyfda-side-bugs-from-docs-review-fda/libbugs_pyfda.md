# pyfda / fdars-core 0.49.1 suspected-bug verification (2026-12-21)
Repros: /tmp/claude-1000/-home-simonm-projects-rust-pyfda/fd98eceb-cd1b-4607-8534-38d49346d28e/scratchpad/libbugs/{b12,b1b,b3,b3b,b4,b5}.py (fdars 0.15.0, .venv)

1. Fdata.depth -- CONFIRMED (pyfda Python, fdata_class.py:959-962 `fn(self.data, ref_data, **kwargs)`).
   1-D: kernel_functional_spatial -> TypeError missing 'argvals'. Worse, SILENT: functional_spatial and
   random_projection_deriv take argvals=None -> uniform [0,1] grid, so the real grid is ignored. Non-uniform
   grid (t=u^3): |fd.depth - native(argvals=t)| max = 0.042 (FS), 0.133 (RPD, seed=1).
   2-D: "band" -> AttributeError (no band_2d; same for modified_band/MEI); others run (but see item 3 layout).
   Fix (pyfda): in depth(), for 1-D pass argvals=self.argvals when the native fn has an `argvals` param
   (kernel_functional_spatial, functional_spatial, random_projection_deriv); raise a clear ValueError for
   methods without a _2d variant.

2. Fdata.distance -- CONFIRMED, but RAISES (no silent misbinding found) (pyfda Python, fdata_class.py:985-987).
   1-D self+cross: dtw (TypeError 'p'), soft_dtw/soft_dtw_div ('gamma'), fourier ('n_basis') all fail since
   argvals (ndarray) lands in the scalar slot; lp, hausdorff, hshift OK. Silent misbinding would only occur for
   a length-1 grid. 2-D: every method fails (lp/hausdorff _self_2d/_cross_2d need argvals_s, argvals_t
   separately; wrapper passes the tuple as one arg).
   Fix (pyfda): dispatch table: grid-taking {lp, hausdorff, hshift} -> pass argvals (2-D: *self.argvals);
   grid-free {dtw, soft_dtw, soft_dtw_div, fourier} -> call fn(data[, other], **kwargs).

3. Fdata 3-D surface layout -- CONFIRMED, silent wrong numbers (pyfda Python, fdata_class.py:176
   `data.reshape(n, m1*m2)` = C order, s-major). fdars-core expects column-major, s fastest: idx = si + ti*m1
   (fdars-core src/fdata.rs:1075/1079 deriv_2d; src/helpers.rs:192 simpsons_weights_2d used by lp_*_2d).
   f(s,t)=3s, m1=5, m2=7: deriv_2d on C-flat -> ds mean 0.429 (range 0..3), dt mean 1.479 (should be 3 / 0);
   on F-flat -> ds=3.000 exactly, dt=0. Fdata(surf).deriv() gives ds in {0,1.5,3} -> wrong.
   lp_self_2d (s on [0,1], t on [0,10], diff=1{s<0.3}): Simpson truth 2.0412; F-flat 2.0412, C-flat 1.9484.
   Pointwise/order-invariant ops (mean_2d, FM depth, sup-norm) are unaffected. pyfda Rust docstrings
   (fdata_mod.rs:35,114 "shape (n_obs, m1*m2)") never state the flattening order -> doc gap too.
   Fix (pyfda): flatten with order="F" in __init__ and use order="F" in every internal reshape back to
   (n,m1,m2) (fdata_class.py:554 _norm_2d, :1012 int_simpson, plot helpers); document "column-major,
   s varies fastest (idx = i + j*m1)" in all *_2d docstrings. Not an upstream bug.

4. Lp with p=inf -- CONFIRMED, upstream fdars-core. Every pair/norm returns 1.0 (true sup dists 3.0/0.5/2.754;
   norms 0/3/0.5 -> all 1.0, even for the zero curve): sum(|d|^inf * w)^(1/inf) = x^0 = 1.
   Affected: metric.lp_self_1d/lp_cross_1d/lp_self_2d (fdars-core src/metric/mod.rs:83-87
   lp_weighted_distance generic branch), fdata.norm_lp_1d (src/fdata.rs:777 norm_lp_1d generic branch),
   hence Fdata.norm(inf) [1-D] and Fdata.distance(p=inf). Fdata.norm(inf) for 2-D is correct (pure numpy).
   p=1e6 gives inf/0 (overflow) -- no usable workaround.
   Fix (upstream sipemu/fdars): `if p.is_infinite() { max_k |d_k| }` branch in lp_weighted_distance and
   norm_lp_1d (and reject p<=0/NaN). Interim pyfda guard: in metric/norm wrappers, if isinf(p) compute
   max|x_i - x_j| in numpy (or raise ValueError).

5. basis_to_fdata_1d / fdata_to_basis_1d domain -- DESIGN ISSUE (works as coded, misleading). Basis domain is
   [min(argvals), max(argvals)] of whatever grid is passed (fdars-core src/basis/bspline.rs:116-119,
   src/basis/fourier.rs:24-26; via basis/projection.rs:194 evaluate_projection_basis). No rangeval/knots/period
   argument in either function (pyfda or core). Fit on t in [0,1], reconstruct on t[:51]=[0,0.5]: bspline err
   vs truth 1.411, but matches truth at 2*sub to 0.001 -> basis stretched. Fourier same (period = grid span).
   Workaround exists: bspline_basis_from_knots + construct_bspline_knots(t_min,t_max,...) /
   fourier_basis_with_period. Fix: upstream add optional `range: Option<(f64,f64)>` to fdata_to_basis /
   basis_to_fdata; pyfda expose `rangeval=None` kwarg. Short-term pyfda: docstring warning "argvals must
   span the same domain used for fitting".
