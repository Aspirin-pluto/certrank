# Why the rules are what they are

A short, self-contained account of the reasoning the code implements. Section,
theorem and figure numbers refer to [the fixed-archive manuscript](../archive/fixed_archive/manuscript.pdf), which carries
the full proofs. `code/certrank/ticks.py` is the canonical implementation for
integer inputs.

## 1. A log entry is an interval

For instance `i` and solver configuration `s`, the true time is `t_i^s` in
`[0, H]`, clipped at the horizon. A completed run gives `[t_i^s, t_i^s]`; a
run interrupted at its cap `c_i^s` gives `[c_i^s, H]`. Including the lower
endpoint is a conservative convention for reported precision, and at zero
tolerance the strict comparisons inherit it. An archive is the Cartesian
product of these closed intervals, and a completion is any point of that box.
This is a feasibility assumption: no probability distribution is assumed and
every joint choice of endpoints is allowed. Additional constraints, for
example correlated timings of replicated runs, can invalidate completeness of
the rule below.

At budget `h` let `r(t, h) = min(t, h)` and

```
D(h; t) = (1/n) * sum_i [ r(t_i^B, h) - r(t_i^A, h) ].
```

Positive values favour `A`. For a tolerance `eps >= 0`, a completion supports
an `A` win if `D(h) > eps` at every budget in `[a, H]`, a `B` win if
`D(h) < -eps` at every budget, and a reversal if there are budgets `p, q`
with `D(p) > eps` and `D(q) < -eps` (no order is imposed on `p, q`). A
certificate for an assertion requires it to hold for *every* completion;
otherwise the result is `?`. A fully observed curve that touches zero and
stays nonnegative at `eps = 0` is therefore `?` as well (Section 3).

A query to a non-point record replaces its interval by its value under the
fixed completion. The archive after querying a set `S` is written
`A[S; t]`. Queries are counted, and separately billed in original cap-seconds
`c`; the same run may also be charged by simulated restart time (`t >= c`) or
by an ideal resume time (`t - c`). These four quantities answer different
questions and are kept apart throughout (Sections 3 and 6.3).

## 2. Two extremal completions settle every budget

Give `A` its slowest time and `B` its fastest on every row: this defines `L`.
Interchanging fast and slow defines `U`:

```
L(h) = D(h; u^A, l^B),        U(h) = D(h; l^A, u^B).
```

Each term is monotone in its own time with opposite signs for the two
solvers, so `L(h) <= D(h; t) <= U(h)` for every completion. Both extremes are
attained by fixed completions simultaneously for all budgets: the budget at
which a bound is evaluated does not change which completion attains it.
Even when the definition allows the witness budgets to depend on the
completion, the same pair `p, q` serves all completions.

Let `F` contain `a`, `H` and every record endpoint in `[a, H]`. There are at
most `4n + 2` distinct points; after every record is revealed one can add all
realised times and use at most `6n + 2` points. Both envelopes are affine
between consecutive points of `F`, because the only kink of `min(t, h)` is at
`h = t` (an interior completion can have additional kinks, so `F` need not
suffice to reconstruct its curve). Therefore the signs over the whole window
are decided on `F`:

- `min_F L > eps`: every completion wins for `A`;
- `max_F U < -eps`: every completion wins for `B`;
- `max_F L > eps` and `min_F U < -eps`: every completion reverses, with
  witnesses `p = argmax_F L` and `q = argmin_F U`;
- otherwise: `?`.

This is Theorem 2 (Section 4, Algorithm 1): the rule is exact for every
product archive and runs in `O(n log n)` time and `O(n)` space, using sorting
and prefix sums or a linear merge. It checks both classes of assertions
uniformly and does not need the completion probabilities or the
efficiency of future solver runs. Proposition 1 makes the same extremal
completions available to the fixed-budget PAR-2 and solved-count scores; only
the capped-mean score varies continuously with the budget.

## 3. Sharp thresholds in the two-cap archive

Suppose `B` is fully observed to `H`, all uncertainty lies in `m` records of
`A` with the same interval `[c, H]`, all other `A` times are at most `c`, and
`a < c < H`, `eps = 0`, `L > 0` on `[a, c]`, `L(H) < 0 < U(H)`. There are two
strict outcomes to aim for: a uniform `A` win, or a reversal with a positive
witness at `c` and a negative one at `H`. Let `b_P` be the smallest number of
queries that could certify assertion `P` for some possible answers.

```
b_A = floor( -n L(H) / (H - c) ) + 1,
b_R = floor(  n U(H) / (H - c) ) + 1.
```

Each query answer `c` raises `nL(H)` by at most `H - c`; the favourable
answers restore a concave lower envelope whose minimum lies at an endpoint,
and the same holds for answers `H` and the upper envelope. The two thresholds
satisfy `b_A + b_R` in `{m + 1, m + 2}` since `n(U(H) - L(H)) = m(H - c)`.
This is Theorem 3 (Section 5.1). The audit applies it to the 38 open pairs in
2022: the thresholds range from 3 to 41 queries for a cloud win and from 139
to 177 for a reversal, and sum to 180 for every pair.

Corollary 4 (exact shared frontier under separation) applies the same
construction when records are shared across comparisons. The 38 open pairs
share the same 179 unfinished `paracooba` records and their thresholds satisfy
`max b_A = 41 < 139 = min b_R`, so the corollary gives a frontier that is
exact at every query count: ten fast answers settle 3 comparisons, twenty
settle 10 and thirty settle 27; 41 fast answers certify the wins, while at
least 177 slow answers are needed to obtain all reversals. The envelope at
the end-point budgets is checked for all 180 query counts in the appendix.

Without that separation, Proposition 8 gives matching lower and upper
bounds on the number of decidable comparisons. Let
`N_A(k) = #{j : b_{A,j} <= k}` and `N_R(k) = #{j : b_{R,j} <= k}`.
Answering `v` shared queries at `c` and `k - v` at `H` certifies all pairs
with `b_{A,j} <= v` as `A` wins and all pairs with `b_{R,j} <= k - v` as
reversals, giving `N_A(v) + N_R(k - v)`; maximising over `v` gives the lower
bound. A decided pair must pass either test, so it needs `k >= b_{A,j}` or
`k >= b_{R,j}`, giving the upper bound
`U(k) = #{j : b_{A,j} <= k or b_{R,j} <= k}`. Under threshold separation
both bounds equal `N_A(k)`. `experiments/shared_bounds.py` checks both
bounds, the mixed-answer construction and the separated case on small shared
panels, and checks the 38-pair separated frontier from the released tables
(`python run.py bounds`).

## 4. Offline certificates: union bounds, hardness and a DP

Revealing a record replaces its interval by a point. Let `F+` add all realised
times in the window to `F`; this one set works for every revealed subset.
Revealing record `j` raises `nL` by `x_j` and lowers `nU` by `y_j`; the gains
are nonnegative, additive across records, and sum to the observable width
contribution `d(l_j, u_j)`. The split between the two sides is hidden.

For a uniform win, a minimum set can be taken as a prefix on each list of
records ordered by gain (smaller `A` times dominate larger ones at every
budget; within a group of `B` records with the same cap, larger times
dominate). With `d` distinct `B` caps, `(m + 1)^(d + 1)` prefix tuples suffice,
which is polynomial for fixed `d`, including a single shared cap. A prefix
exchange can change prices, so this argument concerns unit counts.

For a reversal, let `S_L` be a minimum set making `L` exceed `eps` somewhere
and `S_U` a minimum set making `U` fall below `-eps` somewhere. At each budget
the shortest prefix of decreasing gains that clears the deficit is optimal,
so each single-witness minimum is computable in polynomial time by scanning
`F+`. Then (Proposition 5)

```
max(|S_L|, |S_U|) <= k* <= |S_L union S_U| <= 2 k*.
```

The union preserves both witnesses, and its size is at most the sum of the
minima; the factor two is attained by independently optimal sets (the example
with weights 1, 2, 3 and target 4: weight 3 solves the upper witness alone,
weight 1 the lower, while weight 2 solves both).

Finding a reversal certificate within a query limit is nevertheless hard.
Theorem 6: for binary-encoded rational inputs, deciding whether a specified
completion admits a reversal certificate with at most `K` queries is
NP-complete at zero tolerance with all uncertain intervals identical on one
side, even when the fully revealed curve reverses. The reduction is from
subset sum with an exact cardinality constraint; 173 instances of the
construction are checked against the DP and exhaustive enumeration, and the
exact search status is recorded in `long/joint_*.csv`.

For integer times there is an exact pseudo-polynomial algorithm. Use a common
tick unit for record endpoints, realised times and window endpoints. For each
ordered pair of budgets `p, q` define integer demands

```
r1 = [ floor(n*eps) + 1 - n L(p) ]_+,
r2 = [ floor(n*eps) + 1 + n U(q) ]_+,
```

where `[z]_+ = max(0, z)`. A dynamic programme over the records stores the
minimum cost at each pair of attained gains, clipped at `(r1, r2)`: keep the
old state or add `(x_j(p), y_j(q))` and the record's cost. Two layers suffice.
Minimising over `p, q` gives the exact minimum, which uses at most
`6n + 2` endpoints (Section 5.2, Section 5.3). The time bound is polynomial
in the number of endpoints, records and the two demands; unit or nonnegative
integer prices are supported, and microsecond grids can make the table large.

On the 400-row main-track panels, 909 reversals are found on the first mask;
the union of the two one-sided witness sets uses 235,546 records against
229,485 for the joint optimum (+2.64%). The exact branch-and-bound search
solves all 909 (median 49.7 ms, p95 315.2 ms, peak RSS 136.1 MiB), and the
scaling table compares the DP with the search across 21 cells (Section 6.1,
Appendix B).

## 5. Searching without the completion

The offline minimum is not the cost of finding a certificate. On a family of
`N` equal-price uncertain records with `k* = 1` (one known row `(2, 1.5)`, `N`
rows with `A = 2`, `B in [2, 3]`, one exceptional `B = 3`), no decision is
possible until the exceptional record is revealed: a deterministic adaptive
policy needs `N` queries in the worst case, and the optimal worst-case
expected cost of a randomised policy is `(N + 1) / 2` (Proposition 7,
Section 5.4).

Appendix A gives a family with a growing optimum: `m` known rows `(1, 2)` and
`m + N` hidden rows (both sides in `[10, 100]`, all hidden `A = 30`, exactly
`m` hidden `B = 20`, the rest 100). With `q = floor(m / 10) + 1`, the optimum
is `k* = m + N + q`, the deterministic worst case is `m + 2N + q`, and the
deterministic ratio tends to two; at `m = 4, N = 256` it is
`517 / 261 = 1.98084`. The expected position of the `q`-th short entry gives
the random-order expected cost. Discovery cost and certificate size therefore
must not be conflated (Figure 6).

## 6. Prices and the accounting

A query is billed its original cap in cap-seconds, an observable quantity
known before the run. Simulated restart time under a replay of the same
trajectory is `t >= c`; an ideal checkpoint resume takes `t - c`; the
process time of a new run is measured in the live arms. None of these is a
wall-clock forecast, and cap-seconds do not convert parallel resources into
core-seconds. The paper reports all four quantities, because the ordering
that minimises query counts need not minimise the bill. On the selected
comparisons, the 2022 cap order costs 55,408 s of simulated restart time
against 53,809 s for round-robin, while the cap bill is 361 s against 415 s.
Deduplicating records shared across comparisons on the fixed panel removes
the bill advantage (`-0.085%`); on separate payments the 2023 bill reduction
is 3.79% [3.33, 4.28].

The live experiments add observed process behaviour: in 1,208 paused records,
127 were resumed for validation only (10.5% of records, 4.8% of active
resume time); queried resumes took 310.10 s against 403.04 s for fresh
restarts, and 10 of the 1,208 fresh measurements fell below the original
lower bound. The repeated-measurement study (5,160 observations on one host)
compares point and interval substitution: the calibrated band removes
spurious strict claims but abstains more often; the counts are in Table 8.
A second-host replication of both panels and a one-worker repeat of the
extended panel are archived in `windows_replication/` and described in
Appendix D; they change many strict labels. The separation between point and
band replacement persists, but the band is an empirical guard rather than a
guarantee: in the single-worker Windows run it made four unsupported claims
among 401 block-grid claims.
The short-run study (120 runs at 180–300 variables, 45 s ceiling) and the
twelve fresh 120-second runs are timing observations; they say nothing about
a competition-scale speed-up.

## 7. Scope of the audit

The released-table audit compares recorded configurations under their own
caps (`[30, 5000]`, tolerance 0): 229 cloud wins, no main-track wins, one
reversal and 38 open pairs. The window and tolerance are choices, not facts:
`[1, 5000]` yields 235 reversals, while `[45, 5000]` or tolerance 0.1 leaves
229 wins and 39 open pairs; discarding timeout lower bounds leaves only 3
uniform cloud wins and 265 open pairs. Penalty entries are read as unresolved
through the track limits, conditional on the absence of unreported early
failures; the cloud and main configurations differ in hardware as well as
engine. The main-track evidence is the 2,177 within-year pairs of the
2022–2024 releases; 909 reversals appear on the 400-row panels between 30 and
5,000 seconds, and the censoring masks in Section 6.1 are constructed from
these complete panels. Adding the 45 ranked 2021 main solvers gives 3,167
unordered pairs; over the continuous window the mean, PAR-2 and solved-count
scores reverse 1,187, 1,397 and 1,669 pairs, and a fixed budget uses the common
one-sided envelopes of Proposition 1. On the ranked 2021 cloud–main tables
(6 × 45 = 270 comparisons) treating `memout` as unknown gives 159 cloud wins,
no reversal and 111 open in [30, 5000]; charging it at the 1,000-second cap
gives 159 wins, 43 reversals and 68 open. On the window [30, 1,000] the same
conventions give 227/0/43 and 227/43/0; at the fixed 1,000-second budget they
give 267/0/0/3 and 267/3/0/0 (A/B/reversal/undecided), and at 5,000 seconds
both conventions give 186/0/0/84. The HC-inclusive 7 × 46 = 322 totals are
208/0/114 and 208/44/70. The online band is an empirical guard: its
coverage on finite updates ranges from 65.8% to 90.0%, and the report in
Appendix D treats it as descriptive rather than a 95% confidence band. The
query experiments hide values from complete main-track tables, so every answer
is known, and the timing runs use fresh processes and never claim to disclose
an original latent time. The `windows_replication/` archive is a second-host
timing replication under the same driver; it compares machine plus load and
scheduling, not a causal effect. Results concern the fixed panel and the stated
window only.
