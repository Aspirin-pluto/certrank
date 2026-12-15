# Contributing

This repository accompanies a manuscript, so the priorities for changes are:

1. **Correctness of the shipped numbers.** `results/` is the record of what
   the manuscript reports. If a script changes its output, change the script
   and the result file in the same commit, and say in the commit message
   which table or check moved.
2. **Reproducibility.** A change that needs a new dependency, a solver
   binary, or network access will not be accepted for the deterministic
   pipeline: it must run from `data/` alone. Fresh measurements write only
   under `scratch/`.
3. **Clarity.** One script per experiment, one file per result, and a row in
   `results/README.md` when a file is added.

## Running things

```bash
python -m pip install numpy==2.3.5
python run.py verify        # hashes, quick checks, 62 tests, static checks
python run.py full          # rebuilds every deterministic table (C++17)
```

For the live evidence:

```bash
python -m pip install -r requirements-long.txt
python replicate.py verify
```

## Reporting a problem

Open an issue with the command you ran, the output you got, and the value the
manuscript reports. For a numerical discrepancy, please say whether the CSV
or JSON in `results/` differs or only the printed summary.

## Data

`data/raw/` must stay byte-identical to the published competition tables. Do
not reformat, reorder or re-encode them; the sentinel value for a timeout and
the cap in force in each year are described in `data/README.md`, and
`data/SHA256SUMS` and `data_sha256.json` pin the contents.
