# Changelog

## v1.2.0 — 2026-12-14

Revision of the SAT 2027 manuscript: the decision rule carries a complete
proof set, minimum re-verification gets an exact integer algorithm and a
hardness result, the experiments are re-run on a fixed panel, and the
repository is organised around the new evidence.

- `sat2027/`: updated manuscript (19 pages; six vector figures, 18
  references), same source layout; `manuscript.pdf` replaced.
- `code/certrank/ticks.py`: canonical integer implementation of the decision
  rule, one-sided prefix minima, the union bound and the exact reversal
  dynamic programme.
- `code/tests/`: 62 unit tests, including the new certificate and lower-bound
  cases.
- `experiments/`: `audit.py` and `summarize.py` for the fixed-panel audit,
  `plots.py` for the six figures, `bench_clock.py` for fresh timing runs, and
  `reproduce.py` with 63 quick and 76 full checks.
- `results/`: fixed-panel outputs (`main_pairs.csv`, `cross_pairs.csv`,
  `elite.csv`, `other_years.csv`, `shared.csv`, `difficulty.csv`,
  `tie_order.csv`, `short_wall.csv`, `short_proxy.csv`, `clock.csv`,
  `summary.json`, `audit.json`, and the certificate tables), with a
  file-to-claim map in `results/README.md`.
- `data_sha256.json`: hashes for all 196 inputs.
- Removed the old `code/experiments/`, `code/results/`, `code/scripts/` and
  `docs/notes/` trees; every analysis now lives in `experiments/` with outputs
  in `results/`.
- `README.md`, `docs/derivations.md`, `docs/README.md`, `Makefile` and the CI
  workflow updated.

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

- `code/certrank/`: envelopes over all completions, the four-state decision
  rule, minimum re-verification (`k*`, `k*_rev`), the price model and the five
  re-verification arms.
- `code/experiments/`: one script per experiment of the manuscript; `make tables`
  regenerates the cited CSV/JSON.
- `code/results/`: the outputs cited by the manuscript, with a mapping in
  `code/results/README.md`.
- `data/`: SAT Competition 2022–2024 main and cloud tracks in long format,
  with `SHA256SUMS`.
- `paper/`: LaTeX sources and the compiled manuscript.
- `docs/`: the reasoning behind the rules, plus the author's working notes.
- 48 unit tests, a CI workflow, and a `Makefile` with `test`, `tables`,
  `boards`, `pdf`, `clean`.
