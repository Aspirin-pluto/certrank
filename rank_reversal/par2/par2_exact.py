"""Optimal PAR-2 disclosure at peak and freely chosen witnesses.

Run from the supplementary package root with
python -B par2/par2_exact.py --root . --out rerun --workers 4
"""

import numpy as np
import csv
import io
import argparse
import ctypes as ct
import time
import os
import json
import subprocess
import tempfile
import platform
from pathlib import Path
from decimal import Decimal
from itertools import combinations
from concurrent.futures import ProcessPoolExecutor

S = 1_000_000
H = 5000 * S
START = 30 * S
FILES = {
    2021: "r_main.csv",
    2022: "main-seq.csv",
    2023: "results_main_detailed.csv",
    2024: "detailed_main.csv",
}
OMIT = {
    "hash",
    "filename",
    "result",
    "benchmark",
    "verified-result",
    "claimed-result",
    "vresult",
    "aresult",
    "CaDiCaL_Stability_HC",
}


def load(read, year):
    src = csv.reader(io.StringIO(read(f"data/raw/sc{year}/{FILES[year]}")))
    header = next(src)
    idx = [j for j, v in enumerate(header) if j and v not in OMIT]
    names = [header[j] for j in idx]

    def num(s):
        if s.strip() in ("timeout", "unverified"):
            return 2 * H
        v = Decimal(s) * S
        assert int(v) == v
        return int(v)

    t = np.array([[num(row[j]) for j in idx] for row in src if row], dtype=np.int64)
    assert t.shape == (400, {2021: 45, 2022: 50, 2023: 42, 2024: 14}[year])
    assert ((t > 0) & ((t <= H) | (t == 2 * H))).all()
    return names, t


def release(t, c):
    late = (c < t) & (t <= H)
    return np.where(late, c + 1, t), np.where(late, H, t)


def knots(*parts):
    z = np.unique(np.concatenate([np.array([START, H])] + [p.flatten() for p in parts]))
    return z[(z >= START) & (z <= H)]


def curves(t, h, metric):
    def column(col):
        s = np.sort(col)
        prefix = np.r_[np.int64(0), s.cumsum()]
        r = s.searchsorted(h, side="right")
        assert metric == "par2"
        left = s.searchsorted(h[1:], side="left")
        return np.r_[
            prefix[r] + 2 * (len(col) - r) * h,
            prefix[left] + 2 * (len(col) - left) * h[1:],
        ]

    return np.array([column(z) for z in t.T])


def eligible(root, epsilon=1, checkpoint=60):
    read = lambda p: (root / p).read_text(encoding="utf-8-sig")
    for year in FILES:
        names, w = load(read, year)
        f = curves(w, knots(w), "par2")
        threshold = 400 * S * epsilon
        for i, j in combinations(range(w.shape[1]), 2):
            d = f[j] - f[i]
            if d.max() <= threshold or -d.min() <= threshold:
                continue

            yield (year, i, j, names[i], names[j], epsilon, checkpoint, w[:, [i, j]])


def prepare(args):
    year, i, j, name_a, name_b, epsilon, checkpoint, t = args
    l, u = release(t, checkpoint * S)
    h = knots(t, l, u)
    a, b = curves(t, h, "par2")
    ind = np.flatnonzero((l < u).ravel())
    v = t.ravel()[ind][None, :]
    ub = u.ravel()[ind][None, :]
    lb = l.ravel()[ind][None, :]
    hh = np.r_[h, h[1:]]
    left = np.arange(len(hh)) >= len(h)

    def side(winner):
        g = b - a if not winner else a - b
        good = np.flatnonzero(g > 400 * S * epsilon)
        order = np.argsort(2 * hh[good] - left[good], kind="stable")
        good = good[order]
        fixed = int(np.flatnonzero(good == g.argmax())[0])
        t0 = hh[good, None]
        lt = left[good, None]

        def cost(x):
            return np.where(x <= t0 - lt, x, 2 * t0)

        true = cost(v)
        losses = np.where((ind % 2) == winner, cost(ub) - true, true - cost(lb))
        bound = g[good] - 400 * S * epsilon - 1
        assert (losses >= 0).all()
        return (
            np.column_stack((bound, losses)),
            np.column_stack((hh[good], left[good])),
            fixed,
        )

    return l, u, t, ind, side(0), side(1)


def init(path):
    global lib
    lib = ct.CDLL(str(path))
    I, P = ct.c_int, ct.c_void_p
    lib.solve.argtypes = [I, I, P, I, P, I, P, P]
    lib.solve.restype = I


def solve(x, y, base):
    """Maximize hidden count, given that 'base' is already achievable.
    Call with -1 for a fresh search. If no improvement is possible, return
    (base, None, metadata). All matrices have a nonnegative first column
    of hidden-loss allowances, followed by individual losses.
    """
    x, y = (
        np.ascontiguousarray(x, dtype=np.int64),
        np.ascontiguousarray(y, dtype=np.int64),
    )
    assert 0 < len(x) <= 1610 and 0 < len(y) <= 1610 and x.shape[1] == y.shape[1]
    assert 1 <= x.shape[1] <= 801 and -1 <= base < x.shape[1]
    for z in [x, y]:
        assert (
            z.min() >= 0
            and z[:, 0].max() <= 10**13
            and z[:, 1:].max(initial=0) <= 2 * H
        )
    m = x.shape[1] - 1
    ids = np.full(m, -1, dtype=np.int64)
    meta = np.zeros(5, dtype=np.int64)
    ans = lib.solve(
        m,
        base,
        x.ctypes.data,
        len(x),
        y.ctypes.data,
        len(y),
        ids.ctypes.data,
        meta.ctypes.data,
    )
    if ans < 0:
        raise RuntimeError(
            f"Search aborted for {m} cells on {len(x)} × {len(y)} locations; no result certified"
        )
    if meta[0] != -1:
        i, j = meta[:2]
        chosen = ids[:ans]
        assert len(set(chosen)) == ans and (chosen >= 0).all() and (chosen < m).all()
        for row in [x[i], y[j]]:
            assert row[1 + chosen].sum() <= row[0]
        return ans, chosen, meta
    return ans, None, meta


DEN = 801


def replay(l, u, t, positive, negative, disclosed, epsilon):
    """Direct full-archive check independent of all coefficients used by the search."""
    lo = l.copy()
    hi = u.copy()
    assert len(set(disclosed)) == len(disclosed)
    for rec in disclosed:
        r, c = divmod(rec, 2)
        assert 0 <= r < len(t) and lo[r, c] < hi[r, c]
        lo[r, c] = hi[r, c] = t[r, c]
    out = []
    for win, (event, left) in enumerate([positive, negative]):
        budget = int(event) * DEN - int(left)
        assert START * DEN <= budget <= H * DEN

        def par(x):
            x = x * DEN
            return int(np.where(x <= budget, x, 2 * budget).sum())

        signed = par(lo[:, 1 - win]) - par(hi[:, win])
        assert signed > len(t) * epsilon * S * DEN
        out.append(
            dict(
                event_us=int(event),
                left=bool(left),
                budget_num=budget,
                gap_sum_num=signed,
            )
        )
    return out


def test(z):
    year, i, j, A, B, eps, checkpoint, t = z
    start = time.process_time()
    l, u, t, ind, (x, h, fx), (y, g, fy) = prepare(z)
    m = len(ind)
    # Verify endpoint losses independently against directly recomputed envelopes.
    knots0 = knots(t, l, u)
    lower = curves(l, knots0, "par2")
    upper = curves(u, knots0, "par2")
    signs = []
    for k, mat in enumerate((x, y)):
        certain = bool((lower[1 - k] - upper[k]).max() > len(t) * eps * S)
        assert certain == bool((mat[:, 0] >= mat[:, 1:].sum(1)).any())
        signs.append(certain)
    px = np.flatnonzero(x[:, 0] == x[:, 0].max())
    py = np.flatnonzero(y[:, 0] == y[:, 0].max())
    value = dict(
        year=year,
        i=i,
        j=j,
        A=A,
        B=B,
        m=m,
        initial_signs=sum(signs),
        positive_points=len(x),
        negative_points=len(y),
        peak_p=len(px),
        peak_q=len(py),
    )
    records = dict(year=year, i=i, j=j)
    times = {}
    best = -1
    incumbent = None
    for key, left, right in [
        ("event_first", np.array([fx]), np.array([fy])),
        ("peak", px, py),
        ("free", np.arange(len(x)), np.arange(len(y))),
    ]:
        m0 = time.process_time()
        a, b = x[left], y[right]
        best, ids, meta = solve(a, b, best)
        if ids is not None:
            ip, iq = int(left[meta[0]]), int(right[meta[1]])
            shown = sorted(set(range(m)) - set(map(int, ids)))
            disclosure = [int(ind[slot]) for slot in shown]
            incumbent = (ip, iq, disclosure)
        ip, iq, disclosure = incumbent
        assert ip in left and iq in right and len(disclosure) == m - best
        cert = replay(l, u, t, h[ip], g[iq], disclosure, eps)
        value[key] = m - best
        records[key] = dict(
            k=m - best, positive=cert[0], negative=cert[1], disclosed=disclosure
        )
        times[key] = time.process_time() - m0
        if key == "free":
            value.update(free_rectangles=int(meta[2]), free_singletons=int(meta[3]))
        # One fewer disclosed record means one extra hidden cell.
        # Reverse chronological order for this second integer exclusion pass.
        if best < m:
            alternative, _, again = solve(a[::-1], b[::-1], best)
            assert alternative == best
        else:
            assert value[key] == 0
    value["saving"] = value["peak"] - value["free"]
    assert 0 <= value["free"] <= value["peak"] <= value["event_first"] <= m
    times["total"] = time.process_time() - start
    return value, records, times


def tiny(count):
    """Compare exact search with brute force on nonmonotone matrices.
    Include equal-sum, equal-coordinate and duplicate groups.
    """
    rng = np.random.default_rng(951)
    for case in range(count):
        n = int(rng.integers(2, 11)) if case % 10 else 13
        nx, ny = map(int, rng.integers(1, 6, size=2))
        a = rng.integers(0, 21, size=(nx, n), dtype=np.int64)
        b = rng.integers(0, 21, size=(ny, n), dtype=np.int64)
        if case % 3 == 0:
            a[:] = a[0]
            b[:] = 20 - a[0]
        if case % 3 == 1:
            a[:, : n // 2] = 0
            b[:, n // 2 :] = 0
        if case % 7 == 0:
            a[:, -1] = a[:, 0]
            b[:, -1] = b[:, 0]
        cx = rng.integers(0, n * 10 + 1, size=nx, dtype=np.int64)
        cy = rng.integers(0, n * 10 + 1, size=ny, dtype=np.int64)
        mask = (np.arange(1 << n, dtype=np.int64)[:, None] >> np.arange(n)) & 1
        ok = (mask @ a.T <= cx).any(1) & (mask @ b.T <= cy).any(1)
        opt = int(mask[ok].sum(1).max())
        x = np.column_stack((cx, a))
        y = np.column_stack((cy, b))
        assert solve(x, y, -1)[0] == opt
        assert solve(x[::-1], y[::-1], opt)[1] is None


def summary(rows):
    def one(g):
        d = {
            k: sum(r[k] for r in g)
            for k in ["m", "event_first", "peak", "free", "saving"]
        }
        s = [r["saving"] for r in g]
        d.update(
            n=len(g),
            improved=sum(v > 0 for v in s),
            median=float(np.median(s)),
            max=max(s),
            ties=sum(r["peak_p"] * r["peak_q"] > 1 for r in g),
            ties_help=sum(r["event_first"] != r["peak"] for r in g),
            candidate_pairs=sum(r["positive_points"] * r["negative_points"] for r in g),
            rectangles=sum(r["free_rectangles"] for r in g),
            singletons=sum(r["free_singletons"] for r in g),
        )
        return d

    out = {}
    for scope, selector in [
        ("all", lambda r: True),
        ("joint", lambda r: r["initial_signs"] == 0),
        ("one", lambda r: r["initial_signs"] == 1),
        ("both", lambda r: r["initial_signs"] == 2),
    ]:
        group = list(filter(selector, rows))
        if not group:
            continue
        out[scope] = {"total": one(group)}
        for year in FILES:
            g = [r for r in group if r["year"] == year]
            if g:
                out[scope][year] = one(g)
    return out


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--root",
        default=Path("."),
        type=Path,
        help="supplement directory containing data/raw",
    )
    ap.add_argument("--out", type=Path, default=Path("par2_run"))
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument(
        "--smoke", action="store_true", help="first 8 pairs and 25 small tests"
    )
    args = ap.parse_args()
    assert 1 <= args.workers <= 128
    dest = args.out
    dest.mkdir(exist_ok=True, parents=True)
    compiler = os.environ.get("CXX", "c++")
    src = Path(__file__).resolve().with_name("par2_search.cpp")
    with tempfile.TemporaryDirectory() as d:
        so = Path(d) / "par2_search.so"
        subprocess.run(
            [
                compiler,
                "-O3",
                "-std=c++17",
                "-shared",
                "-fPIC",
                str(src),
                "-o",
                str(so),
            ],
            check=True,
        )
        init(so)
        tiny(25 if args.smoke else 500)
        t0 = time.monotonic()
        data = list(eligible(args.root))
        assert len(data) == 1173
        if args.smoke:
            data = data[:8]
        with ProcessPoolExecutor(
            args.workers, initializer=init, initargs=(so,)
        ) as executor:
            result = list(executor.map(test, data, chunksize=4))
        elapsed = time.monotonic() - t0
    rows, certs, times = zip(*result)
    metrics = summary(rows)
    if not args.smoke:
        assert metrics["joint"]["total"]["n"] == 280
        assert metrics["one"]["total"]["n"] == 889
        assert metrics["both"]["total"]["n"] == 4
    with (dest / "pairs.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (dest / "witnesses.jsonl").open("w", encoding="utf-8") as f:
        for r in certs:
            f.write(json.dumps(r, separators=(",", ":")) + "\n")
    (dest / "summary.json").write_text(json.dumps(metrics, indent=2) + "\n")
    timing = dict(
        wall_s=elapsed,
        workers=args.workers,
        python=platform.python_version(),
        numpy=np.__version__,
        platform=platform.platform(),
        compiler=subprocess.check_output(
            [compiler, "--version"], text=True
        ).splitlines()[0],
    )
    for mode in times[0]:
        a = [r[mode] for r in times]
        timing[mode] = {
            "cpu_s_sum": sum(a),
            "cpu_s_median": float(np.median(a)),
            "cpu_s_p95": float(np.quantile(a, 0.95)),
            "cpu_s_max": max(a),
        }
    (dest / "timing.json").write_text(json.dumps(timing, indent=2) + "\n")
    print("PAR-2 exact and exclusions", metrics["all"]["total"])
    print("Elapsed seconds", round(elapsed, 3))


if __name__ == "__main__":
    main()
