# Results

This directory is the record of the numbers reported in
[the earlier fixed-archive paper](../archive/fixed_archive/manuscript.pdf). It has three parts:

- the top-level tables and JSON files: fixed-panel audit, two-track
  sensitivity, minimum-certificate oracles, selected-pair query order
  experiments, difficulty controls and recorded process clocks;
- `long/`: the long-paper experiments — all-pair census, mixed and high cap
  masks with the exact search, scaling, shared-record cuts, fixed-prefix
  payment, adaptive purchase progress, and the repeated-solve substitution
  study;
- `live/`: live pause/resume acquisition arms (`public`, `extended`, `hold`,
  `competition`) and the external status audit (`external`).

`python run.py verify` checks the stored hashes and the reported quick
checks. `python run.py full` rebuilds every deterministic table in a
temporary directory and compares all fields. `python replicate.py verify`
checks the live evidence and its host metadata. `experiments/sc2021.py`,
`experiments/metric_alignment.py`, `experiments/audit2021.py`,
`experiments/cross_protocol.py`, `experiments/natural_union.py`,
`experiments/verify_onecut.py` and `experiments/calibration_report.py` cover
the 2021 inputs, the score and protocol-horizon comparisons, the natural union
check, the one-cut certificate checks and the band-coverage tables. The
conventions below follow Appendix B of the manuscript.

| Manuscript item | Files | Reading |
|---|---|---|
| Table 1 | [Section 2](../archive/fixed_archive/sections/02_related.tex) | Conceptual comparison of allocation targets; no data file is involved. |
| Figure 1 | `experiments/plots.py` | Three-row worked example, checked with the integer decision rule. |
| Figure 2 | `experiments/plots.py` | Analytic search family; no data file is involved. |
| Figures 3–4 | `main_pairs.csv`, `cross_pairs.csv` | Envelope examples and the best-case thresholds for the 38 open pairs (`best_A`, `best_R`). |
| Figure 5, Table 2 | `long/census.csv`, `long/main_grid.csv`, `long/joint_*.csv`, `sensitivity.csv`, `subsets.csv` | Figure 5 plots reversal counts and panel denominators from the census and the cap sensitivity; `joint_*.csv` holds every reversing pair in each mask, with `kL`, `kU`, `union`, `lower`, `upper`, `optimum`, status and witness; the `_high` suffix uses caps 60, 600, 1250 and 3600 seconds. |
| Table 3 | `metric_alignment.json`, `metric_alignment_rows.tex`, `experiments/metric_alignment.py`, `experiments/sc2021.py`, `data/raw/sc2021/` | Pairwise order dependence on capped mean, PAR-2 and solved count over six budgets for 2021--2024 (3,167 pairs, using the 45 ranked 2021 main solvers); per-year counts, Kendall tau, strict disagreements at 5,000 s and the continuous-window scan. |
| Table 4 | `long/scale.csv` | One coupled pair per size and year at microsecond precision; `status` marks timeouts and memory stops; time, peak RSS and largest `m` refer to solved cases. |
| Tables 5–7, Figures 6–7 | `primary.csv`, `elite.csv`, `other_years.csv`, `shared.csv`, `long/cache.csv`, `long/effects.csv`, `long/progress.csv`, `summary.json` | Fixed-prefix payment, adaptive batch purchasing, the two query objectives and panel sensitivity; initial and exhausted cases stay in the denominator. `primary.csv` holds the three selected 80-row comparisons; `elite.csv` the 180 scenarios; `other_years.csv` the annual top-ten panels. |
| Table 8 | `difficulty.csv`, `tie_order.csv` | Additional cap orders for the selected comparisons and the tie-order control. |
| Table 9 | `cross2021.json`, `cross2021.csv`, `cross_protocol.json`, `natural_union.json`, `cross_onecut.csv`, `data/raw/sc2021/r_main.csv`, `data/raw/sc2021/r_cloud.csv`, `experiments/audit2021.py`, `experiments/cross_protocol.py`, `experiments/natural_union.py`, `experiments/verify_onecut.py` | The 2021 cloud--main audit: 270 ranked pairs (6 × 45) by cloud entry under the at-cap and unknown-memout conventions; HC-inclusive 322-pair totals in the text; fixed 1,000 s and window-horizon conventions, the 15-pair internal cloud order and the natural union benchmark. |
| Figure 8 | `live/public/`, `live/extended/`, `live/hold/`, `live/competition/` | Online acquisition: quota and validation resumption counts; host metadata, runs, labels, coverage and totals. |
| Figure 9, Table 10 | `primary.csv`, `long/host/host.json`, `long/host/runs.csv`, `long/variability.csv`, `long/updates.csv`, `long/decisions.csv` | Recorded cap bills for the fixed 80-row comparisons and repeated SAT solves: file digests, clocks, the temporal split, every setting and the raw point/interval substitution. |
| Tables 11–12 | `results/calibration.json`, `results/coverage_rows.tex`, `results/decision_rows.tex`, `experiments/calibration_report.py`, `windows_replication/` | Empirical coverage of the band on finite later updates and strict claims, unsupported claims, precision, recall and abstentions over all settings and blocks. |
| Table 13 | `short_wall.csv`, `short_proxy.csv`, `clock.csv` | Recorded short-run wall clocks, median-overhead-adjusted times and fresh 120-second ceiling runs. |
| Tables 14–17, Figure 10 | `longrun/run/runs.jsonl`, `longrun/run/retries.jsonl`, `longrun/results/strata.json`, `longrun/results/bootstrap.json`, `longrun/results/coarsening.json`, `longrun/results/coarsening_rows.tex`, `longrun/figures/` | 5,000-second, four-solver sweep over 100 formulas: per-run status and solve/wall times, solver-by-class and budget tables, stratified class margins (Table 16), the instance bootstrap, six-pair retrospective caps (Table 17) and the two-panel figure generated by `longrun/plot_longrun.py`. |
| Appendix F repeatability | `longrun/repeat100_instances.json`, `longrun/repeat100/run/runs.jsonl`, `longrun/repeat100/repeat_results.json`, `longrun/repeat100/repeat_summary.md`, `longrun/repeat100/fig_repeat_gap.{pdf,png}` | Three 100-second repeats over the same 100 formulas and four solvers (1,200 runs; no errors); per-repeat 60/100-second means, Glucose 4--MapleSAT gaps, crossing budgets and the CaDiCaL seed axis. |
| Minimum certificates | `oracles.csv`, `reduction.csv` | `dp` and `brute` are independent optima; the oracle trial number counts draws before conditioning. |
| External status audit | `live/external/` | CSSC snapshot summary and the full 1,200-row candidate list. |

## Conventions

- Arrays in each row have one entry per instance and columns A and B.
  Competition times are integer microseconds; a threshold passed to the
  integer rule is tolerance times sample size in the same units.
- In `summary.json`, verdict vectors are ordered A, B, reversal, undecided.
  Bills are in seconds.
- Seeds 0–3 index positional cap patterns; seeds 4–35 use seeds 50004–50035
  for solver-specific patterns; additional-year panels use seeds
  `100 × year + 0…31`. Bootstrap samples use 20,000 resamples with seed
  20261214, resampling whole cap assignments.
- `long/joint_*.csv` witness ids are twice the sampled row position plus 0 for
  A or 1 for B, starting at zero. A row is part of the reversal census; rows
  with status `exact` supply an optimum.
- `live/` uses host aliases `host.json` → `host`; the archived measurements
  are from host `m1`. All clocks are nanoseconds unless a column name says
  otherwise. Columns `limited`, `beyond_cap` and `finished_later` in
  `engines.csv` separate horizon hits from runs that crossed their cap.
- `data_sha256.json` and `live_sha256.json` at the repository root pin the
  inputs and the live evidence; `data/SHA256SUMS` covers the files under
  `data/`.
