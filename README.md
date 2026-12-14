# certrank

Code, data, and the manuscript for

**Certifying Cross-Budget Solver Comparisons from Heterogeneous Capped
Logs: Minimum Re-Verification and the Price of a Record** — Ruilin Li,
Xinjiang University.

A solver comparison read off a time-capped log is a statement about a set of
possible completions, not a sample of runtimes. A run stopped at its cap `c`
is known only on `[c, H]`; when caps differ across runs, the same table can
support different conclusions at different budgets. This repository treats
the log as a box of completions. It computes exact envelopes for the mean
capped difference, a decision rule for uniform wins and reversals over a
continuous budget window, the minimum number of records that must be
re-verified, sharp best-case thresholds for the two-cap case, and query
policies with separate bills in queries, cap-seconds, restart time and
resume time. The code, the competition tables and the fixed-panel
experiments behind the manuscript are all here; nothing in the deterministic
pipeline needs network access or solver binaries.

## What the paper establishes

- **Exact decisions on a budget window.** For `n` matched instances and two
  solver configurations, two extremal completions bound the mean difference
  `D(h)` for every budget `h`. Evaluating the bounds on at most `4n + 2`
  record and window endpoints decides whether every completion supports an A
  win, a B win or a reversal, or abstains. The rule is exact for every
  product archive and runs in `O(n log n)` time.
- **Audit of the published two-track archive.** Over all 268 within-year
  cloud–main pairs in SAT Competition 2022–2024 with `[a, H] = [30, 5000]`
  and tolerance 0, the released tables settle 229 cloud wins, no
  main-track wins and one reversal, and leave 38 pairs open. The reversal
  (2022, `paracooba` vs `glucose-reboot`) needs no query: `L(1796.92) =
  130.88` s and `U(30) = -0.07741` s. The 38 open pairs all share the same
  179 unfinished `paracooba` records; the sharp best-case thresholds are
  3–41 queries (median 25.5) for a cloud win and 139–177 (median 154.5)
  for a reversal, with a per-pair sum of 180.
- **Offline certificates and online search.** For a reversal, the union of
  two independently computed one-sided witness sets is at most twice the
  optimum, and the factor is tight. Finding a reversal certificate within a
  query limit is NP-complete even when all uncertain intervals are identical
  on one side. On integer ticks an exact pseudo-polynomial dynamic programme
  solves the offline problem. On 3,000 small reversal archives the DP and
  exhaustive enumeration agree, and the union rule is optimal in 2,656 cases
  (88.53%). Without knowledge of the completion, discovery can cost far
  more than the certificate: one exceptional record among `N` can make the
  optimum 1 while any deterministic strategy needs `N` queries in the worst
  case.
- **Query order.** In 180 deliberately censored scenarios from the 2023 top
  ten (45 pairs × 4 cap assignments), all policies return the same 148
  decisions as full disclosure (84 A wins, 8 B wins, 56 reversals) and
  exhaust the remaining 32. On the 40 pairs that need purchases,
  cheapest-first uses 3.56% fewer queries and 8.17% fewer cap-seconds than
  round-robin, and 19.67% / 41.44% fewer than random. On a fixed panel of
  1,440 comparisons the 2023 cap bill falls by 3.79% [3.33, 4.28] against
  round-robin; deduplicating records across comparisons removes the
  advantage (−0.085%).
- **Price versus wall clock.** A cap-second is an ex-ante commitment unit,
  not a wall-clock forecast. On 120 short random 3-SAT runs the median
  realised wall time divided by a retrospective cap falls from 6.18 at
  0.05 s to 1.49 at 4 s. Twelve fresh runs with a 120 s ceiling finished
  (3 SAT, 2 UNSAT) or timed out (7). These observations are reported as
  such and are not a policy comparison.

`python experiments/reproduce.py` re-derives the headline numbers directly
from `data/` and the shipped tables (**63 checks**); `--full` also rebuilds
every deterministic table in a temporary directory and compares all fields
(**76 checks**).

## Layout

| Path | Contents |
|---|---|
| `sat2027/` | LIPIcs manuscript: `main.tex`, `refs.bib`, `sections/01–09`, six vector figures in `figs/`, official `lipics-v2021.cls` (v3.1.3), `tools/static_check.py`, `manuscript.pdf` |
| `code/certrank/` | Library: archives, floating-point reference rule, minimum re-verification and covers, policies and ledgers; `ticks.py` is the canonical integer implementation |
| `code/tests/` | 62 unit tests |
| `experiments/` | `reproduce.py` (published checks), `audit.py` (fixed-panel audit), `summarize.py` (table summaries), `plots.py` (six figures), `bench_clock.py` (fresh timing runs) |
| `results/` | Fixed-panel outputs and their map to the manuscript: see `results/README.md` |
| `data/` | SAT Competition 2022–2024 result tables, 160 DIMACS CNFs, conventions in `data/README.md`; `data_sha256.json` at the root pins all 196 inputs |
| `docs/` | `derivations.md`: the reasoning the rules implement |

## Quick start

The pinned environment is Python 3.12 with NumPy 2.3.5, Matplotlib 3.11.2
and pycosat 0.6.6 (`requirements.txt`). Only NumPy is needed for the checks
and the audit; Matplotlib and pycosat are used by the plotting and timing
scripts.

```bash
pip install -r requirements.txt

python experiments/reproduce.py          # 63 checks, a few seconds
python experiments/reproduce.py --full   # 76 checks, rebuilds every table (< 1 min)

cd code && python -m unittest discover -s tests -q && cd ..   # 62 tests
python sat2027/tools/static_check.py     # manuscript labels / refs / citations
```

The same commands are available through `make test`, `make reproduce` and
`make reproduce-full`. `make audit` writes the full audit tables to
`scratch/full`, `make summarize` writes `scratch/full/summary.json`, and
`make figures` redraws the six figures into `scratch/figs` from the shipped
`results/`; the three can be combined:

```bash
make audit summarize figures
```

Fresh timing observations are produced separately and never overwrite the
shipped ones:

```bash
make clock-smoke   # one short process (~seconds)
make clock         # 12 processes, up to about 24 minutes; resumable
```

`make pdf` builds the manuscript with a full TeX Live installation.

## Manuscript

The sources are in `sat2027/`: `main.tex` inputs the nine sections,
`refs.bib` holds the 18 references, and `figs/` holds the six figures as
vector PDFs. Build with pdfLaTeX → BibTeX → pdfLaTeX twice, or upload the
directory to Overleaf with `main.tex` as the main document.
`sat2027/manuscript.pdf` is the compiled manuscript; the paper is
single-blind. `python sat2027/tools/static_check.py` checks section labels,
references, citations and bibliography entries across the source (0 errors,
0 warnings on the committed sources).

## Data

`data/raw/` holds the published 2022–2024 SAT Competition result tables in
long format; `data/r3sat/` holds 40 random 3-SAT CNFs and `data/r3sat120/`
the 120 CNFs of the short-run timing study (180–300 variables). The caps,
timeout sentinels and conversion conventions are documented in
`data/README.md`. `data_sha256.json` records the SHA-256 of all 196 inputs,
and `data/SHA256SUMS` covers the files under `data/` (verify with
`sha256sum -c data/SHA256SUMS` from the repository root).

## Reproducibility notes

The deterministic pipeline (checks, audit tables, summaries and figures) runs
from the committed data and shipped tables alone. Recorded process times
(`short_wall.csv`, `short_proxy.csv`, `clock.csv`) are observations, and
their summaries are reproducible from those files; fresh timing runs in
`bench_clock.py` depend on the machine and are not part of the checks. The
canonical certification routine is the integer implementation in
`code/certrank/ticks.py`; the floating-point modules are reference code used
for tests and small examples. All reported comparisons concern a fixed panel
and a specified budget window and tolerance; they are not distributional
claims.

## Licence

MIT (see `LICENSE`), except `sat2027/`, which includes the Dagstuhl
`lipics-v2021` class file, licence and logos under their own terms. The
competition data are distributed for research use; cite the corresponding
SAT Competition reports.

## Citation

```bibtex
@article{Li2026certifying,
  title  = {Certifying Cross-Budget Solver Comparisons from Heterogeneous Capped Logs: Minimum Re-Verification and the Price of a Record},
  author = {Li, Ruilin},
  year   = {2026},
  note   = {Preprint; code at https://github.com/Aspirin-pluto/certrank}
}
```
