"""Optional stress test for independently uncertain visible times within 5 ms."""
import json
from common import (HERE, S, A, C, H, ELL, TARGET, DEN, MODES, N, Counter,
                    TemporaryDirectory, np, options, csv_result, pairs, references,
                    compile_search, gap, loss_rows, exact_cost)

HALF = 5000


def events(cols):
    knots = np.unique(np.r_[A,ELL,H,cols.ravel()])
    knots = knots[(knots>=A)&(knots<=H)]
    return np.repeat(knots,2)[1:], np.arange(2*len(knots)-1) % 2


def adverse(cols,winner):
    # Every recorded success may vary independently by half a centisecond.
    # Failure statuses, checkpoint membership and the hidden interval stay fixed.
    shifts = np.array([HALF if s==winner else -HALF for s in (0,1)])[:,None]
    v = np.where(cols<=H,np.clip(cols+shifts,0,H),cols)
    assert np.array_equal(v<=C,cols<=C)
    return v


def classifications(visible, optimistic):
    early, final, any_site = [], [], []
    for w in (0,1):
        v = visible[1-w if optimistic else w]
        z,left = events(v)
        lead = (1-2*w)*gap(v,z,left)
        early.append(lead[:-1].max()>=TARGET)
        final.append(lead[-1]>=TARGET)
        any_site.append(lead.max()>=TARGET)
    return dict(Free=all(any_site),
                Horizon=any(early[w] and final[1-w] for w in (0,1)))


def robust_costs(cols,exact):
    mask = (cols>C)&(cols<=H)
    visible = [adverse(cols,w) for w in (0,1)]
    lo,hi = (classifications(visible,b) for b in (False,True))
    # A positive pessimistic check gives common witnesses. A negative optimistic
    # check rules out every reversal. On these inputs the two decisions agree.
    assert lo == hi
    if not lo['Free']:
        return {}
    rows = [loss_rows(v,mask,w,*events(v)) for w,v in enumerate(visible)]
    out = {'Free':exact_cost(exact,rows,visible,mask,'Free')}
    if lo['Horizon']:
        w = int(cols[1].sum() < cols[0].sum())
        assert rows[w][1][-1] == H and rows[w][2][-1] == 0
        rows[w] = tuple(r[-1:] for r in rows[w])
        out['Horizon'] = exact_cost(exact,rows,visible,mask,'Horizon')
    return out


def archived_lists(root):
    records = {}
    for mode,name,field in [('Horizon','anchor_reference','exact'),
                            ('Free','heldout_witnesses','free')]:
        with (root/f'results/{name}.jsonl').open() as f:
            for line in f:
                r = json.loads(line)
                key = r['year'],r['i'],r['j']
                reverse = mode=='Horizon' and r['A']!=r['i']
                records[key,mode] = (reverse, r[field])
    return records


def original_list(cols,mode,archive):
    reverse, rec = archive
    if reverse:
        cols = cols[::-1]
    hidden = (cols>C)&(cols<=H)
    ids = np.asarray(rec['disclosed'])
    assert len(set(ids)) == len(ids) == rec['k'] and hidden[ids%2,ids//2].all()
    hidden[ids%2,ids//2] = False
    fixed, retimed = True, True
    for w,k in enumerate(('positive','negative')):
        q = rec[k]['budget_num']
        for case,v in enumerate((cols.copy(),adverse(cols,w))):
            v[w,hidden[w]] = H
            v[1-w,hidden[1-w]] = ELL
            costs = np.where(v*DEN<=q,v*DEN,2*q).sum(axis=1)
            observed = int(costs[1-w]-costs[w])
            if case == 0:
                assert observed == rec[k]['gap_sum_num'] > N*S*DEN
            fixed = fixed and observed > N*S*DEN
        z,left = events(v)
        lead = (1-2*w)*gap(v,z,left)
        best = lead.max() if mode=='Free' else (lead[-1] if w else lead[:-1].max())
        retimed = retimed and bool(best>=TARGET)
    assert not fixed or retimed
    return int(fixed),int(retimed)


def main():
    args = options(__doc__)
    root = args.root.resolve()
    values = {}
    with TemporaryDirectory() as tmp:
        exact = compile_search(root,tmp)
        for key,_,cols in pairs(root):
            for mode,k in robust_costs(cols,exact).items():
                values[key,mode] = k
    baseline, archive = references(root), archived_lists(root)
    assert values.keys() == baseline.keys() == archive.keys()
    rows = []
    for key,_,cols in pairs(root):
        for mode in MODES:
            if (key,mode) not in values:
                continue
            a = archive[key,mode]
            k, old = values[key,mode],baseline[key,mode]
            fixed, retimed = original_list(cols,mode,a)
            assert k>=old==a[1]['k'] and (not retimed or k==old)
            rows.append(dict(year=key[0],i=key[1],j=key[2],mode=mode,nominal=old,
                             fixed=fixed,retimed=retimed,robust=k))
    for mode in MODES:
        sub = [r for r in rows if r['mode']==mode]
        stats = (len(sub),sum(r['fixed'] for r in sub),sum(r['retimed'] for r in sub),
                 sum(r['nominal']==r['robust'] for r in sub))
        assert stats == ((104,10,100,101) if mode=='Free' else (102,15,102,102))
        print(mode,'reversals, fixed, retimed, unchanged minimum',*stats)
    matched = [(v,values[key,'Free']) for (key,m),v in values.items() if m=='Horizon']
    summary = (sum(x>y for x,y in matched),sum(x for x,y in matched),sum(y for x,y in matched))
    assert summary == (72,27859,24610)
    print('Matched strict savings, Horizon total, Free total',*summary)
    csv_result(HERE/'rounding.csv',rows,args.verify)


if __name__ == '__main__':
    main()
