# When do two early omissions settle the last record?

[Study index](../README.md) · [Raw bounds](../results/two_early.csv) · [Decision intervals](../results/two_windows.csv) · [Comparison after enumerating quotas](../results/after_split.csv) · [Test breakdown](../tables/two.tex) · [Supplementary search breakdown](FOLD.md)

At a proposed pair of time limits, a recorded solve after the checkpoint is **early** if it has finished by the first limit. We may omit h recorded times in total. The restriction in Theorem 11 is on the number of early omissions among these h. The earlier winner is A. A solve at an event is still unfinished at its left limit.

## How to run the test

With the [dependencies](../requirements.txt), a C++17 compiler and Python assertions enabled, run the following from the study root.

~~~sh
python -B run_two.py --workers 4
~~~

The driver makes a temporary copy. It runs an exhaustive comparison on small inputs, removes the archived results and LP directories from the working study and recomputes the four bounds from the 2025 and 2026 scores. It restores the reference files for evaluation, repeats the comparison with a full quota scan and requires byte equality for three CSV files and the [two-omission breakdown](../tables/two.tex). The [full table](../tables/search.tex) also includes the exchange-layer results from `run_fold.py`. To rebuild the archived Free and Horizon reference profiles as well, see [Reproducing](../REPRODUCING.md).

## Why the exchange matters

For fixed sites p and q, hide i and j early solves of A and B, then α and β of their remaining solves. Write e = i + β. Count d solves of A in (p,q], retaining only t ≤ H − p + ℓ if q is the event H. A solve at H and a solve just before H have different effects on the loss calculation.

If j is positive and α < d, swap a hidden early solve of B for an available one of these d solves. Both losses weakly decrease, while h and e stay fixed. Repeating leaves at most max(e,h − d) early omissions. This gives two tests for a total margin η on a Tails interval [T_h,T_{h−1}).

* Below Q_h, some list with one fewer disclosure works. Q_h is the best lead attainable with at most two early omissions.
* At or above max(Q_h,C′_h), Tails is shortest. C′_h is the count ceiling restricted to max(e,h − d) > 2. In the gap a stronger test may be needed.

[The implementation](../experiments/two_early.cpp) evaluates six choices for (i,j). For fixed h,i,j only two β values can require an interior search on the increasing part of the second lead. A scan from opposite ends finds the best attainable two-term sum. All h together cost O((m+1)²) time and O(m+1) working space **per pair of sites**. This excludes input preparation and calculation of the separate Tails profile. [The exhaustive test](../experiments/check_two.py) evaluates all hidden subsets on 284 eligible small profiles, including examples where dropping either condition in the residual cap breaks the bound.

## Reading the files

CSV i,j identify the two solver columns, independently of quota variables in the proof. All margins use total microseconds. Divide by 400,000,000 for mean seconds per instance. All domains are left-closed, right-open. A lead equal to the margin fails the strict test.

* [two_early.csv](../results/two_early.csv) gives count, two, exceptional and raw. These are C_h, Q_h, C′_h and the alternative cap without the exchange. For raw, use min(e,n_A) + min(h−e,n_B) > 2, with n_A,n_B the early group sizes. Counts at the public floor and all subsequent rows are implicit.
* [score_two.py](../experiments/score_two.py) intersects [T_h,T_{h−1}) with [P_h,I_h) and requires k_c = b = k_I. The exact optimum is used to check the answers and classify the reference switches. The chosen intervals do not depend on the exact optimum.
* [two_windows.csv](../results/two_windows.csv) has one row per nonempty intersection. The test finds a shorter list below shorter_to and proves optimality from optimal_from. These endpoints are clipped to [low,high]. Equality settles the entire interval. The reference column is the clipped exact threshold.
* [after_split.py](../experiments/after_split.py) evaluates all quota caps for i+j > 2 and combines their maximum with Q_h. The resulting endpoint is after_from. Both residual caps give valid bounds. Only the first can be evaluated directly from counts without scanning all quota splits.

The share of the whole domain is the mean over pairs of interval length divided by that pair's joint-domain length. The share resolved within the selected intervals divides the sum of normalised resolved lengths by the sum of normalised interval lengths. Partial resolutions contribute to this second quantity.

| Protocol | Intervals | No exchange | Complete with exchange | Of these, interior switches | Complete after quota scan | Width resolved with exchange |
|---|---:|---:|---:|---:|---:|---:|
| Horizon | 616 | 9 | 343 | 127 | 371 | 74.807% |
| Free | 712 | 13 | 414 | 147 | 426 | 75.575% |

The intervals occupy 0.214% and 0.142% of the respective joint domains on average. No interval contains the one-second margin. Multiple intervals come from the same pair. These are measurements on the same 2025–2026 logs as Section 6.2.

## Three checks on the 2026 data

1. Free, columns 9 and 10, h = 47. The loss sum for ranks 7 and 8 is 198.60 s. Q is 541.42 s and C′ is 494.61 s in total seconds. The minimum increases from 257 to 258 exactly at 1.35355 s per instance. Run <code>python -B verify_switch.py</code> for the [independent check](../verify_switch.py).
2. Horizon, columns 6 and 14, h = 42. Q reaches the true ceiling at 2.02815 s per instance. The count cap alone leaves the upper endpoint open. The full quota scan closes it. Run <code>python -B experiments/check_equal_length.py</code> to verify all 6,216 pairs of early solves.
3. Horizon, columns 15 and 18, h = 78. Q = 723,040,000 falls below the path value 723,180,078 in total microseconds. Both residual tests leave the exact switch 723,200,000 inside the open interval ending at 723,290,039. An exact attainable-sum test remains necessary for this method.
