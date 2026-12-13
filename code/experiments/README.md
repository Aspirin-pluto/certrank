# Experiments

One script per experiment. Run from `code/` (or via `make tables` / `make tables-extra` from the
repository root). Each writes into `results/`; the mapping is repeated in `results/README.md`.

| Script | Computes | Writes |
|---|---|---|
| `real_runner.py` | the instance boards: 80 instances, 20 cap scenarios, three editions | `results/board_YYYY.csv` |
| `real_hetero.py` | cross-track pairs from the real two-cap archive: four-state verdicts, abstentions, naive-log comparison, k\* | `results/real_hetero*.json` |
| `strict_cap_control.py` | the three control variants of the harmonisation experiment | `results/strict_cap_control.json` |
| `share_reversals_2023.py` | the two-completion share of the 2023 sample, and how many pairs reverse | `results/share_reversals_2023.json` |
| `stats_paired.py` | paired bootstrap intervals over scenario repeats | `results/stats_paired.csv` |
| `union_tightness.py` | union upper bound against exact k\* on 3 000 random reversal archives | `results/union_tightness.csv` |
| `ablation_ordering.py` | the ordering ablation (five orderings, one arm each) | `results/ablation_ordering*.csv` |
| `control_nosignal.py` | the honest-accounting control: no cost signal | `results/control_nosignal*.csv` |
| `corr_caps.py` | the run at the reported caps | `results/corr_caps_*.csv` |
| `ip_domain.py`, `mip_domain.py`, `r3sat_domain.py`, `learn_runner.py` | the three extra hardness domains behind the general applicability claims | `results/*_board.csv`, `results/*_times.csv` |
| `runner.py` | the simulated boards used for tuning and ordered-cover experiments | `results/board*.csv` |
| `consolidate.py` | the cross-dataset summary table | `results/cross_dataset_summary.md` |
| `wallclock_overhead.py` | wall-clock cost of certification itself | console |
| `mip_calibrate.py` | calibration of the MILP formulation against the LP bound | console |
| `reversal_pairs_2023.py` | exploratory: pairs whose mean-capped order reverses between the two endpoints | console |

Four scripts call an external solver rather than only the shipped logs: `ip_domain.py`,
`mip_domain.py`, `r3sat_domain.py` and `mip_calibrate.py` import HiGHS (`highspy`) and PySAT from
`_site/` at the repository root, and `wallclock_overhead.py` needs a POSIX `time`. The unit tests
and `make tables` do not touch them; `make tables-extra` does. Every other script here reads only
`data/raw/` and writes only to `results/`.
