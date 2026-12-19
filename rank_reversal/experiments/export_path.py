"""Export one joint-domain PAR-2 certificate using only the raw profiles.

From the supplement root, using zero-based solver indices and a mean margin:
python -B experiments/export_path.py 2026 9 10 1.220 > certificate.json
Times and mean leads in the JSON are exact decimal seconds. For 2025 the
record keys are ranks within each curve, never shared instance identifiers.
"""
import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
import path_caps as pc
from profiles import load, S, H
from path_caps import A, C, ELL, Domain


def seconds(ticks):
    """Finite decimal, exact for dyadic ticks and 400-instance means."""
    x = Fraction(ticks, S)
    assert x >= 0
    q, r = divmod(x.numerator, x.denominator)
    digits = ''
    while r:
        d, r = divmod(10*r, x.denominator)
        digits += str(d)
    return str(q) + ('.' + digits if digits else '')


def scan(cols, F):
    raw = np.asarray(cols, dtype=np.int64)
    times = sorted({A, ELL, H} | {int(t) for t in raw.ravel() if A <= t <= H})
    clock = np.repeat(times, 2)[1:]
    left = np.arange(len(clock)) % 2
    cost = np.where(raw[None, :, :] <= (clock-left)[:, None, None],
                    raw[None, :, :], 2*clock[:, None, None])
    lead = cost[:, 1, :].sum(1) - cost[:, 0, :].sum(1)
    sites = np.column_stack((clock, left, np.abs(lead), lead < 0))[np.abs(lead) > F]
    runs = np.array([(t, s) for s, col in enumerate(cols) for t in col if C < t <= H],
                    dtype=np.int64)
    m = len(runs)
    out = np.full((m+1, 11), -1, dtype=np.int64)
    out[:, :5] = F
    with tempfile.TemporaryDirectory() as tmp:
        so = Path(tmp)/'caps.so'
        subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++17', '-O3', '-shared',
                        '-fPIC', str(Path(pc.__file__).with_suffix('.cpp')), '-o', str(so)],
                       check=True)
        pc.init(so)
        pc.scan(m, runs, len(sites), sites, ELL, H, F, out)
    return sites, out


def reconstruct(cols, sites, h, row):
    pc.replay(cols, sites, h, row)
    ip, iq, i, j, beta, t = map(int, row[5:])
    p, left, _, s = map(int, sites[ip])
    hidden = [set(), set()]
    for side, k in ((s, i), (1-s, j)):
        col = cols[side]
        order = sorted((r for r, v in enumerate(col) if C < v <= H), key=col.__getitem__)
        early = [r for r in order if col[r] <= p-left]
        late = [r for r in order if col[r] > p-left]
        if side == s:
            early.reverse()
            stop = i*(len(early)-i)
            count, step = h-i-j-beta, min(t, stop)
        else:
            late.reverse()
            count, step = beta, max(0, t-stop)
        hidden[side].update(pc.ids(early, k, step) + late[:count])
    assert sum(map(len, hidden)) == h
    return hidden, [sites[ip], sites[iq]]


def guaranteed(endpoint, winner, z, left=False):
    """Opponent's best cost minus winner's worst cost at one physical budget."""
    def cost(s):
        return sum(t if (t < z if left else t <= z) else 2*z
                   for t in endpoint[s][int(s == winner)])
    return cost(1-winner) - cost(winner)


def export(year, i, j, margin):
    keys, names, w = load(year)
    if not 0 <= i < j < len(names):
        raise ValueError(f'use zero-based solver indices 0 <= i < j < {len(names)}')
    names = [names[i], names[j]]
    cols = [w[:, x].tolist() for x in (i, j)]
    n = len(keys)
    eta = Fraction(margin)*n*S
    dom = Domain(cols)
    F = int(max(dom.signs(C)))
    if not F <= eta < dom.R:
        if F >= dom.R:
            raise ValueError('this pair has no joint domain at c = 60 seconds')
        raise ValueError(f'mean margin must be in [{seconds(Fraction(F,n))}, '
                         f'{seconds(Fraction(int(dom.R),n))}) seconds')
    sites, out = scan(cols, F)
    m = len(out)-1
    threshold = eta.numerator // eta.denominator + 1
    assert np.all(out[:, 2] <= out[:, 3]) and out[0, 2] == dom.R
    h = int(np.flatnonzero(out[:, 2] >= threshold)[-1])
    k = int(np.flatnonzero(out[:, 3] >= threshold)[-1])
    assert h <= k <= h+1
    hidden, witnesses = reconstruct(cols, sites, h, out[h])
    disclosures = []
    for s, col in enumerate(cols):
        records = [{'key': keys[r], 'time_s': seconds(t)}
                   for r, t in enumerate(col) if C < t <= H and r not in hidden[s]]
        disclosures.append({'solver_index': (i, j)[s], 'solver': names[s], 'records': records})
    # Independently recover the endpoint table using only public information and
    # the listed disclosures. No unlisted late solve time enters this replay.
    endpoint = []
    for s, block in enumerate(disclosures):
        shown = {r['key']: Fraction(r['time_s'])*S for r in block['records']}
        assert len(shown) == len(block['records'])
        assert all(shown[key] == cols[s][r] for r, key in enumerate(keys) if key in shown)
        endpoint.append([[t if t <= C or t > H else shown.get(key, default)
                          for key, t in zip(keys, cols[s])] for default in (ELL, H)])
    assert sum(len(b['records']) for b in disclosures) == m-h
    wins = []
    for site in witnesses:
        y, left, _, s = map(int, site)
        assert guaranteed(endpoint, s, y, left) >= threshold
        # Integer endpoints imply constant solve sets on [y-1,y). Halve
        # the offset until the actual budget strictly meets the margin.
        delta = Fraction(left)
        while guaranteed(endpoint, s, y-delta) <= eta:
            assert delta > 0
            delta /= 2
        budget = seconds(y-delta)
        z = Fraction(budget)*S
        lead = guaranteed(endpoint, s, z)
        assert A <= z <= H and lead > eta
        wins.append({'winner': names[s], 'event_s': seconds(y), 'left_limit': bool(left),
                     'budget_s': budget, 'guaranteed_mean_lead_s': seconds(Fraction(lead, n))})
        assert Fraction(wins[-1]['guaranteed_mean_lead_s'])*S*n == lead
    assert wins[0]['winner'] != wins[1]['winner']
    return {'year': year, 'record_key': 'instanceid' if year == 2026 else 'within_solver_rank_1_based',
            'metric': 'PAR-2', 'window_s': [30, 5000], 'checkpoint_s': 60,
            'late_interval_s': [seconds(ELL), seconds(H)], 'mean_margin_s': margin,
            'instances': n, 'late_successes': m, 'quota_lower_bound': m-k,
            'path_size': m-h, 'proves_optimality': h == k, 'wins': wins,
            'disclosures': disclosures}


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('year', type=int, choices=[2025, 2026])
    p.add_argument('i', type=int)
    p.add_argument('j', type=int)
    p.add_argument('margin')
    args = p.parse_args()
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', args.margin):
        p.error('expected a nonnegative decimal margin in seconds')
    try:
        result = export(args.year, args.i, args.j, args.margin)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
