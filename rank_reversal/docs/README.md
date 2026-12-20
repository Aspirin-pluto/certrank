# Experiments and supporting analyses

[Study guide](../README.md) · [Paper](../../sat2027/manuscript.pdf) · [Command index](../REPRODUCING.md) · [中文导读](../GUIDE.zh-CN.md)

Run the programs in these notes from `rank_reversal/`. The CSV paths are relative to that directory.

| Where to start | What to look for |
|---|---|
| [Fixed timeouts](../FIXED.md) | Figures 1–2 and Tables 1–2. Minimum length at one second, then maximum guaranteed lead at that length. |
| [Changing timeouts](PROTOCOLS.md) | Section 6.2 and Table 3. Which reversals survive at 5,000 seconds? |
| [Horizon](ANCHORED.md) | The 102 matched pairs and the 60 requiring evidence for both wins at one second. |
| [Free](MARGINS.md) | The continuous margin profiles, checkpoint conventions and source releases. Open [margins.html](margins.html) locally to query an individual pair. |

### Hidden blocks and exchange rules

- [Deadlines and checkpoints](PRESET.md) · [Block counts at the minimum cost](THREE_BLOCKS.md) · [Exchange from Split at the Tails budget](SWAP_BUDGET.md)
- [Tails thresholds](TAILS_PROFILE.md) · [Separate wins and shared lists](REUSE.md) · [Count intervals](INTERVALS.md) · [Linear relaxation](LP.md)

### Searching the remaining cases

- [Two early omissions](TWO_EARLY.md) · [Reducing the quotas](FOLD.md) · [Exchange depth](LAYERS.md) · [Minimum total loss on 2021–24](MIN_TOTAL_DEV.md)

### Additional comparisons

- [Budget grid](GRID.md) · [Cloud correction](CLOUD.md) · [Disclosure models](DISCLOSURE.md)
