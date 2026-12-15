# Second-host timing replication (Windows 11)

This directory archives one repetition of the live-timing evidence on a second
machine. It complements `results/live/`, which records the original runs on an
Apple M1. The purpose is to check whether the qualitative findings — which
claims survive, which methods overclaim, how much decisions vary between
timing runs — depend on that particular host.

The measurements were produced by the unmodified
`replicate.py timing --host win` driver with the same seeds, capture tiers,
solve limits, solver builds and PySAT version as the M1 run:

| | M1 (archived) | Windows (this archive) |
|---|---|---|
| OS / CPU | macOS 27.0.1, Apple M1, 8 GiB | Windows 11, Intel Core i9-13900HX, 32 GiB |
| Python / PySAT | 3.12.16 / 1.9.dev27 | 3.12.14 / 1.9.dev27 |
| public profile | 52 formulas × 3 solvers × 10 passes, 1 worker, 1 s horizon, tiers {2, 10, 50, 250} ms | same |
| extended profile | 120 formulas × 3 solvers × 10 passes, 4 workers, 5 s horizon, tiers {25, 250, 1250, 2500} ms | same |

Driver digest on both hosts:
`6504befbb1c7b58d5aca61eb114e9ce27027e5452c470f6d4a5d36d0bff8dfbc`.
The driver checks that the host manifest and driver digests agree before
producing cross-host tables. Cap seed 74019 and shuffle seed 27185 were reused;
the solver-instance pairs, budgets and tolerance grid are therefore identical
across hosts.

## Files

- `live_win.zip` — raw row-level observations, plus the comparison tables
  computed against `results/live`: `public/` and `extended/` (host manifest,
  runs, labels, totals, coverage, engines, replacements), `comparison/`
  (`paired_hosts.csv`, `host_decisions.csv`, `host_pause.csv`) and
  `SHA256SUMS.txt`. Archive SHA-256:
  `71539ddcf9a5c4a91b72d74b0c2f1b29645a8cfa0f2945d3f8870d07c1ab653`.
- `windows_eval.py` — regenerates `results.md` and `summary.json` from the
  unzipped archive and the repository's `results/live` baseline.
- `results.md`, `summary.json` — tables and aggregate numbers discussed below.
- `live_windows_cleanup.patch` — a small robustness patch for a Windows-only
  pipe race in `experiments/live.py` cleanup (a child exiting between
  `is_alive()` and `poll()` raises `BrokenPipeError`). It is not needed for the
  analysis. The measurements above were taken with the shipped code; the run
  was simply resumed from its row log after the race occurred.

To regenerate the tables:

```bash
mkdir -p scratch/live_win
unzip -q windows_replication/live_win.zip -d scratch/live_win
python windows_replication/windows_eval.py
```

## Timing

The Windows host completed the same work in less wall-clock time. Ratios are
Windows/M1 solve times for rows that finished below the horizon on both
hosts; medians are taken within a formula and then across formulas. This is a
comparison of machine plus load and scheduling, not a causal measurement.

| profile | solver | paired observations | formulas | median ratio |
|---|---|---|---|---|
| public | cadical195 | 520 | 51 | 0.769 |
| public | glucose4 | 520 | 44 | 0.653 |
| public | minisat22 | 520 | 51 | 0.565 |
| extended | cadical195 | 1200 | 101 | 0.784 |
| extended | glucose4 | 1200 | 101 | 0.681 |
| extended | minisat22 | 1200 | 99 | 0.570 |

Truncation changes accordingly: horizon hits fall from 155 to 21 in the
public profile and from 710 to 459 in the extended one. Of 1,560 public calls,
760 finished after the alarm cap but before the horizon on M1 and 868 on
Windows; in the extended profile the respective counts are 1,517 and 1,572.

## Decisions across hosts

`comparison/host_decisions.csv` compares labels A/B/R/? evaluated from the two
hosts' pass-0 reference times for the same 720 public and 2,160 extended
block settings, and 180 whole-panel settings per profile.

| profile | panel | settings | strict on both | strict on M1 only | strict on Windows only | undecided on both | changed | changed among strict-on-both |
|---|---|---|---|---|---|---|---|---|
| public | blocks | 720 | 400 | 18 | 47 | 255 | 129 | 16.00% |
| public | whole | 180 | 139 | 1 | 0 | 40 | 10 | 6.47% |
| extended | blocks | 2160 | 1547 | 74 | 161 | 378 | 575 | 21.98% |
| extended | whole | 180 | 125 | 10 | 15 | 30 | 60 | 28.00% |

The changes are not one-sided: in the extended block settings, 142 M1
reversals become B wins on Windows, 130 A wins become reversals, and 28 A wins
become B wins (full transition counts are in `results.md`). A single-host
certificate must therefore be read against the timing variation it is
sensitive to; this is the point of the repeated-measurement section, and the
second host makes the variation concrete.

## What holds and what does not

The main qualitative separation survives the change of host: the band method,
which retains a tolerance interval around each completed measurement, makes no
wrong claim in either profile on Windows (public: 0/122 whole-panel and 0/69
block-grid claims; extended: 0/35 whole-panel and 0/502 block-grid claims),
while naive and point substitution make wrong block claims on both hosts
(Windows public: 31 naive, 28 point; extended: 87 naive, 63 point). Band
abstention increases where timing is tighter or more variable, and coverage of
later measurements is high but not perfect: one extended band update on
Windows has an interval whose lower end exceeds its upper end, recorded as a
conflict in `coverage.csv` (723 of 1,099 finite updates are covered).

This replication uses one fresh Windows machine and the same driver. It does
not supply continuation times for the original M1 trajectories, and the
repository's live tables still report the M1 runs as the primary evidence.
