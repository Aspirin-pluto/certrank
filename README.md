# CertRank

**[Paper · F1 (PDF)](sat2027/manuscript.pdf)** · **[中文导读](rank_reversal/GUIDE.zh-CN.md)** · [Overleaf 源码](sat2027/SAT2027_F1_Overleaf.zip) · [实验与数据](rank_reversal/) · [复现指南](rank_reversal/REPRODUCING.md) · [CI](https://github.com/Aspirin-pluto/certrank/actions/workflows/test.yml)

*How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?*  
Ruilin Li · Xinjiang University

同一批 SAT 实例，改变时限后两位求解器的排名可能反转。已知最终求解状态和前 60 秒的求解时间，最少还要公开多少条记录，才能独立核实两次胜负？[第 2 页的实例](sat2027/framework.pdf)展示了为什么有时只差一条记录，却需要再做一次精确判断。

CertRank chooses two time limits and one shared list of solve times. At each limit, the claimed winner must keep its PAR-2 lead even if every undisclosed time takes the least favourable admissible value. A record used twice counts once.

## When does one record change the answer?

For Satsuma 9 and 10 in the 2026 SAT Competition, three lower bounds stay at 257. Both Tails and the exchange path return 258 records. The minimum changes within that interval.

[![Satsuma 9 and 10. A 257-record certificate works at 1.352 seconds. The minimum rises to 258 at 1.35355 seconds.](rank_reversal/docs/transition.svg)](sat2027/framework.pdf)

At 1.352 seconds per instance, the path skips the only feasible pair of omissions. That pair guarantees a total lead of 541.42 seconds on 400 instances. At **541.42 / 400 = 1.35355** seconds the required lead is no longer strictly exceeded.

[Figure 2](sat2027/framework.pdf) · [2026 scores](rank_reversal/data/raw/sc2026/scores.csv) · [257-record certificate](rank_reversal/examples/Satsuma_1.352.json) · [Boundary check](rank_reversal/verify_switch.py)

## How close is a simple rule?

Tails discloses all late solves of one solver and a prefix and suffix of the other's sorted late solves. At a one-second margin, 38 pairs from the 2025 and 2026 main tracks need evidence for both wins. Each pair has 400 instances. Counts below are summed across pairs.

| Choice of time limits and records | Records disclosed | Pairs at the minimum |
|---|---:|---:|
| Better of Peak and Separate for each pair | 12,001 | 8/38 |
| Tails | 10,731 | 35/38 |
| Joint optimum | 10,724 | 38/38 |

Tails uses just **seven extra records**. Of the 35 pairs where it is optimal at one second, only 12 stay optimal throughout their eligible margin range. [Pairwise results](rank_reversal/results/heldout_exact.csv)

Across all **102 pairs** that need evidence for both wins at some margin, Tails uses **1.83 extra records** on average. The exchange path and quota lower bound certify a minimum over **99.83%** of the eligible range on average. Each calculation averages over margin length within a pair, then weights pairs equally.

[Cost profiles](rank_reversal/results/tails_costs.csv) · [Coverage by year](rank_reversal/results/decision_rates.csv) · [Data sources](rank_reversal/MARGINS.md#published-data)

## Reproduce the numbers

From the repository root, run the offline demo with Python 3.12. It uses only the standard library.

~~~sh
python -B rank_reversal/demo.py
~~~

| Task | Entry point |
|---|---|
| Check the paper against its figures, tables and Overleaf package | `python -B sat2027/check.py` |
| Inspect the 36 candidate pairs in Figure 2 | [Drawing and verification](rank_reversal/FIGURES.md#framework) |
| Rebuild the competition results | [Linux / WSL setup and commands](rank_reversal/README.md#rebuild-the-results) |
| Explore individual margins in Chinese | [Download the offline HTML](https://github.com/Aspirin-pluto/certrank/raw/refs/heads/main/rank_reversal/docs/margins.html) and open it locally |

The [earlier fixed-archive study](FIXED_ARCHIVE.md) uses a different score and has its own [archived paper](archive/fixed_archive/manuscript.pdf). Its original inputs and timing runs remain available.

[Citation](CITATION.cff) · [Contributing](CONTRIBUTING.md) · [Change log](CHANGELOG.md) · [Code license](LICENSE)
