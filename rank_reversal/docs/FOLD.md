# Which omissions matter after the two-run test?

[Study index](../README.md) · [Search breakdown](../tables/search.tex) · [Per-size results](../results/fold.csv) · [Exchange layers](LAYERS.md) · [Two early omissions](TWO_EARLY.md)

At a fixed pair of sites, different sets of hidden records can give exactly the same two guaranteed leads. Theorem 12 discards redundant quota choices before searching the remaining sums. It preserves every nondominated pair of leads. This gives another way to compute the exact thresholds previously obtained with bitsets.

## From four quotas to two bounded counts

Let A win at p and B at q. For each record hidden after the checkpoint, x and y are the decreases in the two leads under the respective worst completions. Fix the numbers e and r hidden in the classes below, with e + r = h. Sort each class by y, preferring A on ties.

| Class | Members | Mark | Count among the marked records |
|---|---|---|---|
| E | A solved by p, B unfinished at p | First e | sₑ counts B with y > 0 |
| R | A unfinished at p, B solved by p | First r | tᵣ counts B |

If more than sₑ positive-y B records are hidden in E, an unmarked one can exchange places with a marked A or a marked zero-y B that is still available. The replacement costs at most as much y and at most Dₚ in x, which the removed B already costs. In R, if more than tᵣ B records are hidden, an available marked A can replace an unmarked hidden B. Its x is zero and y cannot increase. Each exchange decreases the excess by one. Each remaining choice still consists of actual records.

Every unfinished B in E with y = 0 has losses (Dₚ, 0). Append these z records to the list of solved A records, whose losses also sum to Dₚ. Their identities and multiplicities are retained. For each capacity-feasible choice of ν from 0 through sₑ and j from 0 through tᵣ, hide

* the ν cheapest positive-y unfinished B records and the r − j cheapest unfinished A records, in order of y,
* e − ν records from the augmented list and j from the solved B list, choosing their first losses jointly.

For a given ν and j the first two groups have constant x within each group, so their cheapest y suffices. Write W for the sum of x in the two variable lists. If A₀ and B₀ are the original leads and P denotes a prefix sum of y among unfinished records, maximise min(f − W, g + W) with

    f = A₀ − νDₚ
    g = B₀ − (e − ν)Dₚ − jDq − P_A(r − j) − P_B(z + ν).

The z zero terms add nothing to P_B, even if only some of those records are hidden. When sₑ = tᵣ = 0 only the augmented list remains variable. It can still have a difficult subset choice. The [layer search](LAYERS.md) pairs deletions and additions at increasing distances from a prefix or suffix. An upper bound on the attainable lead excludes deeper layers.

## Why the last timeout changes the optimisation

Theorem 12 holds at fixed p, q, e, r. For q strictly before the endpoint event, including its left limit, each positive-y unfinished B in E has y at least q. Every augmented entry has y at most p − ℓ and x at most Dₚ. Only the least feasible ν survives. In R, A solves between the limits have zero first loss and y at most q − ℓ. Use the cheapest of these first. All remaining R entries have total loss Dq. Thus every nondominated loss pair in the cell has the same total. Several allocations of that total can still matter.

At the final event a hidden success must have finished. Its largest possible cost drops from the limiting timeout penalty 2H to H. For integer d ≥ 1, use checkpoint and lower budget 1, unit ticks, p = (d + 2)² + 2, H = 2p, e = r = d. Solver A has 3d solves at d + 4, 2d at H − 1 and 4d failures. Solver B has d solves at p and 8d at H − d − 1. The observed scores agree at the left limit and the event. At the event the excess totals (d + 1)ν + j for 0 ≤ ν,j ≤ d distinguish (d + 1)² nondominated loss pairs. This counts possible totals within a cell and gives no running-time lower bound.

### Can we keep just the smallest total?

[The controlled comparison](../experiments/min_total.py) keeps all ties for the least x + y **within each cell**, balances the leads among them, then optimises over the cells. It changes 23 of 10,789 Horizon ceilings on 11 of 108 pairs and none of 11,576 Free ceilings on 102 pairs. Free permits q = H. Its observed agreement is empirical. Neither protocol changes its one-second minimum on the joint cohort. See [all ceilings](../results/min_total.csv). The gap column is exact minus restricted in total microseconds. Divide by 400,000,000 for seconds per instance in these tracks.

On 2026 entries 0 and 1, a 313-record list omits 12 of 325 late times. At the unrestricted optimum the cell has e = r = 6. Its least total loss is 67,444,679,988 microseconds. The winning quota (6,5,1,0) uses 69,225,199,988 and attains a ceiling of 16.4981750175 seconds per instance. The best restricted cell instead has e = 9 and r = 3, with quota (9,0,3,0) and ceiling 11.379725. The sites in both cases are 3426.47 from the left and 5000. The [independent check](../experiments/check_total_case.py) bounds all 2,457 cells and exhibits attaining lists. For a strict 15-second margin chosen to illustrate this gap, the shortest lengths are 317 for Tails, 314 for the restriction and 313 for the unrestricted search. At one second all three use 302.

### Why the path and interpolation are recomputed

Use unit ticks, checkpoint and lower budget 1, earliest late time 2, and horizon 10. Take A = (9, 9, failure), B = (10, 10, 10), p = 10⁻ and q = 10. The full leads are 22 and 8. With one omission, A's losses are (11, 7) and B's are (18, 0). The best smaller lead is 4. Each original quota choice fixes its loss, so the original interpolation also yields 4. Interpolating on the augmented list admits W = 16 and yields 6. No record realises that sum.

The program uses the new interpolation to screen candidates. For survivors it fixes how many of the z records were chosen, checks both extremes again and computes the within-list gcd before searching. The starting lead after these checks was below the original path on 85 Free rows. The exact answers agreed throughout. The paper's original bounds and path retain their original definitions.

## Reading the search breakdown

Here Two refers to the two early omissions of Theorem 11. The [Fixed rule Two](../FIXED.md) instead limits the number of hidden blocks.

[Theorem 11](TWO_EARLY.md) gives the columns **Two** and **Open**. **After** measures the alternative test with a complete quota scan. Open always means the intervals left by Two, so subtract Two from Intervals. One list and depth at most three are overlapping properties of that same open set.

| Protocol | Intervals | Two | After | Open | One list | Depth ≤ 3 | Max depth |
|---|---:|---:|---:|---:|---:|---:|---:|
| Horizon | 616 | 343 | 371 | 273 | 241 | 255 | 6 |
| Free | 712 | 414 | 426 | 298 | 284 | 269 | 6 |

“One list” requires sₑ = tᵣ = 0 in **every** cell (p,q,e,r) whose count cap exceeds the interval's lower endpoint. Equivalently, the largest cap from the other cells (`exceptional` in [fold.csv](../results/fold.csv)) is at most `low` in [after_split.csv](../results/after_split.csv). Join on mode, year, i, j, h. Here i and j identify solver columns. Depth is the largest layer actually paired for that h after pruning. Depth zero means bounds suffice. In both protocols the depth-six case is the same 2025 pair (13,17) at h = 52. No universal depth limit follows from these logs.

## What was counted

For the 2025 and 2026 inputs at 60 seconds, keep every omission count with a count cap above the public floor. The 10,789 Horizon and 11,576 Free thresholds all match the archived exact calculation. Multiple thresholds share a solver pair. They use the same observations as the earlier study.

| Work in the two scans | Horizon | Free |
|---|---:|---:|
| Cells above the floor | 14,733,886 | 1,121,598,004 |
| Capacity-feasible splits before pruning, original | 3,510,528,510 | 119,054,422,885 |
| Capacity-feasible splits before pruning, reduced | 16,107,852 | 1,126,261,948 |
| Innermost cap evaluations after pruning, original | 9,012,771 | 8,151,580 |
| Innermost cap evaluations after pruning, reduced | 152,858 | 117,382 |
| Subsequent checks fixing zero multiplicity | 815 | 1,871 |
| Splits reaching exact search after reduction | 782 | 1,109 |

[fold.cpp](../experiments/fold.cpp) computes the first three rows by counting feasible ranges. The next two rows count actual inner-loop visits in separate scans, each using its own best attainable lead so far. [fold.py](../experiments/fold.py) performs the additional checks, including the single case when z = 0. These counts omit site generation, sorting and other shared work.

A separate [comparison](../results/exchange_layers.csv) held the **original** candidate splits fixed across the two exact searches for all 761 Horizon and 843 Free rows with P_h < I_h. Median residual search times in three alternating single-process runs were 6.30 s for exchange layers and 1.96 s for gcd-scaled bitsets. The bitsets were faster here. These measurements exclude common preparation and file I/O. They give no end-to-end timing for the quota reduction. Layer search scales with the depth explored without allocating a vector indexed by the time span.

### Complete scans

[time_grid.py](../experiments/time_grid.py) rotates the four combinations of original or reduced scans and bitsets or layers. Each trial covers raw input, site preparation, scanning and search on a single worker. Compilation, reference validation and writing results are excluded. Four rotations on a shared Xeon 8573C gave median process CPU times of 19.30 and 20.37 seconds for original and reduced bitsets, and 27.52 and 27.96 seconds for original and reduced layers. All 16 threshold maps matched. The scan reduction did not speed up this workload. Counts of searched splits can depend on the traversal order of tied candidates.

## Reproduce

From the study root with [the replay dependencies](../REPRODUCING.md), run

~~~sh
python -B run_fold.py
python -B experiments/check_endpoint.py
python -B experiments/min_total.py --csv /tmp/min_loss.csv
cmp /tmp/min_loss.csv results/min_total.csv
python -B experiments/check_total_case.py
python -B experiments/time_grid.py
~~~

[check_fold.py](../experiments/check_fold.py) compares all nondominated lead pairs by direct enumeration on 287 small logs, covering 1,112 site pairs and 10,992 fixed-count cells. [check_layers.py](../experiments/check_layers.py) compares both searches with enumeration on 10,644 small queries and tests four scaled instances. The [driver](../run_fold.py) moves results, LP outputs and tables out of the temporary study tree before running the reduced scan. It restores the reference files for the matched study and [score_fold.py](../experiments/score_fold.py), then compares both regenerated CSV files and the supplementary search table byte for byte with the archive. For local timings run `python -B experiments/exchange_layers.py --repeat 3` in a working copy. The timing command regenerates the ordinary-split CSV. Elapsed times vary by machine.
