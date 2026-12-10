# Results

Outputs of the shipped runs, as cited by the manuscript. They are committed so that the numbers in
the paper can be checked without re-running anything, and so that any difference after a re-run is
visible in `git diff`.

Regenerate everything here with `make tables` (and `make boards` for the three instance boards).
Section references are to `paper/manuscript.pdf`.

| File | Produced by | Cited in |
|---|---|---|
| `real_board_2022_v5.csv`, `real_board_2023_v4.csv`, `real_board_2024_v4.csv` | `experiments/real_runner.py` | §6.3, Tables 1–2 |
| `real_hetero.json`, `real_hetero_pairs.csv`, `real_hetero_summary.txt` | `experiments/real_hetero.py` | §6.11, Table 6 |
| `strict_cap_control.json` | `experiments/strict_cap_control.py` | §6.11 |
| `share_reversals_2023.json` | `experiments/share_reversals_2023.py` | §6.1 |
| `stats_paired.csv` | `experiments/stats_paired.py` | §6.6 |
| `union_tightness.csv` | `experiments/union_tightness.py` | §6.10 |
| `ablation_ordering.csv`, `ablation_ordering_2022/2023/2024.csv` | `experiments/ablation_ordering.py` | §6.9 |
| `control_nosignal.csv`, `control_nosignal_2022/2023/2024.csv` | `experiments/control_nosignal.py` | §6.4 |
| `corr_caps_2022/2023/2024.csv` | `experiments/corr_caps.py` | §6.5 |
| `ip_board.csv`, `ip_times.csv` | `experiments/ip_domain.py` | §3.6, §5.4, §6.7 |
| `mip_board.csv`, `mip_times.csv` | `experiments/mip_domain.py` | §3.6, §5.4, §6.7 |
| `r3sat_board.csv`, `r3sat_times.csv` | `experiments/r3sat_domain.py` | §3.6, §5.4, §6.7 |
| `learn_board.csv` | `experiments/learn_runner.py` | §3.6, §5.4, §6.7 |
| `board.csv`, `board_n6.csv`, `board_n24.csv`, `board_p04.csv`, `board_p06.csv` | `experiments/runner.py` | §6.7–6.8 |
| `cross_dataset_summary.md` | `experiments/consolidate.py` | §6.7 |

`results/` holds only what the manuscript cites. Working outputs of exploratory scripts are written
to `code/experiments/scratch/out/`, which is not tracked.
