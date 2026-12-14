# Why the rules are what they are

A short, self-contained account of the reasoning the code implements. Section and theorem numbers
refer to `sat2027/manuscript.pdf`, which carries the full proofs.

## 1. What one log entry says

For instance *i* and solver X, the published table gives either the exact runtime, or a cutoff *c*
together with "did not finish within *c*". In the second case the true runtime is some point of
[*c*, *H*], where *H* is the horizon of the table. Every censored record is therefore a one-sided
interval, and a log is a box: each censored coordinate ranges independently over its interval.

## 2. The mean capped runtime is linear on that box

At budget *h* the quantity compared is

```
M_X(h) = (1/n) * sum_i min(t_i^X, h).
```

Fix *h*. Each `min(t, h)` is nondecreasing and 1-Lipschitz in *t*, and is linear in *t* on
`t <= h` while constant on `t >= h`. The difference `D(h) = M_A(h) - M_B(h)` is a sum of such terms
with coefficients `+1/n` and `-1/n`; it is linear in the vector of censored runtimes, so its minimum
and maximum over the box are attained at vertices. Two passes over the records give the exact
envelopes `L(h) <= D(h) <= U(h)`:

- one pass with every A-record at its lower end and every B-record at its upper end gives `L`;
- one pass with the roles swapped gives `U`.

No sampling, no distributional assumption, and no interval arithmetic is involved: the bounds are
the extremes of the whole family of logs consistent with the published one.

## 3. Finitely many budgets to check

`min(t, h)` changes slope only at `h = t`. The data values, the lower ends of the caps, and the
horizon therefore cut `[a, H]` into finitely many pieces — at most `4n + 2` candidate budgets in the
count of the manuscript — and on each piece both envelopes are linear. Checking the pieces decides
the sign over the whole interval.

## 4. The four states

Given *h*, only three things can happen:

- `L(h) > 0`: A is faster at *h* whatever the missing runs would have been — **A wins**;
- `U(h) < 0`: likewise for B;
- `L(h) <= 0 <= U(h)`: the log does not decide, and one completion puts A ahead while another puts
  B ahead — **undecided**.

A **reversal** is the case in which A wins at some budget and B wins at another. Reversal is a
statement about two budgets at once, which is why it needs no single budget to be decided and why
the minimum re-verification bracket for it is wider than for a one-sided verdict.

## 5. Where `k*` comes from

Re-running a censored record replaces its interval by a point, which removes one degree of freedom
from the box. To make `L(h) > 0` hold at every budget:

- every record whose interval reaches above the crossing budget must be re-run (they are the ones
  that can still drag A's envelope down or B's up) — the *m* forced records;
- each such record enters both bounds, so eliminating its two completions costs two records in the
  count — the *2N* term;
- a further *q* records are needed to pin down the maximum of the ambiguity, which gives the
  `k* = m + 2N + q` of the manuscript.

The exactness of that count holds for a shared cap; with heterogeneous caps the argument yields a
bracket, because the record that must be bought to raise the lower end is not the record that must
be bought to lower the upper end. The two passes of `certrank.cover` compute both ends.

## 6. Why a price is needed at all

Every record bought costs its own cap in cap-seconds. A strategy that ignores cost and greedily
buys records by contribution to the ambiguity can pay for many records whose cap is large. The
price model makes the cost of a record part of the objective, and the cheapest-first arm is the
consequence; the experiments report its gap against the offline minimum on the shipped archives.

## 7. Why a blind strategy cannot be optimal

A strategy that does not know in advance which records will matter must hedge: whatever record it
leaves out could be the one that decides. On the constructed family the best blind strategy costs
twice the clairvoyant optimum in the limit, and the gap is still visible at the sizes used in the
experiments (ratio 1.981 at `N = 256`). This is the sense in which the value of the log is
information, not computation: certification is cheap, knowledge of which record to buy is not.

## 8. Union bound for reversals

For a reversal, both an upper and a lower bound must be sharpened, so buying records that fix one
side leaves the other open; adding the two bounds for the two sides and intersecting them gives
`k*` for the reverse-free case and a bracket otherwise. Appendix A of the manuscript states the
result and the empirical check on 3 000 random reversal archives (88.8% exact).
