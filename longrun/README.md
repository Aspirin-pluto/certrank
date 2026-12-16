# Long runs at a 5,000-second horizon

This directory contains the 5,000-second sweep and the three 100-second
repeat runs reported in Appendix F (`app:longrun`) and the closing clause
of Section 6.5 of the manuscript. It is an empirical illustration of budget
dependence on uncensored records, separate from the competition tables and
the live pause/resume experiment.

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
| `repeat100_instances.json` | The same 100 formulas repeated three times (`<id>__r1` to `__r3`, 300 entries) for the 100-second sweep |
| `repeat100_runner.py`, `repeat100_worker.py` | Repeat-sweep runner and worker; CaDiCaL 1.9.5 uses seeds 1--3, other builds repeat in fresh processes |
| `repeat100/run/runs.jsonl` | One row per repeat run (1,200 rows; no errors) |
| `repeat100/analyze_repeat.py`, `repeat_results.json`, `repeat_summary.md` | Repeat analysis: 60/100-second means, Glucose 4--MapleSAT gaps, crossing budgets and CaDiCaL seed axis |
| `repeat100/fig_repeat_gap.pdf`, `.png` | Glucose 4--MapleSAT difference for the base and three repeat sweeps |

## Reproduction

From this directory, using the Python 3.12 environment with
`../requirements-long.txt` (notably `python-sat==1.9.dev27`):

```
python runner_slots.py --instances instances.json --out run --limit 5000 --grace 30
python retry_errors.py
python analyze_results.py > run/summary.txt
python analyze_longrun_deep.py > run/deep_summary.txt
python plot_longrun.py
python repeat100_runner.py --instances repeat100_instances.json --out repeat100/run --limit 100 --grace 30
python repeat100/analyze_repeat.py
```

The runner is resumable: rows already in `runs.jsonl` are skipped and
state/milestone files are written atomically. It takes roughly five hours
on the 24 physical cores. `analyze_results.py` writes
`results_summary.json` and `results_summary.csv` in this directory; the
deep analysis prints the per-budget means, pairwise reversals and
tail counts used in Appendix F.

The repeat sweep reruns the same 100 formulas with all four solvers under
a 100-second cap, three times (1,200 runs; no errors). CaDiCaL 1.9.5 uses
seeds 1--3; the other three solver interfaces expose no seed in these
PySAT builds and repeat the same build in fresh processes. The 60-second
Glucose 4--MapleSAT gap is negative in all three repeats and the
100-second gap is positive in all three, while the crossing moves from
88.7 seconds in the base sweep to 95.3--99.6 seconds. `analyze_repeat.py`
reads `run/runs.jsonl` and `repeat100/run/runs.jsonl` and writes its JSON,
markdown summary and figure in `repeat100/`.
