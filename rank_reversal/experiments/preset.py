"""Fixed PAR-2 deadlines for both wins, on the 2025 and 2026 main profiles.

Run python -B experiments/preset.py [--out results] from the package root.
The release always reveals solve status through H=5000 s, even when q=4999 s.
Use check_preset.py for independent replay and a separate proof of minimality.
"""
import argparse
import csv
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from profiles import ROOT, S, H, load
from tails import tails
sys.path.insert(0, str(ROOT / 'par2'))
import par2_exact as search

P = (1000*S, 2500*S)
Q = (H, 4999*S)
C = 60*S
T = 400*S
METHODS = ('exact', 'tails', 'reuse_p', 'reuse_q', 'block', 'only_A', 'only_B')
COSTS = METHODS + ('reuse', 'one_solver', 'best_simple')


def score(t, d):
    return np.where(t <= d, t, 2*d)


def losses(t, d, s, hidden):
    """Advantage lost when hiding an entry. The win is by column s."""
    actual = score(t.ravel()[hidden], d)
    return np.where(hidden % 2 == s, (H if d == H else 2*d)-actual, actual-(C+1))


def branch(ids, loss, room):
    """Solve two singleton constraints and rerun for one further omission."""
    x, y = np.column_stack((room, loss))
    h, hidden, _ = search.solve(x[None, :], y[None, :], -1)
    assert hidden is not None
    if h < len(ids):
        # Exchange the two constraints and reverse cell order.
        rev = np.column_stack((room, loss[:, ::-1]))
        assert search.solve(rev[1:], rev[:1], h)[0] == h
    return set(ids[hidden].tolist())


def reuse(ids, loss, room, first):
    """Disclose largest remaining gains in each direction, crediting earlier picks.

    Break equal gains by larger gain for the other win, then smaller record ID.
    Among tied first prefixes this minimises the remaining prefix length.
    """
    keep = np.ones(len(ids), dtype=bool)
    for s in (first, 1-first):
        remaining = np.flatnonzero(keep)
        order = np.lexsort((ids[remaining], -loss[1-s, remaining], -loss[s, remaining]))
        ranked = remaining[order]
        costs = loss[s, ranked]
        need = costs.sum() - room[s]
        if need > 0:
            length = np.searchsorted(costs.cumsum(), need) + 1
            keep[ranked[:length]] = False
    return set(ids[keep].tolist())


def block(ids, loss, room, t, s):
    """Best consecutive block on s, counting every disclosure for both wins."""
    active = np.flatnonzero(ids % 2 == s)
    ranked = active[np.argsort(t.ravel()[ids[active]], kind='stable')]
    prefix = np.column_stack((np.zeros(2, dtype=np.int64), loss[:, ranked].cumsum(axis=1)))
    # Both running losses are nondecreasing. Compute the last legal end for
    # every possible start at once, then take the earlier of the two ends.
    stop = np.minimum(*(np.searchsorted(v, v+u, side='right')-1
                        for v, u in zip(prefix, room)))
    first = (stop-np.arange(len(stop))).argmax()
    return set(ids[ranked[first:stop[first]]].tolist())


def solve(t, p, q, gp, gq):
    """A wins at p and B at q. IDs 2r and 2r+1 index rows of A and B."""
    lo, hi = search.release(t, C)
    ids = np.flatnonzero((lo < hi).ravel())
    m = len(ids)
    room = np.array([gp, gq], dtype=np.int64)-T-1
    loss = np.stack([losses(t, d, s, ids) for s, d in enumerate((p, q))])
    assert min(room) >= 0 and (loss >= 0).all()
    public = loss.sum(axis=1) <= room
    sites = (p, False), (q, False)
    curve = {sites[0]: gp, sites[1]: -gq}
    runs = [sorted((v, 2*r+s) for r,v in enumerate(col) if C < v <= H)
            for s,col in enumerate(t.T.tolist())]
    tail = [tails(s, curve, runs[s], C, H, T)[0] for s in range(2)]
    hidden = dict(
        tails=max(tail, key=len),
        reuse_p=reuse(ids, loss, room, 0),
        reuse_q=reuse(ids, loss, room, 1),
        block=max((block(ids, loss, room, t, s) for s in range(2)), key=len),
    )
    for s, name in enumerate(('only_A', 'only_B')):
        select = ids % 2 == s
        hidden[name] = branch(ids[select], loss[:, select], room)
    hidden['exact'] = branch(ids, loss, room)
    row = dict(public_p=int(public[0]), public_q=int(public[1]),
               initial_signs=int(public.sum()))
    masks = set(ids.tolist())
    witness = {}
    for name in METHODS:
        assert hidden[name] <= masks
        shown = sorted(masks-hidden[name])
        leads = search.replay(lo, hi, t, *sites, shown, 1)
        row[name] = len(shown)
        witness[name] = dict(hidden=sorted(hidden[name]),
                             lead_us=[z['gap_sum_num']//search.DEN for z in leads])
    row['reuse'] = min(row['reuse_p'], row['reuse_q'])
    row['one_solver'] = min(row['only_A'], row['only_B'])
    row['best_simple'] = min(row['tails'], row['block'], row['reuse'])
    assert row['exact'] <= row['one_solver'] <= row['block'] <= row['tails'] <= m
    assert row['exact'] <= row['best_simple'] <= m
    return row, witness


def panel():
    records = []
    for y in (2025, 2026):
        _, names, w = load(y)
        assert len(w) == 400
        for i, j in combinations(range(len(names)), 2):
            t = w[:, [i, j]]
            m = int(((C < t) & (t <= H)).sum())
            last = int(((Q[1] < t) & (t <= H)).sum())
            gaps = {}
            for d in P+Q:
                a, b = score(t, d).sum(axis=0)
                gaps[d] = int(b-a)
            for p in P:
                for q in Q:
                    gp, gq = gaps[p], gaps[q]
                    row = dict(year=y, i=i, j=j, p_s=p//S, q_s=q//S, m=m,
                               last_second=last, gap_p_us=gp, gap_q_us=gq)
                    rec = None
                    if min(abs(gp), abs(gq)) > T and gp*gq < 0:
                        a, b = (i, j) if gp > 0 else (j, i)
                        row.update(A=a, B=b)
                        rec = {k:row[k] for k in ('year','i','j','p_s','q_s','A','B')}
                        values, proof = solve(w[:, [a,b]], p, q, abs(gp), abs(gq))
                        row.update(values)
                        rec.update(proof)
                    else:
                        keys = ('A','B','public_p','public_q','initial_signs') + COSTS
                        row.update(dict.fromkeys(keys, -1))
                    records.append((row, rec))
    return records


def match(records):
    """Only join archived comparators after finishing all fixed-site searches."""
    def key(r):
        return tuple(int(r[k]) for k in ('year', 'i', 'j'))
    def archive(name):
        with (ROOT/'results'/name).open(newline='') as f:
            return {key(r): r for r in csv.DictReader(f)}
    horizon = archive('anchor_reference.csv')
    free = archive('heldout_exact.csv')
    assert len(horizon) == 102 and len(free) == 104
    for r, rec in records:
        h, u = horizon.get(key(r)), free.get(key(r))
        r.update(horizon=int(h['exact']) if h else -1,
                 horizon_public=int(h['public_early'])+int(h['public_final']) if h else -1,
                 free=int(u['free']) if u else -1,
                 free_public=int(u['initial_signs']) if u else -1)
        if h:
            assert r['m'] == int(h['m']) and 0 <= r['free'] <= r['horizon']
            assert r['free'] == int(h['free']) and r['free_public'] == int(h['free_public'])
        if rec:
            assert r['m'] == int(u['m']) and 0 <= r['free'] <= r['exact']
            if r['q_s']*S == H:
                assert 0 <= r['horizon'] <= r['exact']
                assert (r['A'], r['B']) == (int(h['A']), int(h['B']))


def write(out, records):
    out.mkdir(parents=True, exist_ok=True)
    for q, name in [(H, 'preset.csv'), (Q[1], 'preset_4999.csv')]:
        rows = [r for r, _ in records if r['q_s']*S == q]
        assert len(rows) == 804
        with (out/name).open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    with (out/'preset_witnesses.jsonl').open('w') as f:
        for _, rec in records:
            if rec:
                print(json.dumps(rec, separators=(',', ':')), file=f)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=ROOT/'results')
    args = ap.parse_args()
    with TemporaryDirectory() as tmp:
        so = Path(tmp)/'search.so'
        subprocess.run([os.getenv('CXX','c++'), '-O3', '-std=c++17', '-shared', '-fPIC',
                        str(ROOT/'par2/par2_search.cpp'), '-o', str(so)], check=True)
        search.init(so)
        records = panel()
    match(records)
    write(args.out, records)
    for q in Q:
        for p in P:
            rows = [r for r, rec in records if rec and (r['p_s']*S, r['q_s']*S) == (p, q)]
            joint = [r for r in rows if r['initial_signs'] == 0]
            print(p//S, q//S, 'reversals', len(rows), 'joint', len(joint),
                  'late records', sum(r['m'] for r in joint))
            for k in ('exact','tails','reuse','block','best_simple','one_solver','horizon','free'):
                print(' ', k, sum(r[k] for r in joint), 'equal', sum(r[k] == r['exact'] for r in joint))


if __name__ == '__main__':
    main()
