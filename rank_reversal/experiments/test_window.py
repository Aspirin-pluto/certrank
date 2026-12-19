"""Small, data-free checks. Run python -B experiments/test_window.py.

One tick is the time unit and the strict margin per instance is one.
Enumerate all disclosure sets and both sides of every integer budget.
"""
from itertools import combinations
from unittest.mock import patch
import numpy as np
import window_round as w


def exhaustive(a, b, start, c, end, peak=None):
    times = np.column_stack((a, b)).astype(np.int64)
    n = len(times)
    late = (times > c) & (times <= end)
    ids = set(np.flatnonzero(late))
    # Direct per-record PAR-2, with a strict solve test at left limits.
    # All score differences are affine between consecutive integer ticks.
    h = np.repeat(np.arange(start, end + 1), 2)[1:]
    left = np.arange(len(h)) % 2 == 1

    def bounds(chosen, budget=h, prior=left, scale=1):
        hide = late.copy()
        hide.flat[list(chosen)] = False

        def cost(fill):
            t = scale * np.where(hide, fill, times)
            return np.where(t <= (budget - prior)[:, None, None],
                            t, 2 * budget[:, None, None]).sum(axis=1)

        fast, slow = cost(c + 1), cost(end)
        return fast[:, 1] - slow[:, 0], slow[:, 1] - fast[:, 0]

    with patch.multiple(w, C=c, H=end, E=n), patch.object(w.m, "START", start):
        row = w.run((0, 0, 1, times))
        cols, events, prior, pos, neg = w.problem(times)
    assert set(cols) == ids
    assert np.array_equal(cols, np.flatnonzero(late))
    idx = 2 * (events - start) - prior.astype(int)
    assert np.array_equal(h[idx], events) and np.array_equal(left[idx], prior)
    opt = kp = kn = fixed = len(ids) + 1
    for k in range(len(ids) + 1):
        for chosen in combinations(sorted(ids), k):
            lo, hi = bounds(chosen)
            if lo.max() > n:
                kp = min(kp, k)
            if hi.min() < -n:
                kn = min(kn, k)
            if lo.max() > n and hi.min() < -n:
                opt = min(opt, k)
            if peak is not None and lo[2 * (peak - start)] > n:
                fixed = min(fixed, k)
            # Confirm both gain decompositions for every set on all retained rows.
            take = np.isin(cols, chosen)
            for signed, (base, gain, margin, ix) in [(lo, pos), (-hi, neg)]:
                assert np.array_equal(base + gain[:, take].sum(1),
                                      signed[idx[ix]] - n)
                if k == len(ids):
                    assert np.array_equal(ix, np.flatnonzero(signed[idx] > n))
                    assert np.array_equal(margin, signed[idx[ix]] - n)
    assert row[3:7] == [len(ids), int(kp > 0) + int(kn > 0), kp, kn]
    assert opt <= row[9] <= opt + 1 and row[9] <= row[8] <= row[7]
    for j, size in enumerate(row[7:10]):
        p, q, text = row[12 + 3*j:15 + 3*j]
        chosen = list(map(int, text.split()))
        assert set(chosen) <= ids and len(set(chosen)) == len(chosen) == size
        assert 801*start <= min(p, q) <= max(p, q) <= 801*end
        lo, hi = bounds(chosen, np.array([p, q]), 0, 801)
        assert lo[0] > 801*n and hi[1] < -801*n
    if peak is not None:
        m = len(ids)
        t = c + 3
        assert (kp, kn, opt, fixed) == (1, 1, 1, m)
        lo, hi = bounds([])
        e = n - 1 - 2*(m + 1)*(h - c)
        assert np.array_equal(lo, e + m*end*((h == end) & ~left))
        assert np.array_equal(hi, e + m*(2*h - c - 1)*(h - left >= c + 1))
        assert lo.max() == n - 1 and lo[-1] < 0 and hi.min() == hi[-1] == -n + 1
        one, upper = bounds(np.flatnonzero(times == t))
        assert one[2*(t - c)] == n + 6 and upper[-1] == -n - 1
        truth, _ = bounds(sorted(ids))
        assert (truth[0], truth[2*(t - c)], truth.max()) == (n - 1, n + 6, n + 4*m - 4)
        assert np.flatnonzero(truth == truth.max()).tolist() == [2*(peak - c)]
    return row, opt


def test_peak():
    for m in (4, 6, 8):
        n, c = 2*m + 3, 6*m + 10
        end = c + n - 1 + m*(c - 1)//2
        v = c + 6*m
        a = [4]*(m + 2) + [2*end, c + 3] + [v]*(m - 1)
        exhaustive(a, [c]*n, c, c, end, peak=v)


def test_window():
    # Two initially unresolved signs. Exercise branching, improvement over
    # both orders, a one-record gap, and a positive sign only at a left limit
    # among the event tests. The last cases have one or zero missing signs.
    cases = [
        ([16, 11, 9, 13], [6, 6, 24, 29], 2),
        ([14, 18, 21, 13], [26, 12, 24, 6], 2),
        ([12, 13, 13], [6, 16, 9], 2),
        ([26, 2, 4], [12, 14, 14], 1),
        ([11, 6, 3], [4, 4, 5], 0),
    ]
    for i, (a, b, missing) in enumerate(cases):
        row, opt = exhaustive(a, b, 3, 5, 30)
        assert row[4] == missing
        if i == 0:
            assert row[10] > 1 and row[8] > row[9] == opt == 6
        if i == 1:
            assert opt == 6 and row[9] == opt + 1
        if i == 2:
            assert row[18] % 801 == 800


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    test_peak()
    test_window()
    print("PASS: peak construction and exhaustive free-window checks")
