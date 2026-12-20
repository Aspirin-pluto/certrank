"""Decide whether Tails can be shortened on each joint margin domain.

From the supplement root: python -B experiments/tails_decisions.py
Inputs are the independently computed count, quota, Basic, path and LP
breakpoints and published timing profiles. Tails is recomputed from those
profiles. Exact costs are read only *after* fixing all decisions, for scoring.
Lengths are integer total microseconds on [low,high). The mean first divides
by each pair's entire joint domain, then weights every pair equally.
"""
import csv
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from domain import Domain
from profiles import cases, H, S
from tails_profile import thresholds

ROOT = Path(__file__).resolve().parents[1]
METHODS = ('Count', 'Count+LP', 'Quotas+LP', 'Basic', 'Path')
YEARS = (2025, 2026)
C = 60*S


def inputs(file, fields):
    """Project onto named fields. Never use an optimum as a test endpoint."""
    with (ROOT/file).open(newline='') as stream:
        for row in csv.DictReader(stream):
            key = tuple(int(row[x]) for x in ('year','i','j'))
            if key[0] in YEARS and int(row.get('c',60)) == 60:
                yield key, tuple(int(row[x]) for x in fields.split())


def decisions():
    count, paths, lp = {}, {}, {}
    for key,(m,h,cap) in inputs('results/caps.csv', 'm h count'):
        count[key,m-h] = cap
    for key,(m,h,base,path,I) in inputs('results/path_caps.csv', 'm h base path overlap'):
        paths[key,m-h] = base,path,I
    for key,(k,l,u,cut) in inputs('lp/breaks.csv', 'kI low high split'):
        assert l <= cut <= u
        lp[key,k] = l,u,cut
    assert paths.keys() == count.keys()

    predicted = {}
    for key,_,cols in cases(YEARS):
        d = Domain(cols)
        F,R = int(max(d.signs(C))), int(d.R)
        if F >= R:
            continue
        # Ascending thresholds by disclosure count k. At eta = threshold the
        # strict inequality has already failed, hence the use of bisect_right.
        T = thresholds(cols,30*S,C,H,F)[::-1]
        m = len(T)-1
        c = [count.get((key,k),F) for k in range(m+1)]
        I = [paths.get((key,k),(F,F,F))[2] for k in range(m+1)]
        assert c == sorted(c) and I == sorted(I)
        assert T[-1] == I[-1] == c[-1] == R
        points = set([F]+T+c+I)
        for k in range(m+1):
            bottom = I[k-1] if k else F
            if I[k] == bottom:
                continue
            l,u,cut = lp[key,k]
            assert (l,u) == (bottom,I[k])
            base,path,cap = paths[key,k]
            assert F <= base <= path <= cap
            points.update([cut,base,path])
        grid = sorted(points)
        assert grid[0] == F and grid[-1] == R
        profile = []
        for l,u in zip(grid,grid[1:]):
            kc,kI,t = [bisect_right(caps,l) for caps in (c,I,T)]
            b = kI - int(l < lp[key,kI][2])
            basic,path,_ = paths[key,kI]
            L = max(kc,b)
            assert L <= kI <= min(t,b+1)
            # Only use the guaranteed rounded cost b+1, never the output
            # of a particular LP solver. Basic and Path need no LP solve:
            # two constraints imply k* <= kI+1. The last two tests look
            # for a feasible list of size kI by their respective rules.
            bounds = [(kc,t), (L,min(t,b+1)), (kI,min(t,b+1)),
                      (kI,min(t,kI+int(l>=basic))),
                      (kI,min(t,kI+int(l>=path)))]
            assert all(lo1<=lo2<=hi2<=hi1 for (lo1,hi1),(lo2,hi2)
                       in zip(bounds,bounds[1:]))
            profile.append((l,u,t,bounds))
        predicted[key] = profile
    assert len(predicted) == 102 and {k for k,_ in lp} == set(predicted)
    return predicted


def check(predicted):
    truth = defaultdict(list)
    for key,row in inputs('results/tails_costs.csv','low high tails optimum'):
        truth[key].append(row)
    assert truth.keys() == predicted.keys()
    audit = {}
    for key,profile in predicted.items():
        actual = truth[key]
        assert profile[0][0] == actual[0][0] and profile[-1][1] == actual[-1][1]
        assert all(x[1] == y[0] for x,y in zip(actual,actual[1:]))
        counts = Counter()
        cursor = 0
        for l,u,t,bounds in profile:
            while l < u:
                x,y,t0,z = actual[cursor]
                assert x <= l < y and t0 == t
                width = min(u,y)-l
                counts['width'] += width
                for name,(low,high) in zip(METHODS,bounds):
                    assert low <= z <= high <= t
                    result = 'optimal' if low == t else 'shorter' if high < t else 'open'
                    counts[name,result] += width
                    if result == 'open':
                        counts[name,'open_optimal' if t == z else 'open_shorter'] += width
                    if low == high:
                        counts[name,'exact_size'] += width
                l += width
                cursor += int(l == y)
        assert cursor == len(actual) and counts['width'] == profile[-1][1]-profile[0][0]
        audit[key] = counts
    return audit


def display(v,digits=8):
    n,r = divmod(round(v*10**digits),10**digits)
    return f'{n}.{r:0{digits}d}'


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    audited = check(decisions())
    measures = ['optimal','shorter','open','open_optimal','open_shorter','exact_size']
    lines = []
    with (ROOT/'results/tails_decisions.csv').open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['group','pairs','method']+[x+'_pct' for x in measures]+['open_pairs'])
        for year in (*YEARS,'All'):
            block = [vals for key,vals in audited.items() if key[0] == year or year == 'All']
            for method in METHODS:
                rates = [sum(Fraction(100*v[method,x],v['width']) for v in block)/len(block)
                         for x in measures]
                assert sum(rates[:3]) == 100 and rates[2] == rates[3]+rates[4]
                writer.writerow([year,len(block),method]+[display(x) for x in rates]+
                                [sum(v[method,'open']>0 for v in block)])
                if year == 'All':
                    lines.append(' & '.join([method]+[display(x,2) for x in rates[:3]])+r' \\')
                    if method == 'Basic':
                        baseline = rates[2]
                    if method == 'Path':
                        print('Basic unresolved width settled by Path (% of the mean unresolved fraction):',
                              display(100*(baseline-rates[2])/baseline))
    (ROOT/'tables/tails_decisions.tex').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(*lines,sep='\n')


if __name__ == '__main__':
    main()
