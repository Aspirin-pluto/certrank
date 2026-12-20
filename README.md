# CertRank

**How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?**  
Ruilin Li · Xinjiang University

[论文 PDF](sat2027/manuscript.pdf) · [框架图](sat2027/framework.pdf) · [中文导读](rank_reversal/GUIDE.zh-CN.md) · [72 项结果](rank_reversal/results/fixed_72.csv) · [Overleaf](sat2027/SAT2027_F5_Overleaf.zip) · [Reproduction guide](rank_reversal/README.md)

同一批 400 道 SAT 题，配置 6 在 2,500 秒时领先，配置 12 到 5,000 秒反超。读者知道哪些运行最终成功，也知道前 60 秒内的求解时间。剩下 315 条求解时间，**最少再看多少条，才能确认两次胜负？**

2026 年这对配置的答案是 **291 条**。要求是两次平均领先都严格超过 1 秒，且其余 24 条时间无论怎样补全，结论都成立。

[![论文图 1。五份清单都披露 291 条。蓝色短条标记隐藏的位置，右侧比较两次领先中较小的保证值。](rank_reversal/docs/selection.svg)](sat2027/selection.pdf)

图 1 把每个求解器的晚解按时间排序，连续隐藏的记录称为一段。两个求解器各隐藏一段，能保证的领先约为每题 1.220 秒。把两段都放在较早获胜的一方，保证值就升到 3.432 秒。**清单同样短，能证明的领先幅度却不同。**

## 为什么能证明最短

一份清单可以证明两次胜负。要排除所有更短的清单，还需要一个下界。

[图 2](sat2027/framework.pdf) 把晚解按求解器和早时限前是否完成分成四组。固定各组隐藏数量后，两次胜负对同一个损失和给出上界与下界。区间重叠给出清单长度下界，Path 通过相邻交换寻找可行清单。上下界最多差一条，相等时就证明了最短。

[定理 8](sat2027/manuscript.pdf#page=9) 进一步限制隐藏位置。每个求解器最多隐藏两段，清单长度至多比最优多一条。若两边合计只允许三段，最坏情况下多披露的条数可随晚解数量线性增长。

## 固定时限的 72 项比较

2025、2026 年主赛道共有 49 对配置产生 72 项双向举证任务。早时限取 1,000 或 2,500 秒，终点为 5,000 秒。每项各取自己的最短清单长度 K，所有方法都在该长度比较。

| 方法 | 两次领先均超过 1 秒 | 达到同长度的最大保证值 |
|---|---:|---:|
| Split · 每侧至多一段 | 43 / 72 | 13 / 72 |
| Two · 两段可在同一侧 | 70 / 72 | 33 / 72 |
| Swap · 从 Two 开始逐条交换 | 71 / 72 | 34 / 72 |
| Window · 滑动连续区段 | 71 / 72 | 32 / 72 |
| Path · 相邻交换 | 72 / 72 | 35 / 72 |
| Exact · 精确求解 | 72 / 72 | 72 / 72 |

按任务合计，最短清单仍需披露 24,833 / 26,529 条晚解（93.6%）。Path 与下界在 72 项上全部吻合。若追求同长度的最大保证值，29 项需要至少四段，但限制为三段时，最大损失只有每题 0.62503 毫秒。

[表 1、表 2 的数据与口径](rank_reversal/FIXED.md) · [原始成绩来源](rank_reversal/REPRODUCING.md) · [图源与算例](rank_reversal/FIGURES.md)

## 复核论文

在仓库根目录使用 Python 3.12，以下命令只需标准库。

~~~sh
python -B rank_reversal/example_291/read.py
python -B rank_reversal/experiments/fixed_summary.py
python -B sat2027/check.py
~~~

第一条只读取[公开信息与 291 条披露记录](rank_reversal/example_291/certificate.json)，独立检查两次胜负。第二条从五份结果表重建上表。第三条检查论文、图源、表格和关键构造。要从竞赛成绩重新求出 72 项的最短长度和最大保证值，运行 [five.py](rank_reversal/experiments/five.py)。

| 目录 | 内容 |
|---|---|
| [sat2027/](sat2027/) | 当前论文 F5、LaTeX 源码与 Overleaf 项目 |
| [rank_reversal/](rank_reversal/) | PAR-2 实验、原始成绩、证书和可复现程序 |
| [archive/](archive/) | 历次论文快照及早期截断均值研究 |

[持续集成](https://github.com/Aspirin-pluto/certrank/actions/workflows/test.yml) · [引用](CITATION.cff) · [版本记录](CHANGELOG.md) · [许可](LICENSE)
