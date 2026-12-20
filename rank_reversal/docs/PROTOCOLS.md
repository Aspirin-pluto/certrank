# When the timeouts can change

[Study index](../README.md) · [Fixed timeouts](../FIXED.md) · [Reproduction](../REPRODUCING.md)

All commands here run from `rank_reversal/`.

## Which time limits must the evidence cover?

**Horizon** keeps the 5,000-second PAR-2 order and asks whether a shorter timeout reverses it. **Free** allows both limits to move. At a strict one-second margin, dropping the final-win requirement reduces the minimum on 72 of the same 102 reversing pairs. Among the 60 that require evidence for both wins at Horizon, Tails is optimal for 52. For 41 of those 52 it fails at a different margin. [Evidence and cohort definitions](ANCHORED.md)

## What changes at 5,000 seconds?

Before the endpoint, all nondominated pairs of losses have the same sum for fixed limits p, q and fixed counts e, r in the two classes of Theorem 12. At the endpoint, a hidden success is guaranteed to finish. Minimising that sum first can miss the best balance. On 2026 entries 0 and 1, 313 disclosed times support margins strictly below 16.4981750175 s per instance, compared with 11.379725 s under the restriction. [Proof and example](FOLD.md#why-the-last-timeout-changes-the-optimisation) · [All results](../results/min_total.csv)

## Why Tails works at one second

In 45 of the 52 shortest cases, the early winner has enough solves after its win that can be omitted together. They already incur a timeout at the early limit. Even the adverse costs at 5,000 seconds leave the final winner ahead. Counting excludes another omission. The Tails list meets the count bound on four further pairs and the quota bound on three more. Of the 45 middle cases, 35 lose optimality at another margin. [Derivation](ANCHORED.md#when-tails-is-shortest) · [Per-pair test](../results/horizon_middle.csv)

~~~sh
python -B experiments/horizon_middle.py
~~~

## What can lists of equal length prove?

Keep the number of records used by Tails at one second and give every consecutive block of omissions on either solver a chance. The best block falls short of the exact margin ceiling on 15 of 60 joint Horizon pairs. Nine of these 15 occur where Tails is already shortest at one second. The other 43 of the 52 shortest cases tie the unrestricted ceiling. [All 60 comparisons](../results/horizon_budget.csv) · [Method](ANCHORED.md#equal-length-comparisons)

In 2026, configurations 6 and 14 need at least 274 records at a strict one-second margin. With that many records, the best single block cannot prove a two-second margin. [Two lists](../examples/README.md) do so by changing which records are shown. The minimum rises to 275 at 2.02815 seconds.

## Can Tails be shortened?

The two-omission test in Theorem 11 looks for a shorter list by testing up to two omissions among the runs already solved at the earlier limit. It decides Tails optimality over 93.54% of the Horizon joint domain on average. In the small region where three matching bounds still leave a one-record gap to both Tails and the exchange path, the test settles 343 of 616 intervals. [Derivation, results and counterexample](TWO_EARLY.md)

Theorems 12 and 13 handle the remaining 273 Horizon intervals and their 298 Free counterparts. The reduction discards a quota choice only when retained choices can match or improve both guaranteed leads. On 241 and 284 intervals, respectively, every count choice still in contention leaves at most one list to search. The exact thresholds agree with the bitset calculation. [Reduction, search depth and timings](FOLD.md)

## Verification commands

Run these commands from `rank_reversal/`.

| Purpose | Command | Required inputs |
|---|---|---|
| Check the two 274-record lists without the raw log | `python -B examples/check_horizon.py` | Python standard library, three files named Horizon_6_14_*.json |
| Verify the minimum and margin ceiling from the original scores | `python -B experiments/check_equal_length.py` | Python standard library and the 2026 main scores |
| Recompute the block comparison and check exact ceilings | `python -B experiments/horizon_budget.py --verify` | NumPy, C++17 and the Horizon data |
| See the Free results | `python -B demo.py` | Python standard library and the archived tables |
| Check Horizon and Free at one second | `python -B experiments/horizon_audit.py` | Python standard library and the stored profiles |
| Verify both wins as a reader | `python -B examples/verify.py` | [Public checkpoint and three separate lists](../examples/) |
| Determine whether 257 entries suffice | `python -B verify_switch.py` | [Corrected 2026 scores](../data/raw/sc2026/scores.csv) |
| Recompute the supplementary mean Tails excess | `python -B excess.py` | [Interval costs](../results/tails_costs.csv) and [per-pair summaries](../results/tails_summary.csv) |
| Check all ten figures | `bash check_figures.sh` | Bash, Python, NumPy and the [drawing inputs](../FIGURES.md) |
| Check the parametric separation on 100 small tables | `python -B experiments/check_combined.py` | Python standard library |
| Redraw the Satsuma transition | `python -B docs/render_transition.py` | [Decision windows](../results/decision_windows.csv) and [path thresholds](../results/path_caps.csv) |

A reader checks a win by setting the winner's remaining times as late as possible and the opponent's as early as possible. Establishing minimality uses the full table. Each certificate is checked on its own.

## A one-second lead on the 2026 Satsuma runs

For Satsuma 9 and 10, fixing both sites at their full-log peak leads requires **289** disclosures at a one-second margin. Horizon also requires **289**, with Tails using 293. Under Free, moving one time limit to just before 72.88 s brings the cost down to **254**. That shorter list no longer needs to prove the order at 5,000 s. Separate and Tails both attain 254 here. In the recorded table, the 50 undisclosed solves all belong to configuration 10 and fall between the two limits. Moving them earlier can only help 10 at the short limit. Even at their earliest allowed time, configuration 9 still wins at the long limit.

![Late solve times ordered on a log scale. Satsuma 10 has 50 hidden runs between the two chosen budgets.](../plots/witnesses.svg)

The remaining Satsuma examples use Free. Peak fixes the largest leads. Separate minimises the cost of each win in isolation. Both then optimise the common list over the eligible time limits. We compare against the better restriction per pair. Tails fixes one solver's late times and discloses a prefix and a suffix of the other. The quota bound counts hidden runs by solver and by status at the earlier budget. The exchange path swaps selected runs while maintaining those counts.

| Required lead (s per instance) | Tails | Quota bound | Exchange path | Exact minimum |
|---:|---:|---:|---:|---:|
| 1.220 | 257 | 256 | 256 | 256 |
| 1.227 | 257 | 256 | 257 | 257 |
| 1.352 | 258 | 257 | 258 | **257** |
| 1.354 | 258 | 257 | 258 | **258** |
| 5.900 | 288 | 288 | 288 | 288 |
| 7.750 | 293 | 291 | 291 | 291 |

At 1.352 s the path skips a feasible choice of two runs. The [raw-score replay](../verify_switch.py) narrows 5,540 candidate site pairs to one and checks 45 choices across two quota allocations. The minimum changes at exactly 1.35355 s. [The Satsuma example](../plots/satsuma_detail.pdf) shows which pair is missed on the path. To try these margins, open the [offline explorer](margins.html) in a browser.

## Data and comparisons

The first three links below concern Free. The corresponding Horizon outputs, record identifiers and additional checks are indexed in [ANCHORED.md](ANCHORED.md).

- [One-second comparisons](../tables/choices_full.tex) use 280 development pairs and 38 later pairs. The 2025 observations come from the published solve curves. The 2026 scores come from the corrected table. [Data conventions and overlap](MARGINS.md)
- [All margins](../results/decision_rates.csv) cover 102 later pairs with a nonempty range in which both wins need evidence. Proving the exact minimum covers 99.83% on average. Deciding whether Tails can be shortened covers 99.85%. The second question can be settled without determining the exact size.
- [Boundary cases](../results/decision_windows.csv) contain 712 intervals where three lower bounds agree and Tails and the path are one larger. The minimum changes inside 428 intervals across 61 pairs. All 712 together cover just 0.142% of the eligible margin range on average.
- [Cloud correction](CLOUD.md) distinguishes certifying the order at two specified limits from demonstrating a change somewhere in a window. This example is excluded from the main-track totals.

The [MIT license](../LICENSE) covers the project code. The data retain their providers’ terms. Please cite the relevant [competition releases](../REPRODUCING.md#development-data-and-population) and [later editions](MARGINS.md).
