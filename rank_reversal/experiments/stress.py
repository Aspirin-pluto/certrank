"""PAR-2 certificates with independent timing intervals, in hundredths of a microsecond."""
from metric_alignment import YEARS, load_year, score_curves, BUDGETS, S, H, combinations, np

def scan(w,r):
    lo=np.where(w<=H,w*(100-r),200*H)
    hi=np.where(w<=H,w*(100+r),200*H)
    t=np.unique(np.clip(np.r_[lo.ravel(),hi.ravel(),30*S*100,100*H],30*S*100,100*H))
    def costs(a):
        return np.hstack([score_curves(a,t,'par2'),score_curves(a,t[1:],'par2','left')])
    low,high=costs(lo),costs(hi)
    return {(i,j) for i,j in combinations(range(len(low)),2) if (high[i]<low[j]).any() and (high[j]<low[i]).any()}

if __name__=='__main__':
    totals=np.zeros((5,2),dtype=int)
    for year in YEARS:
        _,names,w=load_year(year)
        grid=score_curves(w,np.array(BUDGETS)*S,'par2')
        detected={(i,j) for i,j in combinations(range(len(names)),2) if (grid[i]<grid[j]).any() and (grid[j]<grid[i]).any()}
        for k,r in enumerate([0,1,2,5,10]):
            certified=scan(w,r)
            if k: assert certified<=previous
            else: assert detected<=certified
            previous=certified
            totals[k]+=[len(certified-detected),len(certified&detected)]
        if year==2023:
            a,b=[w[:,names.index(s)] for s in ('SBVA-sbva_cadical','Kissat_MAB_prop')]
            for h in (780,5000):print(h,(np.minimum(b,h*S)-np.minimum(a,h*S)).sum()/(400*S))
    print(totals)
    assert totals.tolist()==[[240,1157],[187,1148],[141,1127],[29,959],[0,550]]
