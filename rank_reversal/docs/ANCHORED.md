# A reversal relative to the final time limit

For each pair, let B denote the solver with the smaller full-table PAR-2 mean at 5,000 seconds. The claim requires B to lead at 5,000 seconds and A to lead at some shorter limit in [30, 5,000) seconds, each by strictly more than the chosen mean margin. The shorter limit witnesses a change of order. The final limit stays fixed. The same disclosed times must suffice for both wins under all allowed completions.

Use the [2025 and 2026 releases](MARGINS.md) with the 60-second public checkpoint. Each pair contains 400 entries per solver. Failures cost twice the scoring limit. The code assumes integer microseconds and the public centisecond grid of these releases for subset-sum bitsets. Early sites include the left limit at 5,000 seconds. The sole final site is the event itself.

## Reproduction

Run in the supplement directory with assertions enabled. The second command replaces the three output files described below. Both commands use the C++17 compiler and NumPy.

~~~sh
python -B experiments/check_anchored.py
python -B experiments/anchored.py
~~~

The first command enumerates all subsets on small synthetic logs, evaluating worst-case completions directly. It checks the exact and Tails thresholds, the public floor and one-sided optima. The second command reads the competition records, orders the columns by the result at the final site, and restricts the original site list before scanning. It checks that two implementations agree on all count, quota and Basic thresholds. Each above-floor path witness is replayed on the original pair. A separate computation uses the exact attainable sums for the splits unresolved by Basic.

## Domains and costs

With total observed lead G in favour of A and public lower and upper bounds L and U on the mean, define

- R as the positive part of the smaller of the supremum of G at shorter limits and −G(H).
- F as the maximum of zero, the supremum of nL at shorter limits and −nU(H).

At total margin η = nε, a reversal exists when η < R. The joint domain is [F, R) when F < R. An early public win by B cannot substitute for B at H. Consequently the anchored and unrestricted experiments have different joint domains and pair populations. A single public win leaves just one gain-sorted prefix to optimise.

For Tails, disclose one solver completely. Select the shortest prefix of the other's late times sufficient to certify that solver's designated win, then the shortest suffix establishing the opposite win. Try both choices of the completely disclosed solver. At fixed omission count h, the prefix lead increases weakly with prefix length, whereas the opposing lead decreases weakly as the hidden block of length h shifts right. Checking the two prefix lengths bracketing their crossing finds the best threshold. The validator enumerates every prefix length instead.

## Files

All integer margin values are **totals in microseconds**. Divide by 400,000,000 to convert to seconds per instance. Indices follow the zero-based column order in each release.

- [anchored.csv](../results/anchored.csv) contains all 402 pairs. The winner column identifies B. Public leads are signed. At one second, initial_signs is −1 if the full table has no anchored reversal, otherwise the number of wins already public. The exact field is the minimum for every anchored reversal. The Tails cost, count bound, quota bound (overlap), Basic success flag and path cost are reported for the joint pairs. A −1 in a cost or flag column means inapplicable.
- [anchor_caps.csv](../results/anchor_caps.csv) lists total margin thresholds for hiding h records. Values are clipped below at F. Counts whose bound does not exceed F are omitted. Basic takes the better of the single-choice and spacing tests. For each method an omission count passes when its threshold strictly exceeds the margin. The Basic flag checks the quota bound at its own omission count.
- [anchor_widths.csv](../results/anchor_widths.csv) integrates the indicators over the union of all threshold breakpoints, with one row per nonempty joint domain. Divide each width by domain before averaging across pairs. The excess field integrates the Tails cost minus the optimum. A tail_d1 field refers to Tails costing one more than the quota bound. The decision rule resolves optimality of Tails at a zero gap, proves improvability at gaps of at least two, and resolves a one-record gap if the path meets the bound.

Across 108 pair domains Basic certifies the minimum on 99.0559% of the range on average, and Path on 99.7253%. The incremental 0.6694 percentage points amount to 70.90% of the mean residual after Basic. The denominator is the mean unresolved fraction after normalising within each pair. These are lengths of margin ranges. They imply no distribution of user-selected margins.

## Independent comparison at one second

Use `python -B run_horizon.py` from this directory for the complete comparison. The driver regenerates 16 outputs in a clean temporary copy and compares the bytes. Its Free inputs come from the independent Free replay in [REPRODUCING.md](../REPRODUCING.md). Run both commands there to rebuild both components. No solver needs to be rerun.

[The reference search](../experiments/anchor_reference.py) fixes the last site before branching on individual records. It verifies both adverse completions for each witness and uses no count, quota or path bound. The [reference table](../results/anchor_reference.csv) matches the same year and the same original column indices against [Free](../results/heldout_exact.csv). In [the lists](../results/anchor_reference.jsonl), even IDs 2r address row r in the earlier winner's column and odd IDs 2r+1 the final winner's column. Budget and total guaranteed-lead numerators have denominator 801 in microseconds. A left limit is realised one such step before the event. The three lists per pair are an optimum, an optimum with maximum observed early lead, and Tails. Only the 60 joint pairs enter the one-second method comparison. [Raw PAR-2 order](../results/anchor_order.csv) covers just the included columns, with no eligibility or award rules.

| Year | Reversals at H | Horizon cost | Free cost on these pairs | Strict reductions | Joint at H | Tails optimal | Lose optimality at another margin |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 | 76 | 21,130 | 19,158 | 47 | 37 | 34 | 26 |
| 2026 | 26 | 6,729 | 5,449 | 25 | 23 | 18 | 15 |
| Both | 102 | 27,859 | 24,607 | 72 | 60 | 52 | 41 |

[The join check](../experiments/horizon_audit.py) rechecks all 402 classification keys and all 102 minima. Two extra Free reversals in 2026, (13,15) and (16,17), lack a strict one-second win at H. Of the 60 joint Horizon pairs, 24 become one-public-win cases under Free. The 102 Free domains in Section 6.2 are selected over all margins and intersect the 102 Horizon reversals at one second in 100 keys.

[The miss analysis](../experiments/horizon_misses.py) tries unrestricted omissions on each solver separately, then every contiguous block of optimal length. In [eight misses](../results/horizon_misses.csv), four optima require omissions on both solvers, three allow just one solver but need a noncontiguous set, and one permits a shifted block. Columns only_A and only_B give list lengths when omissions are confined to that solver. The excess columns are the minimum, over eligible earlier sites, of the sum of the requested number of smallest combined losses less the joint allowance, in total microseconds. Strict positivity excludes the omission count. A nonpositive value alone cannot certify feasibility.

For Satsuma (9,10), the minimum excess for 16 omissions is 4,434.319986 s. For 15 omissions limited to one solver the corresponding values are 6,222.819987 and 6,103.309987 s. There are ten eligible earlier sites. The peak witness hides eight solves of 9 and seven of 10. The two numbers certify a feasible omission count only together with the actual records and their two worst-case leads, which the replay verifies.

## Stopping at the first provably shortest list

For h additional omissions counted from the fully disclosed table, Tails discloses m−h+1 times on [T_h,T_{h−1}). A shorter list exists below Z_h. Path constructs it below P_h and the quota bound excludes it from I_h onward. [The direct integration](../experiments/check_stopping.py) intersects this plateau with [P_h,I_h) and compares both protocols with an independent sweep of breakpoints. The disjoint intervals give the unresolved fraction. Summing Z_h−T_h instead gives integrated excess, where a gain of several records counts several times.

For each method compare the lower and upper bounds with the Tails cost. The upper bound is always capped at that cost. Equality at the lower bound proves optimality. A strictly lower upper bound proves a saving without necessarily identifying the minimum. For Count+LP use the larger of the count and LP lower bounds and the guarantee b+1. For Quotas+LP replace the lower bound by the quota bound. For Basic and Path use the quota lower bound and the one-record theorem, reducing the upper bound to that lower bound when the respective construction succeeds. The LP comparison uses the guarantee alone.

| Joint-domain mean (%) | Free, 102 domains | Horizon, 108 domains |
|---|---:|---:|
| Count+LP unresolved | 10.7609 | 13.3898 |
| Quotas+LP unresolved | 9.9426 | 11.8793 |
| Basic unresolved | 0.4484 | 0.5863 |
| Path unresolved | 0.1502 | 0.2298 |
| Path proves Tails optimal | 72.6481 | 68.5632 |
| Path proves a saving | 27.2017 | 31.2071 |
| Path proves the exact minimum | 99.8279 | 99.7253 |

See the [Free decisions](../results/tails_decisions.csv), [Horizon decisions](../results/anchor_decisions.csv), [LP boundaries](../lp/anchor_breaks.csv) and [bounds](../results/anchor_lp.csv). The tests use no exact optimum to make decisions. Exact profiles score their answers afterwards. Basic and Path both leave some margin unresolved on 71 Horizon pairs. Path narrows that set of margins within pairs.

[Grouped enumeration](../experiments/check_families.py) checks Theorems 2(ii) and 7 on 476,376 group-count choices. [LP checks](../lp/check_anchor_lp.py) use small synthetic tables. The study counts entries of existing records. The 60-second release is constructed retrospectively. Competition rules fix scoring limits and do not impose this disclosure model. See the official [2025](https://satcompetition.github.io/2025/tracks.html) and [2026](https://satcompetition.github.io/2026/tracks.html) track descriptions.

## When Tails is shortest

[Run the structural test](../experiments/horizon_middle.py) with `python -B experiments/horizon_middle.py` from the study root. Append `--csv results/horizon_middle.csv` to export [one row per nonempty Horizon domain](../results/horizon_middle.csv). The input tables are the raw columns, anchored.csv and anchor_caps.csv. The code labels each pair before using its exact threshold to check the answer.

For a candidate early win of A at p, take the earliest h late solves of A still unfinished at p and satisfying t ≤ H − p + ℓ. At a left limit p⁻, a solve at p is still unfinished. These omissions cost zero at p and a total of Σ(t − ℓ) at H. If there are too few eligible solves, skip this site. The smaller guaranteed lead is the minimum of G(p) and −G(H) − Σ(t − ℓ). Maximise it over sites and the floor F to get the middle threshold for h. This construction uses the middle solves in Theorem 5, with the counting argument following Theorem 6.

To certify minimality, intersect the margins where h omissions are feasible with the margins where a lower bound rules out h+1 omissions. For feasible threshold V and bound threshold U, the total width is Σₕ max(0, Vₕ − Uₕ₊₁). This sums disjoint half-open intervals. At h=m+1 all thresholds equal F. The file records these widths in total microseconds. Divide by each row's domain before taking the arithmetic mean. Columns are cumulative, with different tests in each column.

| Column | Feasible list and exclusion of one more omission | At one second, of 60 pairs | Mean coverage of 108 domains |
|---|---|---:|---:|
| middle_count | Middle solves with count bound | 45 | 54.29% |
| tails_count | Tails with count bound | 49 | 62.84% |
| tails_quota | Tails with quota bound | 52 | 68.56% |
| tails_optimal | Tails checked against the exact optimum | 52 | 68.72% |

The labels in stage_1s record the first successful test. The values middle, count and quota give 45, 4 and 3 pairs. The other eight are unresolved by these equality tests. Basic attains the quota bound on all 60, proving a strict saving on those eight. The 48 rows marked outside have a nonempty joint range that excludes one second. The 45 middle cases split 31 and 14 by year. In 24 and 11 of them respectively, Tails is suboptimal at some other margin. This comparison allows Tails to select its records again for every new margin.


## Equal-length comparisons

We use the 60 joint Horizon comparisons at a strict one-second margin. For each pair take the length K that Tails uses at that margin and set h = m − K. Keep K fixed but optimise the earlier time limit and the identities of the records afresh. Among the 52 pairs where K is minimal, every stronger feasible claim at this length is also certified with a minimum number of records. Any shorter list would already work at one second.

The comparison tries every single consecutive block of h omissions in the sorted late times of either solver, including a block at either end. Unlike Tails, the test allows the prefix and suffix together to establish either win. Thus the block ceiling can exceed the Tails threshold. For example, for 2026 pair (9,10) at 293 records the two ceilings are 15.2899000275 and 4.48705 seconds respectively. The unrestricted ceiling is 15.6697250075. At h = 0 the single option is full disclosure. A fixed h needs O(nm) time after sorting using separate cumulative losses for each earlier site.

[Equal-length results](../results/horizon_budget.csv) give one row per pair. K is the list size, budget_optimal compares K to the one-second minimum, and h is the number of omitted records. The columns prefix, block, basic, path, exact and gain are total microseconds. Divide by 400,000,000 for mean seconds. The first four values are the threshold for Tails, the best single block, the Basic bound and the path threshold. The last two are the exact threshold and its difference from the best block. All upper endpoints are excluded. For a nonempty winning block, solver and first_rank identify the solver column and the one-based start in its sorted list. early_event and left specify an event in microseconds and whether to take its left limit. The two lead fields are the corresponding adverse total leads.

| Cohort | Pairs | Exact ceiling above best block | Equal ceilings |
|---|---:|---:|---:|
| 2025 | 37 | 8 | 29 |
| 2026 | 23 | 7 | 16 |
| Both years | 60 | 15 | 45 |
| Tails already shortest at one second | 52 | 9 | 43 |

The last row is a subset of the pooled row. For the 52, the mean increase is 0.051255 s per instance and the median is zero. Basic beats the block on all nine strict gains. Path raises the Basic threshold on seven of those nine. Basic and Path are sufficient tests, so a failed test alone does not prove impossibility. The ceiling for each fixed length follows from the same thresholds as the minimum cost curve in Theorem 10.

Run these from the study root. The first command checks the lists without seeing omitted times. The second reconstructs the demonstration from the raw log. The third scores every block and checks each exact ceiling by a separate search with integer demands at the threshold and one total microsecond above it. These demands test the limiting values, not strict attainability of the upper endpoint. Add `--csv results/horizon_budget.csv` to regenerate the table. The final command rebuilds all Horizon results in a temporary directory.

~~~sh
python -B examples/check_horizon.py
python -B experiments/check_equal_length.py
python -B experiments/horizon_budget.py --verify
python -B run_horizon.py
~~~
