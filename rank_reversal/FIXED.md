# Fixed deadlines, one shared list

[Table checker](experiments/check_paper.py) · [Worked certificate](example_291/README.zh-CN.md) · [Figure sources](FIGURES.md) · [Data provenance](REPRODUCING.md)

A task is keyed by edition, solver indices i and j, and the earlier timeout p in seconds. Each pair is rescored at 1,000 and 2,500 seconds against 5,000 seconds. Retain a task if both strict one-second wins hold on the complete table and neither follows from public information alone. Counts include two deadlines for some of the same pairs.

The public table supplies final outcomes and times through 60 seconds. Later solves initially lie in [60.000001, 5000] seconds. Task-level costs count late times. Sort them separately on each solver, then by row for ties. A hidden block is a contiguous subsequence. The cost K is the smallest number disclosed at the one-second margin. With exactly K disclosures the ceiling is the largest attainable smaller adverse lead. A threshold equal to this ceiling fails the strict test.

## One row per task

[fixed_72.csv](results/fixed_72.csv) joins five tables for the 2025–26 comparisons. The first two configuration columns identify the winner at p and at 5,000 s, respectively, using the zero-based indices in the paper. K is the minimum number disclosed for a strict one-second margin. The block counts measure the fewest hidden blocks at K for that margin and for the ceiling. The last six columns give the smaller of the two guaranteed leads in seconds per instance. A negative value means the list fails to guarantee the intended order.

Run `python -B experiments/fixed_summary.py` to verify the CSV in memory and print the comparison on the repository front page. In a working copy, `--write` regenerates only this CSV. All threshold comparisons use integer total microseconds.

## Trace a number to its inputs

| Question | Files | Check |
|---|---|---|
| What is K? | [direct_fixed.csv](audit/direct_fixed.csv) | Independent binary decisions from raw profiles. A negative cost at 2 s marks an ineligible task. |
| Which rules pass at K? | [record_curve.csv](audit/record_curve.csv), [flexible.csv](audit/flexible.csv) | Join on year, i, j, p, h. Use h = m − K, with h omissions among m late solves. |
| How many blocks at a specified demand? | [three_blocks.csv](audit/three_blocks.csv) | Recompute the minimum cost separately for one and two seconds. |
| How many blocks at the exact ceiling? | [fragmentation.csv](audit/fragmentation.csv), [five.txt](audit/five.txt) | Minimise blocks at every feasible budget for the 72 later tasks. The first 72 rows are the K rows. |
| How much can three blocks lose? | [three_loss.csv](audit/three_loss.csv), [independent checks](audit/check_three.txt) | Integer bisection, replay all lists and independently exclude one extra tick in each maximising case. |
| What survives a change in public information? | [cent.csv](audit/cent.csv), [stability.csv](audit/stability.csv) | Vary the lower endpoint up to 60.01 seconds. The recorded solve times stay fixed. |
| How expensive is the computation? | [raw timing](audit/measure_fixed.csv), [summary](audit/measure_fixed.txt) | One warm-up, five measured passes, alternating task order. CPU time excludes compilation and archive loading. |

Divide total lead values in microseconds by 400,000,000 for seconds per instance on the full archive. Year code 20260 denotes a 340-row subset, excluded from both tables. In Fixed witness files, ID 2r is row r of the early winner and 2r+1 is the same row of the final winner. In 2025 r identifies a position in the reconstructed column. No cross-solver identity is inferred from a plot. Rows in the 2026 certificate use instance IDs.

## Names used in the source tables

| Reported rule | Stored score | How the list is chosen |
|---|---|---|
| Split | `record_curve.csv → blocks` | At most one hidden block on each solver. |
| Two | `flexible.csv → two` | Allow both blocks on one solver too. Prefer Split on a tie. |
| Swap | `flexible.csv → local` | Start from Two and repeat the best strictly improving single exchange. |
| Window | `record_curve.csv → window` | Slide contiguous blocks as in Theorem 8. |
| Path | `record_curve.csv → path` | Move by adjacent exchanges at fixed quotas. |
| Exact | `record_curve.csv → exact` | Maximise the smaller of the two guaranteed leads. |

The public summary uses `swap_s` for the paper’s Swap. Its ties are resolved by the newly disclosed ID and then the newly hidden ID. At K it clears one second on 71 tasks. The supplementary **Exchange from Split** uses `local_records.csv → swap` and clears 56 at K. The [comparison at the Tails budget](docs/SWAP_BUDGET.md) also starts from Split, at a different length. The [score report](audit/report_records.txt) identifies the starting lists.

## Four ways to inspect a claim

Run the commands below from **the repository root**.

| Command | Inputs | What it establishes |
|---|---|---|
| `python -B rank_reversal/example_291/read.py` | Public statuses, early times and 291 disclosures | Both wins hold for every completion. |
| `python -B rank_reversal/experiments/five.py` | Official late profiles and the 72 proposed K rows in `fragmentation.csv` | The lengths are minimal, the guarantees are optimal at K and the claimed block counts are necessary at the ceiling. |
| `make rebuild-fixed` | Raw competition files and code | Recompute the six rules, Tables 1–2, the Figure 1 example and the per-task summary. |
| `make benchmark` | Raw profiles and archived numerical targets | Time the searches locally. The 360 new samples go to `build/benchmark/measure_fixed.csv`. |

The two Python commands require only the standard library. For the other two use [the environment in the study guide](README.md#reproduce-the-main-result). The default is two parallel workers for the ceiling search. Set `make rebuild-fixed WORKERS=4` to use four. All stages run offline.

For a sense of scale, one Linux x86-64 run with three workers took 6 min 17 s, including compilation and verification (Python 3.12.16, NumPy 2.3.5, GCC 14.2). This measures elapsed time for the whole reconstruction. The CPU times in the paper cover individual searches.

## Reconstruction order

The [driver](rebuild_fixed.py) copies only code and `data/raw/` into its computation directory. It starts with empty output directories. The code reads integer microseconds from the competition files.

1. `direct_fixed.py` searches the one- and two-second minima. Separately, `records.py` computes the full budget curves. The 16,106 rows include 625 sensitivity rows for the 340-instance subset. Neither paper table includes that subset.
2. `three_blocks.py` and `ceiling_blocks.py` test block restrictions. `local_records.py` and `flexible.py` score exchanges from Split and Two. `fragmentation.py` finds the minimum block counts at the exact ceilings.
3. `three_loss.py`, `tolerance.py`, `cent.py` and `check_precision.py` quantify the loss and sensitivity to timestamp resolution. Independent checks replay the witnesses and the exclusions.
4. `trace291.py` reconstructs the five lists. `record_plot.py` uses [plate.py](plate.py) to write `plots/selection.tex`. `example_291/make.py` exports the certificate from the 2026 scores and the new fragmentation results.
5. The table checker reads the manuscript after the search. It derives the Tails count from the original scores. The driver compares every output with [SHA256SUMS](SHA256SUMS) and any shipped copies before exporting a new run under `build/fixed/`.

The numerical check uses `check_paper.py --recomputed` inside the isolated run. In the original checkout `make check` also checks the paper’s CPU figures against the 360 archived observations. Local timing differences have no effect on either test. [Figure rendering](FIGURES.md) and [variable-timeout comparisons](docs/PROTOCOLS.md) have separate instructions.
