"""Verify the full-log results and checkpoint releases, printing one JSON report.

Run from the supplement root with python -B experiments/check_background.py.
Pass --example to check only the 2022 ranking reversal. Neither mode writes files.
"""
import argparse
from contextlib import redirect_stdout
import io
import itertools
import json
import numpy as np

import metric_alignment as m
import leader_span
import shortlist
import release_sweep
import stress
import controls


def reference(name):
    return json.loads((m.ROOT / "results" / (name + ".json")).read_text(encoding="utf-8"))


def example():
    _, names, w = m.load_year(2022)
    pair = ["kissat-els-v1", "kissat-els-v3"]
    w = w[:, [names.index(name) for name in pair]]
    times = m.budget_points(w)

    def gap(h, side="right"):
        a, b = m.score_curves(w, h, "par2", side)
        return b - a

    at = gap(times)
    before = gap(times[1:], "left")
    x, y = int(at.argmax()), int(before.argmax()) + 1
    witness = 41_300_000
    # Direct sum at an actual budget, without using the sorted-prefix routine.
    a, b = np.where(w <= witness, w, 2 * witness).sum(axis=0)
    assert times[y - 1] < witness < times[y]
    assert (w == times[y]).sum(axis=0).tolist() == [0, 1]
    values = [int(v) for v in (at[0], times[x], at[x], times[y], before[y - 1], at[y], b - a)]
    assert values == [-244373853, 41068800, -898153, 41398300, 1078847, -40319453, 489047]
    return dict(solvers=pair, units="microseconds, total PAR-2 cost B minus A",
                start_gap=values[0], best_event=values[1], best_event_gap=values[2],
                jump=values[3], left_limit_gap=values[4], jump_gap=values[5],
                positive_budget=witness, positive_gap=values[6])


def grids():
    # Both routines recompute from raw logs. Suppress their human-readable output.
    with redirect_stdout(io.StringIO()):
        m.main()  # validates every year and total against metric_alignment.json
        a = controls.margins()
    totals = reference("metric_alignment")["totals"]
    thresholds = [0, 1, 5, 10]
    counts = {}
    for group, mask in [("missed", a[:, 1] <= 0), ("detected", a[:, 1] > 0)]:
        counts[group] = [int((a[mask, 0] > t * 400 * m.S).sum()) for t in thresholds]
    assert counts == {"missed": [240, 149, 102, 71], "detected": [1157, 1024, 759, 623]}
    log_misses = (a[:, 2:] <= 0).sum(axis=0).tolist()
    assert log_misses == [205, 129, 80, 58, 36]
    return dict(totals=totals, fixed_grid_s=m.BUDGETS, log_grid_sizes=[6, 12, 24, 48, 96],
                log_grid_misses=log_misses, thresholds_s=thresholds, above_margin=counts)


def leaders():
    spans = {str(y): leader_span.measure(y) for y in m.YEARS}
    assert spans == reference("leader_span")
    report = shortlist.compute()
    assert report == reference("shortlist")
    return {str(row["year"]): dict(size=row["shortlist_size"],
            omitted_unique_winners=len(row["unique_missed_leaders"]),
            longest_unique_lead_s=max(spans[str(row["year"])].values(), default=0),
            budget_length_above_loss_s={k: v["seconds"]
                for k, v in row["strict_loss_budget_length"].items()})
            for row in report["years"]}


def checkpoints():
    # The original sweep writes a file. Redirect the output root, keeping the
    # data loaders pointed at their original read-only raw CSVs.
    from pathlib import Path
    from tempfile import TemporaryDirectory
    expected = reference("release_sweep")
    old = m.ROOT
    with TemporaryDirectory() as directory:
        try:
            m.ROOT = Path(directory)
            (m.ROOT / "results").mkdir()
            with redirect_stdout(io.StringIO()):
                release_sweep.main()
            got = reference("release_sweep")
        finally:
            m.ROOT = old
    assert got == expected
    for year in got["years"].values():
        for metric, counts in year["certified"].items():
            values = [counts[str(t)] for t in got["checkpoints_seconds"]]
            assert values == sorted(values)
            assert values[-1] <= year["full_reversals"][metric]
    return got["totals"]


def timing():
    radii = [0, 1, 2, 5, 10]
    totals = np.zeros((len(radii), 2), dtype=np.int64)
    for year in m.YEARS:
        _, names, w = m.load_year(year)
        grid = m.score_curves(w, np.array(m.BUDGETS, dtype=np.int64) * m.S, "par2")
        detected = {(i, j) for i, j in itertools.combinations(range(len(names)), 2)
                    if (grid[i] < grid[j]).any() and (grid[j] < grid[i]).any()}
        previous = None
        for k, radius in enumerate(radii):
            cert = stress.scan(w, radius)
            if previous is None:
                assert detected <= cert
            else:
                assert cert <= previous
            previous = cert
            totals[k] += [len(cert - detected), len(cert & detected)]
    assert totals.tolist() == [[240, 1157], [187, 1148], [141, 1127], [29, 959], [0, 550]]
    return dict(radius_percent=radii, missed=totals[:, 0].tolist(), detected=totals[:, 1].tolist())


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", action="store_true", help="check just the 2022 pair")
    args = parser.parse_args()
    report = {"example": example()}
    if not args.example:
        report.update(grid=grids(), shortlist=leaders(), release=checkpoints(), timing=timing())
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
