# Budget sampling in the full tables

These diagnostics describe the source curves before any records are hidden. The grid uses 30, 60, 100, 300, 1,000 and 5,000 seconds. At zero tolerance a reversal requires a strictly positive and a strictly negative gap. The second column of counts below measures detection on the grid. The third uses the full window.

| Year | Pairs | Grid | Window | Distinct grid winners | Other outright winners | Seconds with loss above 1 s per instance |
|---|---:|---:|---:|---:|---:|---:|
| 2021 | 990 | 285 | 360 | 2 | 1 | 0.00 |
| 2022 | 1,225 | 532 | 643 | 5 | 9 | 826.85 |
| 2023 | 861 | 300 | 351 | 2 | 1 | 0.00 |
| 2024 | 91 | 40 | 43 | 1 | 0 | 0.00 |

The last column compares the best mean PAR-2 in the set of grid winners, including ties, with the best mean across all solvers. The calculation splits intervals at solver events, changes of minimiser and crossings of the loss threshold. In 2022 the loss exceeds ten seconds per instance over 50.07 seconds.

Among the 240 missed reversals, 149, 102 and 71 have leads in both directions above one, five and ten seconds per instance, respectively. Logarithmic grids of six and 96 budgets including the endpoints, rounded to microseconds, miss 205 and 36. With the original six budgets the capped-mean score yields 1,133 detections out of 1,187 reversals. Solved count yields 1,243 out of 1,669.

A timing sensitivity check retains the original classification into 240 missed and 1,157 detected pairs. Each success may vary independently by up to 5% in either direction. A time above 5,000 seconds becomes a failure. Recorded failures remain fixed. At zero tolerance the full window still certifies a reversal under every such change for 29 of the misses and 959 of the detections. This worst-case calculation makes no distributional assumption on timing errors.
