"""Compare raw-log results with the original exact profiles and write the supplementary search table."""
import csv
from collections import Counter
from path_summary import ROOT, selected

KEY = ('year', 'i', 'j', 'h')
MODES = ('Horizon', 'Free')


def read(name):
    rows = {}
    with (ROOT/'results'/(name+'.csv')).open(newline='') as f:
        for row in csv.DictReader(f):
            key = (row.pop('mode'), *(int(row[x]) for x in KEY))
            assert key[0] in MODES and key not in rows, key
            rows[key] = {x: int(y) if x != 'stratum' else y for x,y in row.items()}
    return rows


def reference():
    """Assemble the original path and optimum without relying on CSV row order."""
    free = {}
    for pair, row in selected('results/path_caps'):
        key = (*pair, row['h'])
        assert key not in free
        free[key] = row
    refs = {}
    for mode, name in zip(MODES, ('anchor_caps', 'caps')):
        for pair, row in selected('results/'+name):
            key = (*pair, row['h'])
            if mode == 'Free':
                path = free.pop(key)
                assert all(path[x] == row[x] for x in ('n', 'm', 'F', 'overlap'))
                row['path'] = path['path']
            assert (mode,*key) not in refs
            refs[mode,*key] = row
    assert not free
    return refs


def verify(data, windows, matched):
    refs = reference()
    assert refs.keys() == data.keys()
    assert matched.keys() == {k for k,r in refs.items() if r['path'] < r['overlap']}
    assert windows.keys() <= matched.keys()
    for k,r in data.items():
        ref = refs[k]
        assert all(r[x] == ref[x] for x in ('count', 'overlap', 'path', 'exact')), k
        assert ref['F'] < r['count']
        assert ref['F'] <= r['path'] <= r['exact'] <= r['overlap'] <= r['count']
        assert ref['F'] <= r['merged_start'] <= r['exact'] <= r['merged_cap'] <= r['count']
        assert ref['F'] <= r['exceptional'] <= r['count']
        assert 0 < r['cells'] <= r['reduced'] <= r['full']
        assert 0 <= r['passes'] <= r['tested'] <= r['reduced']
        assert 0 <= r['original_passes'] <= r['original_tested'] <= r['full']
        assert 0 <= r['searched'] <= r['residual'] <= r['refinements']
        if k not in matched:
            continue
        study = matched[k]
        assert (study['path'], study['overlap'], study['result']) == (
                ref['path'], ref['overlap'], ref['exact'])
        assert study['candidates'] == r['original_left'], k
        label = 'other'
        if k in windows:
            w = windows[k]
            low, high = w['low'], w['high']
            assert w['path'] == ref['path'] <= low < high <= ref['overlap']
            assert w['kI'] == ref['m'] - ref['h']
            assert w['reference'] == min(high, max(low, r['exact']))
            assert w['shorter_to'] == min(high, max(low, w['two']))
            assert w['optimal_from'] == max(w['shorter_to'], min(high, w['exceptional']))
            assert w['after_from'] == max(w['shorter_to'], w['residual_clipped'])
            assert w['shorter_to'] <= w['reference'] <= min(w['optimal_from'],w['after_from'])
            label = 'closed' if w['shorter_to'] == w['optimal_from'] else 'open'
        assert label == study['stratum']


def summarise(mode, data, windows):
    rows = {k:r for k,r in data.items() if k[0] == mode}
    intervals = {k:w for k,w in windows.items() if k[0] == mode}
    pending = {k:w for k,w in intervals.items() if w['shorter_to'] < w['optimal_from']}
    after = sum(w['shorter_to'] == w['after_from'] for w in intervals.values())
    # An exceptional cell can matter at some margin only if its count cap
    # is strictly greater than the lower endpoint of this half-open window.
    single = sum(rows[k]['exceptional'] <= w['low'] for k,w in pending.items())
    depths = Counter(rows[k]['depth'] for k in pending)
    shallow = sum(v for d,v in depths.items() if d <= 3)
    print(mode, len(rows), 'thresholds,', len({k[:-1] for k in rows}), 'domains')
    print(' original path above merged start:', sum(r['path'] > r['merged_start'] for r in rows.values()))
    print(' open depths from 0:', [depths[i] for i in range(max(depths)+1)])
    for name in ('cells', 'full', 'reduced', 'original_tested', 'tested', 'refinements', 'searched', 'half_sums'):
        print(' ', name, sum(r[name] for r in rows.values()))
    values = [mode, len(intervals), len(intervals)-len(pending), after,
              len(pending), single, shallow, max(depths)]
    return ' & '.join(map(str, values)) + r' \\'


def main():
    if not __debug__:
        raise SystemExit('Enable assertions.')
    data, windows, matched = map(read, ('fold', 'after_split', 'exchange_layers'))
    verify(data, windows, matched)
    lines = [summarise(mode, data, windows) for mode in MODES]
    (ROOT/'tables/search.tex').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print('\n'.join(lines))
    print('PASS', len(data), 'thresholds,', len(matched), 'path gaps,', len(windows), 'strict windows')


if __name__ == '__main__':
    main()
