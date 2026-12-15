from audit import *
from summarize import avg,col,select
def summary(out):
    census=read(out/'census.csv')
    for y in FILES:
        sub=select(census,year=y)
        print(y,len(sub),'a1-n80',len(select(sub,state80_a1='R')), 'selected',select(sub,selected=1)[0]['state80_a1'])
    for name in ('400_high_0','400_high_0.5','400_mixed_0','400_mixed_0.5','80_mixed_0'):
        sub=[v for v in census if v[name+'_truth']=='R']
        print(name,len(sub),Counter(v[name+'_missing'] for v in sub))
    for path in sorted(out.glob('joint_*.csv')):
        q=read(path)
        exact=select(q,status='exact')
        u,b=[col(exact,x) for x in ['union','optimum']]
        print(path.name,len(q),len(b),'worse',sum(u>b),u.sum(),b.sum(),round(100*(u.sum()/b.sum()-1),4),max(u-b),'coupled',sum(col(q,'kL')*col(q,'kU')>0))
    scale=read(out/'scale.csv')
    for name in ['dp','bb']:
        for v in (1,1000,1000000):
            sub=select(scale,method=name,scale=v)
            z=select(sub,status='exact')
            print(name,v,Counter(r['status'] for r in sub),'max m',max(col(z,'m')),'p50 ms',round(np.median(col(z,'seconds'))*1000,3),'peak exact/all MiB',max(col(z,'peak_MiB')),max(col(sub,'peak_MiB')))
    progress=read(out/'progress.csv')
    for y in FILES:
        for k in (25,50,75,100):
            print(y,k,[round(avg(select(progress,year=y,arm=a,pct=k),'settled'),3) for a in ['global','cycle','degree']])
        from summarize import ci
        d=[[float(r['settled']) for r in select(progress,year=y,arm=a,pct=50)] for a in ['global','cycle','degree']]
        print('degree versus cap, percentage point of query budget = 50',y,[float(x) for x in ci(np.subtract(d[2],d[0]))])
    cuts=read(out/'cuts.csv')
    for h in (30,1000,5000):print(h,Counter(r['cut'] for r in select(cuts,h=h)))
    print('shared',read(out/'frontier.csv')[::10][:6])
if __name__=='__main__':summary(Path(sys.argv[1]))
