# Fixed-archive experiments

[Back to CertRank](../../README.md) · [Current PAR-2 paper](../../sat2027/manuscript.pdf) · [Earlier paper (PDF)](manuscript.pdf)

Run the commands below from `archive/fixed_archive/`. This study uses mean-capped runtime. The current paper uses PAR-2.

[Input data](data/README.md) · [Tables and results](results/README.md) · [Timing measurements](LIVE.md) · [Implementation](code/certrank/)

Code, data, and the manuscript for

**Fixed-Archive Certification of Pairwise Order Reversals in Mean-Capped SAT
Runtime** — Ruilin Li, Xinjiang University.

A solver ranking read from a time-capped log is a statement about the
completions of censored runs, not about one realised sample. A run stopped at
its cap `c` is known only on `[c, H]`; changing the budget can change which
solver wins, and when the missing values can fall on either side of the
comparison the sign of the mean difference is not identified by the released
table. This repository treats the log as a box of completions. It contains
the exact decision rule for a continuous budget window, the minimum
re-verification results, the offline/online search bounds, the long-paper
experiments on the 2021–2024 SAT Competition tables, the live pause/resume
measurements, and an independent second-host timing replication.

## What the paper establishes

- **Exact certification on a budget window.** Two extremal completions bound
  the mean capped difference `D(h)` for every budget `h`. Checking the bounds
  on the record and window endpoints decides whether every completion supports
  an A win, a B win or a reversal, or abstains. The rule is exact for every
  product archive, runs in `O(n log n)` time and `O(n)` space (Theorem 2,
  Algorithm 1). Proposition 1 extends the same extremal completions to the
  fixed-budget PAR-2 and solved-count scores; the continuous-window statement
  remains tied to capped mean runtime.
- **Reversal certificates on the main track.** Across the 2022–2024
  releases, 2,177 within-year main-track pairs are compared and 909 capped-mean
  reversals appear on the 400-row panels between 30 and 5,000 seconds. This
  is a what-if shortened-budget count, not the official ranking rule; under
  official PAR-2 the corresponding window count is 1,037. After masking
  both-cap times with caps drawn from `{10, 60, 600, 3600}`, all 909 reversals
  lose both witnesses. The union of two one-sided minima uses 235,546 records
  against 229,485 for the joint optimum (+2.64%). The exact search solves all
  909 cases in median 49.7 ms (p95 315.2 ms, peak RSS 136.1 MiB), and the
  scaling table compares it with the integer dynamic programme.
- **The choice of score.** Across the 3,167 unordered solver pairs of
  2021–2024 (45 ranked 2021 main solvers and 50/42/14 for 2022–2024) and six
  budgets (30, 60, 100, 300, 1,000 and 5,000 s), capped mean reverses 1,133
  pairs, PAR-2 1,157 and solved count 1,243; the continuous window
  [30, 5000] reverses 1,187/1,397/1,669 pairs. At 5,000 s, strict pairwise
  orders disagree on 126 (mean vs PAR-2), 192 (mean vs solved) and 66
  (PAR-2 vs solved) pairs; Kendall tau between the 30 and 5,000 s orders lies
  between 0.209 and 0.640. For 2022–2024 alone the six-budget counts are
  868/872/926, the capped-mean window count is 909, and the 5,000 s
  disagreements 86/132/46 (tau 0.209–0.517).
- **The 2021 cloud--main archives.** The ranked 2021 tables give
  6 × 45 = 270 cloud--main comparisons. At the fixed 1,000-second cloud
  budget, treating `memout` as unknown gives 267 cloud wins and 3 open
  comparisons; charging a memout at the cap gives 267 wins and 3 main wins.
  Over the window [30, 1,000] the same conventions give 227 wins, 0 or 43
  reversals and 43 or 0 open comparisons; at 5,000 seconds the two
  conventions both give 186 wins and 84 undecided pairs, and the window
  [30, 5,000] gives 159 wins, 0 or 43 reversals and 111 or 68 open. The
  HC-inclusive totals (including the unranked stability column and
  hors-concours `mallobhc`) are 7 × 46 = 322 comparisons, giving
  208/0/114 or 208/44/70. The 2021 cloud track also ranks six solvers
  internally: 1,000-second capped means at the cap reproduce the released
  order for all 15 pairs, while an unknown-memout convention leaves only
  5 of 15 decided. A reversal count is therefore partly a convention for
  missing cloud time.
- **Long and repeated runs.** A 5,000-second, one-host sweep of 100 formulas
  and four solvers (400 runs; 50 timeouts) shows a Glucose 4--MapleSAT
  difference of -0.62 s at 60 s, +0.34 s at 100 s and +250.07 s at 5,000 s,
  with a crossing near 88.7 s; the instance-bootstrap 95% interval at 100 s
  is [-0.75, +1.67]. A retrospective 60-second cap censors 64 of 198 records
  and needs 57 reveals to recover the reversal (Appendix F). Three 100-second repeat sweeps (1,200 runs)
  preserve the sign at 60 s and 100 s but move the crossing to
  95.3--99.6 s; the exact crossing and small 100-second margin are not robust.
- **Sharper shared records, fewer queries.** The 38 open comparisons in the
  2022 two-track audit all share the same 179 unfinished `paracooba` records;
  their best-case thresholds are 3–41 queries for a cloud win and 139–177 for
  a reversal. Since 41 < 139, the shared frontier is exact for every query
  count: ten fast answers settle 3 comparisons, twenty settle 10 and thirty
  settle 27; 41 fast answers certify the wins, and 177 slow answers are
  needed for every reversal. Proposition 8 gives matching lower and upper
  bounds for any thresholds; with separation they coincide with this count.
- **Offline certificates and online search.** For a reversal, the union of
  two independently computed one-sided witness sets is at most twice the
  optimum, and the factor is tight (Proposition 5). Finding a reversal
  certificate within a query limit is NP-complete (Theorem 6), while on
  integer ticks an exact pseudo-polynomial dynamic programme solves the
  offline problem. Without knowledge of the completion, one exceptional
  record among `N` can make the optimum 1 while every deterministic strategy
  needs `N` queries in the worst case, and randomisation costs `(N + 1) / 2`
  (Proposition 7).
- **Query order and the price of a record.** On 180 censored 2023 scenarios
  all policies return the same 148 decisions as full disclosure and exhaust
  the remaining 32. On the 40 comparisons that need purchases, cheapest-first
  uses 3.56% fewer queries and 8.17% fewer cap-seconds than round-robin. On
  the annual top-ten panel the 2023 cap bill falls by 3.79% [3.33, 4.28] on
  separate payments, but the advantage disappears under shared records
  (−0.085%). The charging rule matters too: in 2022 the cap order costs
  55,408 s of simulated restart time against 53,809 s for round-robin, while
  its cap bill is lower.
- **Live measurements.** In 117 paused comparisons, 1,208 records were
  suspended; 127 of them were resumed for validation only (10.5% of records,
  4.8% of active resume time). Queried resumes took 310.10 s against
  403.04 s for fresh restarts, and 10 of the 1,208 fresh measurements fell
  below the original lower bound. Across 5,160 repeated observations on the
  archived host, interval substitution removes spurious strict claims at the
  cost of more abstentions. The archived measurements were taken on one
  Apple M1; `windows_replication/` adds a second host and a single-worker
  repeat on that host, and compares the stability of the same decisions
  across runs. The empirical tolerance band is much more conservative than
  point substitution but is not a guarantee: in the single-worker run it
  made four unsupported block claims among 401 (Appendix D).

All statements concern a fixed panel and a stated budget window and tolerance;
they are not distributional claims.

## Layout

| Path | Contents |
|---|---|
| `./` | LIPIcs manuscript: `main.tex`, `refs.bib` (38 references), `sections/01–09`, ten vector figures in `figs/`, official `lipics-v2021.cls`, `tools/static_check.py`, and the compiled 37-page `manuscript.pdf` |
| `code/certrank/` | Library: interval archives, the integer decision rule (`ticks.py`, canonical), the exact search and witnesses, policies and ledgers |
| `code/tests/` | 62 unit tests |
| `experiments/` | Verification and experiment drivers: `reproduce.py`, `verify_long.py`, `report.py`, `shared_bounds.py`, `joint.py`/`joint.cpp`, `scale.py`, `shared_policy.py`, `census.py`, `audit.py`, `sc2021.py`, `metric_alignment.py`, `audit2021.py`, `cross_protocol.py`, `natural_union.py`, `verify_onecut.py`, `calibration_report.py`, `audit_pair.py`, `summarize.py`, `repeat.py`, `live.py`, `hold_worker.py`, `plots.py`, `bench_clock.py` and the remaining analyses |
| `results/` | Top-level long-paper tables, `long/` experiments, `live/` evidence; file-to-claim map in `results/README.md` |
| `data/` | SAT Competition 2021–2024 result tables and 160 DIMACS CNFs; `data_sha256.json` at the root pins all 198 inputs |
| `live_inputs/` | 52 SATLIB formulas, manifests and the 120 generated formulas |
| `competition_inputs/` | The 24 competition CNFs used in the live competition arm and the 1,200-row candidate list |
| `external_cssc/` | CSSC 2014 snapshots used for the external status audit |
| `windows_replication/` | Second-host and single-worker Windows timing replications: raw archives, comparison tables, evaluation script and cleanup patch |
| `longrun/` | 5,000-second, four-solver, 100-formula sweep and its three 100-second repeat runs: CNFs, manifests, runner and retry scripts, logs, per-run results, milestones, repeat analysis, coarsening/bootstrap audits and the plotted figures (see `longrun/README.md`) |
| `docs/` | `derivations.md`: the reasoning the rules implement |
| `LIVE.md` | Protocol and provenance of the live and repeated measurements |

## Quick start

The pinned environment is Python 3.12 with NumPy 2.3.5, Matplotlib 3.11.2
and pycosat 0.6.6 (`requirements.txt`). Only NumPy is needed for the quick
verification path; Matplotlib and pycosat are used by plotting and timing
scripts.

```bash
python -m pip install numpy==2.3.5
python run.py verify        # hashes, quick checks, 62 tests, static checks
python run.py bounds        # shared-query bounds and exhaustive small panels
python run.py full          # rebuilds every deterministic table; C++17 needed
```

`run.py verify` checks all 198 input hashes, the released-panel checks, the
7,950 stored offline certificates, the repeated-run analysis, the unit tests
and the LaTeX static checks. `run.py full` also requires a C++17 compiler
supporting `__int128` and shared libraries (`c++` or `CXX`), regenerates the
tables, recomputes the nine exact panels and reruns the DP on completed
scaling cases; it can take several minutes. Every fresh profile writes only
under `scratch/` and never replaces the shipped results.

The live verification commands need the additional packages:

```bash
python -m pip install -r requirements-long.txt
python replicate.py verify          # stored live evidence and derived tables
python replicate.py verify-native   # also recomputes optima with C++17
```

Fresh measurements on a new host (Linux, WSL2 or macOS) write under
`scratch/live_<alias>/`:

```bash
python replicate.py smoke --host pc2
python replicate.py all --host pc2
```

Native Windows can run the two uninterrupted timing panels with
`python replicate.py timing --host pc2`; see `LIVE.md` for the scheduling
protocol and the files written to `scratch/live_win/`.

The same entry points are available through `make verify`, `make full`,
`make live-verify`, `make live-verify-native`, `make live-smoke`, `make
figures` and `make archive-pdf`.

The long-run sweep is self-contained under `longrun/`; its runner, analysis and
plotting scripts are documented in `longrun/README.md`.

```bash
python longrun/runner_slots.py --instances longrun/instances.json --out scratch/longrun --limit 5000 --grace 30
python longrun/repeat100_runner.py --instances longrun/repeat100_instances.json --out scratch/repeat100 --limit 100 --grace 30
```

`make figures` redraws the nine original figures into `scratch/figs`:

```bash
python experiments/plots.py --out scratch/figs --formats pdf svg png --dpi 300
```

The long-run figure is regenerated from the shipped logs by
`python longrun/plot_longrun.py`; its stratified margins are regenerated by
`python longrun/analyze_strata.py`; the retrospective coarsening and instance
bootstrap are regenerated by `python longrun/coarsening_audit.py` and
`python longrun/bootstrap_strata.py`. The repeat-sweep comparison is regenerated by
`python longrun/repeat100/analyze_repeat.py`. The score comparison in Table 3
is regenerated by `python experiments/metric_alignment.py`; the 2021
cloud--main audit, the protocol-horizon comparisons, the natural union check
and the coverage/decision tables by `python experiments/audit2021.py`,
`python experiments/cross_protocol.py`, `python experiments/natural_union.py`,
`python experiments/verify_onecut.py` and `python experiments/calibration_report.py`.
The certificate procedure on one archive is exercised by
`python experiments/audit_pair.py examples/audit_example.csv --a 20 --H 100 --eps 0`.

## Manuscript

The sources are in this directory: `main.tex` inputs the nine sections, `refs.bib`
holds the 38 references, and `figs/` holds the ten figures as vector PDFs.
Build with pdfLaTeX, BibTeX, then pdfLaTeX twice, or upload the directory to
Overleaf with `main.tex` as the main document. `manuscript.pdf` is the
compiled manuscript. `python tools/static_check.py` checks
section labels, references, citations and bibliography entries across the
source (0 errors, 0 warnings on the committed sources).

## Data and live inputs

`data/raw/` holds the published 2021–2024 SAT Competition result tables in
long format; `data/r3sat/` holds 40 random 3-SAT CNFs and `data/r3sat120/` the
120 CNFs of the short-run timing study. Conventions and source links are in
`data/README.md` and `LIVE.md`; `data_sha256.json` and `live_sha256.json`
record the hashes, and `data/SHA256SUMS` covers the files under `data/`.

## Reproducibility notes

The deterministic pipeline (checks, tables, summaries and figures) runs from
the committed data and shipped tables alone. Recorded process times
(`short_wall.csv`, `short_proxy.csv`, `clock.csv`, `results/long/host/`,
`results/live/**`) are observations and their summaries are reproducible from
those files; fresh timing runs depend on the machine and are not part of the
checks. The canonical certification routine is the integer implementation in
`code/certrank/ticks.py`; the floating-point modules are reference code used
for tests and small examples. The second-host and single-worker replications
in `windows_replication/` use the same driver digest as the archived M1 run
and treat differences as a comparison of machine plus load and scheduling,
not as a measurement of a first host's missing time.

## Licence

Code is MIT-licensed (see [LICENSE](../../LICENSE)). The manuscript includes the Dagstuhl
`lipics-v2021` class file, licence and logos under their own terms. The
competition data are distributed for research use; cite the corresponding
SAT Competition reports.

## Citation

```bibtex
@article{Li2026certifying,
  title  = {Fixed-Archive Certification of Pairwise Order Reversals in Mean-Capped SAT Runtime},
  author = {Li, Ruilin},
  year   = {2026},
  note   = {Preprint; code at https://github.com/Aspirin-pluto/certrank}
}
```
