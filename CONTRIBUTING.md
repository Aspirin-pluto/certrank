# Contributing to CertRank

Run commands on this page from the repository root. The two studies use different scores and different assumptions about the recorded runs. Check which study produced a result before trying to reproduce it.

## Paper and figures

The current [paper](sat2027/) uses the plots and table bodies in `rank_reversal/`.
Run `make paper-check` to compare the two copies and `make pdf` to compile the paper.
For changes to the data or drawings, run `make rank-figures` after installing the PAR-2 dependencies.
Regenerate plots in a working copy. Keep the paper PDF, Overleaf package and checksums in
`sat2027/SHA256SUMS` together when publishing a revision.

## PAR-2 rank reversals

The [demo](rank_reversal/demo.py) uses the Python standard library. It checks archived results and reconstructs one transition from raw scores.

```sh
python -B rank_reversal/demo.py
```

To rebuild the tables, use Python 3.12 on Linux or WSL and a C++17 compiler with signed 128-bit integers. In a fresh virtual environment, run

```sh
python -m pip install -r rank_reversal/requirements.txt
python -B rank_reversal/run.py --smoke
python -B rank_reversal/run.py --workers 4
```

The smoke test checks small cases, archived witnesses and a subset of the optimisation runs. The last command runs the full study in a temporary directory and compares its output with the archive. For changes to the offline explorer, also run `node rank_reversal/docs/check_query.js`.

The [reproduction guide](rank_reversal/REPRODUCING.md#reading-the-evidence) maps each result to its inputs and code. If a result changes, include the command, the old and new values and the reason for the change. Keep the competition inputs byte-exact. Update the corresponding entries in [SHA256SUMS](rank_reversal/SHA256SUMS) for any files you change, including the documentation.

## Earlier fixed-archive study

[Fixed-archive experiments](FIXED_ARCHIVE.md) use the root-level `code/`, `data/` and `results/` directories. The [result index](results/README.md) lists the archived tables. Keep the original competition files in `data/raw/` byte-exact. Their hashes are recorded in `data/SHA256SUMS` and `data_sha256.json`.

```sh
python -m pip install numpy==2.3.5
python run.py verify
python run.py full
```

Both commands run the PAR-2 demo. The root `full` command rebuilds the fixed-archive tables. Use `make rank-replay` for the full PAR-2 calculation.

To check the stored [pause and resume measurements](LIVE.md), run

```sh
python -m pip install -r requirements-long.txt
python replicate.py verify
```

Write fresh measurements to `scratch/`. Keep archived machine timings separate from new runs.

## Reporting a discrepancy

Include the commit, command, working directory, expected value and actual output. For a pairwise result, give the competition year, solver identifiers, checkpoint and required lead. A link to the relevant CSV row or certificate helps locate the calculation.
