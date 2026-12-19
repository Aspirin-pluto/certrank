# CertRank

**How many solve times certify a rank reversal between two SAT solvers?**

同一批题，时限一变，两个求解器的名次可能互换。已知最终成败和前 60 秒的求解时间，最少再公开多少条记录，就能让读者核实两边各赢一次？

[中文导读](rank_reversal/GUIDE.zh-CN.md) · [Reproduce the study](rank_reversal/) · [Explore the margins](rank_reversal/docs/margins.html) · [Earlier experiments](FIXED_ARCHIVE.md)

A solver can win at a short timeout and lose at a longer one. CertRank chooses two time limits and **one list of solve times**. Either win must survive every allowed value of the times left off the list.

## The last record

In the 2026 SAT Competition, two Satsuma configurations have 304 late solves on 400 instances. Require each winner to lead by more than **1.352 seconds per instance** and 257 records suffice. Raise the required lead to **1.354 seconds** and 258 become necessary. All three lower bounds and both list constructions return the same values at the two margins.

![Satsuma 9 and 10. The minimum rises from 257 to 258 at a strict mean PAR-2 margin of 1.35355 seconds. All bounds stay at 257 and both constructed lists stay at 258.](rank_reversal/docs/transition.svg)

The open circle excludes equality. The horizontal axis measures the **required lead**, distinct from the two time limits at which the solvers win. [Replay the exact boundary](rank_reversal/verify_switch.py) · [Inspect the 257-record certificate](rank_reversal/examples/Satsuma_1.352.json)

## Run one check

From the repository root, use Python 3.12. The demo runs offline with the standard library.

~~~sh
python -B rank_reversal/demo.py
~~~

It replays three certificates, reconstructs the example from the 2026 scores and checks the following results against the archived tables.

| Question | Result | Evidence |
|---|---|---|
| How much does choosing both limits jointly save? | At a one-second margin on 38 pairs, the restricted choices need **12,001** records. The minimum is **10,724**. | [Pair-level comparisons](rank_reversal/results/heldout_exact.csv) |
| How close is the simple prefix-and-suffix rule? | Tails is optimal on **35 of 38** pairs. Exact selection saves **7** additional records in total. | [List construction](rank_reversal/TAILS_PROFILE.md) |
| When can we prove a list is shortest? | The exchange path meets the quota bound on **99.83%** of the eligible margin range on average across 102 pairs. | [Coverage](rank_reversal/results/path_summary.csv) |

These comparisons use the 2025 and 2026 main tracks and a 60-second checkpoint. The 38 pairs that need both wins proved at one second are a subset of the 102 with a nonempty range. Each pair has equal weight in the coverage average.

## Find an experiment

| Study | Start here | What it measures |
|---|---|---|
| **Minimum disclosure · PAR-2** | [Experiments and data](rank_reversal/) · [Evidence map](rank_reversal/REPRODUCING.md#reading-the-evidence) | One list for two strict wins. Development on 2021–2024 and evaluation on 2025–2026. |
| Fixed archives · capped mean | [Original guide](FIXED_ARCHIVE.md) · [Implementation](code/certrank/) · [Results](results/README.md) | Which orders hold under all completions of a censored table. |
| Live measurements | [Protocol](LIVE.md) · [Long runs](longrun/) · [Windows replication](windows_replication/) | Observed pause, resume and restart costs on specific hosts. |

The earlier [manuscript](sat2027/) describes the fixed-archive study. Its experiments, assumptions and totals are documented separately.

[Software citation](CITATION.cff) · [Changes](CHANGELOG.md) · [MIT license](LICENSE) · [Competition data and sources](rank_reversal/MARGINS.md)
