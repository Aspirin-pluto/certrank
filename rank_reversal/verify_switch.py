"""Reconstruct the 47-hidden Satsuma transition from 2026 scores alone.

Run python -B rank_reversal/verify_switch.py from the repository root. No external
packages, saved profiles, solver calls, or cached witnesses are needed.
Add --export replay.json to write the off-path list after
matching the public checkpoint and independently checking its two wins.
A site (t, True) is the left limit at t. All totals use microseconds.
At each integer threshold theta the two guaranteed leads must be >= theta.
Thus its corresponding margin endpoint theta / (400 * 10**6) is excluded.
"""
import argparse
import csv
import json
from decimal import Decimal
from itertools import accumulate, combinations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parent
S, H, LO = 10**6, 5000 * 10**6, 60 * 10**6 + 1
PATH, EXACT, QUOTA = 540420000, 541420000, 541985023
P, Q = (80740000, True), (3519110000, True)  # solver 10 first, 9 second


def load():
    with (ROOT / 'data/raw/sc2026/scores.csv').open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['solverid'].endswith('[main]')]
    solvers = sorted({r['solverid'] for r in rows})[9:11]
    assert solvers == ['oertel_satsuma-lex-ae-kissat-mab[main]',
                       'oertel_satsuma-lex-kissat[main]']
    ids = sorted({r['instanceid'] for r in rows})
    scores = {(r['instanceid'], r['solverid']): Decimal(r['score']) * S
              for r in rows if r['solverid'] in solvers}
    assert len(ids) == 400 and len(scores) == 800
    assert all(t == int(t) for t in scores.values())
    # Record 2*r+s is solver 9+s on zero-based instance r.
    return ids, solvers, [int(scores[i, s]) for i in ids for s in solvers]


def cost(site, t):
    z, left = site
    return t if t <= z - left else 2*z


def calculate_sites(times, late):
    events = {30*S, LO, H} | {t for t in times if 30*S <= t <= H}
    sites = [[], []]
    for z in sorted(events):
        for left in (True, False):
            if z == 30*S and left:
                continue
            site = z, left
            gap = sum((2*(j % 2)-1)*cost(site, t) for j, t in enumerate(times))
            if abs(gap) < PATH:
                continue
            s = int(gap < 0)
            loss = {j: (cost(site, H) - cost(site, times[j]) if j % 2 == s
                        else cost(site, times[j]) - cost(site, LO)) for j in late}
            sites[s].append((site, abs(gap), loss))
    return sites


def prefix(values):
    return list(accumulate(sorted(values), initial=0))


def screen(sites, times, late):
    """Check both count sizes and exclude fractional hidden mass 48.

    The smallest demand considered here is PATH. Higher demands cannot
    restore any excluded site pair, count or quota.
    """
    assert tuple(map(len, sites)) == (10, 554)
    survivors = []
    for a, b in product(*sites):
        # A feasible fractional set of mass 48 must also respect this
        # weighted allowance. Its cost is at least the sum of the 48
        # cheapest weights, since every individual mass is at most one.
        assert sum(sorted(a[2][j]+3*b[2][j] for j in late)[:48]) > a[1]+3*b[1]-4*PATH
        winner = int((b[0][0], -b[0][1]) < (a[0][0], -a[0][1]))
        (p, first, x), (q, second, y) = (b, a) if winner else (a, b)
        u, v, d = first-PATH, second-PATH, 2*p[0]-LO
        early = {j for j in late if (j % 2 == winner) == (times[j] <= p[0]-p[1])}
        rest = late - early
        xe = prefix(x[j] for j in early)
        xr = prefix(x[j] for j in rest)
        yr = prefix(y[j] for j in rest)
        for h in (48, 47):
            for e in range(max(0, h-len(rest)), min(h, len(early))+1):
                if xe[e]+xr[h-e] <= u and yr[h-e]+max(0, e*d-u) <= v:
                    assert h == 47
                    survivors.append((p, q, winner, e, first, second, x, y))
    only, = survivors
    assert only[:6] == (P, Q, 1, 2, 740020000, 6273050000)
    return only[4:]


def tails(sites, times, late, theta):
    """Check both orientations of the prefix and suffix rule."""
    best = 0
    for s in (0, 1):
        order = sorted((j for j in late if j % 2 == s), key=lambda j: (times[j], j))
        start = len(order)
        for _, lead, loss in sites[s]:
            for h, total in enumerate(accumulate((loss[j] for j in reversed(order)), initial=0)):
                if lead-total < theta:
                    break
                start = min(start, len(order)-h)
        for _, lead, loss in sites[1-s]:
            for h, total in enumerate(accumulate((loss[j] for j in order[start:]), initial=0)):
                if lead-total < theta:
                    break
                best = max(best, h)
    return len(late) - best


def replay(times, free):
    """Use ordinary rational budgets and adverse endpoints directly."""
    # z^- is realised here at z-1/801 microseconds. Use units of 1/801 us.
    for (z, left), side in ((P, 1), (Q, 0)):
        budget = 801*z-left
        lead = 0
        for j, t in enumerate(times):
            own = j % 2 == side
            if j in free:
                t = H if own else LO
            score = 801*t if 801*t <= budget else 2*budget
            lead += -score if own else score
        assert lead > 801*(EXACT-1)


def export(filename, ids, solvers, times, late, free):
    """Emit one verified off-path list at a physical, integer-tick budget per win."""
    from examples.verify import check as verify_list

    def seconds(ticks, n=1):
        return format((Decimal(ticks) / (n*S)).normalize(), 'f')

    margin = '1.352'
    n = len(ids)
    eta = Decimal(margin) * n * S
    assert PATH <= eta < EXACT <= QUOTA
    public = json.loads((ROOT / 'examples/checkpoint.json').read_text())
    disclosures = []
    for side, name in enumerate(solvers):
        column = times[side::2]
        expected = {k: ('timeout' if t > H else 'late' if t >= LO else t)
                    for k, t in zip(ids, column)}
        assert public[name] == expected
        records = [{'key': k, 'time_s': seconds(t)}
                   for r, (k, t) in enumerate(zip(ids, column))
                   if 2*r+side in late-free]
        disclosures.append({'solver_index': 9+side, 'solver': name, 'records': records})

    wins = []
    for (z, left), side in ((P, 1), (Q, 0)):
        budget = z-left  # One microsecond below the event suffices here.
        lead = 0
        for j, t in enumerate(times):
            own = j % 2 == side
            if j in free:
                t = H if own else LO
            lead += (-1 if own else 1)*cost((budget, False), t)
        assert lead > eta
        wins.append({'winner': solvers[side], 'event_s': seconds(z), 'left_limit': left,
                     'budget_s': seconds(budget), 'guaranteed_mean_lead_s': seconds(lead, n)})

    # The path and quota disagree. The separately constructed list meets
    # the quota bound, so proves_optimality retains its path-only meaning.
    cert = {'year': 2026, 'record_key': 'instanceid', 'metric': 'PAR-2',
            'window_s': [30, 5000], 'checkpoint_s': 60,
            'late_interval_s': [seconds(LO), seconds(H)], 'mean_margin_s': margin,
            'instances': n, 'late_successes': len(late), 'quota_lower_bound': len(late)-47,
            'path_size': len(late)-46, 'proves_optimality': False,
            'list_method': 'off_path', 'list_size': len(late-free), 'list_matches_quota': True,
            'wins': wins, 'disclosures': disclosures}
    assert verify_list(public, cert) == 257
    filename.write_text(json.dumps(cert, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print('Verified off-path list against checkpoint and wrote', filename)


def check(filename=None):
    ids, solvers, times = load()
    late = {j for j, t in enumerate(times) if LO <= t <= H}
    assert len(late) == 304
    sites = calculate_sites(times, late)
    first, second, x, y = screen(sites, times, late)
    assert tails(sites, times, late, PATH) == tails(sites, times, late, QUOTA+1) == 258

    # At the unique surviving site pair the groups are in paper order.
    groups = [sorted((j for j in late if j % 2 == side and
                      (times[j] <= P[0]-P[1]) == done),
                     key=lambda j: (x[j] if done else y[j], j))
              for done in (True, False) for side in (1, 0)]
    a, b, middle, other = groups
    assert list(map(len, groups)) == [9, 2, 148, 145]
    # e=2 forces i+beta=2 and j+alpha=45. Even one B solve by
    # P exhausts the second allowance, so j=0 and alpha=45.
    assert min(y[j] for j in b) > second-PATH
    fixed = middle[:45]
    assert len(set(fixed)) == 45 and set(fixed) == {
        j for j in late if j % 2 == 1 and 85560000 <= times[j] <= 324720000}
    assert all(x[j] == 0 for j in middle)
    assert all(x[j] == 2*P[0]-LO for j in other)
    assert sum(y[j] for j in fixed) == 5726139955
    assert y[other[0]] == y[other[1]] == 0
    # beta=2 fails the first allowance, even fractionally at this quota.
    assert 2*(2*P[0]-LO) > first-PATH
    # For i=1 or 2, cheapest second losses in the unfinished groups
    # dominate every alternative because their first losses are fixed.
    def leads(free):
        return first-sum(x[j] for j in free), second-sum(y[j] for j in free)

    for i in (1, 2):
        choices = {}
        for indices in combinations(range(len(a)), i):
            free = fixed + other[:2-i] + [a[k] for k in indices]
            lo, hi = leads(free)
            assert lo+hi == 1083970047
            choices[indices] = (lo, hi)
        # All one-item choices lie on the path. For two items the
        # right index first advances to the end, then the left follows.
        path = [pair for pair in choices if i == 1 or pair[0] == 0 or pair[-1] == len(a)-1]
        integral = max(min(v) for v in choices.values())
        on_path = max(min(choices[k]) for k in path)
        assert (integral, on_path) == ((540400046, 540400046) if i == 1 else (EXACT, PATH))
        print('quotas', (i, 0, 45, 2-i), 'choices', len(choices), 'integer', integral, 'path', on_path)

    assert [k for k, v in choices.items() if min(v) >= EXACT] == [(6, 7)]
    assert [times[a[k]] for k in (6, 7)] == [62560000, 61800000]
    assert choices[6, 7] == (541420000, 542550047)
    # Replacing even the most expensive of the 45 middle solves by
    # the next cheapest loses more than the remaining second slack.
    assert y[middle[45]]-y[middle[44]] == 9040000 > choices[6, 7][1]-EXACT
    assert path.index((6, 8)) == path.index((5, 8))+1
    assert [x[a[i]]+x[a[j]] for i, j in ((5, 8), (6, 7), (6, 8))] == [
        195650000, 198600000, 199600000]
    # Interpolate two choices at the SAME integer quotas to balance
    # the leads. Their constant total proves the matching upper bound.
    assert choices[5, 8][0] > choices[5, 8][1] and choices[6, 8][0] < choices[6, 8][1]
    assert 1083970047//2 == QUOTA
    # The first path state for 46 hidden still works past the upper end.
    assert min(leads(fixed[:-1] + a[:2])) >= QUOTA+1
    free = set(fixed + [a[6], a[7]])
    assert len(free) == 47 and len(late-free) == 257
    replay(times, free)
    print('hidden record indices', *sorted(free))
    print('exclusive endpoints in total microseconds', PATH, EXACT, QUOTA)
    if filename is not None:
        export(filename, ids, solvers, times, late, free)
    print('PASS')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path, metavar='FILE', help='write the 1.352 s certificate')
    check(parser.parse_args().export)
