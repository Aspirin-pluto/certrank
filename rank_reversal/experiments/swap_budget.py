"""Exchange from Split with the length set by Tails. Run with Python 3 and NumPy.

python -B experiments/swap_budget.py [--root /path/to/rank_reversal] [--out FILE]

Inputs: the raw profiles via profiles.load, results/preset.csv,
audit/block_score.csv and audit/path_budget.csv. All scores are sums of
microseconds. Divide by 400,000,000 for seconds per instance. Record IDs
are 2*row+side, with the earlier winner A on side 0 and B on side 1.
"""
import argparse
import csv
from itertools import accumulate
from pathlib import Path
from statistics import median
import sys

import numpy as np

S = 10**6
H = 5000*S
ELL = 60*S+1
UNIT = 400*S


def read(path):
    with path.open(newline='') as f:
        return [{k: int(v) for k, v in r.items()} for r in csv.DictReader(f)]


def key(r):
    return r['year'], r['i'], r['j'], r.get('preset_s', r.get('p_s'))


def price(t, d):
    return np.where(t <= d, t, 2*d)


def costs(t, p):
    """Form losses by directly replacing a single hidden time at its worst end."""
    ids = np.flatnonzero(((ELL <= t) & (t <= H)).ravel())
    leads, loss = [], []
    for s, d in enumerate((p, H)):
        honest = price(t, d)
        leads.append(honest[:, 1-s].sum() - honest[:, s].sum())
        bad = price(np.where(ids % 2 == s, H, ELL), d)
        loss.append(np.abs(bad-honest.ravel()[ids]))
    return ids, np.array(leads), np.array(loss)


def two_blocks(t, ids, lead, loss, r):
    """Replay the archived maximizer and exhaust all pairs of block positions."""
    hidden = np.zeros(len(ids), dtype=bool)
    sums = []
    for s, label in enumerate('AB'):
        side = np.flatnonzero(ids % 2 == s)
        order = side[np.argsort(t.ravel()[ids[side]], kind='stable')]
        i, n = r['pos_'+label], r['h_'+label]
        assert 0 <= i <= i+n <= len(order)
        hidden[order[i:i+n]] = True
        sums.append(np.column_stack((np.zeros(2, dtype=np.int64),
                                     loss[:, order].cumsum(axis=1))))
    a, b = sums
    h = r['h']
    best = -10**18
    for i in range(max(0, h-b.shape[1]+1), min(h+1, a.shape[1])):
        j = h-i
        x, y = a[:, i:] - a[:, :a.shape[1]-i]
        u, v = b[:, j:] - b[:, :b.shape[1]-j]
        value = np.minimum(lead[0]-x[:, None]-u, lead[1]-y[:, None]-v)
        best = max(best, int(value.max()))
    assert hidden.sum() == h
    assert min(lead-loss[:, hidden].sum(axis=1)) == r['both_blocks'] == best
    return hidden


def improve(ids, lead, loss, hidden):
    """First maximizer in (record newly shown, record newly hidden) ID order."""
    mask = hidden.copy()
    trace = []
    while True:
        base = lead-loss[:, mask].sum(axis=1)
        out, into = np.flatnonzero(mask), np.flatnonzero(~mask)
        if not len(out) or not len(into):
            break
        x, y = base[:, None, None]+loss[:, out, None]-loss[:, None, into]
        values = np.minimum(x, y)
        i, j = np.unravel_index(values.argmax(), values.shape)
        if values[i, j] <= min(base):
            break
        trace.append((int(ids[out[i]]), int(ids[into[j]]), int(values[i, j])))
        mask[out[i]], mask[into[j]] = False, True
    return mask, base, trace


def reuse(ids, lead, loss, budget):
    """Return ordinary Reuse lengths and the best arbitrary first-prefix score.

    For the latter, vary the first prefix from zero to budget, then fill all
    remaining slots by the second ranking. This includes every ordinary Reuse
    solution costing <= budget after padding. Both ranking orders are tested.
    """
    best = -10**18
    lengths = [len(ids)]*2
    order = [np.lexsort((ids, -loss[1-s], -loss[s])) for s in (0, 1)]
    for first in (0, 1):
        for z in (1, 2):
            if min(lead) <= z*UNIT:
                lengths[z-1] = -1  # impossible even at full disclosure
                continue
            keep = np.ones(len(ids), dtype=bool)
            for s in (first, 1-first):
                ranked = order[s][keep[order[s]]]
                need = loss[s, ranked].sum() - lead[s] + z*UNIT + 1
                if need > 0:
                    k = np.searchsorted(loss[s, ranked].cumsum(), need)+1
                    keep[ranked[:k]] = False
            assert min(lead-loss[:, keep].sum(axis=1)) > z*UNIT
            lengths[z-1] = min(lengths[z-1], int((~keep).sum()))
        left = np.ones(len(ids), dtype=bool)
        second = order[1-first]
        for k in range(budget+1):
            # At k, take the last m-budget elements still in the second order.
            omitted = second[left[second]][budget-k:]
            assert len(omitted) == len(ids)-budget
            best = max(best, int(min(lead-loss[:, omitted].sum(axis=1))))
            if k < budget:
                left[order[first][k]] = False
    return lengths[0], lengths[1], best


def path_score(t, ids, lead, loss, p, h):
    """Independently enumerate original Path scores, without the cap scanner.

    Fix all four quotas. Late records incur constant first loss per side, so
    keep those with smallest final losses. For each early list expand the
    monotone walk explicitly, moving the rightmost selected index to the end,
    then the next to the penultimate position, and so on. The original path
    walks A first, then B. Only sums adjacent to the crossing need scoring.
    """
    from bisect import bisect_left
    from functools import lru_cache

    early, late = [], []
    for s in (0, 1):
        times = t.ravel()[ids]
        a = loss[:, (ids % 2 == s) & (times <= p)]
        b = loss[:, (ids % 2 == s) & (times > p)]
        assert len(set((a[0]+a[1]).tolist())) <= 1
        assert len(set(b[0].tolist())) <= 1
        early.append(sorted(a[0].tolist()))
        late.append(list(accumulate(sorted(b[1].tolist()), initial=0)))

    @lru_cache(None)
    def walk(s, k):
        a = early[s]
        value = sum(a[:k])
        path = [value]
        for j in reversed(range(k)):
            base = value-a[j]
            for z in a[j+1:j+1+len(a)-k]:
                value = base+z
                path.append(value)
        return path

    def best_leg(path, fixed, f, g):
        # For selected first loss w, the two leads are f-w and g+w.
        q = bisect_left(path, (f-g+1)//2-fixed)
        return max(min(f-fixed-v, g+fixed+v) for v in path[max(0, q-1):q+1])

    best = -10**18
    gp, gq = map(int, lead)
    for i in range(min(h, len(early[0]))+1):
        for j in range(min(h-i, len(early[1]))+1):
            r = h-i-j
            total = (2*p-ELL)*i+(H-ELL)*j
            for u in range(max(0, r-len(late[1])+1), min(r+1, len(late[0]))):
                v = r-u
                f = gp-v*(2*p-ELL)
                g = gq-total-late[0][u]-late[1][v]
                # The interpolation ceiling safely rejects uncompetitive splits.
                if (f+g)//2 <= best:
                    continue
                a, b = walk(0, i), walk(1, j)
                best = max(best, best_leg(a, b[0], f, g), best_leg(b, a[-1], f, g))
    return best


def evaluate(r, ref, t, path):
    p = r['preset_s']*S
    assert len(t) == 400 and p == r['event'] and r['left'] == 0
    ids, lead, loss = costs(t, p)
    assert tuple(lead) == (abs(ref['gap_p_us']), abs(ref['gap_q_us']))
    assert ref['q_s'] == 5000 and min(lead) > UNIT
    assert len(ids) == ref['m'] and len(ids)-r['h'] == r['budget'] == ref['tails']
    assert path_score(t, ids, lead, loss, p, r["h"]) == path
    initial = two_blocks(t, ids, lead, loss, r)
    mask, achieved, trace = improve(ids, lead, loss, initial)
    assert mask.sum() == r['h']
    # Re-evaluate the terminal disclosure directly on the two adverse completions.
    for s, d in enumerate((p, H)):
        bad = t.copy()
        ix = ids[mask]
        bad.flat[ix] = np.where(ix % 2 == s, H, ELL)
        a = price(bad, d)
        assert achieved[s] == a[:, 1-s].sum()-a[:, s].sum()
    r1, r2, envelope = reuse(ids, lead, loss, r['budget'])
    assert r1 == ref['reuse']
    assert r2 == -1 or r2 > r['budget'] or envelope > 2*UNIT
    score = int(min(achieved))
    assert r['both_blocks'] <= score <= r['exact']
    assert max(envelope, path) <= r['exact']
    return dict(year=r['year'], i=r['i'], j=r['j'], preset_s=r['preset_s'],
                A=ref['A'], B=ref['B'], budget=r['budget'], h=r['h'],
                tails_optimal=r['tails_optimal'], both_blocks=r['both_blocks'],
                reuse_1s_records=r1, reuse_2s_records=r2, reuse_envelope=envelope,
                swaps=len(trace), swap=score, path=path, exact=r['exact'],
                lead_p=int(achieved[0]), lead_H=int(achieved[1]),
                hidden_ids=' '.join(map(str, ids[mask])),
                moves=' '.join(f'{a}/{b}/{v}' for a, b, v in trace))


def summarize(rows):
    print('Fixed timeouts, Tails length at one second. Exchange from Split starts with at most one hidden block per solver.')
    print('For Swap starting from Two at the shortest length K, see audit/report_records.txt.')
    label = {'both_blocks': 'Split', 'reuse_envelope': 'Reuse envelope',
             'swap': 'Exchange from Split', 'path': 'Path', 'exact': 'Exact'}
    print('Tasks', len(rows), 'distinct pairs', len({key(r)[:3] for r in rows}))
    for name in ('both_blocks', 'reuse_envelope', 'swap', 'path', 'exact'):
        above = sum(r[name] > 2*UNIT for r in rows)
        deficits = [r['exact']-r[name] for r in rows]
        print(label[name], 'above 2s', above, 'equal exact', deficits.count(0),
              'mean, median, max deficit (s)', sum(deficits)/len(rows)/UNIT,
              median(deficits)/UNIT, max(deficits)/UNIT)
    for left, right in [('swap', 'both_blocks'), ('path', 'swap'),
                        ('path', 'both_blocks'), ('path', 'reuse_envelope')]:
        g = [r[left]-r[right] for r in rows]
        print(label[left], 'vs', label[right], 'wins/ties/losses', sum(v>0 for v in g),
              g.count(0), sum(v<0 for v in g), 'mean and median gain (s)',
              sum(g)/len(rows)/UNIT, median(g)/UNIT)
    print('Path beats Exchange from Split by >=1s', sum(r['path']-r['swap'] >= UNIT for r in rows),
          'max gain of Exchange from Split over Path (s)', max(r['swap']-r['path'] for r in rows)/UNIT)
    print('Reuse envelope beats Split',
          sum(r['reuse_envelope'] > r['both_blocks'] for r in rows))
    gaps = [r['exact']-max(r['path'], r['swap']) for r in rows]
    print('Exact above both Exchange from Split and Path', sum(g > 0 for g in gaps),
          'max remaining gap (s)', max(gaps)/UNIT)
    print('Swaps total, maximum', sum(r['swaps'] for r in rows),
          max(r['swaps'] for r in rows))
    print('Cases where Split misses two seconds and Exact clears it, scores in seconds')
    for r in rows:
        if r['both_blocks'] <= 2*UNIT < r['exact']:
            print(key(r), 'budget', r['budget'], 'Reuse length', r['reuse_2s_records'],
                  'swaps', r['swaps'], *(f'{label[k]}={r[k]/UNIT}' for k in
                  ('both_blocks', 'reuse_envelope', 'swap', 'path', 'exact')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root/'experiments'))
    from profiles import load
    refs = {key(r): r for r in read(root/'results/preset.csv') if r['exact'] >= 0}
    paths = {key(r): r for r in read(root/'audit/path_budget.csv') if r['preset_s']}
    audits = [r for r in read(root/'audit/block_score.csv') if r['preset_s']]
    assert len(refs) == len(paths) == len(audits) == 72
    assert refs.keys() == paths.keys() == set(map(key, audits))
    w = {y: load(y)[2] for y in (2025, 2026)}
    rows = []
    for r in audits:
        ref = refs[key(r)]
        assert {**r, 'path': paths[key(r)]['path']} == paths[key(r)]
        t = w[r['year']][:, [ref['A'], ref['B']]]
        rows.append(evaluate(r, ref, t, paths[key(r)]['path']))
    out = args.out or root/'audit/swap_budget.csv'
    with out.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    summarize(rows)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    main()
