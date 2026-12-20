# Certifying a PAR-2 rank reversal

[Paper](../sat2027/manuscript.pdf) · [中文导读](GUIDE.zh-CN.md) · [Results by task](results/fixed_72.csv) · [Figures](FIGURES.md) · [Data sources](REPRODUCING.md#development-data-and-population)

How many late solve times must a reader know to establish that A beats B at one timeout and B beats A at another? PAR-2 charges the time taken for a solve within the limit and twice the limit otherwise. A lower mean wins.

The reader knows every final outcome and every solve time up to 60 seconds. A list discloses some of the remaining solve times. Both wins must hold under every allowed completion of the undisclosed times. A record used in both comparisons costs one disclosure.

[![The four hidden counts, guaranteed leads and two constructions for a PAR-2 reversal.](framework_src/framework_paths.svg)](../sat2027/framework.pdf)

*Figure 2.* Path exchanges one hidden record at a time. Window moves a whole block. The diagram uses a [small example](framework_src/check_example.py). Its bottom row summarises [72 fixed-timeout tasks](results/fixed_72.csv) across 49 pairs.

## Reproduce the main result

Run from the **repository root** with Python 3.12 and assertions enabled.

~~~sh
python -B rank_reversal/example_291/read.py
make check
~~~

The first command reads a public table and 291 disclosed times. It never sees the 24 withheld values. The second verifies the archive and the paper. It independently checks 72 proposed solutions against the competition scores, including exclusions of better solutions. Both commands need only the Python standard library.

For a new search, use Linux or WSL with a C++17 compiler supporting signed 128-bit integers.

~~~sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r rank_reversal/requirements.txt
make rebuild-fixed
~~~

The [driver](rebuild_fixed.py) starts with source files and competition inputs in a temporary directory. It reconstructs Tables 1 and 2, the Figure 1 trace, TikZ and certificate, and the 72-row summary. It checks the outputs against the archived digests and writes a new directory under `build/fixed/`. See [Fixed](FIXED.md) for field definitions and the reconstruction order.

## Which comparison should I run?

| Question | Time limits | Command from the repository root |
|---|---|---|
| How short can the list be, and how strong is it at that length? | **Fixed** · 1,000 or 2,500 s against 5,000 s | `make rebuild-fixed` |
| How much evidence does the final order require? | **Horizon** · choose the first limit, keep 5,000 s | `make rebuild-horizon` |
| Can the order reverse anywhere in the window? | **Free** · choose both limits | `make rebuild-free` |
| Which quotas and exchanges close the last gap? | Horizon and Free | `make rebuild-search` |
| How long do the Fixed searches take on this host? | Fixed · 72 tasks | `make benchmark` |

`make reproduce-full` runs the checks and the four numerical replays. The benchmark is separate. It compares answers with the archive and saves 360 new measurements under `build/benchmark/`. The article reports the [original measurements](audit/measure_fixed.csv).

## Reading the results

At each task’s shortest length K for a strict one-second margin, Two succeeds on 70 of 72 tasks. Only 33 of those lists achieve the best possible guarantee at K. Path certifies the minimum length in all 72 cases and reaches the ceiling in 35. In 29 cases the ceiling needs at least four hidden blocks. Limiting the list to three blocks costs at most 0.62503 ms per instance at K.

- [Fixed](FIXED.md) maps the two objectives to six selection rules and the integer scores behind Tables 1 and 2.
- [Horizon and Free](docs/PROTOCOLS.md) explains the changing time limits, the Satsuma example and the 38-pair Free subset.
- [Reproduction index](REPRODUCING.md) links the paper, each input archive and the supplementary analyses.
- [Supporting analyses](docs/) collects the tests of individual bounds, exchange rules and alternative protocols.
- [Figure sources](FIGURES.md) lists the checks and rendering tools for all ten figures.

The [MIT license](LICENSE) covers the code. Competition data retain their providers’ terms. Please cite the original [2021–24](REPRODUCING.md#development-data-and-population) and [2025–26](docs/MARGINS.md#published-data) releases.
