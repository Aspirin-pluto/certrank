# Two prescribed deadlines

Use the same two scoring deadlines for every solver pair. The first is 1,000 or 2,500 seconds and the second is 5,000 seconds. Each setting covers 231 pairs in 2025 and 171 in 2026. These retrospective settings fix the two deadlines before selecting records. The data were also used in the Horizon and Free analyses.

The earlier winner A and later winner B must each lead by **strictly more than one second per instance**. PAR-2 charges time t for a success with t ≤ d and twice the deadline d otherwise. A failure costs 2d. The public information gives all solve statuses through H = 5,000 seconds and exact times through the 60-second checkpoint. A hidden success may take any time from 60,000,001 to 5,000,000,000 microseconds. A common list of additional exact times must establish both wins for every completion. The 2025 columns are sorted marginal profiles. Their row indices convey no shared instance identities.

## Matched results

Every reversing task in these settings needs evidence for both wins. At q = H, 23 solver pairs reverse at both p choices. The 72 tasks therefore involve 49 distinct pairs. Totals count records separately for each task.

| p in seconds | Year | Reversals | Late records | Exact | Tails | Reuse | Best block | Best of three | Horizon | Free |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 2025 | 26 | 10,241 | 9,359 | 9,486 | 9,484 | 9,474 | 9,401 | 7,186 | 6,529 |
| 1,000 | 2026 | 13 | 4,141 | 3,704 | 3,712 | 3,768 | 3,712 | 3,712 | 3,205 | 2,683 |
| 1,000 | Both | 39 | 14,382 | 13,063 | 13,198 | 13,252 | 13,186 | 13,113 | 10,391 | 9,212 |
| 2,500 | 2025 | 20 | 7,998 | 7,801 | 7,829 | 7,852 | 7,819 | 7,819 | 6,367 | 5,700 |
| 2,500 | 2026 | 13 | 4,149 | 3,969 | 3,995 | 3,998 | 3,991 | 3,983 | 3,553 | 2,713 |
| 2,500 | Both | 33 | 12,147 | 11,770 | 11,824 | 11,850 | 11,810 | 11,802 | 9,920 | 8,413 |

Horizon permits any earlier deadline in [30, H) while retaining the final win at H. Free permits both deadlines to vary. The last two columns compare the same solver pairs even when relaxing the deadlines changes the public status. For p = 1,000, 23 of the 39 remain joint under Horizon and 15 under Free. For p = 2,500, 26 of the 33 remain joint under Horizon and 12 under Free. Each remaining case has one public win. The exact cost exceeds Horizon in 39 of 39 and 32 of 33 tasks respectively.

| p in seconds | Tails exact | Reuse exact | Block exact | Any of three exact | One solver sufficient | Count tight | Quota and path tight |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 16/39 | 4/39 | 16/39 | 18/39 | 35/39 | 34/39 | 39/39 |
| 2,500 | 9/33 | 4/33 | 9/33 | 9/33 | 29/33 | 13/33 | 33/33 |

Tails discloses one solver completely. For the other it selects the shortest prefix by increasing late time that proves its win, then the shortest suffix that also establishes the opposite win. The best block allows any start and length on either solver and uses all disclosed records for both proofs. One solver sufficient means an optimum can hide arbitrary records of just one solver. At each p, four tasks require hiding records on both sides.

Reuse tries each win first. It discloses the largest remaining gains until the first inequality holds, credits those disclosures to the other win, then fills that deficit in descending order of remaining gain. For equal gains, prefer the larger gain at the opposite deadline, then the smaller record ID. This gives the best second-stage length among tied first prefixes. Swapping a first-stage selection for one with equal first gain and higher second gain either leaves the final set unchanged, if the replacement was selected later, or increases the second lead. The best of three takes the shortest of Tails, Reuse and the best block separately on each task. The median excess of this choice is one record at either p. The maxima are eight and three respectively.

## A second deadline one second earlier

Keep the release horizon at H and change only the scoring deadline q to 4,999 seconds. No observed success falls in (4,999, 5,000] in either edition. The same pairs reverse with the same winners and neither win is public. The failure charge falls by two seconds. A hidden success may now time out at q, raising its worst score from 5,000 to 9,998 seconds. Both changes enter the comparison. Horizon with a final win at H is a different claim with no general cost ordering relative to this setting.

| p in seconds | Joint tasks | Exact | Tails | Reuse | Best block | Best of three | Best of three exact | Exact increases from q = H |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 39 | 13,108 | 13,198 | 13,281 | 13,191 | 13,158 | 17/39 | 5 |
| 2,500 | 33 | 11,782 | 11,828 | 11,862 | 11,818 | 11,813 | 10/33 | 4 |

For p = 1,000 the five increases are 1, 7, 7, 15 and 15 records. For p = 2,500 the four increases are 1, 3, 4 and 4 records. All other exact costs are unchanged.

## Replay

Run from the study directory with NumPy and a C++17 compiler. Both commands use one worker and accept an alternative output or input directory via `--out` and `--results` respectively. The matched comparisons read the original files in the study's results directory.

~~~sh
python -B experiments/preset.py
python -B experiments/check_preset.py --csv results/preset_bounds.csv
~~~

[The search](../experiments/preset.py) uses the generic two-constraint integer solver with one row per win. At each deadline the total loss allowance is the observed winning lead minus 400,000,001 microseconds. It checks the solution directly and repeats the exclusion of one more omission with constraints and record order reversed. The same search covers the two restrictions to a single solver. The archived Horizon and Free comparisons are joined only after the searches finish.

[The independent checker](../experiments/check_preset.py) reads the two profiles again. At each deadline it substitutes H for hidden successes of the designated winner and the lower endpoint for hidden successes of its opponent, then recomputes PAR-2 from all 800 entries. It checks all seven saved lists per reversal and every baseline length. To exclude one more omission on a single solver, it tries each possible count of records solved by p. For each side of this split it sums the corresponding smallest first losses, second losses and combined losses separately. At least one allowance fails for every split in these data. For unrestricted omissions, the quota lower bound and a feasible path meet at the branch optimum on every task. The [original and reduced scans](FOLD.md) use only the two prescribed sites with the one-second margin as floor. Restricting to minimum total loss within each cell also recovers every optimum at this margin. These checks concern the listed tasks only.

- [preset.csv](../results/preset.csv) and [preset_4999.csv](../results/preset_4999.csv) contain 804 rows each. The key is year, i, j, p_s, q_s. Columns i and j use the original zero-based solver order. The two signed gaps are total PAR-2 scores of j minus i in microseconds. Divide by 400,000,000 for mean seconds. The last_second count covers successes in (4,999, 5,000]. The m field counts late successes. A and B identify the earlier and later winners of strict reversals.
- The public_p and public_q flags indicate which wins are public, and initial_signs counts them. The horizon_public and free_public fields refer to the archived protocols. A value of −1 in a winner, cost or status field marks an inapplicable claim. Costs count records disclosed. The only_A and only_B restrictions allow hidden records only on the named solver. The one_solver field is their minimum.
- [preset_witnesses.jsonl](../results/preset_witnesses.jsonl) records seven lists of omitted IDs per reversal. IDs 2r and 2r+1 denote row r of A and B respectively. Their complements among late successes are the disclosures. Each lead_us field gives the two adverse total leads in microseconds.
- [preset_bounds.csv](../results/preset_bounds.csv) covers every reversal. Count and quota are lower bounds on list length and path is an upper bound. The three tested columns count innermost cap evaluations after pruning across all omission counts in the original, reduced and minimum-total scans. Each scan uses its own incumbent. These are work counts, with no implication for elapsed time.
