# Comparing integral quotas with the linear relaxation

Demand is floor(eta) + 1 in total microseconds. To obtain the mean margin in seconds divide eta by 400,000,000. Costs count additional solve times. Solver indices are zero-based within each year. All comparisons use the same information, strict inequality and time window.

Run `python -B run.py --bounds --workers 4` in `rank_reversal/`. It checks the inventory, works in a temporary directory, regenerates both tables and the three CSV files under lp/, and compares them to the archived files. Assertions must be enabled.

| File | Calculation |
|---|---|
| lp/test_quota.py | Enumerate site pairs, rational vertices, group sizes, integral choices and both Tails orders in the family in Theorem 7. |
| experiments/check_tails_misses.py | At the established count optimum for 318 pairs at one second, test whether an optimal hidden set fits one solver. For every Tails miss also enumerate all contiguous blocks without requiring the first prefix to win. |
| lp/boundaries.py | Reconstruct both loss arrays from the 2025 and 2026 releases. For each constant four-group lower bound maximise the smaller lead at the preceding fractional cost using a convex hull over feasible fractional losses. The optimum column plays no role in this calculation. |
| lp/check.py | Independently rebuild events and left limits, then test the endpoints directly by weighted separation. A positive result needs one site pair. A negative result needs every rectangle excluded. |
| lp/summary.py | Join the unrounded intervals to results/tails_costs.csv. Check the time order, the two Free (1 s) sample rosters and the Satsuma breakpoints. |
| lp/tables.py | Construct tables/choices_full.tex and tables/joint_bounds.tex. Count jumps without reading LP data first, using the rounding argument in Theorem 7 (Section 4.4), and then require exact agreement with the LP intervals. |

## Reading the data

* breaks.csv has one row per (year, i, j, kI). On [low, split) the LP ceiling is kI − 1. On [split, high) it is kI. Either side may be empty. There are 4,004 rows and 6,472 nonempty sides.
* switches.csv has one row per (year, i, j, kT) for which kc = b = kI = kT − 1. On [low, cutoff) a shorter list exists. On [cutoff, high) Tails is shortest. The 871 rows contain 708 interior cutoffs, 159 right endpoints and four left endpoints.
* summary.csv averages exact length fractions first within each pair, then equally across pairs. Differences use unrounded fractions. The 38 Free (1 s) pairs are contained in the 102. Tightness means equality with the exact minimum. Certification means equality with the Tails cost. The separate decision columns count certification plus exclusions where kT exceeds b + 1.
* In Figure 5b, the shaded interval is a subset of the interval in switches.csv. For (2026,9,10,257), the endpoints are 487880048, 490650048 and 491245024. At exactly 490650048 the list is already shortest.

The 708 changes count adjacent transitions on the same tables as the other profiles. They measure how the answer varies with the margin. The NP-completeness result is proved independently of these observations.
