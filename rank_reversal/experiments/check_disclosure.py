"""Run the supplementary disclosure checks from the raw tables and witnesses."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
import json
import numpy as np

from m1_lib import (OUT, S, H, ROOT, A0, cost, envelopes, envelopes_and_gains,
                    release, replay, write_csv)
import m1_solved_exp
import m1_par2_exp
from disclosure_checker import integer_checker
import independent
import independent_test
from joint import inputs, gains, read, reveal, certify_ticks
from reuse import prefix
from add_one import solve_box


def regression(check):
    """Exercise status, endpoint orientation, overlap and jump behavior."""
    t = np.array([[H, 2*H]])
    assert cost('par2', t, H, False).tolist() == [[H, 2*H]]
    assert cost('solved', t, H, False).tolist() == [[-1, 0]]
    l, u = release(t, 3600*S)
    assert l.tolist() == [[3600*S+1, 2*H]] and u.tolist() == [[H, 2*H]]
    points = np.array([[2, 0]])
    for order in ([0,1], [1,0]):
        lo = np.array([[1,4]])[:, order]
        hi = np.array([[3,4]])[:, order]
        for truth in (lo, hi):
            L, U, x, y, ids = envelopes_and_gains('solved', lo, hi, truth, points)
            expected = (0, 1) if order[0] == 0 else (-1, 0)
            assert (L[0], U[0]) == expected and len(ids) == 1
            after = envelopes('solved', truth, truth, points)
            assert after[0][0] == after[1][0] == L[0] + x[0, 0] == U[0] - y[0, 0]
    meta, sets = m1_par2_exp.compare(check, np.array([3,1]), np.array([4,1]), 2, 3)
    assert meta['overlap'] == 1 and all(z == {0} for z in sets.values())
    # A sum gap strictly positive at a left limit but negative one tick earlier.
    # Three fixed costs contribute -(2*h-1), while one unfinished B contributes 2*h.
    h = A0 + 100
    table = np.array([[h-1, 0], [h-1, 0], [1, h]], dtype=np.int64)
    locations = np.array([[h-1, 0], [h, 1], [h, 0]])
    values = envelopes('par2', table, table, locations)[0]
    assert values.tolist() == [-1, 1, 1-h]
    replay('par2', table, table, table, locations[1:], [])


def check_909(check, smoke):
    tests = Counter()
    cases = independent_test.cases()
    for record, args in (islice(cases, 30) if smoke else cases):
        ok = check(*args) is not None
        assert ok == record['expected']
        tests['feasible' if ok else 'infeasible'] += 1
    if not smoke:
        assert tests == dict(feasible=3026, infeasible=1974)
    proofs = {}
    cases = independent.real()
    for record, args in (islice(cases, 1) if smoke else cases):
        assert check(*args) is None
        key = tuple(record[k] for k in ('year','i','j'))
        proofs[key] = record
    return tests, proofs


def recompute(row):
    year, i, j = (int(row[k]) for k in ('year','i','j'))
    l, u, t = inputs(year, 400, i, j)
    _, L, U, x, y, ids = gains(l, u, t, A0, H)
    p, q = prefix(L,x,set()), prefix(-U,y,set())
    best = min(prefix(-U,y,p), prefix(L,x,q), key=len)
    z, calls, pairs = solve_box(l,u,t,A0,H)
    sets = {'independent':ids[sorted(p|q)].tolist(),
            'reuse':ids[sorted(best)].tolist(),
            'rounded':z, 'exact':list(map(int,row['witness'].split()))}
    assert len(sets['independent']) == int(row['union'])
    assert len(sets['exact']) <= len(z) <= min(len(best), len(sets['exact']) + 1)
    for selected in sets.values():
        assert len(selected) == len(set(selected)) and set(selected) <= set(ids.tolist())
        assert certify_ticks(*reveal(l,u,t,selected), A0, H, 0) == 'R'
    return (year, i, j), sets, ids.tolist(), calls, pairs


def capped_and_shared(proofs, smoke, workers):
    def global_id(key,g):
        year,i,j = key
        return year, g//2, j if g%2 else i

    plan = set(map(tuple, json.loads((ROOT/'results/m3_global_plan.json').read_text(
        encoding='utf-8'))['records']))
    source = read(ROOT/'results/long/joint_400_0_0.0.csv')
    if smoke:
        source = source[:1]
    rows, pool, unions = [], set(), {}
    totals, max_extra, matched = Counter(), Counter(), Counter()
    searches = Counter()
    with ProcessPoolExecutor(max_workers=workers) as executor:
        for key, sets, ids, calls, pairs in executor.map(recompute, source, chunksize=3):
            row = proofs[key].copy()
            row['excludes_k_minus_one'] = 1
            assert len(sets['exact']) == row['k']
            for name, selected in sets.items():
                unions.setdefault(name,set()).update(global_id(key,g) for g in selected)
                totals[name] += len(selected)
                diff = len(selected) - row['k']
                assert diff >= 0
                max_extra[name] = max(max_extra[name],diff)
                matched[name] += int(diff == 0)
                row[name] = len(selected)
            pool.update(global_id(key,g) for g in ids)
            selected = [g for g in ids if global_id(key,g) in plan]
            y,i,j = key
            l,u,t = inputs(y,400,i,j)
            assert certify_ticks(*reveal(l,u,t,selected),A0,H,0) == 'R'
            row['shared_plan_replays'] = 1
            row['rounded_ids'] = ' '.join(map(str,sorted(sets['rounded'])))
            searches.update(rectangle_tests=calls, retained_pairs=pairs,
                            improved=int(row['rounded'] < row['reuse']))
            rows.append(row)
    union_sizes = {name:len(items) for name,items in unions.items()}
    result = dict(pairs=len(rows), totals=totals, matched=matched, max_extra=max_extra,
                  union_sizes=union_sizes, search=searches)
    if not smoke:
        assert len(rows) == len(proofs) == 909
        assert totals == dict(independent=235546, reuse=230843, rounded=229845, exact=229485)
        assert matched == dict(independent=22, reuse=307, rounded=549, exact=909)
        assert max_extra == dict(independent=30, reuse=17, rounded=1, exact=0)
        assert union_sizes == dict(independent=22703, reuse=22663, rounded=22615, exact=22634)
        assert plan <= pool and len(plan) == 22595 and len(pool) == 29494
        assert searches == dict(rectangle_tests=163203, retained_pairs=13664367, improved=416)
        result.update(masked_pool=len(pool), shared_size=len(plan))
        write_csv(OUT / 'capped_mixed.csv', rows)
    return result


def run(smoke=False, workers=2):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    out = {}
    with integer_checker() as check:
        regression(check)
        out['solved'] = m1_solved_exp.run(smoke)
        out['par2_fixed'] = m1_par2_exp.run(check, smoke)
        print('Solved count and prescribed PAR-2 checked',flush=True)
        out['integer_tests'], proofs = check_909(check, smoke)
        print('Capped-mean optimality checked for',len(proofs),'pairs',flush=True)
    out['capped_mixed'] = capped_and_shared(proofs, smoke, workers)
    text = json.dumps(out, sort_keys=True, indent=2)
    if not smoke:
        (OUT/'summary.json').write_bytes((text+'\n').encode('utf-8'))
    print(text, flush=True)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--smoke', action='store_true', help='Check the solved panel and one pair per other panel')
    ap.add_argument('--workers', type=int, default=2)
    options = ap.parse_args()
    run(options.smoke, options.workers)
