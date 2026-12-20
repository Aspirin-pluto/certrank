"""Build the typeset tables and check all jumps independently of any LP data."""
from collections import defaultdict,Counter
from pathlib import Path
import csv

if not __debug__:
    raise SystemExit('Enable Python assertions.')

root=Path(__file__).resolve().parents[1]
def read(file):
    with (root/file).open() as f:
        return list(csv.DictReader(f))
rows=read("results/tails_costs.csv")
w={}
last={}
for r in rows:
    y,i,j,c,n,m,l,u,k,I,z,t=map(int,r.values())
    if c!=60 or y not in (2025,2026):continue
    s=y,i,j
    if s in last:
        lo,a,b,d,e=last[s]
        assert lo==l
        if z>d and k==I==t-1==a==b==e-1:
            assert d==k and z==t and (*s,t) not in w
            w[s+(t,)]=l
    last[s]=(u,k,I,z,t)
assert len(w)==708 and len({k[:3] for k in w})==68
assert Counter(k[0] for k in w)=={2025:522,2026:186}
print('Independent integer jumps',len(w),'on',len({k[:3] for k in w}),'pairs')
observed={}
for row in read("lp/switches.csv"):
    y,i,j,t,l,u,b=map(int,row.values())
    if l<b<u:observed[y,i,j,t]=b
assert observed==w
d={r['group']:r for r in read('lp/summary.csv')}
orig=(root/'tables/decision.tex').read_text().splitlines()
def fmt(number):return f"{float(number):.2f}"
result=[]
for line in orig:
    if '&' not in line:
        result.append(line)
        continue
    parts=line.split(' & ')
    row=d[{'All':'all','Free (1 s)':'fixed38'}.get(parts[0],parts[0])]
    assert parts[2]==fmt(row['kc_tight_pct']) and parts[3]==fmt(row['kI_tight_pct'])
    assert parts[4]==fmt(row['kc_cert_pct']) and parts[5]==fmt(row['kI_cert_pct'])
    result.append(' & '.join(parts[:3]+[fmt(row['base_tight_pct'])]+parts[3:5]+[fmt(row['base_cert_pct'])]+parts[5:]))
(root/'tables/joint_bounds.tex').write_text('\n'.join(result)+'\n')
earlier=read('results/compare.csv')
later=[r for r in read('results/heldout_exact.csv') if r['initial_signs']=='0']
cohorts=[earlier]+[[r for r in later if int(r['year'])==y] for y in (2025,2026)]
counts=[sum(int(t['tails'])==int(t['free']) for t in a) for a in cohorts]
assert counts==[262,23,12]
lines=(root/'tables/choices.tex').read_text().splitlines()
(root/'tables/choices_full.tex').write_text(''.join(a.rstrip()[:-2]+'& '+str(b)+r' \\'+'\n' for a,b in zip(lines,counts)))
print('Tails optima',counts)
