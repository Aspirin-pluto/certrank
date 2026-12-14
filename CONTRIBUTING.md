# Contributing

This repository accompanies a manuscript, so the priorities for changes are:

1. **Correctness of the shipped numbers.** `results/` is the record of what
   the manuscript reports. If a script changes its output, change the script
   and the result file in the same commit, and say in the commit message
   which table or check moved.
2. **Reproducibility.** A change that needs a new dependency, a solver
   binary, or network access will not be accepted: the deterministic pipeline
   must run from `data/` alone.
3. **Clarity.** One script per experiment, one file per result, and a row in
   `results/README.md` when a file is added.

## Running things

```bash
pip install -r requirements.txt
make test            # 62 unit tests
make reproduce       # 63 reported checks
make reproduce-full  # 76 checks, rebuilds every deterministic table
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
