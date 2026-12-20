"""Audit one solver pair from an interval archive table.

Input: a CSV file with header
    instance,A_lo,A_hi,B_lo,B_hi
and one row per matched instance.  Values are seconds.  A completed run is
`A_lo == A_hi`; an interrupted run observed up to cap c is `c,H`, where H is
the deployment horizon.  The output is the four-state verdict of
`code/certrank/certify.py`, the witness budgets and the censored record count.

Example:
    python experiments/audit_pair.py examples/audit_example.csv --a 20 --H 100
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "code") not in sys.path:
    sys.path.insert(0, str(ROOT / "code"))

from certrank import Archive, certify  # noqa: E402


def read_archive(path: Path, a: float, H: float) -> Archive:
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        need = ["instance", "A_lo", "A_hi", "B_lo", "B_hi"]
        if reader.fieldnames is None or any(k not in reader.fieldnames for k in need):
            raise SystemExit(f"CSV must have columns {need}")
        for row in reader:
            try:
                rows.append(
                    (
                        float(row["A_lo"]),
                        float(row["A_hi"]),
                        float(row["B_lo"]),
                        float(row["B_hi"]),
                    )
                )
            except ValueError as exc:
                raise SystemExit(f"non-numeric value in row {reader.line_num}: {exc}")
    if not rows:
        raise SystemExit("empty table")
    A_lo, A_hi, B_lo, B_hi = map(list, zip(*rows))
    return Archive(A_lo, A_hi, B_lo, B_hi, a, H)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("table", type=Path, help="CSV with instance,A_lo,A_hi,B_lo,B_hi")
    p.add_argument("--a", type=float, default=30.0, help="window start (seconds)")
    p.add_argument("--H", type=float, default=None, help="deployment horizon (default: max upper endpoint)")
    p.add_argument("--eps", type=float, default=0.0, help="tolerance (seconds)")
    args = p.parse_args()
    if args.H is None:
        # Peek at the largest endpoint.
        with args.table.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            H = max(
                max(float(r["A_hi"]), float(r["B_hi"]))
                for r in reader
            )
    else:
        H = args.H
    arc = read_archive(args.table, args.a, H)
    d = certify(arc, args.eps)
    out = {
        "verdict": d.kind,
        "n_instances": arc.n,
        "censored_records": len(arc.censored()),
        "window": [arc.a, arc.H],
        "epsilon": args.eps,
        "min_L_h": d.h_min_l,
        "min_L": d.min_l,
        "max_L_h": d.h_max_l,
        "max_L": d.max_l,
        "min_U_h": d.h_min_u,
        "min_U": d.min_u,
        "max_U_h": d.h_max_u,
        "max_U": d.max_u,
        "certificate": {
            "positive_budget": d.h_max_l if d.max_l > args.eps else None,
            "negative_budget": d.h_min_u if d.min_u < -args.eps else None,
        },
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
