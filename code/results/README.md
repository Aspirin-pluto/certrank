# Results

Outputs of the shipped runs, as cited by the manuscript. They are committed so
that the numbers in the paper can be checked without re-running anything, and
so that any difference after a re-run is visible in `git diff`.

Section references are to `sat2027/manuscript.pdf`. Regenerate with `make tables`
(and `make boards` for the instance boards); the quickest end-to-end check is
`python experiments/reproduce.py` (logs to `reproduce_log.json`).

| File | Produced by | Cited in |
|---|---|---|
| `real_board_2022_v5.csv`, `real_board_2023_v4.csv`, `real_board_2024_v4.csv` | `experiments/real_runner.py` | §6.3, Tables 1–2 |
| `fig_envelopes.json` | `experiments/fig_envelopes.py`, `experiments/reproduce.py` | §3.2, Figure 2 |
| `real_hetero.json`, `real_hetero_pairs.csv`, `real_hetero_summary.txt` | `experiments/real_hetero.py` | §6.3, Appendix A.1, Table 3 |
| `stress_pairs.csv`, `stress_summary.json`, `stress_cross.csv` | `experiments/stress_real.py` | §6.3, Appendix A.2 |
| `stats_ci.json` | `experiments/stats_ci.py` | §6.3, Appendix B.3 |
| `real_price.csv`, `real_price_partial.csv`, `real_price_summary.json` | `experiments/real_price.py` | Appendix A.3 |
| `real_price_big.csv`, `real_price_big_partial.csv`, `real_price_big_summary.json` | `experiments/real_price_big.py` | Appendix A.3, Appendix E |
| `union_tightness.csv`, `union_tightness_v2.csv` | `experiments/union_tightness.py` | §6.5, Appendix B.1 |
| `strict_cap_control.json` | `experiments/strict_cap_control.py` | Appendix B.2 |
| `share_reversals_2023.json` | `experiments/share_reversals_2023.py` | §6 |
| `stats_paired.csv` | `experiments/stats_paired.py` | Appendix B.3 |
| `ablation_ordering.csv`, `ablation_ordering_2022/2023/2024.csv` | `experiments/ablation_ordering.py` | §6.4, Appendix B |
| `control_nosignal_2022/2023/2024.csv` | `experiments/control_nosignal.py` | Appendix B |
| `corr_caps_2022/2023/2024.csv` | `experiments/corr_caps.py` | Appendix B |
| `ip_board.csv`, `ip_times.csv` | `experiments/ip_domain.py` | Appendix (extra binding domains) |
| `mip_board.csv`, `mip_times.csv` | `experiments/mip_domain.py` | Appendix (extra binding domains) |
| `r3sat_board.csv`, `r3sat_times.csv` | `experiments/r3sat_domain.py` | Appendix (extra binding domains) |
| `learn_board.csv` | `experiments/learn_runner.py` | Appendix (extra binding domains) |
| `board.csv`, `board_n6.csv`, `board_n24.csv`, `board_p04.csv`, `board_p06.csv` | `experiments/runner.py` | Appendix (toy boards) |
| `cross_dataset_summary.md` | `experiments/consolidate.py` | Appendix |
| `reproduce_log.json` | `experiments/reproduce.py` | 22/22 checks |
| `probe_*.txt`, `check_2023_v6.csv`, `real_smoke.csv`, `corr_caps_smoke.csv`, older `real_board_*_v*.csv` | exploratory runs | provenance only |
| `盲策略下界_严格证明.md`, `实验结论汇总.md` | author working notes (Chinese) | provenance |
