"""Independent total-loss test for 2026 pair 0,1 at h=12 using only raw scores."""
from profiles import S,H,cases
from math import gcd
from collections import defaultdict

def main():
    key,names,cols=next(cases([2026]))
    assert key==(2026,0,1)
    ell=60*S+1
    n=len(cols[0])
    h=12
    # Orient by winner at the horizon, using the PAR-2 definition directly.
    def cost(t,z,left=False):
        return t if t<=z-int(left) else 2*z
    A,B=sorted(cols,key=lambda col:-sum(cost(t,H) for t in col))
    late=[(s,t) for s,v in enumerate((A,B)) for t in v if ell<=t<=H]
    m=len(late)
    yfull=sum(cost(t,H) for t in A)-sum(cost(t,H) for t in B)
    assert yfull>0
    knots={ell,H}|{t for s,t in late}
    best={k:0 for k in ('full','least')}
    actual={k:0 for k in best}
    winners={}
    cells=0
    for p in sorted(knots):
        for left in (False,True):
            if (p,left) in ((H,False),(ell,True)):continue
            xfull=sum(cost(t,p,left) for t in B)-sum(cost(t,p,left) for t in A)
            if xfull<=0:continue
            # Compute both single-record losses using adverse endpoints.
            groups=[[],[],[],[]]
            for s,t in late:
                x=(cost(H,p,left)-cost(t,p,left) if s==0 else
                   cost(t,p,left)-cost(ell,p,left))
                y=(cost(t,H)-cost(ell,H) if s==0 else
                   cost(H,H)-cost(t,H))
                groups[2*int(t>p-int(left))+s].append((x,y,t))
            # Within each early group total loss is constant; within each
            # late group first loss is constant. Keep least y in late groups.
            for g in groups[:2]:
                assert len({x+y for x,y,t in g})<=1
                g.sort()
            for g in groups[2:]:
                assert len({x for x,y,t in g})<=1
                g.sort(key=lambda item:item[1])
            common=[gcd(*(x-group[0][0] for x,y,t in group)) for group in groups[:2]]
            mins=defaultdict(list)
            for i in range(h+1):
                for j in range(h-i+1):
                    for a in range(h-i-j+1):
                        b=h-i-j-a
                        quotas=i,j,a,b
                        if any(k>len(g) for k,g in zip(quotas,groups)):continue
                        low=[item for g,k in zip(groups,quotas) for item in g[:k]]
                        high=[item for t,(g,k) in enumerate(zip(groups,quotas))
                              for item in (g[len(g)-k:] if t<2 else g[:k])]
                        total=sum(x+y for x,y,_ in low)
                        assert total==sum(x+y for x,y,_ in high)
                        lossmin=sum(x for x,y,_ in low)
                        lossmax=sum(x for x,y,_ in high)
                        f,g=xfull,yfull-total
                        upper=min(f-lossmin,g+lossmax,(f+g)//2)
                        # All possible x are congruent to lossmin modulo step.
                        # Bound the tent by its largest value on this lattice.
                        step=gcd(*(v for v,g0,k in zip(common,groups,quotas) if 0<k<len(g0)))
                        if step:
                            near=lossmin+step*((f-g-2*lossmin)//(2*step))
                            upper=min(upper,max(min(f-L,g+L) for L in (near,near+step)))
                        value,choice=max((min(f-L,g+L),c) for L,c in ((lossmin,low),(lossmax,high)))
                        mins[i+b].append((total,upper,value,quotas,choice))
            for e,pool in mins.items():
                cells+=1
                lowest=min(row[0] for row in pool)
                # A witness for the one interior optimum, found by testing
                # 3-tuples after the first six early A solves. Verify its
                # multiplicities, total loss and worst-case scores directly.
                if (p,left,e)==(3426470000,True,9):
                    times=[6186,6583,7088,7115,7260,7428,7701,80658,225279,
                           382756,407848,463842]
                    avail=groups[0]+groups[2]
                    choice=[]
                    for t in times:
                        item=next(v for v in avail if v[2]==t*10000)
                        avail.remove(item)
                        choice.append(item)
                    assert sum(int(t<p) for x,y,t in choice)==e and len(choice)==h
                    assert sum(x+y for x,y,t in choice)==lowest
                    actual['least']=min(xfull-sum(x for x,y,t in choice),
                                        yfull-sum(y for x,y,t in choice))
                    winners['least']=(p,left,xfull,yfull,e,lowest,lowest,(9,0,3,0),choice)
                for total,upper,value,quotas,choice in pool:
                    for k in ('full','least'):
                        if k=='least' and total>lowest:continue
                        best[k]=max(best[k],upper)
                        if value>actual[k]:
                            actual[k]=value
                            winners[k]=(p,left,xfull,yfull,e,lowest,total,quotas,choice)

    print('2026',names, 'n',n,'late',m,'hidden',h,'list length',m-h)
    assert best==actual=={'full':6599270007,'least':4551890000}
    for k in best:
        p,left,gp,gq,e,lowest,total,quotas,choice=winners[k]
        a=gp-sum(x for x,y,t in choice)
        b=gq-sum(y for x,y,t in choice)
        assert min(a,b)==best[k]
        print(k,'upper',best[k],'achieved',actual[k],'mean seconds',best[k]/(n*S))
        print(' p',p,'left limit',left,'e',e,'r',h-e,'least total',lowest,
              'total',total,'quotas',quotas,'guaranteed leads',a,b)
        print(' omitted times (us), grouped by quota:',*[t for x,y,t in choice])
    print('PASS all',cells,'site/count cells, upper bounds attained in both scans.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    main()
