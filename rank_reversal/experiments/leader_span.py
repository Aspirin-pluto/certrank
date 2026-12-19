"""Total length of budget intervals with a unique PAR-2 leader, in seconds."""
from fractions import Fraction as F
import json
import numpy as np
import metric_alignment as m


def measure(year):
    _, names, w = m.load_year(year)
    x = m.budget_points(w)
    a = m.score_curves(w, x, 'par2').T
    b = m.score_curves(w, x[1:], 'par2', 'left').T
    grid = np.stack([m.scores(w,h)[1] for h in m.BUDGETS])
    seen = set(np.where(grid == grid.min(1,keepdims=True))[1])
    spans = {}
    for i, name in enumerate(names):
        if i in seen:
            continue
        L = a[:-1]-a[:-1,[i]]
        R = b-b[:,[i]]
        L[:,i] = R[:,i] = 1
        width = F(0)
        for t in np.flatnonzero(((L>0)|(R>0)).all(1)):
            low = max([0]+[F(int(-l),int(r-l)) for l,r in zip(L[t],R[t]) if l<0])
            high = min([1]+[F(int(l),int(l-r)) for l,r in zip(L[t],R[t]) if r<0])
            if high>low:
                width += F(int(x[t+1]-x[t]),int(m.S))*(high-low)
        if width:
            spans[name] = float(width)
    assert sum(spans.values())<=4970
    return spans

if __name__=='__main__':
    reference=json.loads((m.ROOT/'results/leader_span.json').read_text())
    for y in m.YEARS:
        spans=measure(y)
        assert spans=={k:v for k,v in reference[str(y)].items() if v}
        print(y,sum(spans.values()))
