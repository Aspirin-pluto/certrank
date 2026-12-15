"""Draw all figures at the 140 mm LIPIcs text width, with optional editable exports."""
import argparse
import json
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from matplotlib.ticker import FuncFormatter

from audit import ROOT, S, H, load, truth_pair, roots, read, bands, certify_ticks
from summarize import ci, groups, savings

W = 140 * 72 / 25.4
INK, SECOND, RULE = "#162e42", "#40576b", "#c9d6de"
BLUE, OCHRE, TEAL, VIOLET = "#146298", "#a84516", "#006e60", "#624488"
PALE, PEACH, MINT = "#d1e7f5", "#ffebd6", "#d4eee5"
LABEL = 8.35
STYLE = {
    "font.family": "DejaVu Sans", "font.size": LABEL, "mathtext.fontset": "dejavusans",
    "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "sat27",
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": SECOND, "ytick.color": SECOND,
    "lines.linewidth": 1.38, "lines.solid_capstyle": "round", "axes.linewidth": .65,
    "axes.spines.top": False, "axes.spines.left": False, "axes.spines.right": False,
    "axes.edgecolor": "#99acb9", "xtick.major.size": 2.3, "ytick.major.size": 0,
    "xtick.major.pad": 3, "ytick.major.pad": 3, "legend.frameon": False,
    "legend.fontsize": LABEL, "axes.unicode_minus": True, "path.simplify": False,
}
RESULTS = ROOT / "results"


class Plate:
    """Top-left coordinates in PostScript points; no cropping or post-export resizing."""
    def __init__(self, height):
        self.height = height
        self.fig = plt.figure(figsize=(W / 72, height / 72), dpi=144, facecolor="white")
        self.canvas = self.fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(height, 0))
        self.canvas.set_axis_off()

    def txt(self, x, y, label, size=LABEL, color=INK, weight="normal", ha="left", **kw):
        return self.canvas.text(x, y, label, fontsize=size, color=color, weight=weight,
                                ha=ha, va="center", zorder=8, **kw)

    def box(self, x, y, w, h, face, edge="none", radius=0, lw=.6, **kw):
        if radius:
            patch = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                                   fc=face, ec=edge, lw=lw, **kw)
        else:
            patch = Rectangle((x, y), w, h, fc=face, ec=edge, lw=lw, **kw)
        self.canvas.add_patch(patch)
        return patch

    def line(self, xy, color=RULE, lw=.62, **kw):
        return self.canvas.plot(*zip(*xy), color=color, lw=lw, **kw)[0]

    def arrow(self, xy, color=INK, lw=1.05, head=4):
        a, b = map(np.array, xy[-2:])
        u = (b - a) / np.linalg.norm(b - a)
        v = np.array([-u[1], u[0]])
        p = b - head * u
        self.line(list(xy[:-1])+[p], color, lw, solid_joinstyle="round")
        self.canvas.add_patch(Polygon([b, p + .59*head*v, p - .59*head*v], color=color, lw=0, zorder=4))

    def axes(self, x, y, w, h):
        ax = self.fig.add_axes([x/W, 1-(y+h)/self.height, w/W, h/self.height], facecolor="none")
        ax.set_axisbelow(True)
        ax.grid(axis="y", lw=.5, color=RULE)
        return ax

    def title(self, x, y, letter, title):
        self.txt(x, y, f"({letter})", 9.55, BLUE, "bold")
        self.txt(x+19, y, title, 9.55, INK, "bold")


def example():
    """Two censored records. A query to A on row 2 leaves B on row 3 censored."""
    lo = np.array([[5,20],[25,40],[70,85]], dtype=np.int64)
    hi = np.array([[5,20],[100,40],[70,100]], dtype=np.int64)
    before = bands(lo, hi, 20, 100)
    assert certify_ticks(lo, hi, 20, 100) == "?"
    lo[1,0] = hi[1,0] = 85
    after = bands(lo, hi, 20, 100)
    assert certify_ticks(lo, hi, 20, 100) == "R"
    h, lower, upper = after
    assert lower[h==20].item() == 15 and upper[h==70].item() == -15
    assert upper[-1] == 0 and lower[-1] == -15
    return [(h, l/3, u/3) for h,l,u in (before,after)]


def framework():
    p = Plate(257)
    # Two aligned passes with one return path from the undecided state.
    p.canvas.set_position([.015,0,.97,1])
    p.canvas.set_ylim(251,-6)
    p.box(-5.5,-5,W+11,116,"#eff5fb",radius=4,zorder=-3,clip_on=False)
    p.box(-5.5,133,W+11,117,"#eff8f5",radius=4,zorder=-3,clip_on=False)
    data = example()
    xs = (3, 125, 272)
    for x, label, heading in zip(xs, "abc", ["Capped log", "Before reveal (s)", "Four outcomes"]):
        p.title(x, 7, label, heading)
    for x, label, heading in zip(xs, "def", ["One query", "After reveal (s)", "Certificate"]):
        p.title(x, 144, label, heading)

    # Logged cells, in seconds. Interval fills follow the corresponding record.
    p.box(1, 19, 108, 77, "#f2f6fa", "#a6bdce", 3)
    p.box(2, 20, 106, 17, "#dfebf4", radius=2)
    for x, label in zip([11,39,85],["i","A","B"]):
        p.txt(x,28,label,9,INK,"bold","center",style="italic")
    for x in (20,62):
        p.line([(x,19),(x,96)],"#bbcedb")
    for y in (37,56.5,76):
        p.line([(1,y),(109,y)],"#bbcedb")
    for y,row in zip((47,66,86),[(1,"5","20"),(2,"[25, 100]","40"),(3,"70","[85, 100]")]):
        for x,val in zip((11,41,85),row):
            col = INK
            if val in ("[25, 100]","[85, 100]"):
                col, fill, edge = ((OCHRE,PEACH,"#c9834d") if x==41 else
                                   (VIOLET,"#ece7f5","#a796be"))
                p.box(x-20.25,y-7.6,40.5,15.2,fill,edge,1.8,.62)
            p.txt(x,y,str(val),8.35,col,"normal","center")
    p.txt(55,104,"Time (s)",8.35,SECOND,ha="center")

    # These miniature bands are schematic examples of the four possibilities.
    glyphs = [
        ([-2,-3,-4,-3],[-3,-5,-7,-7]),
        ([4,6,6,7],[3,4,3,3]),
        ([-4,-2,4,7],[-5,-4,1,3]),
        ([-2,-1,4,6],[-3,-4,-5,-6])]
    for j,(lo,hi) in enumerate(glyphs):
        y = 29 + j*23
        if j==3:
            p.box(274,y-10,121,20,PEACH,"#c9834d",2.5,.75)
        x = np.array([280,290,302,314])
        p.canvas.fill_between(x, np.array(lo)+y, np.array(hi)+y, color=PALE if j!=3 else "#ffd4ad")
        p.line([(278,y),(316,y)],"#62778b",.64,ls=(0,(1.8,1.6)))
        for yy in [lo,hi]:
            p.line(list(zip(x,np.array(yy)+y)),BLUE if j!=3 else OCHRE,.98)
        p.txt(322,y,["A wins","B wins","Reversal","Undecided"][j],8.85,
              INK if j!=3 else OCHRE, "normal" if j!=3 else "bold")
    p.arrow([(335,109),(335,122),(54,122),(54,135)],OCHRE,1.02)
    p.box(115,116,159,12,"white",zorder=3)
    p.txt(194.5,122,"Inspect one missing time",8.5,OCHRE,"bold","center")

    for y in (64,197):
        for x1,x2 in ((111,122),(256,269)):
            p.arrow([(x1,y),(x2,y)],INK,1,4)

    # Parallel coordinate systems make the change in identified set visible.
    for k,(f,l,u) in enumerate(data):
        dy = k*137
        ax = p.axes(145,28+dy,101,63)
        ax.set(xlim=(20,100),ylim=(-11,21),xticks=[20,40,70,100],yticks=[-10,0,10,20])
        ax.tick_params(axis="both",labelsize=8.15,pad=2.3)
        ax.set_xlabel("Budget (s)", fontsize=8.3,labelpad=2)
        ax.axhline(0,color="#6b7d8d",lw=.73,ls=(0,(2.4,2.0)))
        ax.fill_between(f,l,u,color=PALE if k==0 else MINT,lw=0)
        ax.plot(f,u,color=BLUE,lw=1.6)
        ax.plot(f,l,color=VIOLET,lw=1.23,ls=(0,(3.2,1.8)))
        if not k:
            ax.text(67,16.4,"Upper",color=BLUE,style="italic",weight="bold",fontsize=9.1,ha="center")
            ax.text(58,-8.1,"Lower",color=VIOLET,style="italic",weight="bold",fontsize=9.1,ha="center")
        else:
            ax.plot(f[f<=85],l[f<=85],color=INK,lw=1.42)
            ax.plot(20,5,"o",color=TEAL,ms=4.8,mec="white",mew=.6,clip_on=False)
            ax.plot(70,-5,"D",color=OCHRE,ms=4.5,mec="white",mew=.6)
            ax.text(22,12.3,"+5",color=TEAL,weight="bold")
            ax.text(63,-8.05,"−5",color=OCHRE,ha="right",weight="bold")
            ax.annotate("Remaining gap",xy=(98,-2.5),xytext=(99,14.8),ha="right",
                        color=SECOND,fontsize=8.15,
                        arrowprops={"color":SECOND,"lw":.65,"arrowstyle":"->","shrinkB":1})

    # A single interval is replaced by a point; B on row 3 remains an interval.
    p.txt(54,162,"Solver A, row 2",8.65,INK,"bold","center")
    p.line([(12,178),(96,178)],OCHRE,2.15)
    for x,t in ((12,"25"),(96,"100")):
        p.line([(x,174.5),(x,181.5)],OCHRE,1.1)
        p.txt(x if t=="25" else x+3,190,t,8.3,OCHRE,ha="center")
    x = 12+84*(85-25)/75
    for x0 in (17,87):
        p.arrow([(x0,179.5),(x-2.5 if x0==17 else x+2,202)],"#b37644",.77,3.4)
    p.line([(12,206),(96,206)],"#c1cdd5",.7)
    p.canvas.plot(x,206,"D",ms=5.35,color=OCHRE,zorder=5)
    p.txt(x,216,"85 s",8.7,OCHRE,"bold","center")
    p.txt(54,234,"Revealed time",8.4,SECOND,ha="center")
    p.box(274,156,121,86,"#f1f8f6","#78a99c",3,.75)
    for y,marker,col,formula in [(171,"o",TEAL,"L(20) = +5 s"),(191,"D",OCHRE,"U(70) = −5 s")]:
        p.canvas.plot(286,y,marker,ms=4.75,color=col,zorder=4)
        p.txt(298,y,formula,9.45,INK,"normal")
    p.line([(280,202),(389,202)],"#b6d5cd")
    p.txt(334.5,215,"Reversal",10.1,TEAL,"bold","center")
    p.txt(334.5,230,"B on row 3 unresolved",8.25,VIOLET,ha="center")
    return p


def envelopes():
    p = Plate(159)
    p.title(1,7,"a","Main track, 2023")
    p.title(206,7,"b","Cloud vs. main, 2022")
    left = p.axes(34,21,151,108)
    right = p.axes(233,21,151,108)
    t, _ = truth_pair(2023)
    sub = t[np.random.default_rng(0).choice(400,80,False)]
    for x,label,c,ls in [(t,"400 instances",BLUE,"-"), (sub,"80 instances",OCHRE,(0,(3,2)))]:
        h,d,_ = bands(x,x,S,H)
        left.plot(h/S,d/(S*len(x)),color=c,ls=ls,label=label)
        r, = roots(x)
        left.plot(r,0,marker="o" if len(x)==400 else "D",mec="white",mew=.5,
                  ms=4.55,color=c,zorder=5)
    left.set(ylim=(-58,220),yticks=[-40,0,50,100,150,200])
    left.legend(loc="upper left",facecolor="white",frameon=True,edgecolor="none",framealpha=1,borderaxespad=0,handlelength=1.75,handletextpad=.65)
    for x, c, xy in [(sub,OCHRE,(830,60)),(t,BLUE,(3120,-36))]:
        r, = roots(x)
        left.annotate(f"{r:,.0f} s", (r,0), xytext=xy, color=c, ha="center", weight="bold",
                      arrowprops=dict(arrowstyle="-",lw=.7,color=c,shrinkB=2.8))
    keys, names, w = load(2022)
    ids, cloud, v = load(2022,1)
    y = v[[ids.index(i) for i in keys],cloud.index("paracooba")]
    l = np.minimum(np.column_stack((np.minimum(y,1000*S),w[:,names.index("LStech-Maple-HyWalk")])),H)
    u = l.copy()
    u[y==2000*S,0] = H
    h,L,U = bands(l,u,30*S,H)
    h,L,U = h/S,L/(400*S),U/(400*S)
    right.set(ylim=(-375,1960),yticks=[0,500,1000,1500])
    right.fill_between(h,L,U,color=PALE,lw=0)
    right.plot(h,U,color=BLUE)
    right.plot(h,L,color=VIOLET,ls=(0,(3,2)))
    right.axvline(1000,color=SECOND,ls=(0,(1,2)),lw=.75)
    right.text(1170,1330,"Cloud cap",color=SECOND,fontsize=8.25)
    for y0,c,s,lab in [(U[-1],BLUE,1770,"U"),(L[-1],VIOLET,-269,"L")]:
        right.plot(5000,y0,marker="o" if lab=="U" else "s",color=c,ms=3.7,clip_on=False)
        right.text(4450 if lab=="U" else 4940,s,f"{lab} = {y0:+,.2f}".replace("-","−"),ha="right",color=c,
                   weight="bold",fontsize=8.15)
    for a in [left,right]:
        a.axhline(0,color="#657c8d",lw=.75,zorder=.5)
        a.set(xlim=(0,5000),xticks=[0,1000,3000,5000],xlabel="Budget (s)")
        a.xaxis.labelpad = 2.3
    left.set_ylabel("Mean difference (s)",labelpad=1)
    return p


def thresholds():
    # Keep the two thresholds for each comparison together; ties are stable.
    rows = sorted([r for r in read(RESULTS/"cross_pairs.csv") if r["state"]=="?"],
                  key=lambda r: int(r["best_A"]))
    win = np.array([int(r["best_A"]) for r in rows])
    rev = np.array([int(r["best_R"]) for r in rows])
    assert len(rows)==38 and all(r["timeouts"]=="179" and r["cloud"]=="paracooba" for r in rows)
    assert all(win+rev==180) and (win.min(),win.max(),rev.min(),rev.max())==(3,41,139,177)
    assert all(np.floor(-.1*float(r["H_lo"]))+1==w and np.floor(.1*float(r["H_hi"]))+1==v
               for r,w,v in zip(rows,win,rev))
    p = Plate(136)
    a = p.axes(36,4,346,103)
    x = np.arange(1,len(rows)+1)
    a.set(xlim=(-2.6,41.6),ylim=(-6,186),xticks=[1,5,10,15,20,25,30,35,38],
          yticks=[0,45,90,135,179],ylabel="Best-case queries",
          xlabel="Open pairs ordered by the cloud-win threshold")
    a.xaxis.labelpad=2
    a.yaxis.labelpad=1.5
    a.grid(False)
    a.hlines(179,1,38,lw=.65,ls=(0,(2,2)),color="#a3b1c1")
    a.hlines(0,1,38,lw=.65,color="#a3b1c1")
    a.spines['bottom'].set_visible(False)
    a.vlines(x,win,rev,lw=.62,color="#bbcbd5",zorder=1)
    for y, col, marker, title, level in [(win,TEAL,"o","Uniform cloud win",65),
                                         (rev,VIOLET,"D","Reversal",116)]:
        a.plot(x,y,lw=1.08,color=col,marker=marker,ms=4.2,mew=.48,mec="white",zorder=3)
        a.text(19.5,level,title,fontsize=9.4,ha="center",va="center",weight="bold",color=col,
               bbox=dict(facecolor="white",ec="none",pad=1.4))
        for i,off,align in [(0,-.68,"right"),(-1,.68,"left")]:
            a.text(x[i]+off,y[i],str(y[i]),ha=align,va="center",weight="bold",color=col)
    a.annotate("",xy=(38,139-5),xytext=(38,41+5),
               arrowprops={"arrowstyle":"<->","lw":.9,"color":INK,"shrinkA":0,"shrinkB":0})
    a.text(36.9,90,"98",weight="bold",ha="right",va="center",color=INK,
           bbox=dict(facecolor="white",ec="none",pad=1.1))
    return p


def billing():
    p = Plate(164)
    p.title(1,7,"a","Decisions by budget")
    p.title(208,7,"b","Cap savings vs. round-robin")
    a = p.axes(37,24,152,109)
    b = p.axes(258,24,131,109)
    saved = json.loads((RESULTS/"summary.json").read_text())
    new = [r for r in read(RESULTS/"elite.csv") if int(r["seed"])>=4]
    assert len(new)==1440 and all(float(r["full"])>0 for r in new)
    # Exact empirical step functions. The denominator retains exhausted archives.
    lines = []
    for arm,col,ls,label,marker in [
            ("cheap",TEAL,"-","Cheapest","o"),
            ("rr",BLUE,(0,(3,1.6)),"Round-robin","s"),
            ("random",OCHRE,(0,(1,1.65)),"Random","D")]:
        x = np.array(sorted(float(r[arm+"_bill"])/float(r["full"]) for r in new if r["truth"]!="?"))
        assert len(x)==1184 and (x==0).sum()==160
        k = np.searchsorted(x,.5,side="right")
        assert k==dict(cheap=980,rr=850,random=160)[arm]
        line, = a.step(np.r_[0,x,1]*100,np.r_[0,np.arange(1,len(x)+1),len(x)],where="post",
                      color=col,lw=1.36,ls=ls,label=label)
        a.plot(50,k,marker=marker,color=col,ms=4.1,mec="white",mew=.55,zorder=5)
        lines.append(line)
    a.axvline(50,ls=(0,(2.5,2)),color=SECOND,lw=.75,zorder=1)
    a.axhline(1184,color=RULE,ls=(0,(2,2)),lw=.72,zorder=0)
    a.set(xlim=(0,100),ylim=(0,1440),xticks=[0,25,50,75,100],yticks=[0,400,800,1184,1440],
          xlabel="Budget (% of full cap bill)",ylabel="Decided comparisons")
    a.yaxis.labelpad=1
    a.xaxis.labelpad=3
    a.grid(False)
    for x,y,t,col in [(55,1260,"980",TEAL),(53,713,"850",BLUE),(53,220,"160",OCHRE)]:
        a.text(x,y,t,ha="right" if x<50 else "left",color=col,fontsize=8.15,weight="bold")
    a.annotate("",xy=(50,980),xytext=(56,1242),arrowprops={"arrowstyle":"-","lw":.72,"color":TEAL,"shrinkB":2.7})
    a.legend(handles=lines,loc="upper left",bbox_to_anchor=(0,.825),borderaxespad=0,
             handlelength=1.1,handletextpad=.35,fontsize=8.15)
    # Percentile intervals are computed over 32 complete cap assignments.
    others = read(RESULTS/"other_years.csv")
    shared = read(RESULTS/"shared.csv")
    vals = []
    for year in (2022,2023,2024):
        rows = new if year==2023 else [r for r in others if r["year"]==str(year)]
        batches = groups(rows,lambda r:r["seed"])
        assert len(batches)==32 and all(len(g)==45 for g in batches)
        effect = ci([savings(g,"cheap_bill","rr_bill") for g in batches])
        ref = (saved["elite"]["batch"]["rr_bill"][0] if year==2023 else
               saved["other_years"][str(year)]["_bill"])
        np.testing.assert_allclose(effect,ref)
        vals.append(effect)
    effects=read(RESULTS/"long/effects.csv")
    for year in (2022,2023,2024):
        row=next(r for r in effects if r["year"]==str(year) and r["metric"]=="cap" and r["payment"]=="cached")
        vals.append([float(row[v]) for v in ("mean_pct","lo","hi")])
    np.testing.assert_allclose(vals[-2],saved["elite"]["shared_ci"])
    b.set(xlim=(-.65,5.25),ylim=(-.47,7.43),xticks=[0,1,2,3,4,5],
          yticks=[6,5,4,2,1,0],yticklabels=["2022","2023","2024"]*2,
          xlabel="Mean bill reduction (%)")
    b.xaxis.labelpad=3
    b.grid(False)
    b.vlines([0,0],[-.45,3.52],[2.4,6.45],lw=.72,ls=(0,(2.5,1.7)),color=SECOND)
    for y,label in [(7.03,"Separate payments"),(3.02,"Shared payments")]:
        b.text(-2.05,y,label,fontsize=8.4,weight="bold",va="center",color=INK)
    for j,((mean,lo,hi),y) in enumerate(zip(vals,[6,5,4,2,1,0])):
        ink = TEAL if j<3 else OCHRE
        b.errorbar(mean,y,xerr=[[mean-lo],[hi-mean]],fmt="o" if j<3 else "D",
                   color=ink,lw=1.45,ms=3.85,capsize=2.8,mew=.78)
        label = (f"{mean:.3f}%" if j==4 else f"{mean:.2f}%").replace("-","−")
        b.text(lo-.33 if j==1 else hi+.33,y,label,ha="right" if j==1 else "left",
               va="center",color=ink,weight="bold",fontsize=8.25)
    return p


def blindness():
    p = Plate(151)
    p.title(1,7,"a","One exceptional record")
    p.title(205,7,"b","Growing optimum")
    a = p.axes(34,21,151,100)
    b = p.axes(237,21,149,100)
    x = np.arange(1,257)
    a.plot(x,x,color=BLUE)
    a.plot(x,(x+1)/2,color=OCHRE,ls=(0,(3.5,2)))
    a.plot(x,np.ones(len(x)),color=TEAL,ls=(0,(1,1.6)))
    a.set(xlim=(0,256),ylim=(-7,274),xticks=[0,64,128,192,256],
          yticks=[1,64,128,192,256],xlabel="Hidden records N",ylabel="Queries")
    a.text(9,219,"Worst order",color=BLUE,weight="bold")
    a.annotate("",xy=(199,199),xytext=(128,226),arrowprops=dict(arrowstyle="-",color=BLUE,lw=.7))
    a.text(245,39,"Random order",ha="right",color=OCHRE,weight="bold")
    a.text(147,10,"Oracle",ha="right",color=TEAL,weight="bold")
    b.plot(x,1+x/(5+x),color=BLUE)
    b.plot(x,1+x/(5*(5+x)),ls=(0,(3.5,2)),color=OCHRE)
    b.axhline(2,ls=(0,(1,2)),color=INK,lw=.72)
    b.set(xscale="log",xlim=(1,256),ylim=(.99,2.07),yticks=[1,1.25,1.5,1.75,2],
          ylabel="Queries / optimum",xlabel="Long records N")
    b.set_xticks([1,4,16,64,256],labels=["1","4","16","64","256"])
    b.text(239,1.64,"Worst order",color=BLUE,ha="right",weight="bold")
    b.text(239,1.31,"Random B order",color=OCHRE,ha="right",weight="bold")
    for ax in (a,b):
        ax.yaxis.labelpad=1.6
        ax.xaxis.labelpad=2.3
    return p


def records_bill():
    # Mean purchases and the ratio of total bills, with one marker per year and policy.
    p = Plate(147)
    p.title(1,7,"a","Queries per comparison")
    p.title(203,7,"b","Share of full cap bill")
    ax = [p.axes(87,20,104,100),p.axes(251,20,135,100)]
    summary = json.loads((RESULTS/"summary.json").read_text())
    for a in ax:
        a.grid(False)
        a.grid(axis="x",color=RULE,lw=.5)
        a.set_ylim(8.6,-.6)
        a.set_yticks([])
        a.set_xlim(0,106 if a is ax[0] else 103)
        a.set_xticks([0,25,50,75,100])
        a.tick_params(axis="x",pad=2)
        a.xaxis.labelpad=2
        for y in (2.5,5.5):
            a.axhline(y,color=RULE,lw=.62)
    ax[0].set_xlabel("Mean count")
    ax[1].set_xlabel("Mean bill / mean full bill")
    ax[1].xaxis.set_major_formatter(FuncFormatter(lambda v,p:f"{v:g}%"))
    for i, year in enumerate((2022,2023,2024)):
        s = summary[str(year)]
        ax[0].text(-86,i*3+1,str(year),va="center",weight="bold",fontsize=8.35)
        ax[1].text(-26,i*3+1,str(year),va="center",weight="bold",fontsize=8.35)
        for j,(arm,label,marker,col) in enumerate([("cheap","Cheapest","o",TEAL),
                                                  ("rr","Round-robin","s",BLUE),
                                                  ("random","Random","D",OCHRE)]):
            y = 3*i+j
            ax[0].text(-4,y,label,va="center",ha="right",fontsize=8.15,color=col)
            for a,v in zip(ax,[s[arm][0],100*s[arm][1]/s["full"]]):
                a.hlines(y,0,v,color=col,lw=1.02)
                a.plot(v,y,marker=marker,color=col,ms=4.6,mec="white",mew=.5,clip_on=False)
    return p


def sensitivity():
    p=Plate(141)
    cmap=mpl.colors.LinearSegmentedColormap.from_list("freq",["#f3f7f9","#bddddc","#358888","#064854"])
    for ix,(name,title,total) in enumerate([("long/main_grid","Main track  ·  2,177 pairs",2177),("sensitivity","Cloud–main  ·  268 pairs",268)]):
        x0=ix*204
        p.title(x0+1,7,"ab"[ix],title)
        data=read(RESULTS/(name+".csv"))
        for i,budget in enumerate([1,30,45,300,1000]):
            p.txt(x0+38,31+18*i,str(budget),ha="right",color=SECOND)
            for j,eps in enumerate([0,.01,.1,.5,1]):
                rows=[r for r in data if int(r["a"])==budget and float(r["eps"])==eps]
                assert len(rows)==total
                value=sum(r["state"]=="R" for r in rows)
                v=value/total
                x=x0+42+30*j
                y=22+18*i
                p.box(x,y,29.3,17.3,cmap(v))
                p.txt(x+14.65,y+8.65,f"{value:,}",8.2,"white" if v>.57 else INK,"bold" if i==1 and j==0 else "normal","center")
                if i==1 and j==0:p.box(x,y,29.3,17.3,"none",OCHRE,lw=1.25)
                if i==4:p.txt(x+14.65,119,str(eps),ha="center",color=SECOND)
        p.txt(x0+117,133,"Mean tolerance (s)",ha="center")
        p.txt(x0+6,67,"Start (s)",ha="center",rotation=90)
    return p

def coupling():
    p=Plate(149)
    p.title(1,7,"a","Excess queries per pair")
    p.title(207,7,"b","Shared decisions, 2023")
    a=p.axes(33,24,153,95)
    b=p.axes(234,24,151,95)
    rows=read(RESULTS/"long/joint_400_0_0.0.csv")
    d=np.array([int(r["union"])-int(r["optimum"]) for r in rows])
    assert len(d)==909 and d.sum()==6061
    breaks=[0,1,5,10,15,20,31]
    bins=np.histogram(d,breaks)[0]
    a.bar(range(6),bins,color=[SECOND]+[BLUE]*5,width=.78,zorder=3)
    a.set(xticks=range(6),xticklabels=["0","1–4","5–9","10–14","15–19","20+"],xlabel="Union size minus optimum",ylabel="Pairs",ylim=(0,max(bins)*1.20))
    a.tick_params(axis="x",labelsize=7.8)
    for j,value in enumerate(bins):a.text(j,value+9,str(value),ha="center",weight="bold",fontsize=8.1)
    prog=[r for r in read(RESULTS/"long/progress.csv") if r["year"]=="2023"]
    for arm,col,label,style in [("global",BLUE,"Cap","-"),("cycle",OCHRE,"Cycle","--"),("degree",TEAL,"Degree / cap",":")]:
        x=np.arange(0,101,5)
        z=[np.mean([int(r["settled"]) for r in prog if int(r["pct"])==k and r["arm"]==arm]) for k in x]
        b.plot(x,z,lw=1.55,color=col,label=label,ls=style)
    b.set(xlim=(0,100),ylim=(0,45),xticks=[0,25,50,75,100],yticks=[0,15,30,45],xlabel="Query allowance (%)",ylabel="Mean decided pairs")
    b.legend(loc="upper left",fontsize=8.1,handlelength=1.4,handletextpad=.45,borderaxespad=.18)
    for ax in [a,b]:ax.xaxis.labelpad=2;ax.yaxis.labelpad=1
    return p

def live():
    p=Plate(151)
    p.title(1,7,"a","Outcomes after resuming")
    p.title(211,7,"b","Share left until validation")
    a=p.axes(46,32,149,99)
    b=p.axes(229,32,146,99)
    rows={r["family"]:r for key in ["hold","competition"] for r in read(RESULTS/"live"/key/"online_totals.csv") if r["family"]!="all"}
    order=["ssa","uf175","uf225","uuf225","sc2022","sc2023","sc2024"]
    colors=[TEAL,BLUE,"#cad5de"]
    for ax in [a,b]:
        ax.grid(False)
        ax.set(ylim=(6.47,-.55),xlim=(0,100),xticks=[0,25,50,75,100],yticks=[])
        ax.tick_params(labelsize=8.15)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v,p:f"{v:g}%"))
        ax.axhline(3.5,color=RULE,lw=.6)
    for ix,label in enumerate(["Initial","After query","Open"]):
        x=[46,92,165][ix]
        p.box(x,19,6,6,colors[ix]);p.txt(x+9,22,label,8.05,INK)
    p.txt(229,22,"Records",8.05,TEAL,"bold");p.txt(302,22,"Active time",8.05,OCHRE,"bold")
    p.canvas.plot(222,22,'o',color=TEAL,ms=4.6)
    p.canvas.plot(295,22,'D',color=OCHRE,ms=4)
    for i,key in enumerate(order):
        r=rows[key]
        n,init,end,allq,shadow,active,spent=[int(r[k]) for k in ["comparisons","initial","settled","paused","shadow","active_all_ns","active_query_ns"]]
        a.text(-3,i,key.upper().replace("SC20","SC "),ha="right",va="center",fontsize=8.3)
        start=0
        for val,c in zip([init,end-init,n-end],colors):
            if val:
                a.barh(i,val*100/n,left=start,height=.70,color=c,edgecolor='white',linewidth=.3)
                if val/n>.11:a.text(start+50*val/n,i,str(val),ha="center",va="center",fontsize=8,color=INK if c==colors[-1] else "white",weight="bold")
                start+=val*100/n
        q=100*shadow/allq;t=100*(active-spent)/active
        b.plot([q,t],[i-.12,i+.12],lw=1,color="#99acb9")
        b.plot(q,i-.12,'o',color=TEAL,ms=4.75,clip_on=False)
        b.plot(t,i+.12,'D',color=OCHRE,ms=4,clip_on=False)
        b.text(max(q,t)+4 if max(q,t)<73 else min(q,t)-4,i,f"{shadow}/{allq}",ha="left" if max(q,t)<73 else "right",va="center",fontsize=8.0,color=SECOND)
    return p


FIGURES = (framework, envelopes, thresholds, billing, blindness, records_bill, sensitivity, coupling, live)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=ROOT/"sat2027/figs")
    parser.add_argument("--formats",nargs="+",choices=("pdf","svg","png"),default=["pdf"])
    parser.add_argument("--dpi",type=int,default=600,help="resolution for optional PNGs")
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with mpl.rc_context(STYLE):
        for i,draw in enumerate(FIGURES,1):
            p = draw()
            for suffix in args.formats:
                meta = {"pdf":{"CreationDate":None},"svg":{"Date":None},"png":{}}[suffix]
                path = args.out / ("fig_"+draw.__name__+"."+suffix)
                p.fig.savefig(path,dpi=args.dpi if suffix=="png" else 144,metadata=meta)
                print("Figure",i,path)
            plt.close(p.fig)


if __name__=="__main__":
    main()

