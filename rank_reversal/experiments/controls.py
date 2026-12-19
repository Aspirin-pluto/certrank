"""Recompute the PAR-2 margins and the matched high-cutoff control."""
from metric_alignment import load_year, YEARS, budget_points, score_curves, BUDGETS, combinations, np, S, H, ROOT
from joint import gains, read, reveal, certify_ticks
from reuse import prefix

def margins():
    out=[]
    for year in YEARS:
        _,names,w=load_year(year)
        pts=budget_points(w)
        def curve(t,side='right'):
            return score_curves(w,t,'par2',side)
        full=np.hstack((curve(pts),curve(pts[1:],'left')))
        grids=[curve(np.array(BUDGETS)*S)]+[curve(np.rint(np.geomspace(30*S,H,k)).astype('int64')) for k in (6,12,24,48,96)]
        for i,j in combinations(range(len(names)),2):
            def margin(c):
                d=c[j]-c[i]
                return min(d.max(),-d.min())
            m=margin(full)
            if m>0:out.append([m]+[margin(c) for c in grids])
    a=np.array(out);print('Grid misses', (a[:,1:]<=0).sum(0))
    assert (a[:,1:]<=0).sum(0).tolist()==[240,205,129,80,58,36]
    for mask in [a[:,1]<=0,a[:,1]>0]:
        print('Leads above 0, 1, 5, 10 s', (a[mask,0,None]>np.array([0,1,5,10])*400*S).sum(0))
    assert ((a[:,1]<=0)&(a[:,0]>400*S)).sum()==149
    return a

def control():
    states=[0,0,0]; cost=0
    for y in YEARS[1:]:
        _,_,w=load_year(y); w=np.minimum(w,H)
        tier=np.random.default_rng(y).choice(4,size=w.shape)
        c=np.array([60,600,1250,3600])[tier]*S
        for row in read(ROOT/'results/long/joint_400_0_0.0.csv'):
            if int(row['year'])!=y:continue
            ij=[int(row[k]) for k in ('i','j')];t=w[:,ij];l=np.minimum(t,c[:,ij]);u=np.where(l<t,H,t)
            _,L,U,X,Y,ids=gains(l,u,t,30*S,H)
            count=int(L.max()>0)+int(U.min()<0);states[count]+=1
            assert count and min(int(row['kL']),int(row['kU']))>0
            chosen=prefix(L,X,set())|prefix(-U,Y,set());cost+=len(chosen)
            assert certify_ticks(*reveal(l,u,t,ids[sorted(chosen)].tolist()),30*S,H,0)=='R'
    print('High caps (0,1,2 signs), total',states,cost)
    assert states==[0,630,279] and cost==77218
if __name__=='__main__':
    margins();control()
