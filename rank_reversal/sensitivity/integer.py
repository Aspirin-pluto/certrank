"""Restrict both winning budgets to whole seconds. Keep all archived solve times."""
from common import (HERE, S, A, C, H, TARGET, MODES, Counter, TemporaryDirectory,
                    np, options, csv_result, pairs, references, compile_search,
                    gap, loss_rows, exact_cost)


def replay(exact, cols):
    # Every jump in either adverse completion occurs at an observed solve,
    # at 60 s + 1 microsecond, or at H. Retain both integer ends of each
    # constant-status segment. Each possible disclosure list is affine there.
    knots = np.r_[A,C+1,H,cols.ravel()]
    first = ((knots+S-1)//S)*S
    z = np.unique(np.r_[first,first-S])
    z = z[(z>=A)&(z<=H)]
    left = np.zeros_like(z)
    g = gap(cols,z,left)
    # Independent check of the observed extrema over all 4,971 budgets.
    grid = np.arange(A,H+1,S,dtype=np.int64)
    all_gaps = gap(cols,grid,np.zeros_like(grid))
    assert (g.min(), g.max(), g[-1]) == (all_gaps.min(), all_gaps.max(), all_gaps[-1])
    if min(g.max(), -g.min()) < TARGET:
        return {}
    mask = (cols>C)&(cols<=H)
    rows = [loss_rows(cols,mask,w,z,left) for w in (0,1)]
    values = {'Free': exact_cost(exact,rows,[cols,cols],mask,'Free')}
    if abs(g[-1]) >= TARGET:
        w = int(g[-1]<0)
        assert rows[w][1][-1] == H
        rows[w] = tuple(r[-1:] for r in rows[w])
        values['Horizon'] = exact_cost(exact,rows,[cols,cols],mask,'Horizon')
    return values


def main():
    args = options(__doc__)
    root = args.root.resolve()
    rows, values = [], {}
    with TemporaryDirectory() as tmp:
        exact = compile_search(root,tmp)
        for key,names,cols in pairs(root):
            got = replay(exact,cols)
            values.update({(key,mode):k for mode,k in got.items()})
            rows.append(dict(year=key[0],i=key[1],j=key[2],solver_i=names[0],
                             solver_j=names[1],m=int(((cols>C)&(cols<=H)).sum())))
    # Baselines are read only after every whole-second optimum has been found.
    baseline = references(root)
    assert values.keys() == baseline.keys()
    assert len(rows)==402 and all(values[k]>=v for k,v in baseline.items())
    for r in rows:
        key = r['year'],r['i'],r['j']
        for mode in MODES:
            r[mode.lower()+'_continuous'] = baseline.get((key,mode),-1)
            r[mode.lower()+'_integer'] = values.get((key,mode),-1)
    changed = Counter(m for k,m in values if values[k,m] != baseline[k,m])
    assert changed == {'Free':22,'Horizon':8}
    assert (baseline[(2025,3,6),'Free'],values[(2025,3,6),'Free']) == (217,302)
    for name,table in [('continuous',baseline),('whole seconds',values)]:
        matched = [(v,table[k,'Free']) for (k,m),v in table.items() if m=='Horizon']
        summary = (len(matched),sum(x>y for x,y in matched),
                   sum(x for x,y in matched),sum(y for x,y in matched))
        assert summary == ((102,72,27859,24607) if table is baseline else
                           (102,72,27879,24787))
        print(name,'matched, strict savings, Horizon total, Free total', *summary)
    print('More disclosures on the integer grid',dict(changed))
    csv_result(HERE/'integer.csv',rows,args.verify)


if __name__ == '__main__':
    main()
