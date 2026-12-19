# Minimum disclosure for SAT solver rank reversals

[F1 paper](../sat2027/manuscript.pdf) · [CertRank](../README.md) · [中文导读](GUIDE.zh-CN.md) · [Methods and sources](REPRODUCING.md) · [Figures](FIGURES.md)

The public table gives every final outcome and the solve times through a checkpoint. For the main comparison, each later success can occur independently between 60.000001 and 5,000 seconds. Both scores include every instance. A certificate discloses some of those times and specifies two budgets. At one budget solver A must win, at the other B must win, whatever values the undisclosed times take.

Under PAR-2 a run costs its solve time if it finishes by the budget and twice the budget otherwise. A lower mean wins. The margin is a **strict** difference in mean score, in seconds per instance. The cost of a certificate is the number of additional times disclosed, counting a record used twice only once.

## Verification commands

Run the commands below from this directory. From the repository root, first run `cd rank_reversal`.

| Purpose | Command | Required inputs |
|---|---|---|
| See the main results | `python -B demo.py` | Python standard library and the archived tables |
| Verify both wins as a reader | `python -B examples/verify.py` | [Public checkpoint and three separate lists](examples/) |
| Determine whether 257 entries suffice | `python -B verify_switch.py` | [Corrected 2026 scores](data/raw/sc2026/scores.csv) |
| Recompute the mean Tails excess in §6.2 | `python -B excess.py` | [Interval costs](results/tails_costs.csv) and [per-pair summaries](results/tails_summary.csv) |
| Check all ten figures | `bash check_figures.sh` | Bash, Python, NumPy and the [drawing inputs](FIGURES.md) |
| Check the parametric separation on 100 small tables | `python -B experiments/check_combined.py` | Python standard library |
| Redraw the introductory chart | `python -B docs/render_transition.py` | [Decision windows](results/decision_windows.csv) and [path thresholds](results/path_caps.csv) |

A reader checks a win by setting the winner's remaining times as late as possible and the opponent's as early as possible. Establishing minimality uses the full table. Each certificate is checked on its own.

## A one-second lead on the 2026 Satsuma runs

For Satsuma 9 and 10 the largest leads require **289** disclosures at a one-second margin. Moving one time limit to just before 72.88 s brings the cost down to **254**. Separate and Tails both attain 254 here. In the recorded table, the 50 undisclosed solves all belong to configuration 10 and fall between the two limits. Moving them earlier can only help 10 at the short limit. Even at their earliest allowed time, configuration 9 still wins at the long limit.

![Late solve times ordered on a log scale. Satsuma 10 has 50 hidden runs between the two chosen budgets.](plots/witnesses.svg)

Peak fixes the largest leads. Separate minimises the cost of each win in isolation. Both then optimise the common list over the eligible time limits. We compare against the better restriction per pair. Tails fixes one solver's late times and discloses a prefix and a suffix of the other. The quota bound counts hidden runs by solver and by status at the earlier budget. The exchange path swaps selected runs while maintaining those counts.

| Required lead (s per instance) | Tails | Quota bound | Exchange path | Exact minimum |
|---:|---:|---:|---:|---:|
| 1.220 | 257 | 256 | 256 | 256 |
| 1.227 | 257 | 256 | 257 | 257 |
| 1.352 | 258 | 257 | 258 | **257** |
| 1.354 | 258 | 257 | 258 | **258** |
| 5.900 | 288 | 288 | 288 | 288 |
| 7.750 | 293 | 291 | 291 | 291 |

At 1.352 s the path skips a feasible choice of two runs. The [raw-score replay](verify_switch.py) narrows 5,540 candidate site pairs to one and checks 45 choices across two quota allocations. The minimum changes at exactly 1.35355 s. [Figure 2](plots/framework.pdf) shows which pair is missed on the path. To try these margins, select **Download raw file** on the [offline explorer page](docs/margins.html) and open the saved HTML in a browser.

## Rebuild the results

Use Linux or WSL, Python 3.12, NumPy 2.3.5 and a C++17 compiler with signed 128-bit integers. Keep assertions enabled. These commands use a temporary working copy and compare regenerated tables with the archive. The replay uses recorded scores and does not run the competition solvers.

~~~sh
python -m venv ../.venv-certrank
. ../.venv-certrank/bin/activate
python -m pip install -r requirements.txt
python -B run.py --smoke
python -B run.py --workers 4
~~~

| Focus | Command | Inspect |
|---|---|---|
| Exchange thresholds and decision windows | `python -B run.py --path --workers 4` | [Per-pair windows](results/decision_windows.csv) · [Summary](results/decision_rates.csv) |
| LP and counting bounds | `python -B run.py --bounds --workers 4` | [Method](LP.md) · [Breakpoints](lp/breaks.csv) |
| Nine TikZ plots | `python -B plot.py` | [TeX dependencies and figure sources](FIGURES.md) |
| Explorer regression checks | `node docs/check_query.js` | [Browser-independent tests](docs/check_query.js) |

The plotting command writes to `plots/`. Use a separate copy if you want to keep the archived files untouched. The replay verifies `SHA256SUMS` before running. On success the full command ends with `PASS full`.

## Data and comparisons

- [One-second comparisons](tables/choices_full.tex) use 280 development pairs and 38 later pairs. The 2025 observations come from the published solve curves. The 2026 scores come from the corrected table. [Data conventions and overlap](MARGINS.md)
- [All margins](results/decision_rates.csv) cover 102 later pairs with a nonempty range in which both wins need evidence. Proving the exact minimum covers 99.83% on average. Deciding whether Tails can be shortened covers 99.85%. The second question can be settled without determining the exact size.
- [Boundary cases](results/decision_windows.csv) contain 712 intervals where three lower bounds agree and Tails and the path are one larger. The minimum changes inside 428 intervals across 61 pairs. All 712 together cover just 0.142% of the eligible margin range on average.
- [Cloud correction](CLOUD.md) distinguishes certifying the order at two specified limits from demonstrating a change somewhere in a window. This example is excluded from the main-track totals.

The [MIT license](LICENSE) covers the project code. The data retain their providers’ terms. Please cite the relevant [competition releases](REPRODUCING.md#development-data-and-population) and [later editions](MARGINS.md).
