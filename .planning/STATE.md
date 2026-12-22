---
gsd_state_version: "1.0"
milestone: v14.0
status: Awaiting next milestone
stopped_at: context exhaustion at 76% (2026-12-20)
last_updated: "2026-12-22T19:48:08.282Z"
last_activity: 2026-12-22
last_activity_desc: Milestone v14.0 completed and archived
state_head: 301a1a725ec7220385a48319e7338f5640fb80ba
progress:
  total_phases: 6
  completed_phases: 6
  total_plans: 17
  completed_plans: 17
milestone_name: fdars Software Paper — arXiv Preprint
current_phase: 90
current_phase_name: Close Gate + Citable Release
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-09-08)

**Core value:** A submission-ready arXiv software paper that makes `fdars`'s breadth and method-accuracy provably clear — every code snippet runs against the current API, every number is machine-derived from the live capability/reference maps, and every figure/table is regenerable by a single command.
**Current focus:** Phase 90 — Close Gate + Citable Release

## Current Position

Phase: Milestone v14.0 complete
Plan: —
Status: Awaiting next milestone
Last activity: 2026-12-22 - Seeded random depth bindings, release 0.15.2

## Performance Metrics

**Velocity:**

- Total plans completed (v13.0): 11; prior: 27 (v12.0), 29 (v11.0), 7 (v10.0), 17 (v9.0)
- Average duration: -
- Total execution time (v14.0): 0 hours

**By Phase (v14.0):**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 85 | 2 | - | - |
| 86 | 2 | - | - |
| 87 | 2 | - | - |
| 88 | 5 | - | - |
| 89 | 4 | - | - |
| 90 | - | - | - |

**Recent Trend:**

- Last 5 plans: -
- Trend: -

*Updated after each plan completion*
**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 85 P01 | 2 | 3 tasks | 5 files |
| Phase 85 P85-02 | 3 | 2 tasks | 10 files |
| Phase 86 P86-01 | 3 | 3 tasks | 6 files |
| Phase 86-single-source-of-truth-wiring-ci-gate P02 | 2 | 2 tasks | 1 files |
| Phase 87 P87-01 | 10 | 3 tasks | 5 files |
| Phase 87 P02 | 5min | 2 tasks | 3 files |
| Phase 88 P01 | 22 | 3 tasks | 10 files |
| Phase 88 P02 | 5 | 3 tasks | 15 files |
| Phase 88 P03 | 90 | 2 tasks | 2 files |
| Phase 88 P04 | 15 | 3 tasks | 3 files |
| Phase 88-front-matter-design-architecture-capability-tour P05 | 12 | 2 tasks | 2 files |
| Phase 89-case-studies-reproducible-figures P89-01 | 399 | 3 tasks | 7 files |
| Phase 89 P02 | 6 | 2 tasks | 4 files |
| Phase 89 P03 | 480 | 2 tasks | 4 files |
| Phase 89 P04 | 1950 | 2 tasks | 4 files |
| Phase 90-close-gate-citable-release P01 | 237s | 3 tasks | 5 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [v14.0 roadmap]: Phase numbering CONTINUES from v13.0 (starts at Phase 85; v13.0 ended at Phase 84) — no reset
- [v14.0 roadmap]: 6 phases (85–90), 23 requirements (MANU/PIPE/COMP/CASE/GATE/REL), fine granularity — infrastructure-first: scaffold+pipeline (85) → SSoT wiring + CI gate (86, drift tripwires functional before any prose cites a number) → comparison table + evidence (87, highest peer-review-rejection risk, precedes the tour that cites it) → front-matter/design/capability-tour prose (88) → case studies + figures (89, experiment-dependent) → close gate + citable release (90)
- [v14.0 roadmap]: Writing + reproducible-code milestone — NO `fdars-core` bump, NO new numerical bindings. New tree `paper/` at repo root (peer to `docs/`), plus `.github/workflows/paper.yml`, `CITATION.cff`, `comparison_evidence.md`. Reuses `scripts/docs_fig.py`, `docs/data/`, `_capability_map.json`, `_references_map.json`
- [v14.0 roadmap]: REL-01 (citable 0.13.0 release) folds into the close phase (90) alongside GATE-02/03/04 — the release is gated on human read-through approval + metadata finalization, not a standalone ship phase
- [v14.0 roadmap]: natbib + BibTeX (NOT biblatex/biber) — tectonic silently breaks biber in CI (`[?]` citations); decided before the first `paper.tex` commit (locked in Phase 85)
- [v14.0 roadmap]: NO local LaTeX — PDF compile is CI-only via tectonic (`wtfjoke/setup-tectonic@v4`); the local hard gate is the Python reproducible pipeline (empty `git diff paper/figures/` on re-run)
- [v14.0 roadmap]: Every numeric claim machine-derived — coverage counts from `_capability_map.json` via `assert_coverage.py` → `coverage_counts.tex` macros (non-zero on drift, no hardcoded `.tex` integers); bibliography from `_references_map.json` via `gen_refs_bib.py`; every snippet sourced from an executed `paper/code/` script, never hand-copied
- [v14.0 roadmap]: Deterministic matplotlib — `Agg` backend, module-top rcParams, per-figure `np.random.seed`, PDF with suppressed `CreationDate`; determinism gate = empty `git diff paper/figures/`
- [standing v6.0]: BLOCKING HUMAN manuscript read-through before milestone close (GATE-04, Phase 90) — same shape as the standing diagram/citation reviews; autonomous execution stops there
- [standing v6.0/v11.0]: ALL content phases run SEQUENTIALLY on `main` with `use_worktrees: false`
- [Phase 85]: Import fig/FDARS_COLORS from docs_fig (not reimplemented) — reuses established Agg+rcParams block via import side-effect
- [Phase 85]: save_figure() passes metadata={"CreationDate": None} suppressing PDF timestamp so git diff paper/figures/ is empty on re-run (PIPE-02)
- [Phase 85]: Makefile paper targets use plain python (same convention as docs targets); no tectonic invocation — PDF compile is CI-only (Phase 86)
- [Phase 85]: natbib+BibTeX only (NOT biblatex/biber) — tectonic silently emits [?] citations under biber; locked before first paper.tex commit
- [Phase 85]: \date{} left empty in paper.tex — no timestamp macros anywhere in paper.tex or section stubs; deterministic output enforced
- [Phase 85]: CITATION.cff preferred-citation doi field omitted entirely until Phase 90 assigns arXiv ID; identifiers.type=url used instead to avoid schema validation failure
- [Phase 86]: assert_coverage.py mirrors _coverage_counts() from generate_capability_dataset.py exactly; sorted macro keys ensure byte-identical re-runs (PIPE-03)
- [Phase 86]: gen_refs_bib.py emits @misc for all 47 non-uncurated entries (no journal/booktitle in map); cite-key = paper-key verbatim; double-braced titles; conditional doi/url (PIPE-04)
- [Phase 86]: paper.yml step order load-bearing: offline pipeline (gen_figures → assert_coverage --check → gen_refs_bib) before tectonic PDF compile so drift fails fast
- [Phase 86]: wtfjoke/setup-tectonic@v4 with github-token only (no biber-version for natbib+plain BibTeX)
- [Phase 86]: No maturin/fdars install in paper.yml Phase 86 — stdlib-only scripts; Phase 89 will extend for case study scripts
- [Phase 87]: evidence-first authoring: comparison_evidence.md before table; cells from RESEARCH.md dossiers verbatim, not from memory
- [Phase 87]: \FdarsVersion{0.12.0} macro in comparison_table.tex for single-point Phase 90 update to 0.13.0
- [Phase 87]: check_comparison.py SC-3 gate: escaped-ampersand sentinel split + prefix-match evidence lookup for fda 6.3.0 → fda
- [Phase 87]: DIMENSION_SUBMODULES transcribed from RESEARCH.md §fdars Column Derivation — dimension labels match _parse_table() output after _norm() strips LaTeX accents
- [Phase 87]: check_comparison.py added to paper-check recipe only (not paper: generation target); paper.yml step placed after gen_refs_bib and before Setup tectonic
- [Phase 88]: Use LaTeX listings (not minted) for snippet fragments: no -shell-escape, no pygments CI dependency, tectonic-friendly; proven in Phase 88 Plan 01
- [Phase 88]: Add python/fdars/** + src/** to paper.yml path filter so API changes re-trigger snippet drift gate (Pitfall 5 prevention, Phase 88 Plan 01)
- [Phase 88]: Use Fdata.depth() over module-level fraiman_muniz_1d — avoids PyO3 contiguous-float64 GOTCHA
- [Phase 88]: Metric family represented by lp_self_1d; frechet_mean/density_fda mentioned in prose (plumbing-heavy, no clean one-liner per RESEARCH)
- [Phase 88]: advisor_diag uses build_diagnostics only — LLM-free, offline, deterministic; advise() in prose only (PITFALL 7)
- [Phase 88]: Intro subdivided into three logical subsections (statement-of-need, FDA-background, contributions) rather than one monolithic section
- [Phase 88]: All 8 \citep keys in intro.tex verified against refs.bib before use; automated gate INTRO_OK confirms no unresolved keys
- [Phase 88]: Described PyO3 boundary as read-only views + layout conversion, not zero-copy, matching convert.rs source
- [Phase 88]: PyIrregFdata + irreg_fdata_from_lists named verbatim in represent.tex (never bare IrregFdata)
- [Phase 88]: All architecture/provenance counts use macros only (nsubmodules, nsklearnestimators, ndocpapers, ncoverage) — no hardcoded integers
- [Phase 88]: Verified all availability facts against pyproject.toml; used \nsklearnestimators macro instead of hardcoding 28
- [Phase 88]: Conclusion uses \npubliccallables, \nsubmodules, \ndocpapers macros only; no hardcoded count integers; roadmap-agnostic framing with no JOSS/JSS venue promises
- [Phase 89]: CV accuracy reported as live-computed 0.863 (not hardcoded research value 0.882) per T-89-02 mitigation — honest reproducible metric
- [Phase 89]: casestudies.tex finalized in 89-01; Wave-2 plans add only casestudyN.tex subfiles, no shared-file edits
- [Phase 89]: git diff --exit-code paper/figures/ determinism gate established in CI (paper.yml) and locally (make paper-verify)
- [Phase 89]: 89-02: Used karcher_mean on 30-curve subset for efficiency; align_to_target applied to all 240; converged=False expected and documented
- [Phase 89]: 89-02: Reported CV fold scores honestly including weak fold (0.405); mean CV R2=0.805 reported without adjustment
- [Phase 89]: Study 3 (CASE-03): ftsm_forecast called on raw Xfts (35x365) not model dict; honest caveat that 35 stations is shallow for FTS
- [Phase 89]: 89-04: Study-4 wine pipeline uses FPCATransformer -> sklearn LDA (not FPCKNNClassifier — double-FPCA); GridSearchCV n_jobs=1; best CV accuracy 0.961 at n_components=8 (live grid matches research verbatim)
- [Phase 90]: arXiv URL stays literal PLACEHOLDER in CITATION.cff — no fabricated DOI or arXiv ID (honesty constraint, T-90-02)
- [Phase 90]: Single atomic commit for 0.13.0 release prep; GATE-02 proven green before commit

### Pending Todos

None yet.

### Blockers/Concerns

- [milestone shape]: Writing + reproducible-code ONLY — no crate bump, no new bindings. New tree `paper/` (`paper.tex` + `sections/` + `refs.bib` + `figures/` + `code/`), `.github/workflows/paper.yml`, `CITATION.cff`, `comparison_evidence.md`.
- [stale API snippets — HIGHEST RISK]: every `.tex` snippet must flow from an executed `paper/code/` script (never copy-pasted); the pipeline runner is the hard local gate, re-verified at Phase 90 (GATE-02).
- [hardcoded coverage counts — MILESTONE-GATING]: derive all numbers as `\input{coverage_counts.tex}` macros; `assert_coverage.py` exits non-zero on drift; wired into CI before figures are committed (Phase 86).
- [inaccurate peer-comparison rows — reviewer-rejection risk]: ground every competitor cell in `comparison_evidence.md` (URL + version + date); ≥1 peer package spot-checked; blocking human review at Phase 90.
- [non-deterministic matplotlib]: `Agg` + fixed rcParams + per-figure seed + suppressed `CreationDate`; FreeType/font variance across platforms is the residual risk — generate/verify figures in CI (Phase 86/89 determinism gate).
- [tectonic + biblatex silent bib failure]: natbib + BibTeX only; locked before the first `paper.tex` commit (Phase 85).
- [arXiv self-containment]: close gate must test a clean-dir `pdflatex + bibtex` build with all figures committed under `paper/figures/` (GATE-03, Phase 90).
- [`journal` field missing in `_references_map.json`]: `gen_refs_bib.py` needs a resolved strategy (add venue during a curation pass, or emit `@misc`) — resolve in Phase 86.
- [FTS dataset structure]: verify `canadian_weather_precip.csv` slicing supports the forecast case study before the figure script — resolve in Phase 89.
- [package tick]: reversible 0.12.0 → 0.13.0 pairs with the citable release (REL-01); semver `v0.13.0` tag triggers PyPI publish — handed to user at Phase 90 close.

### Research Flags (from SUMMARY.md)

- Phase 86: verify tectonic caching + path-filter behavior (cache hit/miss when the library changes but `paper/` doesn't) before deploying `paper.yml`.
- Phase 87: spot-check peer-package coverage facts (scikit-fda `check_estimator` status, FDApy v1.x, R refund) against CRAN/PyPI/arXiv before finalizing the table.
- Phase 89: confirm `canadian_weather_precip.csv` structure supports multi-year slicing for the FTS case study before writing the figure script.

## Deferred Items

| Category | Item | Status | Deferred At |
|----------|------|--------|-------------|
| Venue | VENUE-01: JOSS short-form draft (750–1750 words, "state of the field") derived from the arXiv manuscript | future | v14.0 init |
| Venue | VENUE-02: JSS/SoftwareX full-template reshaping with complete API reference | future | v14.0 init |
| References | REF-FUT-01: complete the uncurated `N/437` tail + a coverage floor once curation stabilizes | future | v13.0 init |
| References | REF-FUT-02: opt-in live DOI/URL liveness resolve (`FDARS_ONLINE_CHECKS=1`) run before close — never in CI | future | v13.0 init |
| Documentation | CARD-FUT-01: gallery/card grid for the Advisor + sklearn landing pages | future | v12.0 init |
| Documentation | DEPTH-FUT-01: depth sweep of any older thin pages beyond the v11.0-era set | future | v12.0 init |
| verification_gap | Phase 59 closed via override — no formal `59-VERIFICATION.md`; deliverables shipped | acknowledged | v9.0 close |
| diagram_review | DOCS-03 blocking human diagram review never explicitly approved — now moot (SVG live) | acknowledged | v9.0 close |
| Diagrams | DIAG-FUT-01b: full dark-mode / theming adaptation of the diagram set | future | v10.0 init |
| Diagrams | DIAG-FUT-03: palette / typography re-theme | future | v10.0 init |
| sklearn | FUT-01: `set_output(transform="pandas")` / DataFrame output API | future | v9.0 init |
| sklearn | FUT-02: re-evaluate EXCLUDED methods if fdars-core exposes stored-model/template-free variants | future | v9.0 init |
| sklearn | FUT-03: sklearn 1.7+ support once Python 3.9 is dropped | future | v9.0 init |
| SDK | ANTHROPIC-1X: full `anthropic` 1.x migration (drops Python 3.9) — its own milestone | future | v8.0 init |
| Transport | HTTP-01 / FUT-01: HTTP/SSE MCP transport (stdio shipped v2.0) | v3.x/future | v2.0 close |
| Core | `linalg`-gated `ridge_regression_fit` (Rust 1.84+ > MSRV 1.83) | out of scope | v6.0 init |

## Session Continuity

Last session: 2026-12-19T23:29:21.020Z
Stopped at: context exhaustion at 76% (2026-12-20)
Resume file: None

## Operator Next Steps

- Start the next milestone with /gsd-new-milestone

## Quick Tasks Completed

| # | Description | Date | Commit | Status | Directory |
| --- | ------------- | ------ | -------- | -------- | ----------- |
| 1 | fdars-plugin-marketplace · In-repo Claude Code plugin marketplace (`.claude-plugin/marketplace.json` + `.claude/.claude-plugin/plugin.json`) exposing the fdars-advisor + fdars-capabilities skills via `source: "./.claude"`; README note added; `claude plugin validate .` passed | 2026-09-18 | — | complete ✓ | — |
| 261221-l2a | Fix pyfda-side bugs from docs review: Fdata depth/distance dispatch, 2-D surface layout, elastic length guard, Lp p=inf, optim_bandwidth h range, fosr docstring | 2026-12-21 | ce8be7a | — | [261221-l2a-fix-pyfda-side-bugs-from-docs-review-fda](./quick/261221-l2a-fix-pyfda-side-bugs-from-docs-review-fda/) |
| 261221-lw9 | Fix docs/examples pages from figure review | 2026-12-21 | 4d48e4e | — | [261221-lw9-fix-docs-examples-pages-from-figure-revi](./quick/261221-lw9-fix-docs-examples-pages-from-figure-revi/) |
| 261221-uc9 | Fix docs/represent pages from figure review | 2026-12-21 | 68c404a | — | [261221-uc9-fix-docs-represent-pages-from-figure-rev](./quick/261221-uc9-fix-docs-represent-pages-from-figure-rev/) |
| 261222-br1 | Fix docs/learn pages from figure review | 2026-12-22 | ca068b2 | — | [261222-br1-fix-docs-learn-pages-from-figure-review](./quick/261222-br1-fix-docs-learn-pages-from-figure-review/) |
| 261222-ptp | Fix docs/align pages from figure review | 2026-12-22 | 1300aa7 | — | [261222-ptp-fix-docs-align-pages-from-figure-review](./quick/261222-ptp-fix-docs-align-pages-from-figure-review/) |
| 261222-pub | Fix analyze, regression, inference, monitoring, advisor, sklearn pages from figure review | 2026-12-22 | 4fd5a47 | — | [261222-pub-fix-docs-analyze-regression-inference-mo](./quick/261222-pub-fix-docs-analyze-regression-inference-mo/) |
| 8 | Seed for random_projection/random_tukey depth; release 0.15.2 | 2026-12-22 | 301a1a7 | — | — |
