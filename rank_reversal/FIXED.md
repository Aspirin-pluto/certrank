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

Split keeps one window per solver, possibly empty. The field blocks is its score. Two tries both on the same solver as well, keeping the first best placement, Split before A before B. For Swap, local is the score after steepest strict single exchanges from Two. Ties use the IDs of the newly disclosed and newly hidden records, in that order. Columns called swap in local_records.csv and swap_budget.csv use the older Split start. The two starts are different. Window is the construction of Theorem 8. Path follows adjacent exchanges as in Section 4.3. The file audit/summary.txt tests the historical Split comparison. Use audit/report_records.txt for the stronger comparison.

## Replay

Run from rank_reversal on Linux or WSL. The first commands require only Python 3.12 and read the shipped files.

~~~sh
python -B example_291/read.py
python -B experiments/check_paper.py
python -B experiments/five.py
python -B experiments/case291.py
python -B experiments/report_records.py
~~~

To rebuild the results, work in a separate copy. Install the pinned NumPy version and use a C++17 compiler. No network is needed once dependencies are installed. The final group writes timing data, so run it separately from the numerical checks. Reruns change the hashes of generated files. The table checker compares the original timing sample.

~~~sh
python -m pip install -r requirements.txt
python -B experiments/direct_fixed.py
python -B experiments/records.py
python -B experiments/local_records.py
python -B experiments/flexible.py
python -B experiments/three_blocks.py
python -B experiments/fragmentation.py
python -B experiments/ceiling_blocks.py
python -B experiments/three_loss.py
python -B experiments/check_three.py
python -B experiments/tolerance.py
python -B experiments/cent.py
python -B experiments/check_precision.py
python -B experiments/trace291.py > audit/trace291.json
python -B experiments/record_plot.py
python -B example_291/make.py
python -B experiments/check_paper.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B experiments/measure_fixed.py
~~~

The figure script reuses the TeX preamble of plots/witnesses.tex. Compile plots/selection.tex with pdfLaTeX. The older Satsuma plot and data remain in plots/. Earlier results for a movable early timeout and for two free timeouts have [separate reproduction commands](REPRODUCING.md).
