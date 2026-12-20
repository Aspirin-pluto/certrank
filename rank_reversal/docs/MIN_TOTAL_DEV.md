# Minimum total loss on the 2021–24 development data

[Driver](../experiments/min_total_dev.py) · [Fixed-quota search](../experiments/bounded_sums.cpp) · [Thresholds](../results/min_total_dev.csv)

The earlier SAT Competition main-track tables are development data. The unit of comparison is an omission count within one solver pair. Thresholds from the same pair reuse its observations. These four years use the original main-track loaders and solver order, with 400 instances in each year. The 2021 parser drops the unranked stability entry. The calculation uses PAR-2, a 60 s checkpoint, the continuous budget interval [30, 5000] s and a fixed final witness at 5000 s. It retains the left limit at 5000 s as a distinct earlier site.

## Replay

From the study root, use the [standard environment](../REPRODUCING.md) with Python assertions enabled. The additional archive check recomputes the 2025–26 Horizon thresholds before opening the archived results.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B experiments/min_total_dev.py --check-archive --csv /tmp/min_total_dev.csv
cmp /tmp/min_total_dev.csv results/min_total_dev.csv
python -B experiments/check_dev_losses.py
~~~

Omit `--check-archive` to run the development comparison alone. The driver uses one worker. The compiler writes its shared libraries in a temporary directory.

## Reading the table

For each pair with a nonempty joint domain [F, R), keep **every** h with count cap C_h > F. Columns i and j index the input solver table from zero. The record count m includes late successes in both columns. An omission count h corresponds to m − h disclosed records. All ceilings and gaps use integer total microseconds. Divide by 400,000,000 to obtain mean seconds per instance.

| Column | Meaning |
|---|---|
| F, R | Public floor and complete-table ceiling |
| count | Count cap C_h |
| minimum_total | Best ceiling after minimising total loss within each fixed (p, q, e, r) cell, retaining ties |
| exact | Best unrestricted ceiling |
| tails | Ceiling attained by Tails |
| gap | exact minus minimum_total |

All ceilings are clipped below at F. A strict margin is feasible only when the ceiling exceeds it. For a margin in the joint domain, the shortest list under either optimisation has length m minus the **largest** h satisfying that test. A gap at an individual h need not alter the minimum at a chosen margin.

## Calculation and checks

The two scans start separately from the raw logs. The first uses the four original quotas in [fold.cpp](../experiments/fold.cpp), mode 0. The second uses mode 2 from [the minimum-total test](../experiments/min_total.py). Each scan computes its own bounds and searches its own remaining candidates. The driver compares the two complete key sets, m, F, R and C_h only after both scans finish. It checks that neither the restriction nor Tails exceeds the unrestricted optimum.

Fine timing grids make some unrestricted bitsets large. For each surviving quota split, the new search maximises min(f − x, g + x) over the attainable offsets x from the cheapest selection. Complementing a large quota preserves these offsets when the list is reversed and negated. The recursion conditions on the largest selected index. Each subtree has attainable endpoints from the cheapest and costliest available entries. Their span bounds the remaining offsets. With one variable list left, the gcd of differences in the available prefix gives a necessary grid for any improvement. For a quota of two, a pair below the crossing rules out all smaller partners for the current low index. A pair above the crossing rules out all larger partners for the current high index. Equal-valued records retain distinct positions.

The driver also compares the bounded search with direct subset enumeration on small queries and runs the existing small-log check of the restriction. The optional archive comparison covers both optimum columns, Tails, count caps, domains and omission counts for 2025–26.


## Three one-second differences

On 248 of the 148,705 thresholds, covering 83 of the 1,200 joint pairs, minimising total loss lowered the ceiling. At one second per instance, 586 pairs have a joint domain containing that margin. The following three require one more disclosure under the restriction.

| Year | Pair | m | Unrestricted minimum | Restricted minimum |
|---|---|---:|---:|---:|
| 2021 | 15, 18 | 462 | 455 | 456 |
| 2021 | 15, 21 | 477 | 472 | 473 |
| 2022 | 18, 32 | 443 | 437 | 438 |

The [separate check](../experiments/check_dev_losses.py) uses a second raw-data reader and only the Python standard library. At each earlier site with complete lead above the margin, it sorts each class by total loss. Opposite ways of breaking ties on first loss produce the two attainable extremes. Their interpolation gives an upper bound. For the unrestricted problem it enumerates all four-way splits, testing consecutive blocks when an interior witness is needed. For each optimum it exhibits a list and excludes one further omission. Deleting a selected record of largest total loss within a nonempty class preserves minimum total at the reduced count, so excluding that next omission excludes every larger count too. Printed upper bounds refer only to sites with complete earlier lead above the margin. The other sites fail even with all records disclosed.
