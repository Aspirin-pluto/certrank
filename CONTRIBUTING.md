# Contributing

This repository accompanies a manuscript, so the priority for changes is:

1. **Correctness of the shipped numbers.** `code/results/` is the record of what the manuscript
   reports. If a script changes its output, change the script and the result file in the same
   commit, and say in the commit message which table moved.
2. **Reproducibility.** A change that needs a new dependency, a solver binary, or network access
   will not be accepted: everything here must run from `data/` alone.
3. **Clarity.** One script per experiment, one file per result, and a line in
   `code/results/README.md` when a file is added.

## Running things

```bash
pip install -r requirements.txt
make test        # 48 unit tests
make tables      # the analyses behind Tables 1-6
```

## Reporting a problem

Open an issue with the command you ran, the output you got, and the value the manuscript reports.
For a numerical discrepancy, please say whether it is the JSON/CSV in `code/results/` that differs
or only the printed summary.

## Data

`data/raw/` must stay byte-identical to the published competition tables. Do not reformat, reorder
or re-encode them; the sentinel value for a timeout and the cap in force in each year are described
in `data/README.md`, and `data/SHA256SUMS` pins the contents.
