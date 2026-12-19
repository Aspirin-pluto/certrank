# CertRank

[中文导读](rank_reversal/GUIDE.zh-CN.md) · [Reproduction guide](rank_reversal/) · [Data sources](rank_reversal/MARGINS.md#published-data) · [Tests](https://github.com/Aspirin-pluto/certrank/actions/workflows/test.yml)

Two SAT solvers can trade places when the time limit changes. CertRank finds the shortest list of solve times that proves both wins.

同一批题，换个时限，两个 SAT 求解器的排名就可能反转。最少还要公开多少条记录，才能让读者独立核实两次胜负？

The reader knows which runs eventually succeeded and the exact times of those solved within 60 seconds. Each undisclosed success may fall anywhere from the next clock tick through 5,000 seconds, independently of the others. A certificate specifies two time limits and **one list of additional times**. Each solver must win at its own limit even if every unlisted time takes the least favourable value for that win.

## A seven-record gap across 38 pairs

We found 38 pairs on the 2025 and 2026 SAT Competition main tracks where each solver could win by more than one second per instance and both wins required additional records. Each comparison covers 400 instances. PAR-2 charges the solve time for a success and twice the chosen time limit for a timeout. The lower mean wins.

| Choice of time limits and records | Records disclosed across 38 pairs | Pairs at the minimum |
|---|---:|---:|
| Better of Peak and Separate, chosen per pair | 12,001 | 8 |
| Tails | 10,731 | 35 |
| Joint optimum | 10,724 | 38 |

Peak fixes each win at its largest lead. Separate picks limits where each win on its own needs the fewest records. Both then minimise the shared list. Tails discloses all late times of one solver and a prefix and suffix of the other solver's sorted late times.

**Tails requires seven extra records** across the 38 pairs. The three gaps are five, one and one. Tails is optimal for 35 pairs at one second. A different required lead makes it suboptimal for 23 of those 35 pairs. [Pair results](rank_reversal/results/heldout_exact.csv) · [Margin profiles](rank_reversal/results/tails_summary.csv)

## Where one record matters

For Satsuma configurations 9 and 10 in 2026, the minimum changes at a required mean lead of **1.35355 seconds per instance**. Throughout the interval in the figure, the count, rounded LP and quota lower bounds stay at 257. Both Tails and the exchange path produce 258 records. At the threshold itself, a 257-record list can no longer guarantee a strictly larger lead.

![Minimum disclosures for Satsuma 9 and 10. The minimum is 257 at 1.352 s and 258 at and above 1.35355 s within the plotted range.](rank_reversal/docs/transition.svg)

[Verify the boundary from the scores](rank_reversal/verify_switch.py) · [Inspect the 257-record list](rank_reversal/examples/Satsuma_1.352.json)

In all, 102 pairs have a range of leads at which both wins are possible and both need evidence. The exchange path matches the quota lower bound over **99.83%** of that range on average. A match proves the list is shortest. Each pair contributes its own covered fraction with equal weight. [Coverage by year](rank_reversal/results/decision_rates.csv)

## Reproduce the results

Run the offline demo from the repository root with Python 3.12. It checks three certificates, reconstructs the Satsuma boundary from the corrected scores and checks the summaries against the archived tables.

```sh
python -B rank_reversal/demo.py
```

For the full PAR-2 calculation, follow the [build instructions](rank_reversal/README.md#rebuild-the-results). The [offline explorer](rank_reversal/docs/margins.html) is a self-contained Chinese-language HTML file. On GitHub, select **Download raw file** and open the saved file in a browser.

The earlier [fixed-archive study](FIXED_ARCHIVE.md) covers capped means and [pause/resume measurements](LIVE.md). The [manuscript in this repository](sat2027/) belongs to that study.

[Citation](CITATION.cff) · [Contributing](CONTRIBUTING.md) · [Change log](CHANGELOG.md) · [License](LICENSE)
