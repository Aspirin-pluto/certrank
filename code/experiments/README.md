# Experiment drivers

One script per experiment cited by the manuscript. Run from `code/` with
`python experiments/<name>.py`; outputs land in `code/results/`.

## Main experiments

| Script | What it does |
|---|---|
| `real_runner.py` | builds the three synthetic-archive instance boards (`real_board_*.csv`) |
| `real_hetero.py` | two-cap archive from the 2022–2024 main/cloud tables (`real_hetero.*`) |
| `strict_cap_control.py` | shared-cap control on the same archives |
| `share_reversals_2023.py` | share of 2023 reversals by solver pair |
| `stats_paired.py` | paired statistics over the 60 scenarios |
| `union_tightness.py` | union-bound tightness probe |
| `ablation_ordering.py` | ordering-key ablation |
| `control_nosignal.py` | negative control (caps drawn independently of runtime) |
| `corr_caps.py` | caps correlated with runtime |
| `reversal_pairs_2023.py` | per-pair reversal census on the 2023 track |

## Extra binding domains and calibration

`ip_domain.py`, `mip_domain.py`, `r3sat_domain.py`, `learn_runner.py`
(IP / MIP / random 3-SAT / learning domains), `runner.py` (power-law and toy
boards), `consolidate.py` (cross-dataset summary), `mip_calibrate.py`,
`wallclock_overhead.py`.

`ip_domain.py`, `mip_domain.py`, `r3sat_domain.py` and `learn_runner.py` import
`highspy` / `PySAT` from a local `_site/` directory if one is present rather
than installing them (`pip install -r requirements-extra.txt` provides the
packages); `wallclock_overhead.py` needs a POSIX `time` and does not run on
plain Windows.

## Exploration and checks

`check_family.py`, `debug_greedy.py`, `debug_subsample.py`,
`probe_adaptive.py`, `probe_bill.py`, `probe_ceiling.py`, `probe_glpk.py`,
`probe_lb2.py`, `probe_lowerbound.py`, `probe_sweep.py`, `profile_real.py`,
`scan_caps.py`, `smoke_baselines.py`, `verify_oracle_fix.py`.

## Children

`_child_solve.py` is the worker that `real_price_big.py`-style wall-clock
drivers spawn for one instance per process.
