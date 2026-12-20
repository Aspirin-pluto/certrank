# How to reproduce the reuse comparison

Use `python -B run.py --workers 4` from `rank_reversal/`. The input panel is the 280 main-track pairs with two strict one-second reversals in the full table and neither win forced by the 60-second release. The same four tables informed the design and the evaluation. All comparisons are paired by year and two solver columns. All totals count entries once per solver pair.

## How the first win is chosen

* In results/window_round.csv, Reuse takes the earliest site attaining the cheapest one-sided prefix length. It resolves equal gains by row index. It optimises the cost of the remaining prefix and tries both orders.
* Best ties (cheap in the code) keeps the requirement of a globally cheapest first prefix and optimises over all its sites and tied records. Sweep requires a shortest gain prefix at its first site but may choose any first site. See experiments/prefix_sweep.py for the endpoint argument, tie exchange and exhaustive tests on small inputs. Results include both costs for each order and rational witnesses in results/prefix_sweep.csv and results/prefix_witnesses.jsonl. An independent C++ implementation called by experiments/check_prefix.py computes both minima again from the raw data.
* Anchor retains one individually cheapest budget, allows any shared list and leaves the opposite budget free. The selected direction can be either one. The optimiser par2/one_anchor.py uses the same continuous-domain construction as Separate for the restricted direction only. In results/one_anchor.jsonl the two objects a and b refer to which solver is restricted. Each contains the rational budgets num/den in microseconds, the scaled total lead gap (multiply by 1/den for microseconds), one-sided minimum at each witness and shared disclosed IDs. The script replays both wins, checks the minimum at the restricted budget and repeats the exact exclusion with reversed sites.
* Free removes both restrictions. A strict gap between Anchor and Free implies that neither budget in any optimal pair can be cheapest for its own win. It occurs in 117 pairs. Anchor and Sweep have incomparable constraints. Removing restrictions in the order Best ties, Sweep, Free gives changes of 4, 774 and 26 records starting from Reuse. Going through Anchor gives 4, 351 and 449 instead.
* experiments/compare.py joins the outcomes, reconstructs the positions of the times left hidden by Reuse from the raw solves, and generates results/compare.csv and tables/reuse.tex.

## Construction and lower bound

The following commands run independently from the supplement root.

~~~sh
python -B experiments/tails.py --csv results/tails.csv
python -B experiments/coupled.py --workers 4
~~~

Tails uses only the two ends of one solver's time order, fixing the other solver completely. Its archived list and witnesses are in results/tails.csv. The fields first and last count disclosed early and late records of the partially hidden solver. The independently replayed ordinary budgets are p801 and q801 in units of 1/801 microsecond. The columns from free_earlier to bound describe one archived optimal witness per pair, without claiming uniqueness. The column middle adjusts the right endpoint at the final event. The column hidden_middle counts the actual hidden solves of the earlier winner between its two sites without that adjustment.

The lower-bound program generates eligible pairs directly from the raw tracks and recomputes both heuristic costs from their gains. For each pair start at d, the cheaper of Reuse and Tails. At target K, try to hide h=m−K records. Try both chronological orders and every eligible pair p<q. Split the late solves into E (earlier winner finishes by p, or later winner still unfinished) and its complement R. Write C=2p−ℓ, u and v for the two integer allowances and e for the hidden count in E. X and Y with a group subscript mean the corresponding smallest loss sums within that group, at the requested count. The three successive filters in results/coupled.csv require some integer e with the correct group sizes and

1. separate — X_E(e) ≤ u and Y_R(h−e) ≤ v,
2. coupled — X_E(e) ≤ u and Y_R(h−e) + max(0,eC−u) ≤ v,
3. strong — X_E(e) + X_R(h−e) ≤ u and Y_R(h−e) + max(0,eC−u) ≤ v.

Each column counts site pairs surviving the specified filter. Zero proves infeasibility. A positive count is inconclusive. Targets reuse, tails, d1, d2 and free ask for one less than Reuse, one less than Tails, d−1, d−2 and one less than the derived lower bound, respectively. The script starts at d−1 and decreases K until strong excludes the entire window. Only then does it open the exact witness file to check the resulting bound. On these inputs each lower bound equals the size of a verified feasible list. No off-the-shelf LP or exact optimiser is used to compute these bounds. At d−1 only 191 site pairs in 12 comparisons survive, out of 21,451,773. No claim about elapsed speed follows from these counts.

The regression scripts test_reuse.py and sweep_gap.py in experiments/ enumerate grouped disclosure sets directly on a family for Reuse and an additional family for the unrestricted first limit. The former tests 17 scales, the latter eight. These are checks on the derivations.

## Construct the lists independently

First run this command on the raw archives. It does not read any prior optima or heuristic results.

~~~sh
python -B experiments/construct.py --workers 4
python -B experiments/check_counts.py
~~~

The first command writes results/construct.csv and results/construct.jsonl. The trace counts surviving site pairs at d−1, d−2 and successively smaller disclosure targets through the first exclusion. In the survivors array each tuple gives the earlier solver, the zero-based positions in its and its opponent's chronological eligible-site lists, and the admissible class counts at d−1. Lists use original record IDs. Divide budget_num and gap_sum_num by 801 for microseconds. The first method reaching the bound is reported, breaking ties in favour of Reuse. For the remaining 12 comparisons, at the lower bound try each surviving site pair and quota in order. Scan in increasing second loss, then first loss, then record ID. Accept a hidden record whenever the residual quotas remain affordable at the first site. Check the second loss at the end. The 12 successes take 14 attempts in all. No singleton exact search was needed. An unsuccessful attempt gives no infeasibility conclusion.

The second command uses another archive reader, rebuilds the losses with direct comparisons and enumerates the integer counts by C++ without the fast filter or the optimiser. It checks the 840 constructed lists at 1,680 ordinary budgets and excludes a shorter list for each final solution over 21,451,773 eligible site pairs.

## Exchange bound and plot

Run experiments/overlap.py after experiments/tails.py. The file results/overlap.csv uses one archived optimum and the first prefix in the order that starts with its earlier winner. Column `b` stores δ = max(e,h−d) from Theorem 5. Column `upper` stores δ+w, where w counts records of the adjusted middle group disclosed by that prefix. Here the column d is the size of the middle group. In construct.csv and coupled.csv d is instead the size of the better initial list. This bound explains observed costs in hindsight. The independent count test described above certifies a minimum without needing an optimal witness as input.
