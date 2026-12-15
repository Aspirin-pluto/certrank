# Second-host timing replication: Windows 11, 1 worker against the Windows 11 (4 workers) baseline

`live_pc2serial.zip` holds the raw observations written by `replicate.py extended --host pc2serial --jobs 1`; the decisions and paired tables in `comparison_win/` were produced by the same driver as the archived baseline run. Ratios below compare machine plus load and scheduling; they are not a causal measurement.

## Hosts and configuration

| Item | Windows 11 (4 workers) | Windows 11, 1 worker (replication) |
|---|---|---|
| host | win | pc2serial |
| OS | Windows-11-10.0.26300-SP0 | Windows-11-10.0.26300-SP0 |
| CPU | Intel64 Family 6 Model 183 Stepping 1, GenuineIntel | Intel64 Family 6 Model 183 Stepping 1, GenuineIntel |
| Python | 3.12.14 | 3.12.14 |
| PySAT | 1.9.dev27 | 1.9.dev27 |
| threads | 32 | 32 |
| memory GiB | 31.7 | 31.7 |
| workers | 1 | 1 |
| rounds | 10 | 10 |
| limit_ms | 1000 | 5000 |
| tiers_ms | [2,10,50,250] | [25,250,1250,2500] |
| cap_seed | 74019 | 74019 |
| shuffle_seed | 27185 | 27185 |

Configuration is read from the `public` profile of the baseline and the `extended` profile of the replication.

Driver digest Windows 11 (4 workers): `6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`
Driver digest Windows 11, 1 worker: `6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`

## Timing and truncation

- **extended**: Windows 11 (4 workers) 3600 calls, 459 horizon hits, 2031 completed beyond the alarm cap, 1572 before the horizon (process time 6273.3 s); Windows 11, 1 worker 3600 calls, 456 horizon hits, 2000 beyond the cap, 1544 before the horizon (process time 6294.1 s).

## Decision totals

### extended

| method/level/scope | Windows 11 (4 workers) | Windows 11, 1 worker |
|---|---|---|
| naive/whole/grid | claims 98 / wrong 0 / open 28 / abstain 28 | claims 98 / wrong 0 / open 28 / abstain 28 |
| naive/whole/primary | claims 21 / wrong 0 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| naive/blocks/grid | claims 1223 / wrong 87 / open 315 / abstain 289 | claims 1176 / wrong 94 / open 343 / abstain 336 |
| naive/blocks/primary | claims 252 / wrong 22 / open 0 / abstain 0 | claims 252 / wrong 24 / open 0 / abstain 0 |
| point/whole/grid | claims 96 / wrong 0 / open 28 / abstain 30 | claims 98 / wrong 0 / open 28 / abstain 28 |
| point/whole/primary | claims 21 / wrong 0 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| point/blocks/grid | claims 1080 / wrong 63 / open 315 / abstain 432 | claims 1107 / wrong 87 / open 343 / abstain 405 |
| point/blocks/primary | claims 217 / wrong 13 / open 0 / abstain 35 | claims 238 / wrong 23 / open 0 / abstain 14 |
| band/whole/grid | claims 35 / wrong 0 / open 28 / abstain 91 | claims 7 / wrong 0 / open 28 / abstain 119 |
| band/whole/primary | claims 0 / wrong 0 / open 0 / abstain 21 | claims 0 / wrong 0 / open 0 / abstain 21 |
| band/blocks/grid | claims 502 / wrong 0 / open 315 / abstain 1010 | claims 401 / wrong 4 / open 343 / abstain 1111 |
| band/blocks/primary | claims 91 / wrong 0 / open 0 / abstain 161 | claims 70 / wrong 0 / open 0 / abstain 182 |

| method/cohort | Windows 11 (4 workers) | Windows 11, 1 worker |
|---|---|---|
| naive/all | covered 301/1435, conflict 34 | covered 303/1393, conflict 17 |
| naive/finite | covered 0/1099, conflict 34 | covered 0/1078, conflict 17 |
| naive/horizon | covered 301/336, conflict 0 | covered 303/315, conflict 0 |
| point/all | covered 335/1435, conflict 34 | covered 320/1393, conflict 17 |
| point/finite | covered 34/1099, conflict 34 | covered 17/1078, conflict 17 |
| point/horizon | covered 301/336, conflict 0 | covered 303/315, conflict 0 |
| band/all | covered 1030/1435, conflict 1 | covered 1211/1393, conflict 1 |
| band/finite | covered 723/1099, conflict 1 | covered 901/1078, conflict 1 |
| band/horizon | covered 307/336, conflict 0 | covered 310/315, conflict 0 |

## Paired timing ratios

Median Windows 11, 1 worker/Windows 11 (4 workers) solve-time ratio on rows completed before the horizon on both hosts; medians are taken within a formula and then over formulas.

| profile | solver | paired | formulas | median ratio | both limited | only Windows 11 (4 workers) limited | only Windows 11, 1 worker limited |
|---|---|---|---|---|---|---|---|
| extended | cadical195 | 1200 | 105 | 0.971679281294931 | 154 | 5 | 7 |
| extended | glucose4 | 1200 | 105 | 0.9637583701072748 | 148 | 3 | 1 |
| extended | minisat22 | 1200 | 107 | 0.9553502006901113 | 134 | 15 | 12 |

## Decision labels across hosts

Each setting is a (profile, panel, pass, solver pair, a, epsilon) tuple; labels are A, B, R or ?. `both strict` counts settings labelled strictly on both hosts; `changed` counts settings whose two labels differ.

| profile | panel | settings | both strict | only Windows 11 (4 workers) strict | only Windows 11, 1 worker strict | both ? | changed | changed among both strict |
|---|---|---|---|---|---|---|---|---|
| extended | blocks | 2160 | 1641 | 67 | 71 | 381 | 294 | 9.51% |
| extended | whole | 180 | 140 | 0 | 0 | 40 | 0 | 0.00% |

- extended/blocks transitions (left Windows 11 (4 workers), right Windows 11, 1 worker): ?->?:381, ?->A:12, ?->B:29, ?->R:30, A->?:24, A->A:254, A->B:23, A->R:22, B->?:12, B->A:6, B->B:884, B->R:33, R->?:31, R->A:6, R->B:66, R->R:347
- extended/whole transitions (left Windows 11 (4 workers), right Windows 11, 1 worker): ?->?:40, A->A:30, B->B:100, R->R:10

