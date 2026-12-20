# Minimum number of hidden blocks at the exact cost

Run `python -B experiments/three_blocks.py` with Python and NumPy. The input
`audit/direct_fixed.csv` supplies the exact minimum disclosure cost for each
strict margin. The program searches for the minimum number of hidden blocks
at that cost. It reads the raw profiles, checks each reported lead by direct
adverse completion, and writes `audit/three_blocks.csv`. The script also
checks its search against exhaustive subset enumeration on 1,000 small cases.

Sort each solver's eligible successes by time, using row number to break ties.
A block is a contiguous segment of this list. Count the total number of blocks
across both solvers, allowing all blocks on one solver. Zero blocks means all
eligible records must be disclosed. The comparison column counts tasks whose
optimal certificates permit at most one block on each solver.

| Years | Strict margin | Feasible tasks | One per solver suffices | Minimum 0 | Minimum 1 | Minimum 2 | Minimum 3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2021–24 | 1 s | 529 | 325 | 5 | 187 | 333 | 4 |
| 2021–24 | 2 s | 507 | 317 | 2 | 190 | 313 | 2 |
| 2025–26 | 1 s | 72 | 43 | 0 | 25 | 45 | 2 |
| 2025–26 | 2 s | 70 | 43 | 0 | 28 | 42 | 0 |

The only 2025–26 tasks requiring three blocks are the 2025 pairs (10, 17)
and (11, 17) at 2,500 seconds and a one-second margin. In the same years,
allowing two blocks on a single solver recovers 27 optimal costs at each
margin. The two-second rows omit tasks failing the strict threshold under
full disclosure. These are fixed-margin feasibility results. They do not
establish equality of the best guaranteed margins at other budgets.

## Search and verification

Reverse B's ordered list. In both lists, first-deadline losses now decrease
weakly with position and final losses increase weakly. For fixed block length
the same holds for window sums. For each possible first block and each length
of a second block, find the last second start compatible with the remaining
final-loss allowance. This start minimizes first loss among those passing the
final constraint. On the same solver, it must also leave at least one shown
record between blocks. The procedure covers one block per solver and both
blocks on either solver. For three blocks, enumerate a singleton block on one
solver and two on the other, or the first of three blocks on a single solver
and two in its remaining suffix. Pruning uses sums of the smallest required
numbers of individual losses for each deadline and their sum.

The CSV uses solver A as the first-deadline winner and B as the final winner.
An ID is twice the zero-based row number plus zero for A or one for B.
In 2025 each sorted profile has its own row numbering. The two lead columns
give total microseconds. Divide by the number of instances and by one million
for seconds per instance. The field `one_per_side` gives the optimal cost
with at most one block per solver. The reported allocation of blocks is one
feasible minimizer and need not be unique.
