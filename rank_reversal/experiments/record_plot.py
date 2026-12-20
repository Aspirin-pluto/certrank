"""TikZ figure of the example; use the same fonts as the other plots."""
from pathlib import Path
import json, sys
d=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(d))
from plate import FRONT

if not __debug__:
    raise SystemExit('Enable assertions for Figure 1.')
v=json.loads((d/'audit/trace291.json').read_text())
assert [row['label'] for row in v['records']] == ['Split', 'Two', 'Swap', 'Path', 'Exact']
assert v['counts'] == [154, 161] and v['by_p'] == [132, 122]
out = FRONT + '\n'
def put(text):
    global out
    out+=text+'\n'
def txt(x,y,s,anchor='center',color='ink',sz=8):
    put(fr'\node[anchor={anchor},text={color},font=\fontsize{{{sz}}}{{9.5}}\selectfont] at ({x:.3f},{y:.2f}) {{{s}}};')
def ln(x0,y0,x1,y1,style='ax'):
    put(fr'\draw[{style}] ({x0:.3f},{y0:.2f}) -- ({x1:.3f},{y1:.2f});')
def box(x0,y0,x1,y1,c):
    put(fr'\fill[{c}] ({x0:.3f},{y0:.2f}) rectangle ({x1:.3f},{y1:.2f});')
put(r'\path[use as bounding box] (0,0) rectangle (396,93);')
left=43; step=1.08
def rank(i):return left+step*i
txt(0,87,r'\textbf{List}','west')
txt(124,87,r'Hidden ranks on $A$ (154 late solves)')
txt(237,87,r'On $B$')
txt(336,87,r'Guaranteed lead (s)')
box(rank(132),16,rank(154),80,'wash')
ln(rank(132),15,rank(132),81,'ref')
for i in [1,40,80,120,154]:
    x=rank(i-.5); ln(x,16,x,13)
    txt(x,7,str(i))
for i in [0,1,2,3,4]:
    x=268+24*i;ln(x,16,x,80,'ref' if i==2 else 'fine')
    txt(x,7,str(i))
for i,r in enumerate(v['records']):
    y=73-i*13
    txt(0,y,r['label'],'west')
    ln(left,y,rank(154),y,'fine')
    for k in r['ranks'][0]:
        box(rank(k-1),y-3.45,rank(k),y+3.45,'blue')
    txt(237,y,','.join(map(str,r['ranks'][1])) if r['ranks'][1] else r'---')
    assert len(r['ranks'][1])<=1
    z=min(r['us'])/400000000
    x=268+24*z
    col='blue' if z>2 else 'rust'
    ln(268,y,x,y,col+',line width=1.05bp')
    if z>2:put(fr'\fill[blue] ({x},{y}) circle (2bp);')
    else:box(x-1.85,y-1.85,x+1.85,y+1.85,'rust')
    txt(396,y,f'{z:.3f}','east',col)
ln(268,16,364,16)
ln(left,16,rank(154),16)
put(r'\end{tikzpicture}'+'\n'+r'\end{document}')
(d/'plots/selection.tex').write_text(out)
