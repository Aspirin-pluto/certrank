# Results

This directory holds the outputs of the fixed-panel audit and of the timing
observations. `experiments/audit.py` regenerates every CSV and `audit.json`;
`experiments/summarize.py` rebuilds `summary.json` from those tables and the
recorded timings (`short_wall.csv`, `short_proxy.csv`, `clock.csv`).
`experiments/reproduce.py --full` performs both steps in a temporary
directory and compares every field with the files here.

Manuscript item numbers refer to `sat2027/manuscript.pdf`. Seeds, estimators
and tie rules are specified in Appendix B of the manuscript and in
`experiments/audit.py`.

| Manuscript item | Files | Reading |
|---|---|---|
| Table 1, Figures 2–3 | `cross_pairs.csv`, `sensitivity.csv`, `main_pairs.csv`, `subsets.csv`, `audit.json` | For cross-track rows, A is the cloud entry. `best_A` and `best_R` count favourable answers only; `?` marks an open comparison. |
| Minimum certificates | `oracles.csv`, `reduction.csv` | `dp` and `brute` are independent optima; the oracle trial number counts draws before conditioning. |
| Tables 3 and 5, Figure 6 | `primary.csv` | A witness id is twice the sampled row position plus 0 for A or 1 for B, starting at zero; reconstruct positions from the unsorted subset of seed 0. |
| Table 4, Figure 4, panel sensitivity | `elite.csv`, `other_years.csv`, `shared.csv`, `summary.json` | Seeds 0–3 index positional cap patterns; seeds 4–35 use seeds 50004–50035 for solver-specific patterns. `shared.csv` deduplicates fixed prefixes by solver and instance. |
| Difficulty controls | `difficulty.csv`, `tie_order.csv` | The same assignments are run in hard-first and original sample order. |
| Table 6, long runs | `short_wall.csv`, `short_proxy.csv`, `clock.csv` | Individual wall times, median-overhead-adjusted times, and fresh 120-second ceiling observations. |
| Figures 1 and 5 | `experiments/plots.py` | The three-row example is checked with the integer certificate rule; the analytic search family uses four short entries. |

## Conventions

- Arrays in each row have one entry per instance and columns A and B.
  Competition times are integer microseconds; a threshold passed to the
  integer rule is tolerance times sample size in the same units.
- In `summary.json`, verdict vectors are ordered A, B, reversal, undecided.
  Bills are in seconds. A `_time` suffix denotes the complete
  horizon-capped restart charge.
- The 4,320-comparison panel combines 10 solvers × 45 pairs × 3 releases ×
  32 cap assignments (three positional patterns and 32 solver-specific
  draws per release). Bootstrap samples use 20,000 resamples with seed
  20261214, resampling whole cap assignments.
- Rows in `elite.csv` and `other_years.csv` with seed values in 4–35 were
  added with seeds 50004–50035; the additional-year panels use seeds
  `100 × year + 0…31`.
- `audit.json` keeps the raw counts (`raw`), the grid sensitivity table and
  the oracle summary; `summary.json` aggregates the CSV tables and the
  recorded clocks used in the paper.
