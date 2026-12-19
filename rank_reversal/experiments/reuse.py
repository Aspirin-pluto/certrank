"""Two-order offline repair of independent certificates. Run with --check to verify."""
import sys
import csv
from decimal import Decimal, ROUND_FLOOR
import numpy as np
from joint import ROOT, inputs, gains, S, H, read, certify_ticks, reveal


def prefix(base, gain, fixed):
    # Selected records contribute for free at every budget.
    free = np.zeros(gain.shape[1], dtype=bool)
    free[list(fixed)] = True
    b = base + gain[:, free].sum(1)
    cols = np.flatnonzero(~free)
    valid = np.flatnonzero(base + gain.sum(1) > 0)
    g = gain[np.ix_(valid, cols)]
    order = np.argsort(-g, axis=1, kind='stable')
    k = (np.take_along_axis(g, order, 1).cumsum(1) + b[valid,None] <= 0).sum(1) + (b[valid] <= 0)
    i = int(k.argmin())
    return fixed | set(cols[order[i,:k[i]]])


def compute(row, mode="mixed"):
    y,i,j = (int(row[k]) for k in ('year','i','j'))
    n = int(row['n'])
    l,u,t = inputs(y,n,i,j,int(row['seed']),mode=mode)
    # For integer sums, strict comparison with n*eps*S is equivalent to
    # comparing with floor(n*eps*S) in the integer-threshold formulation.
    e = int((Decimal(row['eps']) * n * S).to_integral_value(rounding=ROUND_FLOOR))
    a = 30*S
    _,L,U,X,Y,ids = gains(l,u,t,a,H)
    L,U = L-e,U+e
    p,q = prefix(L,X,set()),prefix(-U,Y,set())
    pq,qp = prefix(-U,Y,p),prefix(L,X,q)
    opt = int(row['optimum'])
    assert (len(p),len(q),len(p|q)) == tuple(int(row[k]) for k in ('kL','kU','union'))
    for z in (pq,qp):
        assert opt <= len(z) <= len(p|q)
        assert certify_ticks(*reveal(l,u,t,ids[sorted(z)].tolist()),a,H,e)=='R'
    return [y,i,j,max(len(p),len(q)),len(p|q),len(pq),len(qp),min(len(pq),len(qp)),opt]


if __name__ == '__main__':
    folder = ROOT/'results/long'
    path = folder/'reuse.csv'
    rows = [compute(r) for r in read(folder/'joint_400_0_0.0.csv')]
    assert len(rows)==909
    names = 'year i j lower union positive_first negative_first best optimum'.split()
    if '--check' in sys.argv:
        assert rows == [[int(r[k]) for k in names] for r in read(path)]
    else:
        with path.open('w',newline='') as f:
            csv.writer(f).writerows([names]+rows)
    x=np.array(rows)[:,3:]
    print(names[3:],x.sum(0), (x==x[:, -1:]).sum(0))
