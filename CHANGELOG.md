# Changelog

## v1.1.0 — 2026-12-14

SAT 2027 submission: LIPIcs manuscript, reproducibility harness for the
headline numbers, and the new data sets.

- `sat2027/`: LIPIcs (`lipics-v2021` v3.1.3) manuscript — `main.tex`,
  `refs.bib`, `sections/01–09`, vector figures, class file and compiled PDF;
  replaces `paper/`.
- `experiments/`: `reproduce.py` (22 headline checks; `--full` re-derives the
  268-pair two-cap table), paired bootstrap (`stats_ci.py`), elite-ten stress
  test (`stress_real.py`), wall-clock price study (`real_price_big.py`) and
  figure scripts (`fig_*.py`).
- `code/results/`: new outputs `fig_envelopes.json`, `stats_ci.json`,
  `stress_*.csv`, `real_price_big.*`, `reproduce_log.json`.
- `data/`: added `r3sat/` (40 CNFs) and `r3sat120/` (120 CNFs for the
  wall-clock study); `SHA256SUMS` covers every data file.
- `code/`: refreshed `certrank/` and experiment drivers; 48 unit tests.
- `Makefile`: `reproduce`, `reproduce-full`; `pdf` builds `sat2027/main.tex`
  with BibTeX.
- `docs/`: pointers updated to `sat2027/manuscript.pdf`.

## v1.0.0 — 2026-12-13

Initial public release, matching the manuscript as submitted.

- `code/certrank/`: envelopes over all completions, the four-state decision rule, minimum
  re-verification (`k*`, `k*_rev`), the price model and the five re-verification arms.
- `code/experiments/`: one script per experiment of the manuscript; `make tables` regenerates the
  cited CSV/JSON.
- `code/results/`: the outputs cited by the manuscript, with a mapping in `code/results/README.md`.
- `data/`: SAT Competition 2022–2024 main and cloud tracks in long format, with `SHA256SUMS`.
- `paper/`: LaTeX sources and the compiled manuscript.
- `docs/`: the reasoning behind the rules, plus the author's working notes.
- 48 unit tests, a CI workflow, and a `Makefile` with `test`, `tables`, `boards`, `pdf`, `clean`.
