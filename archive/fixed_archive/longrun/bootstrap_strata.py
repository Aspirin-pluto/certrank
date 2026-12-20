"""Instance bootstrap for the Glucose 4--MapleSAT long-run margins.

Resamples the 100 formulas with replacement (10,000 draws, seed 20261216)
and reports percentile intervals for the capped mean difference at selected
budgets, overall and by class.  The one error row is in the MergeSat 3
column only and does not affect this pair.  Writes results/bootstrap.json.
"""
from pathlib import Path
import json
import numpy as np

HERE = Path(__file__).resolve().parent
BUDGETS = (60, 100, 1000, 5000)
DRAWS = 10000
SEED = 20261216


def main():
    rows = [json.loads(line) for line in
            (HERE / 'run/runs.jsonl').read_text(encoding='utf-8').splitlines()]
    by = {(r['instance_id'], r['solver']):
          max(0, min(float(r['solve_s']), 5000.0)) for r in rows}
    ids = sorted({r['instance_id'] for r in rows})
    g = np.array([by[(i, 'glucose4')] for i in ids])
    m = np.array([by[(i, 'maplesat')] for i in ids])
    panels = {
        'all_100': np.arange(len(ids)),
        'easy_76': np.array([k for k, i in enumerate(ids)
                             if not i.startswith('hard')]),
        'added_24': np.array([k for k, i in enumerate(ids)
                              if i.startswith('hard')])}
    rng = np.random.default_rng(SEED)
    out = dict(pair='glucose4-maplesat', draws=DRAWS, seed=SEED, panels={})
    for name, idx in panels.items():
        rec = dict(n=len(idx), margins={})
        for h in BUDGETS:
            d = np.minimum(g[idx], h) - np.minimum(m[idx], h)
            samples = np.array([d[rng.integers(0, len(d), len(d))].mean()
                                for _ in range(DRAWS)])
            lo, hi = np.percentile(samples, [2.5, 97.5])
            rec['margins'][str(h)] = dict(
                mean=float(d.mean()), ci95=[float(lo), float(hi)])
        out['panels'][name] = rec
    (HERE / 'results/bootstrap.json').write_text(
        json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
