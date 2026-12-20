"""The figure primitives use PDF points. Only the vector artwork needs TeX.
Run with -B from the supplement. The emitted TeX files are self-contained.
"""
from pathlib import Path
import math, tempfile, os, subprocess, shutil
PLOT=Path(__file__).resolve().parent/'plots'
PLOT.mkdir(exist_ok=True)
FRONT=r"""\documentclass[tikz,border=0pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern,amsmath,booktabs}
\usetikzlibrary{arrows.meta,decorations.pathreplacing}
\definecolor{ink}{HTML}{202326}
\definecolor{blue}{HTML}{225F92}
\definecolor{rust}{HTML}{AD481F}
\definecolor{grey}{HTML}{62686D}
\definecolor{pale}{HTML}{C1C5C8}
\definecolor{wash}{HTML}{EAF1F7}
\tikzset{ax/.style={ink,line width=.36bp},ref/.style={grey,line width=.38bp,dash pattern=on 2bp off 1.7bp},
 fine/.style={pale,line width=.35bp},main/.style={blue,line width=1.04bp},other/.style={rust,line width=.92bp,dash pattern=on 3.15bp off 1.55bp},
 bound/.style={ink,line width=.97bp,dash pattern=on 1bp off 1.4bp},
 cnt/.style={rust,line width=.89bp,dash pattern=on 3.35bp off 1.9bp},
 curve/.style={ink,line width=.82bp},measureline/.style={ink,line width=.48bp}}
\begin{document}
\begin{tikzpicture}[x=1bp,y=1bp,inner sep=0pt,outer sep=0pt,line join=round,text=ink]
"""
def fmt(x):
    return f'{float(x):.5f}'.rstrip('0').rstrip('.') or '0'
def pt(x,y):return '('+fmt(x)+','+fmt(y)+')'
def scale(a,b,u,v):
    return lambda t:u+(float(t)-a)*(v-u)/(b-a)
class Plate:
    def __init__(self,name,h):
        self.name,self.h=name,h
        self.lines=[FRONT,r'\path[use as bounding box] (0,0) rectangle '+pt(396,h)+';']
    def raw(self,s):self.lines.append(s)
    def path(self,p,pen='ax'):
        self.raw(r'\draw['+pen+'] '+' -- '.join(pt(x,y) for x,y in p)+';')
    def line(self,x,y,u,v,pen='ax'):self.path([(x,y),(u,v)],pen)
    def label(self,x,y,s,anchor='center',size=8.4,c='ink',extra=''):
        self.raw(r'\node[anchor='+anchor+',text='+c+r',font=\fontsize{'+str(size)+'}{'+fmt(size*1.13)+r'}\selectfont'+(','+extra if extra else '')+'] at '+pt(x,y)+' {'+str(s)+'};')
    def dot(self,x,y,r=1.75,c='blue',hollow=False,shape='o',edge=None,lw=.7):
        attrs='fill='+('white' if hollow else c)+',draw='+(edge or c)+',line width='+fmt(lw)+'bp'
        if shape=='o':form=pt(x,y)+' circle[radius='+fmt(r)+'bp]'
        elif shape=='s':form=pt(x-r,y-r)+' rectangle '+pt(x+r,y+r)
        else:form=' -- '.join(pt(u,v) for u,v in [(x-r,y),(x,y+r),(x+r,y),(x,y-r)])+' -- cycle'
        self.raw(r'\path['+attrs+'] '+form+';')
    def many(self,coords,r,c='blue'):
        for n in range(0,len(coords),48):
            self.raw(r'\fill['+c+'] '+' '.join(pt(x,y)+' circle[radius='+fmt(r)+'bp]' for x,y in coords[n:n+48])+';')
    def axis(self,x0,x1,y0,y1,xt,yt=None,xlabel=None,ylabel=None,pad=25):
        self.line(x0,y0,x1,y0)
        for x,t in xt:
            self.line(x,y0,x,y0-2.45)
            if t!='':self.label(x,y0-8.1,str(t),size=8)
        if yt is not None:
            self.line(x0,y0,x0,y1)
            for y,t in yt:
                self.line(x0-2.45,y,x0,y)
                self.label(x0-4.7,y,t,'east',8)
        if xlabel:self.label((x1+x0)/2,y0-20.1,xlabel,size=8.65)
        if ylabel:self.label(x0-pad,(y1+y0)/2,ylabel,size=8.6,extra='rotate=90')
    def step(self,rows,fx,fy,key,pen,unit=4e8):
        last=None;p=[]
        for z in rows:
            v=key(z)
            if last is None:p.append((fx(z['low']/unit),fy(v)))
            elif last!=v:p.extend([(fx(z['low']/unit),fy(last)),(fx(z['low']/unit),fy(v))])
            last=v
        p.append((fx(rows[-1]['high']/unit),fy(last)))
        self.path(p,pen)
    def finish(self):
        self.raw('\\end{tikzpicture}\n\\end{document}\n')
        source=PLOT/(self.name+'.tex')
        source.write_text('\n'.join(self.lines))
        render(source, self.h)


def render(source, height):
    """Compile one standalone TikZ source unless only TeX was requested."""
    if os.getenv('TEX_ONLY')=='1':return
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/source.name
        shutil.copyfile(source,src)
        env={**os.environ,'SOURCE_DATE_EPOCH':'1735689600','FORCE_SOURCE_DATE':'1'}
        result=subprocess.run(['pdflatex','-halt-on-error','-interaction=nonstopmode',src.name],cwd=temp,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError(result.stdout.decode(errors='replace')[-1900:])
        pdf=source.with_suffix('.pdf')
        shutil.copyfile(src.with_suffix('.pdf'),pdf)
    try:import fitz
    except ImportError:
        print('PDF done. Install PyMuPDF for SVG export.');return
    with fitz.open(pdf) as doc:
        page=doc[0]
        assert len(doc)==1 and abs(page.rect.width-396)<.25 and abs(page.rect.height-height)<.25,(source.stem,page.rect)
        assert not page.get_images()
        svg=page.get_svg_image(text_as_path=1)
        assert '<image' not in svg
        pdf.with_suffix('.svg').write_text(svg)
    print('Rendered',source.stem)
