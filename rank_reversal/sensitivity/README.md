# How sensitive are the shortest lists?

Run from the supplement root under Linux or WSL with Python, NumPy and a C++17 compiler. Keep assertions enabled. The two checks are independent of one another. Each compares a newly computed table with the accompanying CSV. Omit `--verify` to write that table beside the script.

~~~sh
python -B sensitivity/integer.py --verify
python -B sensitivity/rounding.py --verify
~~~

Both checks use the 2025 and 2026 releases at a 60 s checkpoint and a strict PAR-2 lead above one second per instance. Each pair has 400 observations per solver. Colour tags identify the 2025 curves, which are checked against the legend and against the separate SAT and UNSAT profiles. Occurrences on these curves are labelled within each solver. The 2026 columns and hashes follow sorted order. All indices start at zero.

Each script builds its own loss matrices from the raw releases. It uses the supplement's exact branch-and-bound search in `par2/`, repeats the exclusion in reverse site order, and checks the returned list by scoring its two adverse completions at ordinary budgets. No result file supplies a search bound. Baseline lengths are read from `results/heldout_exact.csv` and `results/anchor_reference.csv` after optimisation. All totals below count a disclosure once per solver pair.

## Whole-second budgets

The main check keeps recorded solve times unchanged. Hidden successes can lie anywhere from 60.000001 through 5,000 seconds. Only the two scoring budgets are restricted to integer seconds from 30 through 5,000 inclusive. For each possible event, keep its ceiling and the preceding integer second within the window. This includes the two endpoints of every segment of integer budgets on which all solve statuses are constant. For any list, each adverse lead is affine on that segment and attains its maximum at an endpoint. The script also checks the full-log extrema on all 4,971 integer budgets.

[integer.csv](integer.csv) gives all 402 pairs. The field `m` counts late successes across the two columns. For each protocol, `continuous` gives the original minimum and `integer` gives the new minimum. A value of −1 indicates no reversal.

| Protocol | Reversals in both settings | Pairs requiring more records | Largest increase |
|---|---:|---:|---:|
| Horizon | 102 | 8 | 6 |
| Free | 104 | 22 | 85 |

All 402 reversal classifications agree between the two settings for each protocol. Among the 102 matched reversals, Free saves records on 72 in both settings. Horizon and Free respectively total 27,859 and 24,607 records with continuous budgets and 27,879 and 24,787 with integer budgets. On 2025 entries 3 and 6, Free rises from 217 to 302 records.

## Optional check for uncertainty in the visible times

This second calculation keeps continuous budgets. It assumes each visible success time, including each disclosed value, may vary independently within ±0.005 s of its published value, clipped to [0, 5,000]. This is a hypothetical stress test. It makes no claim about the recording process or the uncertainty in a new run. The outcomes and checkpoint membership remain fixed. Undisclosed late successes retain the original interval [60.000001, 5,000].

For each direction the adverse table moves the intended winner's visible successes up and the opponent's down. A certificate must pass both adverse tables. Positive decisions at adverse endpoints and negative decisions at favourable endpoints agree on all 402 pairs for both protocols. The reversal counts are unchanged.

[rounding.csv](rounding.csv) gives the 206 protocol and pair combinations with a reversal. The field `nominal` gives the original minimum. The indicators `fixed` and `retimed` test the particular archived optimal list from `results/heldout_witnesses.jsonl` or `results/anchor_reference.jsonl`. The first holds both original budgets fixed. The second allows both budgets to be chosen again under the same protocol. The field `robust` gives the recomputed minimum over all lists.

| Protocol | Archived list and budgets work | Archived list works after budget choice | Minimum unchanged |
|---|---:|---:|---:|
| Horizon | 15 / 102 | 102 / 102 | 102 / 102 |
| Free | 10 / 104 | 100 / 104 | 101 / 104 |

An archived budget immediately before a recorded event can lose its guarantee when the event moves. In many cases a different budget restores the guarantee with the same disclosures. Free needs one extra record on 2025 pairs (4,7) and (11,13) and 2026 pair (4,6). On the 102 matched reversals the new totals are 27,859 for Horizon and 24,610 for Free. The number of strict savings remains 72.
