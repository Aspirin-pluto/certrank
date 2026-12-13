# certrank — certifying cross-budget solver comparisons

[![tests](https://github.com/Aspirin-pluto/certrank/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/Aspirin-pluto/certrank/actions/workflows/test.yml)

Code, data and manuscript for *Certifying Cross-Budget Solver Comparisons from Heterogeneous
Capped Logs: Minimum Re-Verification and the Price of a Record*.

Ruilin Li, Xinjiang University · 2840580454@qq.com

**Status.** Manuscript under review. This repository is the reference implementation and the
archive of the experiments reported in it; `paper/manuscript.pdf` is the compiled manuscript for
the current commit.

## 1. The problem

A competition table reports a mean runtime under a time cap. A run cut at *c* is recorded only as
"not finished within *c*", so each record is a one-sided interval [*c*, *H*]. When caps differ
between tracks, the published log cannot in general decide even the **sign** of a comparison: the
same pair can be ahead at one budget and behind at another. Treating the log as a sample, or as
uncensored runtimes, produces verdicts that no completion of the log supports.

## 2. What this repository contains

- A four-state decision rule (A wins / B wins / reversal / undecided) computed from lower and upper
  envelopes over **all** completions consistent with the log, decided on at most 4n+2 breakpoints.
- The minimum re-verification problem: which censored records must be re-run to settle a verdict,
  with an exact count for one-sided verdicts under a shared cap and a bracket for reversals.
- The price model: a record's cost, in cap-seconds, is its old cap; cheapest-first re-verification
  is near-optimal on the shipped archives.
- Every table of the manuscript, regenerable from `code/experiments/`.

## 3. Results at a glance

Section numbers refer to the manuscript.

| Result | Value |
|---|---|
| Scenarios settled without a false verdict (2022–2024 main tracks) | 60 / 60 |
| Records bought by cheapest-first, against offline minima | 36.10 / 74.40 / 91.75 vs 18.05 / 44.85 / 57.65 |
| Billed time spent, relative to full replay | 0.9% / 16.9% / 25.5% |
| Saving on sign-changing records only | 97.9% / 62.9% / 61.5% |
| Real two-cap archive: cross-track pairs settled | 85.8% of 268 (14.2% abstained) |
| Union bound exact on random reversal archives | 88.8% of 3 000 |
| Blind-to-clairvoyant ratio, constructed family | 1.981 at N = 256 |

## 4. Layout

```
paper/                    main.tex, refs.tex, sections/, figs/, manuscript.pdf
code/
  certrank/               library: archive, certification, pricing, cover, ingest
  experiments/            one script per experiment; see experiments/README.md
  results/                outputs cited by the manuscript; see results/README.md
  scripts/                conversion of the raw competition archives
  tests/                  48 unit tests
data/
  raw/sc2022, sc2023, sc2024   competition result tables, long format
  README.md, SHA256SUMS        provenance, caps, checksums
docs/                     derivation notes, experiment log, provenance of the numbers
Makefile                  test / tables / tables-extra / boards / pdf / clean
```

## 5. Reproduce

Python ≥ 3.10 and NumPy ≥ 2.0 (tested with Python 3.14.7 and NumPy 2.5.3). No GPU, no network
access, no solver binaries: everything is computed from the logs in `data/`.

```bash
pip install -r requirements.txt
make test       # 48 unit tests, about 10 s
make tables     # regenerates every CSV/JSON in code/results that the manuscript cites
```

`make tables` runs the analyses behind Tables 1–6 in about sixteen minutes on one core; the
three `control_nosignal.py` runs take about eleven of those minutes, `stats_paired.py` about one,
and `union_tightness.py` about one and a half. The three instance boards are
produced by the runner and stay fixed across those analyses; `make boards` regenerates them under
the names the analyses read:

```bash
cd code
python experiments/real_runner.py --year 2023 \
    --A SBVA-sbva_cadical --B Kissat_MAB_prop \
    --n 80 --scenarios 20 --inst_seed 0 --out results/real_board_2023_v4.csv
```

`make tables-extra` covers the domain experiments behind Tables 4 and 5. It needs solver bindings
that the core package does not: install them with `pip install -r requirements-extra.txt`
(HiGHS and GLPK for the 0-1 programming runs, PySAT for the CNF runs). Nothing in it is needed
for Tables 1-3.

`code/experiments/README.md` maps each script to the output it writes. Raw logs are converted to
the canonical CSVs by `code/scripts/`; `data/raw/` already holds the converted files.

## 6. Data

`data/raw/` holds the main-track and cloud-track tables published by the SAT Competition
organisers for 2022, 2023 and 2024, converted to long format. `data/README.md` gives the columns,
the cap in force in each year and on each track, the sentinel convention for timeouts, and the
terms of use. `data/SHA256SUMS` pins the files.

## 7. Building the manuscript

`paper/main.tex` compiles with pdfLaTeX, no shell escape and no external packages beyond TeX Live:

```bash
make pdf          # runs pdflatex twice in paper/
```

or upload `paper/` to Overleaf. `paper/manuscript.pdf` was compiled from these sources on
2026-12-13, and the board files it reads ship under the names it prints.

## 8. Licence

Code: MIT (`LICENSE`). Manuscript text and figures: all rights reserved by the author.
Competition data: terms of the SAT Competition organisers (`data/README.md`).

## 9. Citation

```bibtex
@article{li2026certifying,
  title  = {Certifying Cross-Budget Solver Comparisons from Heterogeneous Capped Logs:
            Minimum Re-Verification and the Price of a Record},
  author = {Li, Ruilin},
  year   = {2026},
  note   = {Manuscript}
}
```

`CITATION.cff` carries the same metadata.
