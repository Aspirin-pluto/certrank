"""Verify vector marks in the Satsuma supplement using its native SVG.

Usage: python3 figure_checks/audit_svg.py plots/satsuma_detail.svg satsuma_src/data.json
Input numbers must first be validated by verify.py and check_satsuma.py.
Expects the native (editable) SVG, not the outlined SVG.
"""
from pathlib import Path
from itertools import combinations
from decimal import Decimal
import sys, re, json
from xml.etree import ElementTree as ET
if not __debug__:
    sys.exit("Run with assertions enabled.")
svg = ET.parse(sys.argv[1])
d = json.loads(Path(sys.argv[2]).read_text(),parse_float=Decimal)
def group(id):
    return svg.find(f'.//{{*}}g[@id="{id}"]')
def labels(g):
    return [''.join(t.itertext()).replace('\u200b','').replace(' ','').replace('\u2009','') for t in g.findall('{*}text')]
def coords(g):
    return list(map(float,re.findall(r'\d+(?:\.\d+)?',g.attrib['d'])))
def val(g,k):
    return float(g.attrib[k])
def check(a,b):
    assert abs(float(a)-float(b)) < 0.0011, (a,b)
wins=labels(group('PAR2-reversal-at-two-left-limits'))
assert wins[6:10]==['10','9','9','10'] and 'LS(p)>ε' in wins and 'US(q)<−ε' in wins
assert labels(group('selected-quota-split'))[4:]==['10','2of9','45of148','9','0of2','0of145','(i,j,α,β)=(2,0,45,0)']
assert d['quotas']==[[[2,9],[45,148]],[[0,2],[0,145]]]
print('Ranks and strict inequalities agree. Quotas (i,j,alpha,beta)=(2,0,45,0).')
times=labels(group('the-nine-early-times'))[4:]
assert len(times)==27
for k,w in enumerate(d['loss']):
    assert times[3*k:3*k+3]==[str(k+1),f"{Decimal('161.48')-w:.2f}",f"{w:.2f}"]
assert d['loss']==sorted(d['loss'])
bar=[g for g in group('fixed-omissions').findall('{*}rect') if val(g,'height')>10]
assert len(bar)==len(d['later'])==45 and d['later']==sorted(d['later'])
for g,t in zip(bar,d['later']):
    check(val(g,'height'),float(t)*0.245)
    check(val(g,'height')+val(g,'y'),1039)
print('All nine ranks with loss 2p - t and all 45 late bar heights agree.')
tri=group('all-36-pairs')
matrix=[g for g in tri if g.tag.endswith('rect') and val(g,'width')==31]
assert len(matrix)==36
walk=[]
pairs={}
for (i,j),cell in zip(combinations(range(1,10),2),matrix):
    pairs[i,j]=int((d['loss'][i-1]+d['loss'][j-1])*1000000)
    x,y=479+37*(j-2),432+37*(i-1)
    check(val(cell,'x')+15.5,x)
    check(val(cell,'y')+15.5,y)
    after=list(tri)[list(tri).index(cell)+1]
    if i==1 or j==9:
        walk.append((i,j))
        if (i,j)==(8,9):
            assert after.tag.endswith('circle')
        else:
            x1,y1,x2,y2=coords(after)
            if j<9: assert x1<x<x2 and y1==y2==y
            else: assert y1<y<y2 and x1==x2==x
    elif (i,j)==(7,8):
        assert after.attrib['fill']=='#ffc94c'
    else:
        assert after.tag.endswith('circle')
assert len(walk)==15 and walk[-3:-1]==[(6,9),(7,9)]
assert pairs[6,9]==195650000 and pairs[7,9]==199600000 and pairs[7,8]==198600000
print('36 cells, 15 path states, 14 directed moves and 21 off-path states agree.')
g=group('which-pair-certifies-both-wins')
intervals=[el for el in g.findall('{*}rect') if el.attrib['fill']=='#b7e5cd']
assert len(intervals)==2
axis=[coords(el)[0] for el in g.findall('{*}path') if el.get('stroke-dasharray')]
x0,x1,mark=axis
def X(w): return x0+(x1-x0)*(w-pairs[6,9])/(pairs[7,9]-pairs[6,9])
check(mark,X(pairs[7,8]))
for index,el in enumerate(intervals):
    eps=[1352000,1354000][index]
    lo,hi=400*eps+1-343950047,740020000-400*eps-1
    check(val(el,'x'),X(lo))
    check(val(el,'x')+val(el,'width'),X(hi))
    hits=[ij for ij in pairs if lo<=pairs[ij]<=hi]
    assert hits==([ (7,8) ] if index==0 else [])
    assert set(hits).isdisjoint(walk)
    print(f'Margin {eps/1e6:.3f} s per instance. Interval [{lo/1e6:.6f}, {hi/1e6:.6f}] s, hits {hits}. Geometry agrees.')
results=labels(group('one-list-verification-and-minimum'))
assert results[-30:]==[str(v) for row in d['sizes'] for v in row]
assert 'BoundskI≤k∗≤kP≤kI+1' in results and '|S|=304−(45+2)=257' in results
assert results[2:6]==['10','110','9','147']
assert '541.42>540.8s' in results and '542.550047>540.8s' in results
print('The disclosed counts, both total leads, the bound and six rows agree.')
assert '400LS(p)' in results and '−400US(q)' in results
assert wins[10] == 'p=80.74−s' and wins[12] == 'q=3519.11−s',wins
check(val(bar[0],'x')+3.1,31)
check(val(bar[-1],'x')+3.1,371.56)
assert labels(group('global-optimality-at-the-two-margins'))[-6:]==['1.352s','1/36','k∗=257','1.354s','0/36','k∗=258']
print('PASS')
