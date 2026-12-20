"""Check <=3 blocks at exact integer ceiling Z in all recorded 2025/26 tasks.
Use --last to restrict to K(1). In min_blocks, -1 certifies >3 needed.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import sys
import numpy as np
from three_blocks import Side, solve, verify, raw, S


def read(path):
    with path.open() as f:
        return [{k:int(v) for k,v in row.items()} for row in csv.DictReader(f)
                if int(row['year']) in (2025, 2026)]


def key(r):
    return tuple(r[k] for k in ('year', 'i', 'j', 'p'))


def one_task(args):
    r, w, rr = args
    y, i, j, p = key(r)
    A, B = r['A'], r['B']
    lead = np.array(raw(w, p*S, []))
    assert lead.tolist() == [r['lead_p_us'],r['lead_q_us']]
    a, b = [Side(w[:,s], s, p*S) for s in (0,1)]
    assert a.n+b.n == r['m']
    ans = []
    for z in rr:
        target = z['exact']
        h = z['h']
        assert target > len(w)*S and z['m'] == r['m'] and z['k'] == r['m']-h
        cap = lead-target
        hidden, count = solve(a, b, h, np.array([*cap, cap.sum()]))
        if hidden is not None:
            na, nb, gp, gq = verify(w, p*S, hidden, h, target-1, count)
            assert min(gp, gq) == target
            assert (max(na,nb) <= 1) == (z['blocks'] == target)
        else:
            assert z['blocks'] < target
            na = nb = gp = gq = -1
        ans.append(dict(year=y,i=i,j=j,p=p,A=A,B=B,m=r['m'],h=h,k=z['k'],
                        last=int(z['k'] == r['exact1']),exact=target,
                        min_blocks=count,A_blocks=na,B_blocks=nb,
                        lead_p_us=gp,lead_q_us=gq,
                        hidden_ids=' '.join(map(str, sorted(hidden or [])))))
    return ans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--last',action='store_true')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--workers',type=int,default=4)
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path.insert(0,str(root/'experiments'))
    from profiles import load
    direct = read(root/'audit/direct_fixed.csv')
    curve = read(root/'audit/record_curve.csv')
    assert (len(direct),len(curve)) == (72,1768)
    data = {y:load(y)[2] for y in (2025,2026)}
    tasks = []
    for r in direct:
        rr = [z for z in curve if key(z)==key(r)]
        assert [z['h'] for z in rr] == list(range(r['m']-r['exact1']+1))
        w = data[r['year']][:,[r['A'],r['B']]]
        tasks.append((r,w,rr[-1:] if args.last else rr))
    out = args.out or root/'audit'/('ceiling_last.csv' if args.last else 'ceiling_blocks.csv')
    ans = []
    with out.open('w',newline='') as f, ProcessPoolExecutor(max_workers=args.workers) as pool:
        for group in pool.map(one_task,tasks):
            if not ans:
                writer = csv.DictWriter(f,fieldnames=list(group[0]),lineterminator='\n')
                writer.writeheader()
            writer.writerows(group)
            f.flush()
            ans.extend(group)
    for rows in ([z for z in ans if z['last']], ans)[:1 if args.last else 2]:
        print('n',len(rows),'minimum blocks (-1 means >3)',sorted(Counter(z['min_blocks'] for z in rows).items()))
        print('tasks needing >3',len({key(z) for z in rows if z['min_blocks']<0}))
        if len(rows)==72:
            print('last >3',[(key(z),z['k'],z['exact']) for z in rows if z['min_blocks']<0])


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    main()
