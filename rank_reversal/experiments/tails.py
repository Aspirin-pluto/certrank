"""Check the two-tail heuristic on main-track pairs requiring both proofs.

Run from the supplement root with python -B experiments/tails.py.
An optional --csv PATH writes one row per comparison, including the
selected original record IDs and both witness budgets in 1/801 microseconds.
"""

import argparse
from bisect import bisect_right
import csv
from itertools import accumulate
import json
from pathlib import Path
import sys


def tails(order, curve, times, checkpoint, horizon, threshold):
    """Fix all late solves of solver 1-order. Choose two tails for order."""
    direction = 1 - 2 * order
    ticks = [t for t, _ in times]
    sums = list(accumulate(ticks, initial=0))
    m = len(ticks)
    # Each site stores its event tick and whether it is a limit from below.
    sites = [(site, bisect_right(ticks, site[0] - site[1]), direction * gap)
             for site, gap in curve.items() if abs(gap) > threshold]

    # The shortest initial prefix forcing this solver to win at some site.
    first = m + 1
    for site, solved, gap in sites:
        if gap <= threshold:
            continue
        h, left = site
        high = horizon if h == horizon and not left else 2 * h
        lo, hi = 0, solved
        while lo < hi:
            i = (lo + hi) // 2
            loss = (solved - i) * high - (sums[solved] - sums[i])
            if loss < gap - threshold:
                hi = i
            else:
                lo = i + 1
        if lo < first:
            first, p = lo, site
    assert first <= m

    # Maximise the hidden block [first,end) while forcing the other win.
    end = -1
    for site, solved, gap in sites:
        if gap >= -threshold:
            continue
        h, left = site
        low = checkpoint + 1 if checkpoint + 1 <= h - left else 2 * h
        lo, hi = first, m
        while lo < hi:
            j = (lo + hi + 1) // 2
            mid = max(first, min(solved, j))
            loss = sums[mid] - sums[first] + 2 * h * (j - mid) - low * (j - first)
            if loss < -gap - threshold:
                lo = j
            else:
                hi = j - 1
        if lo > end:
            end, q = lo, site
    assert end >= first
    hidden = {idx for _, idx in times[first:end]}
    return hidden, (p, q) if order == 0 else (q, p), first, m - end


def structure(free, late, curve, low, horizon, threshold, den, cost):
    """Test the middle-interval bound at the archived free optimum's sites."""
    a, b = sorted(('positive', 'negative'), key=lambda side: free[side]['budget_num'])
    s = int(a == 'negative')
    first, second = free[a], free[b]
    p, q = first['event_us'], second['event_us']
    p0, q0 = p - first['left'], q - second['left']
    assert low <= p0 <= q0 <= horizon
    assert [v['event_us'] * den - v['left'] for v in (first, second)] == [
        first['budget_num'], second['budget_num']]
    sign = 1 - 2 * s
    u = sign * curve[p, first['left']] - threshold - 1
    v = -sign * curve[q, second['left']] - threshold - 1
    assert min(u, v) >= 0
    # At H itself a late solve of the later winner costs H when hidden.
    # At H from below the penalty remains 2H.
    high = horizon if q0 == horizon else 2 * q
    right = min(q0, high - p + low)
    disclosed = set(free['disclosed'])
    A, B = late[s], late[1 - s]
    hidden_a = [t for t, idx in A if idx not in disclosed]
    hidden_b = [t for t, idx in B if idx not in disclosed]
    h = len(hidden_a) + len(hidden_b)
    assert len(A) + len(B) == h + free['k']
    d = sum(p0 < t <= right for t, _ in A)
    middle = sum(p0 < t <= q0 for t in hidden_a)
    e = sum(t <= p0 for t in hidden_a) + sum(t > p0 for t in hidden_b)
    assert e * p <= u
    # Every nonexceptional hidden entry outside the adjusted middle
    # costs at least high-p on the later side.
    # The sites H^- and H share a clock value. Avoid dividing by zero.
    assert high >= p
    assert max(0, h - d - u // p) * (high - p) <= v
    assert cost - free['k'] <= max(e, h - d)
    return dict(free_earlier=s, free_later_hidden=len(hidden_b),
                free_p_tick=p, free_p_left=int(first['left']),
                free_q_tick=q, free_q_left=int(second['left']),
                u=u, v=v, middle=d, hidden_middle=middle, exceptions=e,
                bound=max(u // p, h - d))


def key(row):
    return tuple(int(row[k]) for k in ('year', 'i', 'j'))


def study(root):
    sys.path.insert(0, str(root / 'par2'))
    from check_witnesses import C, H, T, DEN, read, sweep

    with (root / 'results' / 'paired.csv').open() as f:
        rows = {key(r): r for r in csv.DictReader(f) if int(r['initial_signs']) == 0}
    with (root / 'par2/results' / 'witnesses.jsonl').open() as f:
        opt = {key(r): r['free'] for r in map(json.loads, f) if key(r) in rows}
    assert len(rows) == len(opt) == 280

    for pair, _, columns in read(root):
        if pair not in rows:
            continue
        row = rows[pair]
        curve = sweep(*columns)
        late = [sorted((t, 2 * i + s) for i, t in enumerate(col) if C < t <= H)
                for s, col in enumerate(columns)]
        masked = {idx for seq in late for _, idx in seq}
        assert len(masked) == int(row['m'])
        runs = [tails(s, curve, late[s], C, H, T) for s in (0, 1)]
        # Ties favour the even-numbered solver as the partially hidden one.
        s = max((0, 1), key=lambda i: len(runs[i][0]))
        hidden, sites, first, last = runs[s]
        disclosed = sorted(masked - hidden)
        budgets = [t * DEN - left for t, left in sites]

        # Replay strict signs at ordinary rational budgets from the raw inputs.
        for winner, h in enumerate(budgets):
            total = []
            for solver, col in enumerate(columns):
                fill = H if solver == winner else C + 1
                values = (fill if 2 * i + solver in hidden else t for i, t in enumerate(col))
                total.append(sum(t * DEN if t * DEN <= h else 2 * h for t in values))
            assert total[1 - winner] - total[winner] > T * DEN

        free = opt[pair]
        assert int(row['free']) == free['k'] <= len(disclosed)
        stats = structure(free, late, curve, C + 1, H, T, DEN, len(disclosed))
        yield dict(year=pair[0], i=pair[1], j=pair[2], m=len(masked),
                   free=free['k'], reuse=int(row['reuse']), tails=len(disclosed),
                   partial=s, first=first, last=last, p801=budgets[0], q801=budgets[1],
                   earlier=int(budgets[0] > budgets[1]), **stats,
                   ids=' '.join(map(str, disclosed)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--csv', type=Path)
    args = parser.parse_args()
    rows = list(study(args.root.resolve()))
    assert len(rows) == 280
    if args.csv:
        with args.csv.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    excess = [r['tails'] - r['free'] for r in rows]
    print('Pairs, cost, exact matches, total and largest excess',
          len(rows), sum(r['tails'] for r in rows), excess.count(0), sum(excess), max(excess))
    print('Better, tied, worse than Reuse',
          *(sum((r['tails'] > r['reuse']) - (r['tails'] < r['reuse']) == v
                 for r in rows) for v in (-1, 0, 1)))
    print('Partially hidden solver wins first',
          sum(r['earlier'] == r['partial'] for r in rows))
    print('Free witnesses with all later-winner records fixed, hidden later-winner records',
          sum(r['free_later_hidden'] == 0 for r in rows), sum(r['free_later_hidden'] for r in rows))


    print('Hidden middle records, all hidden records, pairs hiding only middle records',
          sum(r['hidden_middle'] for r in rows), sum(r['m'] - r['free'] for r in rows),
          sum(r['hidden_middle'] == r['m'] - r['free'] for r in rows))
    print('Zero bounds, of which at the final event',
          sum(r['bound'] == 0 for r in rows),
          sum(r['bound'] == 0 and r['free_q_tick'] == 5000 * 10**6 and not r['free_q_left']
              for r in rows))


if __name__ == '__main__':
    main()
