"""Verify preset.py results against the raw profiles, without the branch solver.

Run python -B experiments/check_preset.py [--results DIR] [--csv FILE].
The optional CSV exports counts and bounds from three variants of the quota
scan, each using the strict margin as floor.
"""
import argparse
import csv
from itertools import accumulate
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from profiles import ROOT, S, H, cases
import fold

C = 60*S
ELL = C+1
T = 400*S
METHODS = ('exact','tails','reuse_p','reuse_q','block','only_A','only_B')
COSTS = METHODS + ('reuse','one_solver','best_simple')


def key(r):
    return tuple(int(r[k]) for k in ('year','i','j','p_s','q_s'))


def index(path):
    with path.open(newline='') as f:
        rows = list(csv.DictReader(f))
    result = {tuple(int(r[k]) for k in ('year','i','j')): r for r in rows}
    assert len(rows) == len(result)
    return result


def price(t, d):
    return t if t <= d else 2*d


def lead(cols, hidden, s, d):
    def cost(k):
        fill = H if s == k else ELL
        return sum(price(fill if 2*r+k in hidden else v, d)
                   for r, v in enumerate(cols[k]))
    return cost(1-s)-cost(s)


def prefix_costs(ids, losses, s):
    return list(accumulate((losses[z][s] for z in ids), initial=0))


def check_one(ids, values, p, loss, room, h):
    """Exclude h+1 omissions on a single solver by splitting at p.

    For every possible early count require the individual and combined
    allowances to cover the corresponding cheapest losses in both groups.
    These necessary conditions suffice to exclude h+1 in this data set.
    """
    groups = [[z for z in ids if (values[z] <= p) == early] for early in (True, False)]
    lower = []
    for g in groups:
        triples = [(x,y,x+y) for x,y in (loss[z] for z in g)]
        lower.append([list(accumulate(sorted(row[k] for row in triples), initial=0))
                      for k in range(3)])
    for e in range(max(0,h+1-len(groups[1])), min(h+1,len(groups[0]))+1):
        assert any(lower[0][k][e]+lower[1][k][h+1-e] > cap
                   for k,cap in enumerate((*room, sum(room))))


def check_rules(cols, deadlines, gaps, r, rec):
    """Recompute each baseline using scalar prices and monotone block ends."""
    values = {2*i+s:v for s,col in enumerate(cols)
              for i,v in enumerate(col) if C < v <= H}
    masks = set(values)
    m = len(masks)
    assert m == r['m']
    public = [int(lead(cols, masks, s, d) > T) for s,d in enumerate(deadlines)]
    assert public == [r['public_p'],r['public_q']] and sum(public) == r['initial_signs']
    for k in METHODS:
        hidden = set(rec[k]['hidden'])
        assert hidden <= masks and len(hidden) == len(rec[k]['hidden']) == m-r[k]
        actual = [lead(cols, hidden, s, d) for s,d in enumerate(deadlines)]
        assert actual == rec[k]['lead_us'] and min(actual) > T
        assert r[k] >= r['exact']
    loss = {}
    for z,v in values.items():
        def penalty(s,d):
            return (price(H,d)-price(v,d) if z%2 == s else price(v,d)-price(ELL,d))
        loss[z] = [penalty(s,d) for s,d in enumerate(deadlines)]
    room = [g-T-1 for g in gaps]
    for s,k in enumerate(('reuse_p','reuse_q')):
        left = masks.copy()
        for win in (s,1-s):
            total = sum(loss[z][win] for z in left)
            for z in sorted(left, key=lambda z: (-loss[z][win],-loss[z][1-win],z)):
                if total <= room[win]:
                    break
                left.remove(z)
                total -= loss[z][win]
        assert left == set(rec[k]['hidden'])
    longest = tail = 0
    for s,k in enumerate(('only_A','only_B')):
        ids = sorted((z for z in values if z%2 == s), key=lambda z:(values[z],z))
        assert set(rec[k]['hidden']) <= set(ids)
        check_one(ids, values, deadlines[0], loss, room, m-r[k])
        pref = [prefix_costs(ids, loss, side) for side in (0,1)]
        end = 0
        for first in range(len(ids)+1):
            end = max(first,end)
            while end < len(ids) and all(a[end+1]-a[first] <= u for a,u in zip(pref,room)):
                end += 1
            longest = max(longest, end-first)
            # For Tails the prefix alone must suffice for this solver's win.
            if pref[s][-1]-pref[s][first] <= room[s]:
                tail = max(tail, end-first)
    assert (m-longest, m-tail) == (r['block'],r['tails'])
    assert r['reuse'] == min(r['reuse_p'],r['reuse_q'])
    assert r['one_solver'] == min(r['only_A'],r['only_B']) <= r['block']
    assert r['best_simple'] == min(r[k] for k in ('block','reuse','tails'))


def check_scans(cols, deadlines, gaps, r):
    """Bracketing the exact list size by quota and path proves minimality."""
    sites = [(d,0,g,s) for s,(d,g) in enumerate(zip(deadlines,gaps))]
    row = {k:r[k] for k in ('year','i','j','p_s','q_s','m','exact')}
    for mode, label in enumerate(('original','folded','minimum_total')):
        raw, _, _ = fold.scan_pair(cols, sites, ELL, H, T, mode)
        m = r['m']
        assert len(raw) == m+1
        count, quota, path = [m-max(h for h,z in enumerate(raw) if z[k] > T)
                              for k in range(3)]
        assert count <= quota == r['exact'] == path
        if not mode:
            row.update(count=count, quota=quota, path=path)
        assert row['count'] == count
        row[label+'_tested'] = sum(z[7] for z in raw)
    return row


def run(root):
    tables = {}
    for q, name in [(5000,'preset.csv'),(4999,'preset_4999.csv')]:
        with (root/name).open(newline='') as f:
            rows = [{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]
        assert len(rows) == 804 and all(r['q_s'] == q for r in rows)
        tables.update({key(r):r for r in rows})
    assert len(tables) == 1608
    with (root/'preset_witnesses.jsonl').open() as f:
        items = list(map(json.loads,f))
    witnesses = {key(r):r for r in items}
    assert len(witnesses) == len(items)
    htab = index(ROOT/'results/anchored.csv')
    ftab = index(ROOT/'results/heldout_exact.csv')
    output = []
    for pair, names, cols in cases([2025,2026]):
        def gap(d):
            sums = [sum(price(t,d) for t in col) for col in cols]
            return sums[1]-sums[0]
        diffs = {z:gap(z*S) for z in (1000,2500,4999,5000)}
        m = sum(C < t <= H for col in cols for t in col)
        last = sum(4999*S < t <= H for col in cols for t in col)
        assert last == 0
        h = htab[pair]
        u = ftab.get(pair)
        if u:
            assert tuple(u[k] for k in ('A','B')) == names
        for p in (1000,2500):
            matched = []
            for q in (5000,4999):
                k = (*pair,p,q)
                r = tables.pop(k)
                assert (r['m'],r['last_second']) == (m,last)
                assert (r['horizon'],r['horizon_public']) == (int(h['exact']),int(h['initial_signs']))
                target = (int(u['free']),int(u['initial_signs'])) if u else (-1,-1)
                assert (r['free'],r['free_public']) == target
                gp, gq = diffs[p], diffs[q]
                assert (gp,gq) == (r['gap_p_us'],r['gap_q_us'])
                reverse = gp > T and gq < -T or gq > T and gp < -T
                matched.append((reverse,r['A'],r['B']))
                if not reverse:
                    assert all(r[z] == -1 for z in ('A','B','public_p','public_q','initial_signs')+COSTS)
                    continue
                rec = witnesses.pop(k)
                a,b = (0,1) if gp > 0 else (1,0)
                assert (rec['A'],rec['B']) == (r['A'],r['B']) == (pair[1+a],pair[1+b])
                oriented = cols[a],cols[b]
                deadlines, gaps = (p*S,q*S), (abs(gp),abs(gq))
                check_rules(oriented, deadlines, gaps, r, rec)
                output.append(check_scans(oriented, deadlines, gaps, r))
                assert 0 <= r['free'] <= r['exact']
                if q == 5000:
                    assert r['free'] <= r['horizon'] <= r['exact']
            assert matched[0] == matched[1]
    assert not tables and not witnesses
    return output


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=ROOT/'results')
    ap.add_argument('--csv', type=Path)
    args = ap.parse_args()
    with TemporaryDirectory() as tmp:
        fold.build(tmp)
        rows = run(args.results)
    if args.csv:
        with args.csv.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    for q in (5000,4999):
        for p in (1000,2500):
            sub = [r for r in rows if (r['p_s'],r['q_s']) == (p,q)]
            print(p,q,'reversals',len(sub),'count tight',sum(r['count']==r['exact'] for r in sub),
                  'tested',*(sum(r[s+'_tested'] for r in sub) for s in ('original','folded','minimum_total')))
    print('PASS 1608 pair classifications,',len(rows),'optima,',len(rows)*len(METHODS),'witnesses')


if __name__ == '__main__':
    main()
