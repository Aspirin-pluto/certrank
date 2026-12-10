# Raw data

The tables in `raw/` are the result summaries published by the SAT Competition organisers for
2022, 2023 and 2024, converted to long format (one row per instance, one column per solver).

## Files

| Directory | Main track (5 000 s cap) | Cloud track (1 000 s cap) |
|---|---|---|
| `raw/sc2022/` | `results_main_detailed.csv`, `main-clo.csv` | `main-clo.csv` |
| `raw/sc2023/` | `results_main_detailed.csv` | `results_cloud_detailed.csv` |
| `raw/sc2024/` | `detailed_main.csv`, `meta.csv` | `detailed_cloud.csv` |

Each year has 400 instances on the main track and the same 400 on the cloud track; the instance
sets coincide only where organisers reused the benchmark, which is what makes a cross-track
comparison meaningful. Instance identity is the SHA-256 hash of the CNF file, given in the
`hash` column of the per-year meta files.

## Conventions

- A run that did not finish within the cap is recorded with the sentinel value
  (`10 000` in the main tables, `2 000` in the cloud tables), not with a runtime.
- Only the columns named in the manuscript's appendix are used; the remaining solvers are kept
  so that the files stay a faithful copy of the published tables.
- Runtimes are in seconds, wall clock, as published.

## Conversion

`code/scripts/` contains the download and conversion scripts used to build these files from the
organisers' archives (`results_*.zip`, `detailed_results.zip`). The zips themselves are not
committed; the converted CSVs are, so that every number in the paper can be recomputed offline.

## Licence

The data are distributed by the SAT Competition organisers for research use. Cite the
corresponding competition report when reusing them; see the manuscript's reference list for the
2022, 2023 and 2024 reports.
