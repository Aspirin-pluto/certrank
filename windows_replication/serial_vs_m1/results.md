# Second-host timing replication: Windows 11, 1 worker against the M1 baseline

`live_pc2serial.zip` holds the raw observations written by `replicate.py extended --host pc2serial --jobs 1`; the decisions and paired tables in `comparison/` were produced by the same driver as the archived baseline run. Ratios below compare machine plus load and scheduling; they are not a causal measurement.

## Hosts and configuration

| Item | M1 (archived) | Windows 11, 1 worker (replication) |
|---|---|---|
| host | m1 | pc2serial |
| OS | macOS-27.0.1-arm64-arm-64bit | Windows-11-10.0.26300-SP0 |
| CPU | Apple M1 | Intel64 Family 6 Model 183 Stepping 1, GenuineIntel |
| Python | 3.12.16 | 3.12.14 |
| PySAT | 1.9.dev27 | 1.9.dev27 |
| threads | 8 | 32 |
| memory GiB | 8.0 | 31.7 |
| workers | 1 | 1 |
| rounds | 10 | 10 |
| limit_ms | 1000 | 5000 |
| tiers_ms | [2,10,50,250] | [25,250,1250,2500] |
| cap_seed | 74019 | 74019 |
| shuffle_seed | 27185 | 27185 |

Configuration is read from the `public` profile of the baseline and the `extended` profile of the replication.

Driver digest M1 (archived): `6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`
Driver digest Windows 11, 1 worker: `6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`

## Timing and truncation

- **extended**: M1 3600 calls, 710 horizon hits, 2227 completed beyond the alarm cap, 1517 before the horizon (process time 6534.2 s); Windows 11, 1 worker 3600 calls, 456 horizon hits, 2000 beyond the cap, 1544 before the horizon (process time 6294.1 s).

## Decision totals

### extended

| method/level/scope | M1 | Windows 11, 1 worker |
|---|---|---|
| naive/whole/grid | claims 103 / wrong 0 / open 21 / abstain 23 | claims 98 / wrong 0 / open 28 / abstain 28 |
| naive/whole/primary | claims 21 / wrong 0 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| naive/blocks/grid | claims 1125 / wrong 164 / open 378 / abstain 387 | claims 1176 / wrong 94 / open 343 / abstain 336 |
| naive/blocks/primary | claims 252 / wrong 40 / open 0 / abstain 0 | claims 252 / wrong 24 / open 0 / abstain 0 |
| point/whole/grid | claims 103 / wrong 0 / open 21 / abstain 23 | claims 98 / wrong 0 / open 28 / abstain 28 |
| point/whole/primary | claims 21 / wrong 0 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| point/blocks/grid | claims 1125 / wrong 164 / open 378 / abstain 387 | claims 1107 / wrong 87 / open 343 / abstain 405 |
| point/blocks/primary | claims 252 / wrong 40 / open 0 / abstain 0 | claims 238 / wrong 23 / open 0 / abstain 14 |
| band/whole/grid | claims 0 / wrong 0 / open 21 / abstain 126 | claims 7 / wrong 0 / open 28 / abstain 119 |
| band/whole/primary | claims 0 / wrong 0 / open 0 / abstain 21 | claims 0 / wrong 0 / open 0 / abstain 21 |
| band/blocks/grid | claims 229 / wrong 0 / open 378 / abstain 1283 | claims 401 / wrong 4 / open 343 / abstain 1111 |
| band/blocks/primary | claims 27 / wrong 0 / open 0 / abstain 225 | claims 70 / wrong 0 / open 0 / abstain 182 |

| method/cohort | M1 | Windows 11, 1 worker |
|---|---|---|
| naive/all | covered 392/1491, conflict 0 | covered 303/1393, conflict 17 |
| naive/finite | covered 0/1099, conflict 0 | covered 0/1078, conflict 17 |
| naive/horizon | covered 392/392, conflict 0 | covered 303/315, conflict 0 |
| point/all | covered 392/1491, conflict 0 | covered 320/1393, conflict 17 |
| point/finite | covered 0/1099, conflict 0 | covered 17/1078, conflict 17 |
| point/horizon | covered 392/392, conflict 0 | covered 303/315, conflict 0 |
| band/all | covered 1137/1491, conflict 0 | covered 1211/1393, conflict 1 |
| band/finite | covered 745/1099, conflict 0 | covered 901/1078, conflict 1 |
| band/horizon | covered 392/392, conflict 0 | covered 310/315, conflict 0 |

## Paired timing ratios

Median Windows 11, 1 worker/M1 solve-time ratio on rows completed before the horizon on both hosts; medians are taken within a formula and then over formulas.

| profile | solver | paired | formulas | median ratio | both limited | only M1 limited | only Windows 11, 1 worker limited |
|---|---|---|---|---|---|---|---|
| extended | cadical195 | 1200 | 103 | 0.7656325034256641 | 160 | 70 | 1 |
| extended | glucose4 | 1200 | 101 | 0.6559386009853204 | 149 | 89 | 0 |
| extended | minisat22 | 1200 | 99 | 0.5348853563503722 | 141 | 101 | 5 |

## Decision labels across hosts

Each setting is a (profile, panel, pass, solver pair, a, epsilon) tuple; labels are A, B, R or ?. `both strict` counts settings labelled strictly on both hosts; `changed` counts settings whose two labels differ.

| profile | panel | settings | both strict | only M1 strict | only Windows 11, 1 worker strict | both ? | changed | changed among both strict |
|---|---|---|---|---|---|---|---|---|
| extended | blocks | 2160 | 1541 | 80 | 171 | 368 | 612 | 23.43% |
| extended | whole | 180 | 125 | 10 | 15 | 30 | 60 | 28.00% |

- extended/blocks transitions (left M1, right Windows 11, 1 worker): ?->?:368, ?->A:8, ?->B:80, ?->R:83, A->?:40, A->A:269, A->B:40, A->R:145, B->?:10, B->B:721, B->R:14, R->?:30, R->A:1, R->B:161, R->R:190
- extended/whole transitions (left M1, right Windows 11, 1 worker): ?->?:30, ?->B:15, A->?:5, A->A:30, B->B:50, R->?:5, R->B:35, R->R:10

