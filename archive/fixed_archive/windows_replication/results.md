# Second-host timing replication: Windows 11 against the M1 baseline

`live_win.zip` holds the raw observations written by `replicate.py timing --host win`; the decisions and paired tables in `comparison/` were produced by the same driver as the archived M1 run. Ratios below compare machine plus load and scheduling; they are not a causal measurement.

## Hosts and configuration

| Item | M1 (archived) | Windows 11 (replication) |
|---|---|---|
| host | m1 | win |
| OS | macOS-27.0.1-arm64-arm-64bit | Windows-11-10.0.26300-SP0 |
| CPU | Apple M1 | Intel64 Family 6 Model 183 Stepping 1, GenuineIntel |
| Python | 3.12.16 | 3.12.14 |
| PySAT | 1.9.dev27 | 1.9.dev27 |
| threads | 8 | 32 |
| memory GiB | 8.0 | 31.7 |
| public workers | 1 | 1 |
| rounds | 10 | 10 |
| limit_ms | 1000 | 1000 |
| tiers_ms | [2,10,50,250] | [2,10,50,250] |
| cap_seed | 74019 | 74019 |
| shuffle_seed | 27185 | 27185 |

Driver digest M1: `6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`
Driver digest Windows 11: `6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`

## Timing and truncation

- **public**: M1 1560 calls, 155 horizon hits, 915 completed beyond the alarm cap, 760 before the horizon (process time 520.3 s); Windows 11 1560 calls, 21 horizon hits, 889 beyond the cap, 868 before the horizon (process time 794.8 s).
- **extended**: M1 3600 calls, 710 horizon hits, 2227 completed beyond the alarm cap, 1517 before the horizon (process time 6534.2 s); Windows 11 3600 calls, 459 horizon hits, 2031 beyond the cap, 1572 before the horizon (process time 6273.3 s).

## Decision totals

### public

| method/level/scope | M1 | Windows 11 |
|---|---|---|
| naive/whole/grid | claims 98 / wrong 3 / open 28 / abstain 28 | claims 98 / wrong 0 / open 28 / abstain 28 |
| naive/whole/primary | claims 21 / wrong 3 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| naive/blocks/grid | claims 294 / wrong 24 / open 231 / abstain 210 | claims 317 / wrong 31 / open 196 / abstain 187 |
| naive/blocks/primary | claims 67 / wrong 4 / open 21 / abstain 17 | claims 80 / wrong 4 / open 0 / abstain 4 |
| point/whole/grid | claims 98 / wrong 3 / open 28 / abstain 28 | claims 98 / wrong 0 / open 28 / abstain 28 |
| point/whole/primary | claims 21 / wrong 3 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| point/blocks/grid | claims 294 / wrong 24 / open 231 / abstain 210 | claims 260 / wrong 28 / open 196 / abstain 244 |
| point/blocks/primary | claims 67 / wrong 4 / open 21 / abstain 17 | claims 67 / wrong 3 / open 0 / abstain 17 |
| band/whole/grid | claims 28 / wrong 0 / open 28 / abstain 98 | claims 0 / wrong 0 / open 28 / abstain 126 |
| band/whole/primary | claims 7 / wrong 0 / open 0 / abstain 14 | claims 0 / wrong 0 / open 0 / abstain 21 |
| band/blocks/grid | claims 122 / wrong 0 / open 231 / abstain 382 | claims 69 / wrong 0 / open 196 / abstain 435 |
| band/blocks/primary | claims 28 / wrong 0 / open 21 / abstain 56 | claims 21 / wrong 0 / open 0 / abstain 63 |

| method/cohort | M1 | Windows 11 |
|---|---|---|
| naive/all | covered 83/630, conflict 0 | covered 11/630, conflict 13 |
| naive/finite | covered 0/546, conflict 0 | covered 0/609, conflict 13 |
| naive/horizon | covered 83/84, conflict 0 | covered 11/21, conflict 0 |
| point/all | covered 83/630, conflict 0 | covered 24/630, conflict 13 |
| point/finite | covered 0/546, conflict 0 | covered 13/609, conflict 13 |
| point/horizon | covered 83/84, conflict 0 | covered 11/21, conflict 0 |
| band/all | covered 471/630, conflict 0 | covered 569/630, conflict 0 |
| band/finite | covered 387/546, conflict 0 | covered 548/609, conflict 0 |
| band/horizon | covered 84/84, conflict 0 | covered 21/21, conflict 0 |

### extended

| method/level/scope | M1 | Windows 11 |
|---|---|---|
| naive/whole/grid | claims 103 / wrong 0 / open 21 / abstain 23 | claims 98 / wrong 0 / open 28 / abstain 28 |
| naive/whole/primary | claims 21 / wrong 0 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| naive/blocks/grid | claims 1125 / wrong 164 / open 378 / abstain 387 | claims 1223 / wrong 87 / open 315 / abstain 289 |
| naive/blocks/primary | claims 252 / wrong 40 / open 0 / abstain 0 | claims 252 / wrong 22 / open 0 / abstain 0 |
| point/whole/grid | claims 103 / wrong 0 / open 21 / abstain 23 | claims 96 / wrong 0 / open 28 / abstain 30 |
| point/whole/primary | claims 21 / wrong 0 / open 0 / abstain 0 | claims 21 / wrong 0 / open 0 / abstain 0 |
| point/blocks/grid | claims 1125 / wrong 164 / open 378 / abstain 387 | claims 1080 / wrong 63 / open 315 / abstain 432 |
| point/blocks/primary | claims 252 / wrong 40 / open 0 / abstain 0 | claims 217 / wrong 13 / open 0 / abstain 35 |
| band/whole/grid | claims 0 / wrong 0 / open 21 / abstain 126 | claims 35 / wrong 0 / open 28 / abstain 91 |
| band/whole/primary | claims 0 / wrong 0 / open 0 / abstain 21 | claims 0 / wrong 0 / open 0 / abstain 21 |
| band/blocks/grid | claims 229 / wrong 0 / open 378 / abstain 1283 | claims 502 / wrong 0 / open 315 / abstain 1010 |
| band/blocks/primary | claims 27 / wrong 0 / open 0 / abstain 225 | claims 91 / wrong 0 / open 0 / abstain 161 |

| method/cohort | M1 | Windows 11 |
|---|---|---|
| naive/all | covered 392/1491, conflict 0 | covered 301/1435, conflict 34 |
| naive/finite | covered 0/1099, conflict 0 | covered 0/1099, conflict 34 |
| naive/horizon | covered 392/392, conflict 0 | covered 301/336, conflict 0 |
| point/all | covered 392/1491, conflict 0 | covered 335/1435, conflict 34 |
| point/finite | covered 0/1099, conflict 0 | covered 34/1099, conflict 34 |
| point/horizon | covered 392/392, conflict 0 | covered 301/336, conflict 0 |
| band/all | covered 1137/1491, conflict 0 | covered 1030/1435, conflict 1 |
| band/finite | covered 745/1099, conflict 0 | covered 723/1099, conflict 1 |
| band/horizon | covered 392/392, conflict 0 | covered 307/336, conflict 0 |

## Paired timing ratios

Median Windows 11/M1 solve-time ratio on rows completed before the horizon on both hosts; medians are taken within a formula and then over formulas.

| profile | solver | paired | formulas | median ratio | both limited | only M1 limited | only Windows 11 limited |
|---|---|---|---|---|---|---|---|
| extended | cadical195 | 1200 | 101 | 0.7839917783341399 | 156 | 74 | 3 |
| extended | glucose4 | 1200 | 101 | 0.6812513181898364 | 151 | 87 | 0 |
| extended | minisat22 | 1200 | 99 | 0.5701053839844845 | 143 | 99 | 6 |
| public | cadical195 | 520 | 51 | 0.7693371061678396 | 10 | 41 | 0 |
| public | glucose4 | 520 | 44 | 0.6533792896636059 | 11 | 78 | 0 |
| public | minisat22 | 520 | 51 | 0.5647353485870039 | 0 | 15 | 0 |

## Decision labels across hosts

Each setting is a (profile, panel, pass, solver pair, a, epsilon) tuple; labels are A, B, R or ?. `both strict` counts settings labelled strictly on both hosts; `changed` counts settings whose two labels differ.

| profile | panel | settings | both strict | only M1 strict | only Windows 11 strict | both ? | changed | changed among both strict |
|---|---|---|---|---|---|---|---|---|
| extended | blocks | 2160 | 1547 | 74 | 161 | 378 | 575 | 21.98% |
| extended | whole | 180 | 125 | 10 | 15 | 30 | 60 | 28.00% |
| public | blocks | 720 | 400 | 18 | 47 | 255 | 129 | 16.00% |
| public | whole | 180 | 139 | 1 | 0 | 40 | 10 | 6.47% |

- extended/blocks transitions (left M1, right Windows 11): ?->?:378, ?->A:6, ?->B:70, ?->R:85, A->?:29, A->A:307, A->B:28, A->R:130, B->?:14, B->A:6, B->B:695, B->R:30, R->?:31, R->A:4, R->B:142, R->R:205
- extended/whole transitions (left M1, right Windows 11): ?->?:30, ?->B:15, A->?:5, A->A:30, B->B:50, R->?:5, R->B:35, R->R:10
- public/blocks transitions (left M1, right Windows 11): ?->?:255, ?->B:26, ?->R:21, A->?:2, A->A:45, A->B:35, A->R:11, B->A:2, B->B:267, B->R:1, R->?:16, R->B:15, R->R:24
- public/whole transitions (left M1, right Windows 11): ?->?:40, A->?:1, A->A:19, A->R:9, B->B:100, R->R:11

