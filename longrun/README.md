# Long runs at a 5,000-second horizon

This directory contains the 5,000-second sweep reported in Appendix F
(`app:longrun`) and the closing clause of Section 6.5 of the
manuscript. It is an empirical illustration of budget dependence on
uncensored records, separate from the competition tables and the live
pause/resume experiment.

`instances.json` lists 100 formulas: 52 SATLIB formulas, the 24 released
competition formulas used in the live experiment, and 24 added main-track
formulas from the 2022--2024 releases (eight per year: 3 medium, 3 hard
and 2 vhard; the selection is held to compressed size <= 350 kB and CNF
size <= 14 MiB). Each formula is run once with each of CaDiCaL 1.9.5,
MergeSat 3, Glucose 4 and MapleSAT, for 400 runs. Every run has a
5,000-second cap and no restart, on a Windows 11 laptop with an Intel
Core i9-13900HX (24 physical cores pinned), Python 3.12.14 and PySAT
1.9.dev27. Solver-internal solve time (`solve_s`) and process wall time
(`wall_s`) are stored separately; timeouts are killed after the cap plus
a 30-second grace and recorded with `solve_s = 5000`, `timed_out = true`.

## Contents

| Path | Contents |
|---|---|
| `instances.json` | The 100 formulas, their paths relative to this directory, class, year, source metadata, size and SHA-256 |
| `selection.json` | Selection details and URLs of the 24 added formulas; CNFs are in `cnf2/` |
| `cnf2/` | The 24 added CNF files |
| `run/runs.jsonl` | One row per scheduled run (400 rows; status SAT/UNSAT/timeout/error) |
| `run/retries.jsonl` | Rerun rows for failed workers (override the original row by `task_id`) |
| `run/runner.log`, `run/state.json`, `run/milestones/` | Runner log, resumable state and periodic snapshots |
| `run/retry/` | Worker specs and raw result files of retries |
| `figures/fig_longrun.pdf`, `.png` | Figure of the capped means and the Glucose 4--MapleSAT difference |
| `runner_slots.py` | 24-slot runner: one pinned worker per solver--formula pair |
| `worker.py` | Single-pair worker (PySAT solver, affinity, internal time) |
| `retry_errors.py` | Rerun error rows with the same 5,000 + 30-second watchdog |
| `analyze_results.py`, `analyze_longrun_deep.py`, `plot_longrun.py` | Summary tables, deep checks and the figure |

## Reproduction

From this directory, using the Python 3.12 environment with
`../requirements-long.txt` (notably `python-sat==1.9.dev27`):

```
python runner_slots.py --instances instances.json --out run --limit 5000 --grace 30
python retry_errors.py
python analyze_results.py > run/summary.txt
python analyze_longrun_deep.py > run/deep_summary.txt
python plot_longrun.py
```

The runner is resumable: rows already in `runs.jsonl` are skipped and
state/milestone files are written atomically. It takes roughly five hours
on the 24 physical cores. `analyze_results.py` writes
`results_summary.json` and `results_summary.csv` in this directory; the
deep analysis prints the per-budget means, pairwise reversals and
tail counts used in Appendix F.
