# Timing choices and the cost of Tails

The cost unit is one disclosed solve time in one solver comparison. All terminal outcomes and times through the checkpoint are public. We reconstruct this information state retrospectively. The solver runs themselves are fixed.

## From a pair of columns to a cost curve

For each solver chosen as the partially hidden side, the other column is fixed. The first pass discloses a prefix of length r in time order and must prove its own win with the entire suffix still free. The second pass can then fix the end of that suffix to prove the other win. The guarantee for a prefix increases weakly with r. The opponent's guarantee decreases weakly as a hidden block of h entries moves right. The crossing search in Theorem 9 computes a threshold T[h] for each h. It uses only the two columns. It does not consult the exact costs when choosing the prefix.

An arithmetic step operates on total score ticks. For an average margin e in seconds, set eta = n × 1000000 × e. Each threshold passes for eta strictly below it. Between F and R, the cost is m minus the greatest passing h. If I[h+1] ≤ eta < T[h], the four-group relaxation certifies this list without an exact subset search. When d = kT − kI is at least two, a shorter list exists. Only d = 1 leaves both outcomes possible from this difference alone. Theorem 7 proves hardness in that case. Beyond the joint domain these tests do not describe the problem.

## Reproduction map

Use `python -B run.py --workers 4` from `rank_reversal/` to generate the input profiles and exact data first. The following commands can also be run directly in a working copy containing those files.

```sh
python -B experiments/check_tails_profile.py
python -B experiments/tails_profile.py
python -B experiments/tails_table.py
python -B experiments/check_satsuma.py
```

* The first command compares the moving crossing to direct two-pass enumeration on 13,417 small tables. These include 1,189 nonempty domains and 4,186 constant-cost intervals. The check covers repeated times, left limits and solves at the horizon.
* The second writes tables/choices.tex for the first eight columns of the joint comparison table (lp/tables.py adds the Opt column in tables/choices_full.tex), using results/compare.csv and results/heldout_exact.csv. Restricted is the sum of per-pair minima of Peak and Separate. Gain counts strict improvements over both. Hit counts the improved pairs for which Tails attains Free. The same script merges the independently computed Tails thresholds with results/costs.csv and checks the signed area identity.
* The third writes tables/tails.tex for an additional breakdown by edition and checks the middle-solve counts against results/intervals.csv and results/frozen_pairs.csv. The fixed sample comprises the 25 and 13 later pairs with both wins requiring evidence at one second. The full sample of 76 and 26 includes those pairs. Only full editions at the 60-second checkpoint enter this table. The 340-instance subset and the 300-second checkpoint are separate checks.
* The fourth reads the 2026 scores, reconstructs the two columns for (9,10), checks the one-second lists, tests all 996 eligible site pairs at 7.75 seconds and replays the explicit list of 291 records. It excludes any list of 290 and all one-sided hidden sets of size 13. A one-sided set of size 12 is feasible. The prefix requirement limits Tails to 11.

## Data fields and denominators

The 11,847 rows of results/tails_costs.csv refine the 9,480 intervals of results/costs.csv. Each row contains year, solver indices i and j, checkpoint c in seconds, instance count n, late solve count m, integer low and high endpoints, two lower bounds kc and kI, the optimum and the Tails cost. The interval in eta includes low and excludes high. Code 20260 denotes the separate subset of 2026.

Each row of results/tails_summary.csv covers one of 247 nonempty pair/checkpoint domains. After the six identifying columns, width is R minus F, exact_width is the length where Tails attains the minimum, and certified_width counts the part where it meets kI. The integral of Tails minus the optimum is area. Divide each length or area by that row's width, then average across pairs. max_excess is the largest difference on the domain. one_second gives the cost there or −1 outside the domain.

Of the 38 fixed pairs, 35 have an optimal Tails list at one second and 12 throughout. The mean length fractions for exact and certified agreement are 81.25% and 81.15%. These are geometric measures over margins. No distribution of user choices is assumed.

## Tails decisions and Figure 5

The supplementary protocol comparison uses experiments/path_summary.py. The script decision_table.py takes exact fractions of each domain with d = 0, d = 1 and d ≥ 2. The pooled 102 pairs give 72.65%, 10.60% and 16.75%. The 38 fixed pairs form a subset. At 1.220 and 1.227 seconds for 2026 (9,10), d is one in both cases. Tails is optimal only at the latter point. Run verify_inset.py from the root to check both endpoints using the original table. The file figures.py plots right-continuous steps with simplification disabled. Vertical joins mark jumps.
