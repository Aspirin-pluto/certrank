"""Shared input and exact exclusion routines for the sensitivity checks."""
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import csv
import io
import os
import re
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
S = 1_000_000
N = 400
A, C, H = 30*S, 60*S, 5000*S
ELL = C+1
TARGET = N*S+1
DEN = 801
MODES = ('Free', 'Horizon')


def options(description):
    if not __debug__:
        raise SystemExit("Please keep assertions enabled")
    p = argparse.ArgumentParser(description=description)
    p.add_argument('--root', type=Path, default=ROOT,
                   help='supplement root (defaults to parent of this directory)')
    p.add_argument('--verify', action='store_true',
                   help='compare the recomputed CSV with the copy beside the script')
    return p.parse_args()


def csv_result(path, rows, verify):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    if verify:
        assert path.read_text(encoding='utf-8') == buf.getvalue(), path
        print('PASS', path.name, len(rows), 'rows')
    else:
        path.write_bytes(buf.getvalue().encode('utf-8'))
        print('Wrote', path.name, len(rows), 'rows')


def ticks(s):
    t = Decimal(s)*S
    assert t == int(t) and int(t) % 10_000 == 0
    return int(t)


def plots(raw, label):
    """Use only plot colours for IDs, independently checking the legend."""
    text = (raw / f'sc2025/main-{label}.tex').read_text(encoding='utf-8')
    labels = dict(re.findall(r'\\newcommand\{\\solver(.)\}\{([^}]+)\}', text))
    tags, cols = [], {}
    for line in text.splitlines():
        if not line.startswith(r'\addplot[color=col'):
            continue
        tag = line.split('color=col', 1)[1][0]
        tags.append(tag)
        points = line.split('coordinates {', 1)[1].split('}', 1)[0].strip()
        entries = [p.split(',') for p in re.split(r'\)\s+\(', points[1:-1])]
        values = [(ticks(t.strip()), int(k)) for t,k in entries]
        assert values.pop() == (2*H, len(values))
        assert [k for _,k in values] == list(range(1, len(values)+1))
        ts = [t for t,_ in values]
        assert ts == sorted(ts) and 0 <= ts[0] <= ts[-1] <= H
        cols[labels[tag]] = ts
    legend, = [s for s in text.splitlines() if s.startswith(r'\legend')]
    assert tags == re.findall(r'\\solver([a-z])', legend)
    assert len(tags) == len(cols) == len(labels) == 22
    return cols


def inputs(root):
    raw = root/'data/raw'
    all_, sat, unsat = [plots(raw, label) for label in ('ALL','SAT','UNSAT')]
    assert all_.keys() == sat.keys() == unsat.keys()
    assert all(ts == sorted(sat[k]+unsat[k]) for k,ts in all_.items())
    assert sum(map(len, all_.values())) == 6676
    cols = [ts+[2*H]*(N-len(ts)) for ts in all_.values()]
    assert all(len(c) == N for c in cols)
    yield 2025, list(all_), np.array(cols, dtype=np.int64)
    table = defaultdict(dict)
    with (raw/'sc2026/scores.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            name, key = r['solverid'], r['instanceid']
            if not name.endswith('[main]'):
                continue
            value = ticks(r['score'])
            if r['status'] in ('sat-verified','unsat-verified'):
                assert value == ticks(r['runtime']) and 0 <= value <= H
                assert r['status'] == r['vresult']+'-verified'
            else:
                assert value == 2*H
            assert key not in table[name]
            table[name][key] = value
    ids = sorted(set().union(*table.values()))
    assert len(ids) == N and len(table) == 19
    names = sorted(table)
    cols = np.array([[table[n][k] for k in ids] for n in names], dtype=np.int64)
    assert np.count_nonzero(cols <= H) == 4445
    yield 2026, names, cols


def pairs(root):
    for year, names, cols in inputs(root):
        for i,j in combinations(range(len(names)), 2):
            yield (year,i,j), (names[i],names[j]), cols[[i,j]]


def references(root):
    out = {}
    for mode, name, field in [('Free','heldout_exact','free'),
                              ('Horizon','anchor_reference','exact')]:
        with (root/f'results/{name}.csv').open(newline='') as f:
            for r in csv.DictReader(f):
                key = tuple(int(r[k]) for k in ('year','i','j'))
                assert (key,mode) not in out
                out[key,mode] = int(r[field])
    assert Counter(mode for _,mode in out) == {'Free':104,'Horizon':102}
    return out


def compile_search(root, tmp):
    sys.path.insert(0, str(root/'par2'))
    import par2_exact as exact
    lib = Path(tmp)/'search.so'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O3','-fPIC','-shared',
                    str(root/'par2/par2_search.cpp'),'-o',str(lib)], check=True)
    exact.init(lib)
    return exact


def price(col, sites, left):
    """PAR-2 totals. A left limit uses the clock at the event but excludes its solves."""
    a = np.sort(col)
    k = np.searchsorted(a, sites-left, side='right')
    return np.r_[0,a.cumsum()][k] + 2*sites*(len(a)-k)


def gap(cols, sites, left):
    return price(cols[1],sites,left) - price(cols[0],sites,left)


def loss_rows(visible, mask, winner, sites, left):
    # The visible table is the adverse endpoint for this direction after
    # disclosure of every late time. Concealing one entry loses a known amount.
    lead = (1-2*winner)*gap(visible, sites, left)
    use = lead >= TARGET
    z, l = sites[use,None], left[use,None]
    def charge(t):
        return np.where(t <= z-l,t,2*z)
    actual = charge(visible[mask])
    losses = np.where(np.where(mask)[0] == winner, charge(H)-actual, actual-charge(ELL))
    assert (losses >= 0).all()
    return np.column_stack([lead[use]-TARGET, losses]), sites[use], left[use]


def exact_cost(exact, rows, visible, mask, mode):
    x, y = [r[0] for r in rows]
    h, hidden, meta = exact.solve(x,y,-1)
    assert hidden is not None
    assert exact.solve(x[::-1],y[::-1],h)[0] == h
    # Convert selected left limits, if any, to ordinary rational budgets.
    # Replay both worst completions directly, without using the loss matrix.
    hide = np.zeros_like(mask)
    hide[np.where(mask)[0][hidden], np.where(mask)[1][hidden]] = True
    assert np.count_nonzero(hide) == h
    budgets = []
    for w,(_,zs,ls) in enumerate(rows):
        idx = meta[w]
        q = int(zs[idx])*DEN-int(ls[idx])
        budgets.append(q)
        v = visible[w].copy()
        v[w,hide[w]] = H
        v[1-w,hide[1-w]] = ELL
        totals = np.where(v*DEN <= q,v*DEN,2*q).sum(axis=1)
        assert totals[1-w]-totals[w] > N*S*DEN
    if mode == 'Horizon':
        assert min(budgets) < H*DEN == max(budgets)
    return int(mask.sum())-h
