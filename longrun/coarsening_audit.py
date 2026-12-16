"""Retrospective coarsening of the 5,000-second sweep.

Reads the per-run records, treats the 99 common formulas as if every record
had been cut at c in {30, 60, 100} seconds (all with the 5,000-second
horizon), and measures the cheapest-first and round-robin reveal cost for
the Glucose 4--MapleSAT reversal on the window [30, 5000].  Writes
results/coarsening.json.
"""
from pathlib import Path
import json, sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments'))
from audit import S, H, certify_ticks, run

HERE = Path(__file__).resolve().parent


def load_times():
    rows = [json.loads(line) for line in
            (HERE / 'run/runs.jsonl').read_text(encoding='utf-8').splitlines()]
    bad = {r['instance_id'] for r in rows if r['status'] == 'error'}
    by = {(r['instance_id'], r['solver']):
          max(0, min(float(r['solve_s']), 5000.0))
          for r in rows if r['instance_id'] not in bad}
    ids = sorted({k[0] for k in by})
    t = np.column_stack([
        np.rint(np.array([by[(i, s)] for i in ids]) * S).astype(np.int64)
        for s in ('glucose4', 'maplesat')])
    return ids, t


def main():
    ids, t = load_times()
    out = dict(n=len(ids), pair='glucose4-maplesat', window_s=[30, 5000],
               truth=certify_ticks(t, t, 30 * S, H), records=[])
    for c in (30, 60, 100):
        caps = np.full_like(t, c * S)
        r = run(t, caps, 30 * S, 0, 1, ['cheap', 'rr'])
        out['records'].append(dict(
            cap_s=c, censored_records=int(r['m']), initial=r['initial'],
            truth=r['truth'], cheap_queries=int(r['cheap']),
            cheap_bill_s=float(r['cheap_bill']),
            rr_queries=int(r['rr']), rr_bill_s=float(r['rr_bill'])))
    assert out['truth'] == 'R'
    assert [r['initial'] for r in out['records']] == ['?', '?', 'R']
    outdir = HERE / 'results'
    outdir.mkdir(exist_ok=True)
    (outdir / 'coarsening.json').write_text(
        json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
