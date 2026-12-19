## Joint optimum with individually cheapest budgets

Run `python -B par2/continuous.py --workers 4` from the supplement root, after
`par2/results/pairs.csv` is available. The command writes
`par2/results/continuous.jsonl` for the 280 pairs with neither direction
initially guaranteed.

For a direction let k be the smallest disclosure count at any budget.
The comparator restricts each actual budget to those where k disclosures
suffice in that direction, then minimizes the number of jointly disclosed
records over both restricted domains. The joint set may use any records.

Between consecutive events before the common lower bound l, every loss is
zero. On each event interval in [l,H), the descending order of losses is
fixed. An unsolved loser costs 2h − l, a solved winner costs 2h − t, a solved
loser costs t − l and an unsolved winner costs zero. Within each class true
times give a fixed ordering. H is checked separately. Thus the best k-record
signed lead minus the required threshold is affine on each interval. Intersect
the interval with the strict positivity set of that affine function. For each
joint selection its own signed margin is affine on the retained interval,
so positivity anywhere is detected by an endpoint or an inward limit.

At a clipping root r the threshold function has nonzero integral slope s with
absolute value at most 800. Multiply all losses and allowances by |s|, then
require at least one unit of integer slack. A strict joint limit at r works at
the actual budget r + sgn(s)/(801 |s|) microseconds. This lies inside the
retained interval, since the root has denominator dividing |s| and the outer
knots are integral. The shift makes the best k-record threshold function
strictly positive and leaves the joint margin positive by the slope bound.
The script directly checks PAR-2 and the single-direction minimum at every
shifted clipping root and at every reported budget. The search uses a temporary
copy of the same C++ code with the mixture multiplier reduced to 2^18 to keep
scaled losses within 64 bits.

In the output, `kp` and `kq` give the individual minima. `np` and `nq` count
eligible original sites. `extra_p` and `extra_q` count stored clipping limits.
`discrete` gives the optimum on the original sites and `k` the optimum over all
real budgets. The 766 added limits leave all 280 optima unchanged. The total
is 107,918 disclosures versus 88,249 with unrestricted witnesses.
Divide `budget_num` by `budget_den` for microseconds and `gap_sum_num` by
`budget_den × 400 × 1,000,000` for the guaranteed mean lead in seconds.
