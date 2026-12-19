# Exact disclosure at fixed and freely chosen PAR-2 witnesses

For each of the 1,173 reversing solver pairs, the search minimizes the number of
late runtimes disclosed to guarantee both signs with a strict mean lead above
one second. All budgets in [30, 5000] seconds are eligible. The archive shows
successes by 60 seconds and final failures. Each remaining success has a public
interval [60.000001, 5000] seconds. Disclosures reveal the actual stored runtime.
The objective is per pair. Sums across pairs count a repeated disclosure each
time it is used.

## Reproduce

From the directory containing `data/raw` and `par2`, run

```sh
python -B par2/check_witnesses.py --root .
python -B par2/par2_exact.py --root . --out rerun --workers 4
python -B par2/check_witnesses.py --root . --results rerun
```

The first command uses standard Python alone to check every archived disclosure
at both rational budgets. It reconstructs the full reversal census, initial signs
and peak sets by sweeping jumps and slopes in the raw tables. The second command
recomputes all optima and excludes every improvement by one record. It needs
NumPy and a C++17 compiler with signed 128-bit integers, such as GCC or Clang on
Linux. Set `CXX` to the compiler executable as needed. The final command checks
the regenerated witnesses. Add `--smoke` to the second and third commands for
the first eight pairs. Keep Python assertions enabled.

## Reading the files

Each row of `results/pairs.csv` and the corresponding line of
`results/witnesses.jsonl` share the key `(year,i,j)`. Solver indices start at
zero after removing metadata and the incomplete 2021 HC entry.
`m` counts masked cells, and `initial_signs` counts the directions already
guaranteed. The three objective columns minimize the same disclosure count.

* `event_first` fixes one full-data extremum in each direction. It chooses
  the earliest tied event value, then the earliest tied left limit if needed.
* `peak` allows every tie at each directional full-data supremum.
* `free` optimizes over all witness locations. `saving` is peak minus free.

`positive` certifies solver A ahead of B, and `negative` certifies B ahead of A.
A disclosed cell ID is twice its zero-based input data row, plus zero for A or
one for B. Each `event_us` is an integer microsecond. A left-limit witness uses
the actual budget `budget_num / 801` in microseconds, which is one 801st of a
microsecond before the event. This works because a strict integer summed margin
has at least one microsecond of slack, slopes have absolute value at most 800,
and consecutive distinct events are at least one microsecond apart.
Divide `gap_sum_num` by 801 × 400 × 1,000,000 for the guaranteed mean lead in
seconds. The checker evaluates PAR-2 directly at the published rational budget.

`results/summary.json` groups all pairs and the three strata with zero, one or
two signs initially guaranteed (`joint`, `one`, `both`). In the 280 pairs with
zero signs, peak and free disclosure totals are 102,634 and 88,249. In the full
census they are 409,088 and 309,728. Ties occur in 328 pairs and leave the peak
objectives unchanged relative to the event-first choice.

## Optimality check

At a budget h, let C(t) equal t for t ≤ h and 2h otherwise. At a symbolic left
limit, use t < h instead. For either sign let g be the true summed cost of the
loser minus that of the winner. Only locations with g > 400,000,000 microseconds
can work. Test both values and left limits of events in the two columns, including
public interval endpoints and the ends of the budget range. Skip the exterior
left limit at 30 seconds. Between events each guaranteed signed margin is affine,
so a strict lead anywhere survives at an endpoint or an interior left limit.

For a winner record with bounds [l,u] and value t, hiding it costs C(u) − C(t)
of the signed lead. For a loser record the loss is C(t) − C(l). A set of q hidden
cells is feasible at a location exactly when its losses sum to at most
g − 400,000,000 − 1. The same hidden set must fit both signs. Thus the disclosure
minimum is m minus the largest feasible q.

The C++ search stores, for each interval of locations, the greatest allowance
and the smallest loss of each cell. These relaxed rows bound every location in
the interval, even across PAR-2 jumps. For any nonnegative integer mixture of
the two relaxed rows, the q cheapest cells lower-bound the weighted loss of
every q-set. If that bound exceeds the weighted allowance, the whole rectangle
is excluded. Otherwise the search splits a range until it reaches a single
location pair or excludes that rectangle. Only actual pairs can supply a witness.

At a single pair the search fixes cells whose exchange would exceed the
weighted slack. It can group cells with equal first, second or summed loss and
bound every allocation by the corresponding cheapest prefix sums. A failed
attempt to construct a subset within these bounds triggers exact branching.
For a pivot cell, an optimal feasible selection minimizing total loss and
preferring the pivot among ties either contains the pivot and all strictly
cheaper componentwise predecessors, or excludes it and every weak successor.
Both cases follow by replacing one selected cell with a cheaper or tied cell.
The recursion checks both cases as needed. All exclusions use integer arithmetic.

For each optimum q below m a second pass with the two location orders reversed
tests q + 1. Every larger feasible set would have a feasible subset of that size.
If q equals m, zero disclosures already attains the absolute minimum. The search
also checks 500 small generated instances against exhaustive enumeration, or 25
in smoke mode. A search safety limit aborts the run with an error.

## Measurements

The primary free search starts from the best peak certificate.
`positive_points × negative_points` gives the size of the unpruned product.
`free_rectangles` counts visited nodes including leaves, and `free_singletons`
counts visited leaves. The second exclusion pass is excluded from both counters.
`results/timing.json` records the environment and worker count. Wall time
includes data loading, search, rational replay and the second exclusion pass.
Compilation, small exhaustive tests and output writing are excluded
from that wall interval. Per-mode worker CPU time includes search and replay.
The total per-pair CPU times also cover preparation and reverse exclusions.
