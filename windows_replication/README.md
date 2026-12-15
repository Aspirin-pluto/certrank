# Timing replications on a second host (Windows 11)

This directory archives timing replications that complement `results/live/`,
the primary runs on an Apple M1. They ask whether the qualitative findings —
which claims survive, which methods overclaim, and how much decisions vary
between timing runs — depend on the particular host or on the amount of
concurrent load.

Three timing runs are compared:

| Run | Directory | Host / workers | Profile |
|---|---|---|---|
| M1 (archived) | `results/live/` | Apple M1, 1 worker (public) or 4 workers (extended) | public + extended |
| win | `live_win.zip` | Windows 11, 4 workers | public + extended |
| pc2serial | `serial/live_pc2serial.zip` | same Windows 11 machine, 1 worker | extended |

The measurements used the unmodified `replicate.py timing --host win` and
`replicate.py extended --host pc2serial --jobs 1` drivers, with the same
seeds, capture tiers, solve limits, solver builds and PySAT version as the
archived M1 runs:

| | M1 (archived) | Windows 11 (4 workers) | Windows 11 (1 worker) |
|---|---|---|---|
| OS / CPU | macOS 27.0.1, Apple M1, 8 GiB | Windows 11, Intel Core i9-13900HX, 32 GiB | same |
| Python / PySAT | 3.12.16 / 1.9.dev27 | 3.12.14 / 1.9.dev27 | same |
| public profile | 52 formulas × 3 solvers × 10 passes, 1 worker, 1 s horizon, tiers {2, 10, 50, 250} ms | same | — |
| extended profile | 120 formulas × 3 solvers × 10 passes, 4 workers, 5 s horizon, tiers {25, 250, 1250, 2500} ms | same | 1 worker |

Driver digest in all runs:
`6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`.
The driver checks that the host manifest and driver digests agree before
producing cross-host tables. Cap seed 74019 and shuffle seed 27185 were
reused; the solver--instance pairs, budgets and tolerance grid are therefore
identical across runs. The single-worker run is a change of load on the same
machine, not a new machine; the M1/Windows and Windows/Windows ratios
therefore describe machine plus load and scheduling together.

## Files

- `live_win.zip` — Windows 4-worker raw rows plus comparisons against
  `results/live`: `public/` and `extended/` (host manifest, runs, labels,
  totals, coverage, engines, replacements), `comparison/` (`paired_hosts.csv`,
  `host_decisions.csv`, `host_pause.csv`) and `SHA256SUMS.txt`. Archive
  SHA-256: `71539ddcf9a5c4a91b72d74b0c2f1b29645a8cfa0f2945d3f8870d07c1ab653`.
- `windows_eval.py` — regenerates `results.md` and `summary.json` from an
  unzipped archive and a baseline. Options: `--host` (default `win`),
  `--base {m1,win}` (default `m1`), `--out-dir`.
- `results.md`, `summary.json` — tables and aggregates for Windows against the
  M1 baseline.
- `serial/live_pc2serial.zip` — one-worker Windows run and its comparison
  against the Windows 4-worker run (`comparison_win/`). SHA-256:
  `9fa48c3bdb9e54f3c1acde0778a23bd852d9cf824736a8110ee34dd99ef1cf14`.
- `serial/{results.md,summary.json,paired_hosts.csv,host_decisions.csv}` —
  one-worker Windows against four-worker Windows.
- `serial_vs_m1/{results.md,summary.json,paired_hosts.csv,host_decisions.csv}`
  — one-worker Windows against M1.
- `live_windows_cleanup.patch` — a small robustness patch for a Windows-only
  pipe race in `experiments/live.py` cleanup (a child exiting between
  `is_alive()` and `poll()` raises `BrokenPipeError`). It is **not applied**
  to the shipped driver: all archived runs use the shipped code, whose digest
  is quoted above. The 4-worker run was interrupted by this race once and was
  resumed from its row log; the single-worker run completed without it. The
  patch is included for Windows users; applying it changes the driver digest
  and therefore the checks against the archived results.

To regenerate the tables:

```bash
mkdir -p scratch/live_win scratch/live_pc2serial
unzip -q windows_replication/live_win.zip -d scratch/live_win
unzip -q windows_replication/serial/live_pc2serial.zip -d scratch/live_pc2serial
python windows_replication/windows_eval.py
python windows_replication/windows_eval.py --host pc2serial --base win \
    --out-dir windows_replication/serial
python windows_replication/windows_eval.py --host pc2serial --base m1 \
    --out-dir windows_replication/serial_vs_m1
```

## Timing

Solve times below the horizon are shorter on Windows. Ratios are right run
over left run for rows that finished below the horizon on both; medians are
taken within a formula and then across formulas.

| profile | solver | Windows 4w / M1 | Windows 1w / M1 | Windows 1w / 4w |
|---|---|---|---|---|
| public | cadical195 | 0.769 (520 pairs, 51 formulas) | — | — |
| public | glucose4 | 0.653 (520, 44) | — | — |
| public | minisat22 | 0.565 (520, 51) | — | — |
| extended | cadical195 | 0.784 (1200, 101) | 0.766 (1200, 103) | 0.972 (1200, 105) |
| extended | glucose4 | 0.681 (1200, 101) | 0.656 (1200, 101) | 0.964 (1200, 105) |
| extended | minisat22 | 0.570 (1200, 99) | 0.535 (1200, 99) | 0.955 (1200, 107) |

Truncation changes accordingly: horizon hits fall from 155 to 21 in the
public profile and from 710 (M1) to 459 (4 workers) and 456 (1 worker) in the
extended profile. Of 1,560 public calls, 760 finished after the alarm cap but
before the horizon on M1 and 868 on Windows. In the extended profile the
respective counts are 1,517 (M1), 1,572 (4 workers) and 1,544 (1 worker).
Recorded process time is 794.8 s on Windows against 520.3 s on M1 in the
public profile; in the extended profile it is 6,534.2 s (M1), 6,273.3 s
(Windows 4 workers) and 6,294.1 s (Windows 1 worker).

## Decisions across hosts

`host_decisions.csv` compares labels A/B/R/? evaluated from the two runs' pass-0
reference times for the same settings. The extended profile has 2,160
ten-formula block settings and 180 whole-panel settings per comparison.

| comparison | profile | panel | settings | strict on both | left only | right only | both ? | changed | changed among strict-on-both |
|---|---|---|---|---|---|---|---|---|---|
| M1 / Windows 4w | public | blocks | 720 | 400 | 18 | 47 | 255 | 129 | 16.00% |
| M1 / Windows 4w | public | whole | 180 | 139 | 1 | 0 | 40 | 10 | 6.47% |
| M1 / Windows 4w | extended | blocks | 2160 | 1547 | 74 | 161 | 378 | 575 | 21.98% |
| M1 / Windows 4w | extended | whole | 180 | 125 | 10 | 15 | 30 | 60 | 28.00% |
| Windows 4w / 1w | extended | blocks | 2160 | 1641 | 67 | 71 | 381 | 294 | 9.51% |
| Windows 4w / 1w | extended | whole | 180 | 140 | 0 | 0 | 40 | 0 | 0.00% |
| M1 / Windows 1w | extended | blocks | 2160 | 1541 | 80 | 171 | 368 | 612 | 23.43% |
| M1 / Windows 1w | extended | whole | 180 | 125 | 10 | 15 | 30 | 60 | 28.00% |

The changes are not one-sided. Between M1 and Windows 4-worker, in the
extended block settings, 142 M1 reversals become B wins on Windows, 130 A wins
become reversals, and 28 A wins become B wins. Between the Windows 4-worker
and 1-worker runs, 66 reversals become B wins, 33 B wins become reversals, and
22 A wins become reversals (full transitions are in `results.md`). A
single-host certificate must therefore be read against the timing variation it
is sensitive to; this is the point of the repeated-measurement section, and
the second host makes the variation concrete.

## What holds and what does not

The main qualitative separation survives the change of host and the change of
worker count: point and naive substitution make many unsupported block claims
on every run, while the tolerance band is far more conservative. On the
extended block grid, naive/point claims and unsupported claims are:

| run | naive claims / unsupported | point claims / unsupported | band claims / unsupported |
|---|---|---|---|
| M1 | 1125 / 164 | 1125 / 164 | 229 / 0 |
| Windows 4w | 1223 / 87 | 1080 / 63 | 502 / 0 |
| Windows 1w | 1176 / 94 | 1107 / 87 | 401 / 4 |

On the public block grid, M1 point makes 24 unsupported claims among 294 and
Windows 4-worker makes 28 among 260; the band makes none (122 and 69 claims).
The band is therefore a strong empirical guard, not a guarantee: in the
one-worker Windows run it made four unsupported claims, all on the same
ten-formula block at a 1% start and zero tolerance, where it claimed a
reversal and the pass-0 reference labelled B.

Coverage of finite later measurements by the band's interval is high but not
perfect: 745/1099 finite updates (M1), 723/1099 (Windows 4w) and 901/1078
(Windows 1w); the two Windows runs each record one conflicting update and
retain the old interval. The naive and point methods record more conflicts
(34 and 34 on the 4-worker run, 17 and 17 on the 1-worker run; 0 on M1).

These replications use fresh independent Windows runs and the same driver.
They do not supply continuation times for the original M1 trajectories. The
repository's live tables still report the M1 runs as the primary evidence;
the Windows runs are archived here and summarised in Appendix D of the
manuscript.
