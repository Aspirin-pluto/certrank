# CertRank

**How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?**  
Ruilin Li · Xinjiang University

[论文 PDF](sat2027/manuscript.pdf) · [中文导读](rank_reversal/GUIDE.zh-CN.md) · [框架图](sat2027/framework.pdf) · [72 项逐项结果](rank_reversal/results/fixed_72.csv) · [LaTeX 与配图](sat2027/) · [Reproduction guide](rank_reversal/)

## 确认一次排名反转，最少要看多少条记录？

2026 年 SAT 竞赛的同一批 400 道题，配置 6 在 2,500 秒时领先，配置 12 到 5,000 秒反超。按 PAR-2 计分，按时解出记实际用时，超时记时限的两倍，平均分低者胜。

假设读者知道每次运行最终是否成功，也知道前 60 秒内的求解时间。其余 315 条成功记录只知道在 60 秒之后解出。要证明两次平均领先都严格超过 1 秒，**最少再公开 291 条**。剩下 24 个时间在允许范围内任意变化，胜负都不会变。

[![图 1。五份清单都披露 291 条。蓝色短条标出按求解时间排序后隐藏的位置，右侧比较两场最不利领先中较小的一个。](rank_reversal/docs/selection.svg)](sat2027/selection.pdf)

图中五份清单同样短，能保证的领先幅度却不同。把每个求解器的晚解按用时排序，连续隐藏的记录称为一段。这个[例子](rank_reversal/example_291/README.zh-CN.md)里，**隐藏一段就能通过一秒门槛。要让两次领先都至少达到每题 3.4772250025 秒，必须隐藏至少五段。**

## 为什么能证明最短？

[图 2](sat2027/framework.pdf) 将晚解按求解器和早时限前是否完成分成四组。给定各组隐藏的数量，两次胜负分别限制同一个损失和的上界与下界。区间重叠给出清单长度下界，Path 通过相邻交换构造清单。两者最多差一条，相等时就证明了最短。

[定理 8](sat2027/manuscript.pdf#page=9) 限制隐藏位置。每个求解器最多隐藏两段，清单长度至多比最优多一条。若两边合计只允许三段，最坏情况下多披露的条数可随晚解数量线性增长。

## 同样长的清单，能保证多大的领先？

2025、2026 年主赛道中，49 对配置产生 72 项需要双向举证的任务。早时限为 1,000 或 2,500 秒，终点为 5,000 秒。对每项任务，先求通过一秒门槛的最短长度 K，再让六种方法各选 K 条记录。保证值取两次最不利领先中较小的一个。

| 选择方法 | 两次领先均超过 1 秒 | 达到同长度的最大保证值 |
|---|---:|---:|
| Split · 每侧至多一段 | 43 / 72 | 13 / 72 |
| Two · 两段可在同一侧 | 70 / 72 | 33 / 72 |
| Swap · 从 Two 开始逐条交换 | 71 / 72 | 34 / 72 |
| Window · 滑动连续区段 | 71 / 72 | 32 / 72 |
| Path · 相邻交换 | 72 / 72 | 35 / 72 |
| Exact · 精确求解 | 72 / 72 | 72 / 72 |

按任务合计，最短清单仍需披露 24,833 / 26,529 条晚解（93.6%）。Path 在全部 72 项上都达到长度下界，其中 35 项也获得最高保证。29 项需要至少四段才能达到最高保证，但限制为三段时，最大损失只有每题 0.62503 毫秒。

[表 1、2 的计算与字段](rank_reversal/FIXED.md) · [竞赛数据来源](rank_reversal/REPRODUCING.md) · [图表索引](rank_reversal/FIGURES.md)

## 复核与重算

在仓库根目录使用 Python 3.12。只想检查开头的例子，运行第一条即可。它只读取公开信息和 291 条披露记录。

~~~sh
python -B rank_reversal/example_291/read.py
make check
~~~

`make check` 只用 Python 标准库，核对论文、归档和给定证书，并检查错误证据能否被拒绝。[独立核验程序](rank_reversal/experiments/five.py) 使用原始成绩排除更短或更强的候选解。要从原始输入重新求解，在 Linux 或 WSL 准备 C++17 编译器，再运行

~~~sh
python -m pip install -r rank_reversal/requirements.txt
make rebuild-fixed
~~~

| 入口 | 结果 |
|---|---|
| `make rebuild-fixed` | 从空目录重算六年 601 项任务、表 1 和表 2，重建图 1 的数据、图源及证书，写入 `build/fixed/` |
| `make benchmark` | 在本机重新计时，写入 `build/benchmark/`，保留论文计时原件 |
| `make reproduce-full` | 在主实验之外，复算可变时限比较、附录表 3 和两组搜索实验 |

[论文与 Overleaf](sat2027/) · [实验复现步骤](rank_reversal/) · [历史版本与早期研究](archive/) · [自动测试](https://github.com/Aspirin-pluto/certrank/actions/workflows/test.yml) · [引用](CITATION.cff) · [许可](LICENSE)
