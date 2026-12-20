"""Replay Figure 1 directly from the 2026 scores and check the released artwork."""
import csv
import json
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = 10**6
P, H, FIRST = 2500*S, 5000*S, 60*S+1


def check_trace(root):
    trace = json.loads((root / 'audit/trace291.json').read_text())
    with (root / 'data/raw/sc2026/scores.csv').open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['solverid'].endswith('[main]')]
    names = sorted({r['solverid'] for r in rows})
    pair = [names[6], names[12]]
    assert pair == [trace['earlier'], trace['later']]
    instances = sorted({r['instanceid'] for r in rows})
    scores = {(r['instanceid'], r['solverid']): int(Decimal(r['score'])*S)
              for r in rows if r['solverid'] in pair}
    assert len(instances) == 400 and len(scores) == 800
    times = [scores[i, s] for i in instances for s in pair]
    # The stable tie breaker for equal times is row number, separately for A and B.
    late = {i for i, t in enumerate(times) if FIRST <= t <= H}
    order = [sorted((i for i in late if i % 2 == side), key=lambda i: (times[i], i))
             for side in (0, 1)]
    assert [len(series) for series in order] == trace['counts'] == [154, 161]
    assert [sum(times[i] <= P for i in series) for series in order] == trace['by_p'] == [132, 122]

    with (root / 'results/fixed_72.csv').open(newline='') as f:
        case, = (r for r in csv.DictReader(f)
                 if (r['year'], r['winner_at_p'], r['winner_at_5000'], r['p_s'])
                 == ('2026', '6', '12', '2500'))
    assert int(case['late']) == len(late) and int(case['K']) == 291
    labels = ['Split', 'Two', 'Swap', 'Path', 'Exact']
    assert [r['label'] for r in trace['records']] == labels
    for r in trace['records']:
        hidden = set(r['ids'])
        assert hidden <= late and len(hidden) == len(r['ids']) == 24, r['label']
        ranks = [[j for j, i in enumerate(series, 1) if i in hidden] for series in order]
        assert r['ranks'] == ranks, (r['label'], 'hidden ranks', ranks)

        # Make the winner as slow as allowed and the other solver as fast as allowed.
        leads = []
        for winner, limit in enumerate((P, H)):
            totals = [0, 0]
            for i, t in enumerate(times):
                if i in hidden:
                    t = H if i % 2 == winner else FIRST
                totals[i % 2] += t if t <= limit else 2*limit
            leads.append(totals[1 - winner] - totals[winner])
        assert r['us'] == leads, (r['label'], 'total leads', leads)
        assert min(leads) == Decimal(case[r['label'].lower() + '_s'])*len(instances)*S
    print('PASS Figure 1: five lists of 291 disclosures, hidden ranks and both PAR-2 leads.')


def check_artwork(root):
    # Check the actual released files independently of the numerical replay.
    manifest = (root / 'SHA256SUMS').read_text().splitlines()
    digests = {name: h for h, name in (line.split('  ', 1) for line in manifest)}
    tikz = ['selection', 'event', 'exchange', 'margins', 'bands', 'intervals', 'reuse', 'case', 'excess']
    files = [f'plots/{name}.{ext}' for name in tikz for ext in ('tex', 'pdf')]
    files += ['audit/trace291.json', 'docs/selection.svg', 'plots/framework.pdf',
              'plots/framework.svg', 'framework_src/framework_paths.svg', 'framework_src/flow.json']
    for name in files:
        path = root / name
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != digests.get(name):
            raise SystemExit(f'Missing or modified figure file: {name}')
    print('PASS Released artwork: ten PDFs, nine TikZ sources, Figure 2 and preview assets.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions for figure verification.')
    check_trace(ROOT)
    check_artwork(ROOT)
