"""Build the supplementary Horizon and protocol rows from exact interval widths and LP results."""
from csv import DictReader
from fractions import Fraction
from pathlib import Path


if not __debug__:
    raise SystemExit('Enable Python assertions.')

root = Path(__file__).resolve().parents[1]
with (root / 'results/anchor_lp.csv').open(newline='') as f:
    stats, = [r for r in DictReader(f) if r['group']=='All']
with (root / 'results/anchor_widths.csv').open(newline='') as f:
    widths = list(DictReader(f))
assert len(widths)==int(stats['pairs'])
def mean(column):
    return sum(Fraction(100*int(d[column]),int(d['domain'])) for d in widths) / len(widths)
for name,key in (('count_tight','count'),('quota_tight','quota'),('tail_opt','tails')):
    assert abs(mean(name)-Fraction(stats[key+'_tight_pct'])) < Fraction(1,10**8)
values = [Fraction(stats[key+'_tight_pct']) for key in ('count','lp','max','quota')]
values += [mean(key) for key in ('basic','path','tail_opt')]
row=' & '.join(['Horizon',stats['pairs']]+[f'{float(v):.2f}' for v in values])+r' \\'
print(row)
(root / 'tables/horizon.tex').write_text(row+'\n',encoding='utf-8')

# Make the four Free samples explicit in the article, retaining the source table.
lines = (root/'tables/path.tex').read_text(encoding='utf-8').splitlines()
assert [s.split(' & ')[0] for s in lines]==['Free (1 s)',r'\midrule','2025','2026','All']
for i,label in ((2,'Free 2025'), (3,'Free 2026'), (4,'Free')):
    lines[i]=label+' & '+lines[i].split(' & ',1)[1]
(root/'tables/protocols.tex').write_text('\n'.join(lines+[r'\midrule',row])+'\n',encoding='utf-8')
