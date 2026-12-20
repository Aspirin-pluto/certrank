"""Generate Figures 3–5, or the separate Satsuma timeline with --satsuma."""
from pathlib import Path
from fractions import Fraction
from itertools import combinations
import csv, json, sys, math
import numpy as np
from plate import Plate, scale
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'experiments'))
import check_satsuma as sat
from test_tails_gap import instance

def timeline():
    with (root/'results/heldout_witnesses.jsonl').open() as f:
        w,=(r for r in map(json.loads,f) if (r['year'],r['i'],r['j'])==(2026,9,10))
    free=sat.late-set(w['tails']['disclosed'])
    assert free==sat.late-set(w['free']['disclosed'])
    assert free=={j for j in sat.late if j%2 and 75960000<=sat.times[j]<=324720000}
    assert len(free)==50 and len(sat.late)==304
    left,right=72880000,3519110000
    assert min(sat.times[j] for j in free)==75960000 and max(sat.times[j] for j in free)==324720000
    assert sat.gap[right,True]==max(sat.gap.values()) and -sat.gap[left,True]==438930000
    assert sat.gap[right,True]-sum(sat.losses((right,True),0)[j] for j in free)==454020050
    assert all(sat.losses((left,True),1)[j]==0 for j in free)
    g=Plate("witnesses",83)
    pos=scale(math.log(60),math.log(5000),55,377)
    def x(t):return pos(math.log(t))
    g.axis(55,377,25,72,[(x(t),str(t)) for t in (60,100,200,500,1000,2000,5000)],xlabel='Solve time (s, log scale)')
    for k,y in [(0,60.5),(1,36)]:
        g.label(48,y,'Satsuma '+str(k+9),'east',8.55)
        g.line(55,y,377,y,'fine')
        for j in sorted(sat.late):
            if j%2==k:
                z=x(sat.times[j]/1e6)
                w=5.7 if j in free else 4.5
                g.line(z,y-w,z,y+w,'blue,line width=.86bp' if j in free else 'ink,line width=.49bp')
    for t,lab,offset,anchor in [(left/1e6,r'Satsuma 10 wins at $72.88^{-}$',3,'west'),
                                (right/1e6,r'Satsuma 9 wins at $3519.11^{-}$',-3,'east')]:
        g.line(x(t),26,x(t),76,'rust,dash pattern=on 2.3bp off 1.55bp,line width=.7bp')
        g.label(x(t)+offset,75,lab,anchor,9,'rust')
    lo=x(min(sat.times[j] for j in free)/1e6); hi=x(max(sat.times[j] for j in free)/1e6)
    mid=(lo+hi)/2
    g.path([(lo,43),(lo,48),(mid-23,48)],'blue,line width=.48bp')
    g.path([(mid+23,48),(hi,48),(hi,43)],'blue,line width=.48bp')
    g.label(mid,48,'50 hidden',size=8.55,c='blue')
    g.finish()

def event():
    import metric_alignment as m
    _,names,data=m.load_year(2022)
    columns=data[:,[names.index('kissat-els-v1'),names.index('kissat-els-v3')]]
    def value(t,before=False):
        a,b=np.where(columns<=t-int(before),columns,2*t).sum(axis=0)
        return int(b-a)
    x,y=41068800,41398300
    events=sorted({30000000,5000000000}|{int(t) for t in columns.ravel() if 30000000<=t<=5000000000})
    assert len(events)==499 and max(map(value,events))==-898153
    assert [t for t in events[1:] if value(t,True)>0]==[y]
    assert [t for t in events if 40800000<t<41650000]==[x,y]
    assert [value(x,True),value(x),value(y,True),value(y),value(41300000)]==[-41966953,-898153,1078847,-40319453,489047]
    slope=Fraction(value(y,True)-value(x),y-x)
    cross=x-value(x)/slope
    assert slope==6 and y-cross==Fraction(1078847,6)
    print('2022: unique positive interval (s)',float(cross/10**6),y/1e6,'width (ms)',float((y-cross)/1000))
    g=Plate('event',110)
    L,R=34,186
    a=scale(40.8,41.65,L,R)
    b=scale(-47,7,26,106)
    z0,z1=x/1e6,y/1e6
    g.axis(L,R,26,106,[(a(t),f'{t:.1f}') for t in (40.8,41,41.2,41.4,41.6)],[(b(t),'$%d$'%t) for t in (-40,-20,0)],r'(a) Time limit $z$ (s)',r'Total gap $G(z)$ (s)',26)
    g.line(L,b(0),R,b(0),'ref')
    for t,u,l in [(40800000,x,True),(x,y,True),(y,41650000,False)]:
        g.line(a(t/1e6),b(value(t)/1e6),a(u/1e6),b(value(u,l)/1e6),'main' if t==x else 'curve')
    for t in (x,y):
        xx=a(t/1e6)
        lo,hi=(b(value(t,k)/1e6) for k in (True,False))
        g.line(xx,lo,xx,hi,'ref')
        g.dot(xx,lo,2.03,'blue' if t==y else 'ink',True)
        g.dot(xx,hi,1.85,'blue' if t==x else 'ink')
    g.label(a(z0)-4,b(-19),'v1 solves','east',8.25)
    g.label(a(z1)+4,b(-19),'v3 solves','west',8.25)
    w=float(cross)/1e6
    L,R=233,378
    a=scale(z0-.009,z1+.009,L,R)
    b=scale(-1.28,1.62,26,106)
    g.axis(L,R,26,106,[(a(t),v) for t,v in [(z0,'41.0688'),(w,'41.2185'),(z1,'41.3983')]],[(b(t),'$%d$'%t) for t in (-1,0,1)],r'(b) Time limit $z$ (s), enlarged',r'Total gap $G(z)$ (s)',23)
    g.line(L,b(0),R,b(0),'ref')
    g.line(a(w),26,a(w),b(0),'ref')
    g.line(a(z0),b(value(x)/1e6),a(z1),b(value(y,True)/1e6),'main')
    g.dot(a(z0),b(value(x)/1e6),1.85)
    g.dot(a(z1),b(value(y,True)/1e6),2.03,'blue',True)
    g.line(a(w),b(.03),a(w),b(1.43),'fine')
    g.line(a(z1),b(1.18),a(z1),b(1.43),'fine')
    g.line(a(w),b(1.35),a(z1),b(1.35),'measureline,{Stealth[length=3.2bp,width=3.0bp]}-{Stealth[length=3.2bp,width=3.0bp]}')
    g.label((a(w)+a(z1))/2,b(1.35),'179.8 ms',size=8.2,extra='fill=white,inner sep=1.45bp')
    qx,qy=a(41.3),b(value(41300000)/1e6)
    g.dot(qx,qy,1.86,'rust',False,'d',lw=.75)
    g.line(qx+2.3,qy-2.3,qx+10,b(-.32),'grey,line width=.42bp')
    g.label(qx+10,b(-.54),r'$z=41.3$',size=8.2,c='ink')
    g.finish()

def exchange():
    a,c,H,A,B=instance([2],1)
    n=len(A);tau=H-3
    assert (a,c,H,tau,n)==(8998,8999,17975,17972,29)
    ids=[j for j,t in enumerate(A) if t is not None and c<t<tau]
    assert len(ids)==9 and [A[j]-c-1 for j in ids]==[3075]*8+[3081]
    def leads(R):
        out=[]
        for first,z,fill in [(True,tau,c+1),(False,H,H)]:
            def price(t):
                return 2*z if t is None or t>z-int(first) else t
            v=sum(price(t) for t in B)-sum(price(fill if j in R else t) for j,t in enumerate(A))
            out.append(-v if first else v)
        return tuple(out)
    assert {leads(r) for r in combinations(ids,6)}=={(33,27),(27,33)}
    left=set(ids[:5]+ids[7:8]);right=set(ids[:5]+ids[8:])
    R=[left,right,left&right]
    vals=list(map(leads,R));assert vals==[(33,27),(27,33),(3108,5927)]
    print('Exchange: guaranteed leads at tau- and H',vals)
    g=Plate('exchange',103)
    fx=scale(-.1,2.1,28,158)
    fy=scale(26,34,26,99)
    g.axis(28,158,26,99,[(fx(s),str(s)) for s in (0,1,2)],[(fy(t),str(t)) for t in [27,30,33]],r'Hidden weight $s$',r'Lead (ticks)',22)
    g.line(28,fy(30),158,fy(30),'ref')
    g.line(fx(1),26,fx(1),fy(30),'ref')
    for j,(col,pen) in enumerate([('blue','main'),('rust','other')]):
        g.line(fx(0),fy(vals[0][j]),fx(2),fy(vals[1][j]),pen)
        for x,k in [(0,0),(2,1)]:g.dot(fx(x),fy(vals[k][j]),1.85,col,shape='o' if j==0 else 's',lw=.55)
    g.dot(fx(1),fy(30),2.45,'ink',True)
    g.label(fx(.45),fy(32.8),r'$\tau^-$',size=9,c='blue')
    g.label(fx(1.55),fy(32.8),r'$H$',size=8.75,c='rust')
    g.label(fx(1.75),fy(30.55),r'$\theta$',size=8.6,c='grey')
    left,right=179,394
    xx=[left+3,283,333,374]
    g.line(left,95,right,95,'ink,line width=.56bp')
    g.line(left,78,right,78,'ink,line width=.34bp')
    for j,t in enumerate(['Hidden set','Size',r'At $\tau^-$',r'At $H$']):
        g.label(xx[j],86.4,t,'west' if not j else 'center',8.55)
    for i,(lab,Y) in enumerate(zip([r'$R_- = C\cup\{j_0\}$',r'$R_+ = C\cup\{j_2\}$',r'$C=R_-\cap R_+$'],(68,52.5,32.5))):
        g.label(xx[0],Y,lab,'west',9)
        g.label(xx[1],Y,str(len(R[i])),size=9)
        for j in (0,1):g.label(xx[2+j],Y,str(vals[i][j]),size=9)
    g.line(left,43,right,43,'grey,line width=.33bp')
    g.line(left,22,right,22,'ink,line width=.56bp')
    g.label((left+right)/2,8,r'$w(j_0)=0,\quad w(j_2)=2,\quad \theta=30$',size=8.5)
    g.finish()

def margins():
    with (root/'results/tails_costs.csv').open() as f:
        rows=[{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)
              if (r['year'],r['i'],r['j'],r['c'])==('2026','9','10','60')]
    assert all(r['n']==400 and r['m']==304 and r['kc']<=r['kI']<=r['optimum']<=r['tails']
               and r['optimum']<=r['kI']+1 for r in rows)
    assert all(r['high']==s['low'] for r,s in zip(rows,rows[1:]))
    D=400*10**6
    def sample(t):
        r,=(row for row in rows if row['low']<=Fraction(t)*D<row['high'])
        return tuple(r[k] for k in ('kc','kI','optimum','tails'))
    for t,v in [('1',(254,254,254,254)),('1.220',(256,256,256,257)),('1.227',(256,256,257,257)),
                ('1.352',(257,257,257,258)),('1.35355',(257,257,258,258)),('1.354',(257,257,258,258)),
                ('6',(281,288,288,288)),('7.75',(281,291,291,293))]:
        assert sample(t)==v
    # Cross-check the introduction and the highlighted band against the path.
    with (root/'results/path_caps.csv').open() as f:
        path={int(r['h']):tuple(int(r[k]) for k in ('path','overlap'))
              for r in csv.DictReader(f) if (r['year'],r['i'],r['j'],r['c'])==('2026','9','10','60')}
    assert path[47]==(540420000,541985023)
    assert path[48]==(490650048,491245024)
    for t,q,p,cost in [('1.220',256,256,257),('1.227',256,257,257),('1.352',257,258,258),('1.354',257,258,258),('5.900',288,288,288),('7.750',291,291,293)]:
        assert sample(t)[1::2]==(q,cost)
        assert min(304-h for h,v in path.items() if v[0]>Fraction(t)*D)==p
    # Panel (a) subtracts the optimum. Panel (b) shows the integer costs.
    x=[r['low']/D for r in rows]+[rows[-1]['high']/D]
    assert all(r['kI']==r['kc'] for r in rows if r['high']>1218*400000 and r['low']<1230*400000)
    assert len(rows)==61
    g=Plate('margins',144)
    lo,hi=x[0],x[-1]
    a=scale(lo,hi,32,207)
    b=scale(-11.25,6.4,26,119)
    g.axis(32,207,26,119,[(a(t),l) for t,l in [(1,'1'),(3,'3'),(6,'6'),(7.75,'7.75'),(10,'10'),(13,'13'),(15,'15')]],[(b(y),'$%d$'%y)for y in (-10,-5,0,5)],r'(a) Mean margin $\varepsilon$ (s)',r'Difference from $k^*$ (records)',26)
    for t in (6,7.75):g.line(a(t),26,a(t),119,'ref')
    for xx,tag,p,key in [(25,r'Tails $k_T$','main','tails'),(116,r'Count $k_c$','cnt','kc'),(206,r'Four groups $k_I$','bound','kI')]:
        g.line(xx,136,xx+17,136,p)
        g.label(xx+21,136,tag,'west',8.65)
        g.step(rows,a,b,lambda r:r[key]-r['optimum'],p)
    g.line(311,136,328,136,'curve')
    g.label(332,136,r'Optimum $k^*$','west',8.65)
    for t in [6,7.75]:
        r,=(r for r in rows if r['low']<=t*D<r['high'])
        for k,clr,shape in [('tails','blue','o'),('kc','rust','s')]:
            g.dot(a(t),b(r[k]-r['optimum']),1.8,clr,shape=shape,lw=.45)
    l,r=1.215,1.232
    sel=[{**v,'low':max(v['low'],round(l*D)),'high':min(v['high'],round(r*D))} for v in rows if v['low']<r*D and v['high']>l*D]
    assert len(sel)==4 and all(v['kI']==v['kc'] for v in sel)
    assert sel[2]['low']==490650048 and sel[2]['high']==491245024
    f=scale(l,r,266,384)
    # Only the shaded interval needs the LP conclusion. There, the chain
    # k* <= b+1 <= k_I+1 = k_T = k* forces b = k_I = k_c.
    band,=(v for v in sel if v['kc']==v['kI']==v['tails']-1 and v['optimum']==v['tails'])
    assert band is sel[2]
    x0,x1=f(band['low']/D),f(band['high']/D)
    g.raw(rf'\fill[blue!13] ({x0:.5f},26) rectangle ({x1:.5f},119);')
    for edge in (x0,x1):g.line(edge,26,edge,119,'fine')
    g.axis(266,384,26,117,[(f(t),f'{t:.3f}') for t in (1.215,1.220,1.227,1.232)])
    g.label(314,5.9,r'(b) Record counts by mean margin $\varepsilon$ (s)',size=8.65)
    for t in (1.220,1.227):g.line(f(t),26,f(t),119,'ref')
    for tag,k,y,pen in [(r'$k_T$','tails',98,'main'),(r'$k^*$','optimum',67,'curve'),(r'$k_c=k_I$','kI',36,'bound')]:
        h=scale(256,257,y,y+15)
        g.label(244,y+7.5,tag,'east',8.65)
        g.axis(266,266,y,y+15,[],[(h(j),str(j)) for j in [256,257]])
        g.step(sel,f,h,lambda v:v[k],pen)
    for t in (1.220,1.227):
        value=sample(f'{t:.3f}')[2]
        g.dot(f(t),67+(value-256)*15,1.68,'ink',edge='white',lw=.32)
    g.finish()

def main():
    if not __debug__:
        raise SystemExit('Enable assertions for figure generation.')
    event()
    exchange()
    margins()
    print('Generated TikZ sources for Figures 3–5.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--satsuma', action='store_true', help='draw only the supplementary Free timeline')
    if not __debug__:
        raise SystemExit('Enable assertions for figure generation.')
    if parser.parse_args().satsuma:
        timeline()
        print('Generated the supplementary Satsuma timeline (witnesses.tex).')
    else:
        main()
