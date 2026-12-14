# Why the rules are what they are

A short, self-contained account of the reasoning the code implements. Section,
theorem and figure numbers refer to `sat2027/manuscript.pdf`, which carries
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
stays nonnegative at `eps = 0` is therefore `?` as well.

A query to a non-point record replaces its interval by its value under the
fixed completion. The archive after querying a set `S` is written
`A[S; t]`. Queries are counted, and separately billed their original cap
`c`; the same run may also be charged by restart time or by an ideal resume
time `t - c`. These three quantities answer different questions (Section 3).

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

Let `F` contain `a`, `H` and every record endpoint in `[a, H]`. There are at
most `4n + 2` distinct points. Both envelopes are affine between consecutive
points of `F`, because the only kink of `min(t, h)` is at `h = t`
(an interior completion can have additional kinks, so `F` need not suffice to
reconstruct its curve). Therefore the signs over the whole window are decided
on `F`:

- `min_F L > eps`: every completion wins for `A`;
- `max_F U < -eps`: every completion wins for `B`;
- `max_F L > eps` and `min_F U < -eps`: every completion reverses, with
  witnesses `p = argmax_F L` and `q = argmin_F U`;
- otherwise: `?`.

The same two budgets `p, q` serve every completion because `L` and `U` bound
`D` at every budget. This is Theorem 4.2: the rule is exact for every product
archive and runs in `O(n log n)` time (sorting the four endpoint lists; prefix
sums give each capped sum in logarithmic time, or a linear merge scan).

## 3. Sharp thresholds in the two-cap archive

Suppose `B` is fully observed to `H`, all uncertainty lies in `m` records of
`A` with the same interval `[c, H]`, all other `A` times are at most `c`, and
`a < c < H`, `eps = 0`, `L > 0` on `[a, c]`, `L(H) < 0 < U(H)`. There are two
strict outcomes to aim for: a uniform `A` win, or a reversal (positive witness
at `c`, negative at `H`). Let `b_P` be the smallest number of queries that
could certify assertion `P` for some possible answers.

```
b_A   = floor( -n L(H) / (H - c) ) + 1,
b_Rev = floor(  n U(H) / (H - c) ) + 1.
```

Each query answer `c` raises `nL(H)` by at most `H - c`; those favourable
answers restore a concave lower envelope whose minimum lies at an endpoint,
and the same holds for answers `H` and the upper envelope. The two thresholds
satisfy `b_A + b_Rev` in `{m + 1, m + 2}` since `n(U(H) - L(H)) = m(H - c)`.
This is Theorem 5.2 (Section 5.1); the audit applies it to the 38 open pairs,
whose thresholds range from 3 to 41 and from 139 to 177, and sum to 180.

## 4. Offline certificates: union bounds, hardness and a DP

Revealing a record replaces its interval by a point. Let `F+` add all realised
times in the window to `F`; this one set of at most `6n + 2` points works for
every revealed subset. Revealing record `j` raises `nL` by `x_j` and lowers
`nU` by `y_j`; the gains are nonnegative, additive across records, and sum to
the observable width contribution `d(l_j, u_j)`. The split between the two
sides is hidden.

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
`F+`. Then (Proposition 5.5)

```
max(|S_L|, |S_U|) <= k* <= |S_L union S_U| <= 2 k*.
```

The union preserves both witnesses, and its size is at most the sum of the
minima; the factor two is attained by independently optimal sets (the example
with weights 1, 2, 3 and target 4: weight 3 solves the upper witness alone,
weight 1 the lower, while weight 2 solves both).

Finding a reversal certificate within a query limit is nevertheless hard.
Theorem 5.8: for binary-encoded rational inputs, deciding whether a specified
completion admits a reversal certificate with at most `K` queries is
NP-complete at zero tolerance with all uncertain intervals identical on one
side, even when the fully revealed curve reverses. The reduction is from
subset sum with an exact cardinality constraint; 173 instances of the
construction are checked in the appendix against the DP and exhaustive
enumeration.

For integer times there is an exact pseudo-polynomial algorithm. Use a common
tick unit for record endpoints, realised times and window endpoints. For each
ordered pair of budgets `p, q in F+` define integer demands

```
r1 = [ floor(n*eps) + 1 - n L(p) ]_+,
r2 = [ floor(n*eps) + 1 + n U(q) ]_+,
```

where `[z]_+ = max(0, z)`. A dynamic programme over the records stores the
minimum cost at each pair of attained gains, clipped at `(r1, r2)`: keep the
old state or add `(x_j(p), y_j(q))` and the record's cost. Two layers suffice.
Minimising over `p, q` gives the exact minimum. The time bound is
`O(|F+|^2 (m + 1) (r1 + 1) (r2 + 1))` after tabulating gains; it works for
unit or nonnegative integer prices, and microsecond grids can make the table
impractical.

## 5. Searching without the completion

The offline minimum is not the cost of finding a certificate. On a family of
`N` equal-price uncertain records with `k* = 1` (one known row `(2, 1.5)`, `N`
rows with `A = 2`, `B in [2, 3]`, one exceptional `B = 3`), no decision is
possible until the exceptional record is revealed: a deterministic adaptive
policy needs `N` queries in the worst case, and the optimal worst-case
expected cost of a randomised policy is `(N + 1) / 2` (Proposition 5.11).

Appendix A gives a family with a growing optimum: `m` known rows `(1, 2)` and
`m + N` hidden rows (both sides in `[10, 100]`, all hidden `A = 30`, exactly
`m` hidden `B = 20`, the rest 100). With `q = floor(m / 10) + 1`, the optimum
is `k* = m + N + q`, the deterministic worst case is `m + 2N + q`, and the
deterministic ratio tends to two; at `m = 4, N = 256` it is
`517 / 261 = 1.98084`. Discovery cost and certificate size therefore must not
be conflated.

## 6. Prices and the accounting

A query is billed its original cap in cap-seconds, an observable quantity
known before the run. Restart time under a replay of the same trajectory is
`t >= c`; an ideal checkpoint resume takes `t - c`. None of these is a
wall-clock forecast, and cap-seconds do not convert parallel resources into
core-seconds. The paper reports all three ledgers, because the ordering that
minimises query counts need not minimise the bill: in 2022 the cap order cost
55,408 s of simulated restart time against 53,809 s for round-robin on the
selected pairs, and deduplicating records shared across comparisons on the
fixed panel removes the bill advantage (`-0.085%`). The 120-run short study
and the twelve fresh 120-second runs are timing observations; they say
nothing about a competition-scale speed-up.

## 7. Scope of the audit

The released-table audit compares recorded configurations under their own
caps (`[30, 5000]`, tolerance 0): 229 cloud wins, no main-track wins, one
reversal and 38 open pairs. The window and tolerance are choices, not
facts: `[1, 5000]` yields 235 reversals, while `[45, 5000]` or tolerance 0.1
leaves 229 wins and 39 open pairs; discarding timeout lower bounds leaves
only 3 uniform cloud wins and 265 open pairs. Penalty entries are read as
unresolved through the track limits, conditional on the absence of
unreported early failures; the cloud and main configurations differ in
hardware as well as engine. The query experiments hide values from complete
capped main-track tables, so every answer is known, and the new timing runs
use fresh processes and never claim to disclose an original latent time.
Results concern the fixed panel and the stated window only.
