"""Draw appendix Figures 6-10. Running this file typesets all nine TikZ plots (1 and 3-10)."""
import csv
import json
import subprocess
import sys
from collections import Counter
from itertools import combinations, groupby
from math import log, sqrt
from pathlib import Path
import numpy as np

from par2.check_witnesses import C, H, read
from plate import Plate, scale, pt, render

ROOT = Path(__file__).resolve().parent
UNIT = 400 * 10**6


def table(filename):
    with (ROOT / 'results' / filename).open() as f:
        return list(csv.DictReader(f))


def ticks(f, nums):
    return [(f(v), '$'+str(v)+'$') for v in nums]


def pair_id(i, j):
    return lambda r: (r['year'], r['i'], r['j'], r['c']) == ('2026', str(i), str(j), '60')


def margin_figure():
    """Keep every right-continuous step and the three original half-open ranges."""
    def select(file, i, j):
        return [{k: int(v) for k, v in r.items()} for r in filter(pair_id(i, j), table(file))]
    rows = select('tails_costs.csv', 9, 10)
    band, = [r for r in select('bands.csv', 0, 1) if r['h'] == 8]
    assert len(rows) == 61 and all(a['high'] == b['low'] for a, b in zip(rows, rows[1:]))
    f = Plate('bands', 139)
    x, y = scale(.5, 16, 31, 194), scale(248, 302, 39, 135)
    f.axis(31, 194, 39, 135, ticks(x, [1, 4, 8, 12, 15.68]),
           ticks(y, range(250, 301, 10)), r'Mean margin $\varepsilon$ (s)', 'Records')
    for key, pen in [('tails', 'main'), ('optimum', 'curve'), ('kc', 'cnt')]:
        f.step(rows, x, y, lambda z: z[key], pen, UNIT)
    for yy, name, pen in [(85, r'Tails $k_T$', 'main'), (73, r'Optimum $k^*$', 'curve'),
                          (61, r'Count $k_c$', 'cnt')]:
        f.line(111, yy, 127, yy, pen)
        f.label(131, yy, name, 'west')
    for t, low, high in [(1, 254, 254), (7.75, 281, 291)]:
        row, = [r for r in rows if r['low'] <= t * UNIT < r['high']]
        assert (row['kc'], row['optimum']) == (low, high)
    f.dot(x(1), y(254), 1.5, 'ink')
    f.label(x(1)+7, y(254), '254', 'west', 8)
    f.line(x(7.75), y(281), x(7.75), y(291), 'ink,line width=.48bp')
    for a in (281, 291):
        f.line(x(7.75)-2, y(a), x(7.75)+2, y(a), 'ink,line width=.48bp')
    f.label(112.5, 5.8, r'(a) Pair $(9,10)$')
    x = scale(39.2, 42.15, 225, 392)
    f.axis(225, 392, 39, 135, ticks(x, [39.5, 40, 40.5, 41, 41.5, 42]),
           xlabel=r'Mean margin $\varepsilon$ (s)')
    start = x(band['low']/UNIT)
    for key, h, label, col, pen in [('high', 115, 'Count bound', 'rust', 'cnt'),
                                    ('exact', 85, 'Attainable', 'ink', 'curve'),
                                    ('spacing', 55, 'Spacing test', 'blue', 'main')]:
        end = x(band[key]/UNIT)
        f.line(start, h, end, h, pen)
        f.dot(start, h, 1.65, col)
        f.dot(end, h, 1.9, col, True)
        f.label(start-1.5, h+9, label, 'west')
        f.label(end+2, h+9, f"{band[key]/UNIT:.4f}", 'east')
    f.label(308.5, 5.8, r'(b) Pair $(0,1)$, $h=8$')
    f.finish()


def attainable():
    """Centre the plotted sums on the lower target, preserving the original windows."""
    groups = [{k: int(v) for k, v in r.items() if k != 'stage'} for r in table('interval_sites.csv')
              if r['year'] == '2022' and (r['i'],r['j']) in [('4','44'),('6','26')]]
    data = {key: cols for key, names, cols in read(ROOT) if key in [(2022,4,44),(2022,6,26)]}

    def early(r):
        col = data[2022, r['i'], r['j']][r['first']]
        return sorted(2*r['p']-t for t in col if C < t <= r['p'] - r['left_p'])

    f = Plate('intervals', 154)
    r, = [r for r in groups if r['i'] == 4]
    width = (r['U']-r['L']) / 1e6
    entries, k = early(r), r['na']
    vals = [sum(entries[:k])]
    for i in reversed(range(k)):
        for j in range(i, len(entries) - k + i):
            vals.append(vals[-1] + entries[j+1] - entries[j])
    vals = (np.array(vals) - r['L']) / 1e6
    i = int(np.searchsorted(vals, 0))
    assert len(entries) == 62 and k == 12 and i == 574 and 0 <= vals[i] <= width
    x, y = scale(i-5.6, i+8.45, 32, 190), scale(-14, 29, 39, 150)
    f.raw(r'\fill[wash] '+pt(32,y(0))+' rectangle '+pt(190,y(width))+';')
    for line in (0,width):
        f.line(32, y(line), 190, y(line), 'ref')
    f.axis(32, 190, 39, 150, ticks(x, [570,574,578,582]), ticks(y,[-10,0,10,20]),
           'Adjacent exchanges',r'$W-W_-$ (s)')
    sel = [(x(j), y(vals[j])) for j in range(i-5,i+9)]
    f.path(sel,'curve')
    f.many(sel,1.55,'ink')
    f.dot(x(i),y(vals[i]),2.9,'blue',shape='d',edge='white',lw=.45)
    f.line(x(i)-21, y(vals[i])+29, x(i)-2, y(vals[i])+3, 'ink,line width=.48bp')
    f.label(x(i)-23, y(vals[i])+35, 'Exchange 574',size=8.3)
    f.label(111, 5.8, r'(a) Pair $(4,44)$')
    x = scale(-.48, 1.98, 238, 393)
    sites = [r for r in groups if r['i']==6 and r['p']==72466900]
    assert len(sites) == 2
    width = .386380
    f.raw(r'\fill[wash] '+pt(x(0),39)+' rectangle '+pt(x(width),150)+';')
    for off in (0,width):
        f.line(x(off), 39, x(off), 150, 'ref')
    f.axis(238, 393, 39, 150, ticks(x,[0,.5,1,1.5]),xlabel=r'$W-W_-$ (s)')
    for r in sites:
        values, k = early(r), r['na']
        d = (np.array([sum(q) for q in combinations(values,k)])-r['L'])/1e6
        hit = (d >= 0) & (d <= width)
        left = r['left_p']
        assert (r['U']-r['L'])/1e6 == width and sum(hit) == (0 if left else 3)
        h = 120 if left else 69
        f.label(234, h, r'$72.4669^-\,$s' if left else r'$72.4669\,$s', 'east', 8)
        f.line(238,h,393,h,'fine')
        for val in d[(d>=-.48) & (d<=1.98)]:
            f.line(x(val),h-5,x(val),h+5,'ink,line width=.57bp')
        for val in d[hit]:
            f.dot(x(val),h,2.2,'blue',shape='d',edge='white',lw=.38)
    f.label(315.5, 5.8, r'(b) Pair $(6,26)$')
    f.finish()


def reuse_figure():
    """Draw each contiguous segment in the original solve order."""
    example = (2022,12,43)
    def key(r):
        return tuple(int(r[k]) for k in ('year','i','j'))
    _, _, cols = next(row for row in read(ROOT) if row[0] == example)
    rows = [{k:int(v) for k,v in r.items()} for r in table('overlap.csv')]
    with (ROOT/'results/construct.jsonl').open() as fp:
        raw = next(r for r in map(json.loads,fp) if key(r)==example)
    data = next(r for r in rows if key(r)==example)
    point = (data['upper'],data['reuse']-data['free'])
    values = sorted((t,2*i) for i,t in enumerate(cols[0]) if C < t <= H)
    assert data['first_order']==0 and len(values)==218
    assert len(rows)==280 and point==(27,26)
    f = Plate('reuse',149)
    x = scale(0,218,31,193)
    f.axis(31,193,39,145,ticks(x,[0,50,100,150,218]),xlabel=r'Late solves of \texttt{Kissat\_cfexp}')
    for y, tag in [(116,'reuse'),(67,'tails')]:
        fixed = set(raw[tag]['disclosed'])
        assert sum(i%2 for i in fixed)==231
        f.label(25,y,tag.capitalize(),'east')
        left = 0
        for is_fixed, group in groupby(i in fixed for t,i in values):
            count = len(list(group))
            mid = x(left+count/2)
            f.line(x(left),y,x(left+count),y,'ink,line width=2.1bp' if is_fixed else 'ref')
            f.line(x(left),y-3,x(left),y+3,'ink,line width=.48bp')
            f.label(mid,y+9,str(count) if is_fixed else f'{count} free',size=8.25)
            left += count
        assert left==218
        f.line(x(left),y-3,x(left),y+3,'ink,line width=.48bp')
    f.label(112,5.8,r'(a) Pair $(12,43)$ in 2022')
    counts = Counter((z['upper'],z['reuse']-z['free']) for z in rows)
    x,y = scale(-3.5,38,232,393),scale(-2.7,31,39,145)
    f.axis(232,393,39,145,ticks(x,[0,10,20,30]),ticks(y,[0,10,20,30]),
           r'Exchange bound $\delta+w$', 'Reuse excess (records)',pad=22)
    f.line(x(0), y(0), x(30), y(30), 'ref')
    for (a,b),n in counts.most_common():
        if (a,b)==point:
            f.dot(x(a),y(b),2.7,'rust',shape='d',edge='white',lw=.38)
        else:
            f.dot(x(a),y(b),sqrt(6.5+.62*n)/2,'blue',edge='white',lw=.28)
    f.label(x(27)-6, y(26)+4, r'$(27,26)$','east',8)
    f.label(312.5,5.8,r'(b) All 280 pairs')
    f.finish()


def case():
    """The same 533 budgets for A in both panels, logarithmic time axis."""
    rows = np.loadtxt(ROOT/'results/case_curve.csv',delimiter=',',skiprows=1)
    budgets = rows[:,0]/1e6
    leads, costs = rows[:,2]/400e6, rows[:,3]
    peak = leads.argmax()
    assert len(rows)==533 and costs[0]==costs.min()
    f = Plate('case',182)
    for offset,values,lo,hi,yticks,name,desc in [
        (27, leads,-2,37,[0,10,20,30],r'Mean PAR-2 lead of $A$ (s)','(a) Observed lead'),
        (230, costs,282,495,[300,350,400,450],r'Minimum records','(b) Certificate size')]:
        fx = scale(log(80),log(3050),offset,offset+162)
        x = lambda val: fx(log(val))
        y = scale(lo,hi,39,177)
        xt = [(x(t),str(t)) for t in [100,200,500,1000,2500]]
        f.axis(offset,offset+162,39,177,xt,ticks(y,yticks),r'Time limit for $A$ (s)',name,pad=26 if offset == 230 else 21)
        f.many([(x(t),y(v)) for t,v in zip(budgets,values)],.78,'blue')
        for j,marker in [(0,'d'),(peak,'o')]:
            xx, yy = x(budgets[j]),y(values[j])
            label = f'{values[j]:.2f} s' if values is leads else str(int(values[j]))
            f.dot(xx,yy,3 if j==0 else 2.5,'ink' if j==0 else 'rust',shape=marker,edge='white',lw=.5)
            u,v = (xx+8,yy+20) if j==0 else (xx-15,yy+7)
            f.line(u,v, xx+1.5 if j==0 else xx-3.5, yy+3 if j==0 else yy+1.5, 'ink,line width=.48bp')
            f.label(u,v+5,label,'west' if j==0 else 'east')
        f.label(offset+81,5.8,desc)
    f.finish()


def gaps():
    """Survival counts for each integer threshold, with a common vertical scale."""
    rows = [r for r in table('paired.csv') if int(r['initial_signs'])==0]
    assert len(rows)==280
    f = Plate('excess',175)
    y = scale(-10,286,39,171)
    for u,end,step,methods,desc in [
        (30,215,50,[('peak','Peak'),('individual','Separate')],'(a) Restricted budgets'),
        (225,27,5,[('reuse','Reuse'),('rounded','Round')],'(b) Free budgets')]:
        x = scale(-end*.023,end,u,u+166)
        yt = ticks(y,[0,50,100,150,200,250])
        f.axis(u,u+166,39,171,ticks(x,range(0,end,step)),yt,
               r'Extra records $x$',r'Pairs with excess $>x$' if u==30 else None)
        for j,(field,legend) in enumerate(methods):
            excess = np.array([int(r[field])-int(r['free']) for r in rows])
            values = (excess[:,None]>np.arange(end+1)).sum(0)
            poly = [(x(0),y(values[0]))]
            for k in range(1,end+1):
                if values[k]!=values[k-1]:
                    poly.extend([(x(k),y(values[k-1])),(x(k),y(values[k]))])
            poly.append((x(end),y(values[-1])))
            pen = 'curve' if j==0 else 'main,dash pattern=on 3bp off 1.6bp'
            f.path(poly,pen)
            f.dot(x(0),y(values[0]),1.55,'ink' if j==0 else 'blue',hollow=bool(j))
            f.line(u+98,157-13*j,u+116,157-13*j,pen)
            f.label(u+120,157-13*j,legend,'west')
        f.label(u+83,5.8,desc)
    f.finish()


def appendices():
    margin_figure()
    attainable()
    reuse_figure()
    case()
    gaps()


def selection():
    """Rebuild the five Fixed lists before drawing Figure 1."""
    def run(script):
        return [sys.executable, '-B', str(ROOT / 'experiments' / script)]

    data = subprocess.check_output(run('trace291.py'))
    (ROOT / 'audit' / 'trace291.json').write_bytes(data)
    subprocess.run(run('record_plot.py'), check=True)
    render(ROOT / 'plots' / 'selection.tex', 93)
    print('Figure 1: wrote audit/trace291.json and plots/selection.tex')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions for figure generation.')
    import figures
    selection()
    figures.main()
    appendices()
    print('Generated TikZ sources for Figures 1 and 3–10.')
