# Checking a result

Run these commands at the repository root with Python 3.12.

~~~sh
make check
~~~

The checks use the Python standard library and compare the manuscript, Overleaf files, data inventory, figures and certificates. Temporary copies exercise invalid witnesses and missing figure files. For an individual certificate run `python -B rank_reversal/example_291/read.py`.

## Recompute an experiment

Install [the numerical dependency](rank_reversal/requirements.txt) and a C++17 compiler with signed 128-bit integers on Linux or WSL. [The study guide](rank_reversal/) maps each paper result to its command.

~~~sh
python -m pip install -r rank_reversal/requirements.txt
make rebuild-fixed
make benchmark
~~~

The new results and local timings go into separate directories under `build/`. Run `make check` again to confirm that the reference files did not change. For the other protocols use `make rebuild-free`, `make rebuild-horizon` and `make rebuild-search`. To run all four studies in order, use `make reproduce-full`. The offline explorer has a separate test, `node rank_reversal/docs/check_query.js`.

## Updating the paper or figures

Run `make pdf` with latexmk and the [TeX dependencies](sat2027/). The local output is `sat2027/main.pdf`. Compare it with the manuscript before replacing any release file. Keep the [Overleaf project](sat2027/SAT2027_F5_Overleaf.zip) and [paper checksums](sat2027/SHA256SUMS) in sync.

Use the [figure index](rank_reversal/FIGURES.md) in a separate working copy for redraws. For a deliberate change to derived files, inspect the diff and update [the study inventory](rank_reversal/SHA256SUMS). Do not change the reference digest to resolve a failed reproduction. Competition inputs and historical measurements are preserved verbatim.

## Earlier study

The [mean-capped study](archive/fixed_archive/) has separate data, code and host measurements. Use `make archive-verify`, `make archive-full` or `make live-verify`. The original root wrappers `python run.py verify`, `python run.py full` and `python replicate.py verify` remain available.

## Reporting a discrepancy

Include the commit, command, environment and expected and observed results. For a solver comparison give the competition year, configuration indices, protocol, timeouts and margin. For a rounding issue include the integer total before conversion to mean seconds.
