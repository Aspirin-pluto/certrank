# When is the count bound tight?

Run from `rank_reversal/`. The full command in README.md runs the following studies and compares the regenerated outputs. Python assertions must be enabled.

## Prediction before construction

~~~sh
python -B experiments/intervals.py --predict-only --workers 4
python -B experiments/intervals.py --workers 4
python -B experiments/four_audit.py
python -B experiments/check_intervals.py
~~~

The first command needs the raw competition files only, together with the Python source and NumPy. It runs with no par2/results or existing results directory. No exact value, chosen sites, prefix, Tails length, greedy solution, linear programme or earlier count bound is supplied. The second command repeats the predictions, writes them, then constructs the lists. The third independently rescans the logs. Only the fourth compares the results with the stored or regenerated exact references. This separation tests computation without oracle access. The four tracks were used in designing the study, so the exercise is retrospective.

For each solver pair and both chronological orders, the first program recovers the largest hidden count h satisfying the two-class test at some sites p,q with some count e. It starts at an upper bound found by dropping the R first loss and the E second loss. At each smaller target until the first survivor, it tests both original inequalities, retaining every maximizing triple (p,q,e). The second implementation uses a C++ scan with monotone group counts. It calculates the largest admissible R count as the E count increases.

## Certificate fields

* results/intervals.csv contains one row per solver pair. The bound is m−h. The sites column counts distinct maximizing budget pairs and site_counts includes all ties in e. A positive width_any reports at least one overlap passing the gap condition. The all_sites column asks if every maximizing budget pair admits a sufficient certificate. The selected column is a zero-based offset among that comparison's rows in interval_sites.csv.
* results/interval_sites.csv records the two sites in microseconds, flags for a limit from the left, allowances, first solver, h and e. Each row describes the easiest sufficient condition across all compatible splits, together with one such split. The n_ fields count all tested splits by stage. n_width is separate and can overlap the easier cases. For a fully excluded triple the retained split is only diagnostic. For each split, na and nb count hidden solves through p of the earlier and later winners. la and lb count their hidden late solves after p. Then e=na+lb. The sum of first losses in the two early groups must lie in the inclusive interval [L,U]. Its extremes are minsum,maxsum. delta is the largest adjacent first-loss gap in an early group with a nontrivial quota. The boolean width requires both interval overlap and U−L+1 ≥ delta.
* The mutually exclusive stages are middle (all h can be hidden among the adjusted middle solves), extreme (one attainable extreme suffices), spacing (only the gap test succeeds), unknown (overlap without either sufficient condition), and excluded (no overlap). Each coarser unit takes the easiest stage among its alternatives. The prediction uses no subset enumeration. The extra diagnostic interval_blocks.csv settles narrow splits separately using block counts only. Its allocations field counts quota allocations to blocks and passing counts overlapping block ranges. The split point is a gap strictly greater than U−L+1.
* results/interval_witnesses.jsonl stores original disclosed IDs as defined in [the record ID convention](REPRODUCING.md#development-data-and-population). The earlier and later budgets in microseconds are p801/801 and q801/801. The list quota is [na,nb,la,lb]. An adjacent exchange certificate uses the sorted early losses of the earlier winner first. Within each list it advances the rightmost selected position to its final suffix index, then the next one to its left, until the required sum is reached.
* results/four_audit.csv is the independent census, with a separate only_late_a subcase folded into extreme in the paper. Only after classifying the surviving triples is a small enumeration used to cross-check the block decisions on ten narrow splits. No such enumeration enters the sufficient condition. The joint check compares all triples, classifications and block decisions and replays the chosen 560 wins from raw records. Then it joins the independent exact answers and the earlier two-rule construction to generate tables/intervals.tex.

## What the counts measure

The principal unit is the solver pair, for which a single successful budget pair suffices. Among the 280 comparisons, 218 admit the middle case, 57 additional comparisons have a suitable extreme, and the last five require the spacing argument in this hierarchy. On its own the spacing test with interval overlap has coverage 280. The 12 comparisons where the better of Reuse and Tails misses the minimum split into seven extreme and five spacing cases.

The 3,037 distinct candidate site pairs are a different denominator. The first two stages cover 2,980, spacing adds 40, eight are excluded, and nine are left open. Splitting at the large gaps resolves those nine, six feasible and three infeasible. These statements concern hiding the full-window target count at that particular pair of sites. All 280 comparisons have at least one successful pair. Each comparison also has an independently checked lower-bound exclusion at one fewer disclosure.

## Theoretical examples

Write w = U−L+1 for the inclusive width (ω in the paper). The diagnostic column width of check_sharp.py reports the span U−L, so add one to obtain the inclusive width. The command python -B experiments/check_sharp.py tests two one-tick perturbations for each of ten size parameters. The smaller sizes include exhaustive grouped checking of 81,392 patterns. The command python -B experiments/count_separation.py computes both bounds on the scaled family shared with the unrestricted-prefix example. Neither script uses the competition tables.

## Which solver's runs must stay free?

After prediction, run python -B experiments/sides.py. This reads the raw logs and every surviving (p,q,e) from interval_sites.csv. It tries the two forced splits when only one solver's runs may stay free. The output results/sides.csv classifies each comparison by its easiest site and count. Capacity means every such split had insufficient records in a group. Disjoint means at least one split met the group sizes but all size-compatible ranges missed their targets. Both outcomes rule out an optimum of that form. An open case would be inconclusive. No comparison has open as its best result. The 272 earlier-only successes comprise 218 middle, 49 further extreme and five spacing cases. For the remaining eight, inspect the corresponding extreme rows in interval_sites.csv. Every optimum must leave at least one record free from each solver.

For the five rows of the spacing example table, group interval_sites.csv by year,i,j in file order and use the zero-based selected field from intervals.csv for comparisons classified as spacing. The table reports na, la, U-L+1 and delta in integer microseconds. The two other quotas are zero.
