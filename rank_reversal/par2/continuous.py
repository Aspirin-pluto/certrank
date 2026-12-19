"""Joint disclosure when both actual budgets must be individually cheapest."""

import argparse
import csv
import json
import os
import subprocess
import tempfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import par2_exact as ex

ROOT = Path(__file__).resolve().parents[1]
S, H, N = 10**6, 5 * 10**9, 400
D = 2 * N + 1


def solve(x, y, base):
    # The rows at clipping boundaries are scaled by at most 800.
    x, y = (np.ascontiguousarray(t, dtype=np.int64) for t in (x, y))
    m = x.shape[1] - 1
    assert 0 <= m <= 800 and y.shape[1] == m + 1 and -1 <= base <= m
    for a in (x, y):
        assert 0 < len(a) <= 3210 and a.min() >= 0
        assert a[:, 0].max() <= 2 * H * N * (D - 1) and a[:, 1:].max() <= 2 * H * (
            D - 1
        )
    ids = np.full(m, -1, dtype=np.int64)
    meta = np.zeros(5, dtype=np.int64)
    q = ex.lib.solve(
        m,
        base,
        x.ctypes.data,
        len(x),
        y.ctypes.data,
        len(y),
        ids.ctypes.data,
        meta.ctypes.data,
    )
    if q < 0:
        raise RuntimeError("Unfinished integer search")
    if meta[0] != -1:
        ids = ids[:q]
        assert len(set(ids)) == q and (ids >= 0).all() and (ids < m).all()
        for row in [x[meta[0]], y[meta[1]]]:
            assert row[1 + ids].sum() <= row[0]
    else:
        assert q == base
        ids = None
    return q, ids, meta


def domain(knots, truth, l, u, t, ind, side, old):
    # Non-strict threshold column. For each interval the losses are affine,
    # ordered by status and by the true time inside each status class.
    h = np.r_[knots, knots[1:]]
    left = np.arange(len(h)) >= len(knots)
    g = truth[1 - side] - truth[side] - N * S

    def score(a):
        v = a.ravel()[ind][None, :]
        return np.where(v <= h[:, None] - left[:, None], v, 2 * h[:, None])

    actual = score(t)
    costs = np.where((ind % 2) == side, score(u) - actual, actual - score(l))
    orders = np.sort(costs, axis=1)
    q = int((orders.cumsum(1) < g[:, None]).sum(1).max())
    k = len(ind) - q
    assert 0 < k <= len(ind)
    margin = g - orders[:, :q].sum(1)
    mat = np.column_stack((g, costs))
    # Exact endpoint order used by the fixed-site comparison.
    p = np.flatnonzero(margin > 0)
    p = p[np.argsort(2 * h[p] - left[p])]
    fixed = mat[p].copy()
    fixed[:, 0] -= 1
    previous, locations, _ = old
    keep = (np.sort(previous[:, 1:], axis=1).cumsum(1) <= previous[:, 0, None]).sum(
        1
    ) == q
    assert np.array_equal(fixed, previous[keep])
    assert np.array_equal(np.column_stack((h[p], left[p])), locations[keep])
    locs = [(int(h[i]), 1, -int(left[i])) for i in p]
    # Restrict each event interval to the strict half-line margin > 0.
    # An excluded boundary is used only as the limit from the allowed side.
    leftrows = np.arange(len(knots) - 1)
    rightrows = leftrows + len(knots)
    cross = (margin[leftrows] > 0) != (margin[rightrows] > 0)
    ii, jj = leftrows[cross], rightrows[cross]
    width = knots[ii + 1] - knots[ii]
    diff = mat[jj] - mat[ii]
    assert (diff % width[:, None] == 0).all()
    assert ((margin[jj] - margin[ii]) % width == 0).all()
    slope = (margin[jj] - margin[ii]) // width
    sign = np.sign(slope)
    den = np.abs(slope)
    assert (den > 0).all() and (den < D).all()
    offset = -sign * margin[ii]
    num = den * knots[ii] + offset
    assert (num >= den * knots[ii]).all() and (num <= den * knots[ii + 1]).all()
    assert ((num * D + sign) > den * D * knots[ii]).all()
    assert ((num * D + sign) < den * D * knots[ii + 1]).all()
    boundary = mat[ii] * den[:, None] + (diff // width[:, None]) * offset[:, None]
    assert (np.sort(boundary[:, 1:], axis=1)[:, :q].sum(1) == boundary[:, 0]).all()
    # Verify every clipped endpoint by actual PAR-2 at a rational budget
    # just inside the individually admissible half-interval.
    hd = (num * D + sign)[:, None, None]
    default_den = (den * D)[:, None, None]

    def direct_cost(a):
        v = a[None, :, :] * default_den
        return np.where(v <= hd, v, 2 * hd)

    exact = direct_cost(t)
    low = direct_cost(l)
    high = direct_cost(u)
    direct_loss = np.where(
        np.arange(2)[None, None, :] == side, high - exact, exact - low
    )
    gross = exact[:, :, 1 - side].sum(1) - exact[:, :, side].sum(1) - N * S * (den * D)
    actual_rows = np.column_stack(
        (gross, direct_loss.reshape((len(ii), 2 * N))[:, ind])
    )
    assert np.array_equal(
        actual_rows, boundary * D + sign[:, None] * (diff // width[:, None])
    )
    sorted_loss = np.sort(actual_rows[:, 1:], axis=1)
    assert (sorted_loss[:, :q].sum(1) < gross).all()
    assert (sorted_loss[:, : q + 1].sum(1) >= gross).all()
    # A nonpositive true margin at this limit precludes a strict joint
    # lead there. The opposite endpoint covers any strict interior lead.
    valid = boundary[:, 0] > 0
    boundary = boundary[valid]
    boundary[:, 0] -= 1
    locs.extend(
        (int(a), int(b), int(c)) for a, b, c in zip(num[valid], den[valid], sign[valid])
    )
    return np.vstack((fixed, boundary)), locs, k, len(p)


def direct(l, u, t, ind, disclosed, site, side, k):
    num, den, direction = site
    h = num * D + direction
    d = den * D
    assert ex.START * d <= h <= H * d

    def score(arr):
        x = arr * d
        return np.where(x <= h, x, 2 * h)

    lower, upper, actual = map(score, (l, u, t))
    base = int(lower[:, 1 - side].sum() - upper[:, side].sum())
    gains = np.where(
        (ind % 2) == side, (upper - actual).ravel()[ind], (actual - lower).ravel()[ind]
    )
    top = np.sort(gains)[::-1]
    assert base + int(top[: k - 1].sum()) <= N * S * d < base + int(top[:k].sum())
    low = lower.copy()
    high = upper.copy()
    for idx in disclosed:
        r, c = divmod(idx, 2)
        low[r, c] = high[r, c] = actual[r, c]
    signed = int(low[:, 1 - side].sum() - high[:, side].sum())
    assert signed > N * S * d
    return dict(budget_num=h, budget_den=d, gap_sum_num=signed)


def run(z):
    year, i, j, A, B, eps, checkpoint, t = z
    assert eps == 1 and checkpoint == 60
    l, u, t, ind, pos, neg = ex.prepare(z)
    knots = ex.knots(l, u, t)
    truth = ex.curves(t, knots, "par2")
    a, h, kp, n = domain(knots, truth, l, u, t, ind, 0, pos)
    b, g, kq, r = domain(knots, truth, l, u, t, ind, 1, neg)
    peak, oldids, oldmeta = solve(a[:n], b[:r], -1)
    best, ids, meta = solve(a, b, peak)
    if ids is None:
        ids, meta = oldids, oldmeta
    assert solve(a[::-1], b[::-1], best)[0] == best
    mask = np.ones(len(ind), dtype=bool)
    mask[ids] = False
    disclosed = ind[mask].tolist()
    assert max(kp, kq) <= len(disclosed) <= kp + kq
    wp = direct(l, u, t, ind, disclosed, h[meta[0]], 0, kp)
    wn = direct(l, u, t, ind, disclosed, g[meta[1]], 1, kq)
    return dict(
        year=year,
        i=i,
        j=j,
        kp=kp,
        kq=kq,
        np=n,
        nq=r,
        extra_p=len(a) - n,
        extra_q=len(b) - r,
        discrete=len(ind) - peak,
        k=len(disclosed),
        positive=wp,
        negative=wn,
        disclosed=disclosed,
    )


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    root = args.root
    path = args.out or root / "par2/results"
    path.mkdir(exist_ok=True, parents=True)
    with (root / "par2/results/pairs.csv").open() as f:
        joint = {
            (int(r["year"]), int(r["i"]), int(r["j"])): int(r["free"])
            for r in csv.DictReader(f)
            if int(r["initial_signs"]) == 0
        }
    assert len(joint) == 280
    args0 = [z for z in ex.eligible(root) if z[:3] in joint]
    assert len(args0) == 280
    with tempfile.TemporaryDirectory() as tmp:
        lib = str(Path(tmp) / "search.so")
        # At 800 times the integer units, the largest single weighted loss
        # is at most 800 * 10^10 * 2^18 < 2^63. Aggregate slack uses int128.
        src = Path(tmp) / "search.cpp"
        text = (root / "par2/par2_search.cpp").read_text()
        assert text.count("I(1) << 22") == 1
        src.write_text(text.replace("I(1) << 22", "I(1) << 18"))
        subprocess.run(
            [
                os.getenv("CXX", "c++"),
                "-O3",
                "-std=c++17",
                "-shared",
                "-fPIC",
                str(src),
                "-o",
                lib,
            ],
            check=True,
        )
        with ProcessPoolExecutor(
            args.workers, initializer=ex.init, initargs=(lib,)
        ) as pool:
            records = list(pool.map(run, args0))
    diffs = []
    with (path / "continuous.jsonl").open("w") as f:
        for rec in records:
            d = rec["k"] - joint[rec["year"], rec["i"], rec["j"]]
            assert d >= 0
            diffs.append(d)
            print(json.dumps(rec, separators=(",", ":")), file=f)
    print(
        "individually cheapest budgets, exact",
        len(records),
        sum(r["k"] for r in records),
        "saving from free choice",
        sum(diffs),
        sum(d > 0 for d in diffs),
        max(diffs),
    )
    print(
        "locations added",
        sum(r["extra_p"] + r["extra_q"] for r in records),
        "continuous improvements",
        sum(r["k"] < r["discrete"] for r in records),
        "discrete",
        sum(r["discrete"] for r in records),
    )


if __name__ == "__main__":
    main()
