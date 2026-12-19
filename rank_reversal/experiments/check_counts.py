"""Verify the submitted lists and their lower bounds from the raw logs."""
import sys,json,subprocess,tempfile,ctypes as ct,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'par2'))
from check_witnesses import read,sweep,C,H,T,DEN,START
I=ct.c_longlong
def vals(seq):return (I*len(seq))(*seq)
def run(f):
    with (ROOT/'results/construct.jsonl').open() as stream:
        archive={(r['year'],r['i'],r['j']):r for r in map(json.loads,stream)}
    wins=pairs=checked=0
    for key,_,cols in read(ROOT):
        curve=sweep(*cols)
        if min(curve.values())>=-T or max(curve.values())<=T:continue
        high=[[H if C<t<=H else t for t in c] for c in cols]
        low=[[C+1 if C<t<=H else t for t in c] for c in cols]
        if any(max(sweep(high[z],low[1-z]).values())>T for z in (0,1)):continue
        rec=archive.pop(key)
        masked={2*i+j:t for j,c in enumerate(cols) for i,t in enumerate(c) if C<t<=H}
        for tag in ('reuse','tails','solution'):
            entry=rec[tag]
            shown=set(entry['disclosed'])
            assert shown<=masked.keys() and len(shown)==len(entry['disclosed'])==entry['k']
            for w,name in enumerate(('positive','negative')):
                s=entry[name];b=s['budget_num']
                assert START*DEN<=b<=H*DEN and b==s['event_us']*DEN-int(s['left'])
                def score(z):
                    total=0
                    for i,t in enumerate(cols[z]):
                        idx=2*i+z
                        if idx in masked and idx not in shown:t=H if z==w else C+1
                        total+= t*DEN if t*DEN<=b else 2*b
                    return total
                assert score(1-w)-score(w)==s['gap_sum_num']>T*DEN
                wins+=1
        sites=sorted((a,int(left),abs(g)-T-1,int(g<0)) for (a,left),g in curve.items() if abs(g)>T)
        sites.sort(key=lambda v:(v[0],-v[1]))
        m=len(masked)
        n=f(m,vals(list(masked.values())),vals([z%2 for z in masked]),len(sites),
            vals([v for row in sites for v in row]),m-rec['solution']['k']+1,C+1,H)
        pos=sum(v[-1]==0 for v in sites)
        assert n==pos*(len(sites)-pos),(key,n)
        pairs+=n;checked+=1
    assert not archive and checked==280 and pairs==21451773 and wins==1680
    print('Independent direct count check PASS',checked,'optimal lists,',pairs,'pairs of sites,',wins,'wins')
with tempfile.TemporaryDirectory() as tmp:
    so=str(Path(tmp)/'check_counts.so')
    subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3','-fPIC','-shared',str(Path(__file__).with_suffix('.cpp')),'-o',so],check=True)
    f=ct.CDLL(so).count_check
    f.argtypes=[ct.c_int,ct.POINTER(I),ct.POINTER(I),ct.c_int,ct.POINTER(I),ct.c_int,I,I]
    f.restype=I
    run(f)
