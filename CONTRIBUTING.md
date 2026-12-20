# Reproducing a result

Run the following commands from the repository root with Python 3.12. The [paper](sat2027/manuscript.pdf) uses PAR-2. The [earlier study](archive/fixed_archive/) uses mean-capped time and has its own input tables.

## Check the current paper

~~~sh
python -B rank_reversal/example_291/read.py
python -B rank_reversal/experiments/fixed_summary.py
python -B sat2027/check.py
~~~

These checks use the Python standard library. The reader checks both wins without seeing the 24 omitted times. The summary joins five archived tables at the minimum length for each task. The paper check also compares the TeX inputs with the Overleaf archive and runs the checks for the two constructions.

Use `make pdf` to compile the article with latexmk. `sat2027/main.pdf` is a local build. The checked-in PDF and the Overleaf archive are listed in [SHA256SUMS](sat2027/SHA256SUMS). Keep the two in sync when publishing a revision.

## Recompute PAR-2 results

For the two main tables start with [Fixed](rank_reversal/FIXED.md). The commands below require Linux or WSL, Python 3.12 and a C++17 compiler with signed 128-bit integers. The explorer uses Node.js.

~~~sh
python -m pip install -r rank_reversal/requirements.txt
make rank-smoke
make rank-figures
node rank_reversal/docs/check_query.js
~~~

[Reproduction guide](rank_reversal/REPRODUCING.md) lists each protocol and the corresponding script. [Figure sources](rank_reversal/FIGURES.md) explains how to edit the illustrations. Work on a copy when regenerating plots and tables. Keep competition inputs and recorded timings byte-exact. If derived files change, update [the study manifest](rank_reversal/SHA256SUMS) and run the checks again.

## Earlier study

The original code, input hashes, host measurements and results now travel together under [archive/fixed_archive](archive/fixed_archive/). The root commands `python run.py verify`, `python run.py full` and `python replicate.py verify` still work. The first two also run the paper check and the PAR-2 demo. Use the archived [timing instructions](archive/fixed_archive/LIVE.md) for fresh measurements.

## Reporting a discrepancy

Include the commit, command, working directory, expected and observed results. For a solver comparison include the competition year, configuration indices, timeouts and margin. For a rounding issue give the integer total before conversion to mean seconds.
