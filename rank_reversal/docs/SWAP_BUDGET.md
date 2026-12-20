# Exchange from Split at the Tails budget

The exchange rule on this page starts from Split and uses the length of Tails. [Table 1](../FIXED.md) evaluates Swap from Two at the shortest length K. The two comparisons use different starting lists and can use different lengths.

Run `python -B experiments/swap_budget.py` from `rank_reversal/`. The default
input root is the parent of the script's directory, independent of the shell's
working directory. Use `--root DIR` and `--out FILE` for other locations.
The only external Python dependency is NumPy. Assertions must be enabled.

Each of 72 tasks (49 solver pairs, with 23 pairs contributing twice) has
p = 1,000 or 2,500 seconds, q = 5,000 seconds, n = 400, and checkpoint 60
seconds. Use the number of records shown by Tails at a strict one-second
margin as the common budget. Both deadlines and the budget remain fixed.
The objective is to maximize the smaller guaranteed lead. Divide integer
scores in the CSV by 400,000,000 to get seconds per instance.

The program reads `results/preset.csv`, `audit/block_score.csv` and
`audit/path_budget.csv`. It uses the raw profile loader and independently
checks all pairs of block positions, explicitly walks the original Path
for all competitive four-group quotas, and reproduces ordinary Reuse costs
in both orders. The exact ceiling is taken from the archived audit. Its
independent optimality check is `experiments/check_fixed_scores.py`.

Start with the particular maximizing pair of hidden blocks recorded in
`audit/block_score.csv`. Sort within each solver by increasing runtime,
then record ID. At each iteration try every exchange of one hidden record
for one shown record, including exchanges across solvers. Choose the largest
strict improvement. Resolve ties by the smallest newly shown ID, then the
smallest newly hidden ID. Stop when no exchange strictly improves the minimum.
The initial tie choice and refusal of plateau moves are part of the rule.
This search provides an attainable score, with no global guarantee. It uses
neither the archived Path score nor the exact ceiling to choose moves.
Both terminal leads are checked by filling every hidden record adversely.

The Reuse envelope allows every possible first-prefix length from zero
through the budget and fills the remaining slots by the other ranking.
The two orders are both tested. Rank by decreasing benefit for the chosen
deadline, decreasing benefit for the other, then increasing ID. Every
ordinary Reuse list that fits the budget can be padded this way, so this
score upper-bounds what ordinary Reuse can achieve at the same cost.
A negative score means the list does not guarantee both wins.

| Method | Equal to exact | Strictly above 2 s | Mean shortfall (s) | Maximum shortfall (s) |
|---|---:|---:|---:|---:|
| Reuse envelope | 16 | 48 | 3.348760 | 13.681450 |
| Split | 19 | 62 | 1.512865 | 13.681450 |
| Exchange from Split | 32 | 65 | 0.743587 | 13.615850 |
| Path | 37 | 67 | 0.007637 | 0.111800 |
| Exact | 72 | 67 | 0 | 0 |

Exchanges improve 45 tasks in 89 moves, with at most seven moves per task.
They recover three of the five two-second crossings missed by Split.
Path wins 22 comparisons against exchanges, ties 33, and loses 17. Its
median gain is zero. Its gain is at least one second on 14 tasks, while
the largest opposing gain is 0.111225 seconds. Path also trails unmodified
Split on one task. Taking the better of Path and exchanges leaves
34 scores strictly below exact, by at most 0.037925 seconds. These are
retrospective comparisons at equal disclosure cost. Computational work
differs between methods.

The two remaining two-second crossings are 2025 pair (3, 7) at 1,000
seconds and 2026 pair (6, 12) at 2,500 seconds. In both cases Tails already
attains the shortest list for one second. Both comparisons therefore
concern the strength of a certificate of unchanged length.

In `audit/swap_budget.csv`, A is the early winner and B the final winner.
Record ID is twice the zero-based row index plus 0 for A or 1 for B.
The 2025 row index is local to each sorted solver profile. The
`hidden_ids` field gives the terminal hidden set, `lead_p` and `lead_H`
its two guaranteed leads, and `moves` lists successive triples
`shown_ID/hidden_ID/new_score`. A value of −1 in `reuse_2s_records` means
even complete disclosure fails the strict two-second requirement.
