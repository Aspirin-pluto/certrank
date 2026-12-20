# CertRank

**[F4 · 论文 PDF](sat2027/manuscript.pdf)** · [Overleaf](sat2027/SAT2027_F4_Overleaf.zip) · [中文导读](rank_reversal/GUIDE.zh-CN.md) · [复现实验](rank_reversal/FIXED.md) · [Actions](https://github.com/Aspirin-pluto/certrank/actions/workflows/test.yml)

*How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?*  
Ruilin Li · Xinjiang University

同一批 SAT 实例上，求解器 A 在短时限领先，B 在长时限反超。已知每次运行的最终状态和前 60 秒内的求解时间，还要检查多少条晚解记录，才能确认两次胜负？两场共用一张清单。即使把其余时间都填成对每场胜者最不利的值，领先也必须严格超过指定门槛。

## 固定时限下的答案

2025 和 2026 年主赛道的 49 对求解器配置，产生 72 项两次胜负都需要额外证据的比较。每项在 400 个实例上比较 1,000 或 2,500 秒与 5,000 秒。按每次比较单独计数，保证每例平均领先超过一秒，最短清单合计仍需披露 **24,833 / 26,529 条晚解（93.6%）**。

| 选取规则 | 在最短长度上通过一秒门槛 | 同长度达到最大保证领先 |
|---|---:|---:|
| Split · 每个求解器各隐藏至多一段 | 43 / 72 | 13 / 72 |
| Two · 两段可放在同一侧 | 70 / 72 | 33 / 72 |
| Swap · 在 Two 上做单条交换 | 71 / 72 | 34 / 72 |
| Path · 按相邻交换搜索 | 72 / 72 | 35 / 72 |
| Exact · 精确求解 | 72 / 72 | 72 / 72 |

按求解时间排序后，最多隐藏三段，在这些最短长度上距离最大保证领先最多相差 **0.62503 毫秒/例**。论文第 8 个定理证明，在最坏情形下，三段可能需要线性数量的额外披露，四段则至多多披露一条。

[图 1 的五张清单](rank_reversal/audit/trace291.json) · [逐项结果](rank_reversal/audit/direct_fixed.csv) · [三段误差](rank_reversal/audit/three_loss.csv) · [时间精度](rank_reversal/audit/cent.csv)

## 复核一份 291 条的清单

用 Python 3.12 在仓库根目录运行。下列命令只依赖标准库，分别验证给定清单、核对正文表格、从原始成绩排除更短清单及更少分段。

~~~sh
python -B rank_reversal/example_291/read.py
python -B sat2027/check.py
python -B rank_reversal/experiments/five.py
python -B rank_reversal/experiments/case291.py
~~~

2026 年配置 6 和 12 共有 315 次晚解。读者只看到其中 291 条，即可验证两场领先均超过 3.477 秒。把晚解可取的最小时间从 60.000001 秒改为 60.01 秒，最短长度不变，达到最大保证领先所需的段数从五段变为四段。

## What changes if the timeouts can move?

Fixed specifies both deadlines. Horizon keeps the final winner at 5,000 seconds. Free lets both deadlines move. The experiments rescore archived runs under those three distinct questions. The publication model is a retrospective reconstruction.

[![A 257-record certificate works at 1.352 seconds, but the minimum rises to 258 at 1.35355 seconds.](rank_reversal/docs/transition.svg)](sat2027/framework.pdf)

For Satsuma 9 and 10 the exchange path misses the only feasible pair of early omissions at 1.352 seconds. The optimum changes when the guaranteed total lead of 541.42 seconds stops exceeding the requested margin on 400 instances. [Figure 2](sat2027/framework.pdf) · [Certificate](rank_reversal/examples/Satsuma_1.352.json) · [Check the switch](rank_reversal/verify_switch.py)

[Data and methods](rank_reversal/REPRODUCING.md) · [Figure sources](rank_reversal/FIGURES.md) · [Offline explorer](https://github.com/Aspirin-pluto/certrank/raw/refs/heads/main/rank_reversal/docs/margins.html) · [Earlier fixed-archive study](FIXED_ARCHIVE.md) · [F1 source snapshot](https://github.com/Aspirin-pluto/certrank/tree/489ada1829162069efd943df88717a0618b3b9d1/sat2027) · [Citation](CITATION.cff) · [Changes](CHANGELOG.md) · [License](LICENSE)
