# Changelog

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
