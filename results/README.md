# Results

This directory is the record of the numbers reported in
`sat2027/manuscript.pdf`. It has three parts:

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
checks the live evidence and its host metadata. The conventions below follow
Appendix B of the manuscript.

| Manuscript item | Files | Reading |
|---|---|---|
| Figure 1 | `experiments/plots.py` | Three-row worked example, checked with the integer decision rule. |
| Figure 2, Table 2, Figure 4a | `long/census.csv`, `long/main_grid.csv`, `long/joint_*.csv`, `sensitivity.csv`, `subsets.csv` | Figure 2 plots reversal counts and panel denominators from the census. `joint_*.csv` holds every reversing pair in each mask, with `kL`, `kU`, `union`, `lower`, `upper`, `optimum`, status and witness; the `_high` suffix uses caps 60, 600, 1250 and 3600 seconds. |
| Table 3 | `long/scale.csv` | One coupled pair per size and year at microsecond precision; `status` marks timeouts and memory stops; time, peak RSS and largest `m` refer to solved cases. |
| Tables 4–6, Figures 3–4 | `primary.csv`, `elite.csv`, `other_years.csv`, `shared.csv`, `long/cache.csv`, `long/effects.csv`, `long/progress.csv`, `summary.json` | Fixed-prefix payment, adaptive batch purchasing and panel sensitivity; initial and exhausted cases stay in the denominator. `primary.csv` holds the three selected 80-row comparisons; `elite.csv` the 180 scenarios; `other_years.csv` the annual top-ten panels. |
| Table 7 | `difficulty.csv`, `tie_order.csv` | Additional cap orders for the selected comparisons and the tie-order control. |
| Table 8 | `long/host/host.json`, `long/host/runs.csv`, `long/variability.csv`, `long/updates.csv`, `long/decisions.csv` | Repeated SAT solves: file digests, clocks, the temporal split, every setting and the raw point/interval substitution. |
| Table 9, Figure 9 | `short_wall.csv`, `short_proxy.csv`, `clock.csv`, `primary.csv` | Recorded short-run wall clocks, median-overhead-adjusted times, fresh 120-second ceiling runs, and the selected-pair cap bills. |
| Figure 5 | `live/public/`, `live/extended/`, `live/hold/`, `live/competition/` | Online acquisition: quota and validation resumption counts; host metadata, runs, labels, coverage and totals. |
| Figure 6 | `experiments/plots.py` | Analytic search family; no data file is involved. |
| Figures 7–8 | `main_pairs.csv`, `sensitivity.csv`, `subsets.csv`, `cross_pairs.csv` | Envelope examples and the best-case thresholds for the 38 open pairs (`best_A`, `best_R`). |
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
