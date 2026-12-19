"""Closed product intervals in microseconds. A stored failure is a time above H."""
from pathlib import Path
import csv

import numpy as np
from audit import load, S, H
import sc2021

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'disclosure'
A0 = 30 * S
TIERS = np.array([10, 60, 600, 3600], dtype=np.int64) * S


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def load_year(year):
    _, names, t = sc2021.load_main() if year == 2021 else load(year)
    return names, t


def release(t, c):
    late = (t > c) & (t <= H)
    l, u = np.where(late, c + 1, t), np.where(late, H, t)
    assert (l <= t).all() and (t <= u).all()
    assert (l[t > H] > H).all()
    return l, u


def release_mask(t, year, seed=0):
    c = np.random.default_rng(year + 10000 * seed).choice(TIERS, size=t.shape)
    return (*release(t, c), c)


def points_for(lo, hi, t, metric):
    """Events in ascending order first, then left limits in ascending order."""
    h = np.unique(np.r_[A0, H, lo.ravel(), hi.ravel(), t.ravel()])
    h = h[(h >= A0) & (h <= H)]
    points = np.column_stack((h, np.zeros_like(h)))
    if metric == 'par2':
        points = np.vstack((points, np.column_stack((h[1:], np.ones_like(h[1:])))))
    return points


def cost(metric, t, h, left):
    if metric == 'mean':
        return np.minimum(t, h)
    solved = np.where(left, t < h, t <= h)
    if metric == 'par2':
        return np.where(solved, t, 2 * h)
    if metric == 'solved':
        return -solved.astype(np.int64)
    raise ValueError(metric)


def total(metric, col, points):
    col = np.sort(col)
    h, left = points[:, 0], points[:, 1].astype(bool)
    ix = np.where(left, col.searchsorted(h), col.searchsorted(h, side='right'))
    if metric == 'solved':
        return -ix
    assert metric in ('mean', 'par2')
    return np.r_[0, col.cumsum()][ix] + (2 if metric == 'par2' else 1) * (len(col) - ix) * h


def full_sides(metric, t, points):
    return total(metric, t[:, 1], points) - total(metric, t[:, 0], points)


def envelopes(metric, lo, hi, points):
    L = total(metric, lo[:, 1], points) - total(metric, hi[:, 0], points)
    U = total(metric, hi[:, 1], points) - total(metric, lo[:, 0], points)
    assert (L <= U).all()
    return L, U


def envelopes_and_gains(metric, lo, hi, t, points):
    assert (lo <= t).all() and (t <= hi).all()
    L, U = envelopes(metric, lo, hi, points)
    ids = np.flatnonzero((hi > lo).ravel())
    h, left = points[:, 0, None], points[:, 1, None].astype(bool)
    a, b, c = [cost(metric, v.ravel()[ids][None, :], h, left) for v in (lo, t, hi)]
    x = np.where(ids % 2, b - a, c - b)
    y = np.where(ids % 2, c - b, b - a)
    assert (x >= 0).all() and (y >= 0).all()
    truth = full_sides(metric, t, points)
    assert np.array_equal(L + x.sum(1), truth)
    assert np.array_equal(U - y.sum(1), truth)
    return L, U, x, y, ids


def replay(metric, lo, hi, t, points, ids):
    """Rebuild endpoints after disclosure, verify both signs on actual budgets."""
    l, u = lo.copy(), hi.copy()
    assert len(points) == 2 and len(ids) == len(set(ids))
    for z in ids:
        row, col = divmod(int(z), 2)
        assert l[row, col] < u[row, col]
        l[row, col] = u[row, col] = t[row, col]
    L, U = envelopes(metric, l, u, points)
    assert L[0] > 0 and U[1] < 0
    # In one microsecond the absolute change of a PAR-2 sum gap can be
    # 2*n. Approach a left limit by 1/(2*n+1) microseconds. This costs
    # less than the smallest strict integer margin and crosses no event.
    d = 2 * len(t) + 1 if metric == 'par2' else 1
    h = points[:, 0] * d - points[:, 1]
    assert (h >= A0 * d).all()
    actual = np.column_stack((h, np.zeros_like(h)))
    L, U = envelopes(metric, l * d, u * d, actual)
    assert L[0] > 0 and U[1] < 0
    return dict(p_num=int(h[0]), q_num=int(h[1]), denominator=d)
