"""Scan every raw CSV: infer the effective cap (sentinel value) and the largest genuine solve time."""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv, os, collections, json

BASE = _CR_ROOT + "/data/raw"
out_lines = []
summary = []
for root, dirs, files in os.walk(BASE):
    for fn in sorted(files):
        if not fn.lower().endswith(".csv"):
            continue
        path = os.path.join(root, fn)
        try:
            with open(path, newline="", encoding="utf-8-sig") as fh:
                rd = csv.reader(fh)
                header = next(rd)
                rows = [r for r in rd if r and len(r) == len(header)]
        except Exception as e:
            out_lines.append(f"{fn}: READ FAIL {e}")
            continue
        if not rows:
            continue
        # numeric columns
        cols = []
        for j in range(1, len(header)):
            vals = []
            ok = True
            for r in rows:
                try:
                    vals.append(float(r[j]))
                except (ValueError, IndexError):
                    ok = False
                    break
            if ok and vals:
                cols.append((header[j], vals))
        if not cols:
            continue
        maxima = collections.Counter(max(v) for _, v in cols)
        sentinel, sent_count = maxima.most_common(1)[0]
        n_sent = sum(1 for _, v in cols for x in v if x == sentinel)
        below = [x for _, v in cols for x in v if x < sentinel]
        record = {
            "file": f"{os.path.relpath(root, BASE)}/{fn}",
            "rows": len(rows),
            "n_numeric": len(cols),
            "sentinel": sentinel,
            "cols_at_sentinel": sent_count,
            "n_sentinel_cells": n_sent,
            "max_genuine": max(below) if below else None,
            "n_above_5000_below_sentinel": sum(1 for x in below if x > 5000),
        }
        summary.append(record)
        out_lines.append(
            f"{record['file']:<52} rows={record['rows']:<4} cols={record['n_numeric']:<3} "
            f"sentinel={sentinel:<9g} cells={n_sent:<5} maxgenuine={record['max_genuine'] if record['max_genuine'] is None else round(record['max_genuine'],2)}"
        )

dest = _CR_ROOT + "/code/results/_cap_scan.txt"
with open(dest, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out_lines) + "\n")
with open(_CR_ROOT + "/code/results/_cap_scan.json", "w", encoding="utf-8") as fh:
    json.dump(summary, fh, ensure_ascii=False, indent=1)
print("files:", len(summary), "->", dest)
