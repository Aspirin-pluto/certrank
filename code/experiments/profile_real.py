"""Profile the real SAT competition detailed results: caps, coverage, solver overlap."""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv, json, os, collections

BASE = _CR_ROOT + "/data/raw"
FILES = {
    "2022_main": os.path.join(BASE, "sc2022", "main-seq.csv"),
    "2023_main": os.path.join(BASE, "sc2023", "results_main_detailed.csv"),
    "2024_main": os.path.join(BASE, "sc2024", "detailed_main.csv"),
}

report = {}
for tag, path in FILES.items():
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        rows = [r for r in rd if r and len(r) == len(header)]
    # last column may be vresult; detect
    solvers = header[1:]
    numeric_cols = []
    for j, name in enumerate(solvers, start=1):
        vals = []
        for r in rows:
            try:
                vals.append(float(r[j]))
            except (ValueError, IndexError):
                vals = None
                break
        if vals:
            numeric_cols.append((name, vals))
    entry = {"path": path, "n_rows": len(rows), "n_cols": len(header), "columns": header[:3] + ["..."]}
    solver_stats = {}
    for name, vals in numeric_cols:
        mx = max(vals)
        n_at_mx = sum(1 for v in vals if v == mx)
        # count the most common "big" value that looks like a cap
        big = collections.Counter(v for v in vals if v >= 3000)
        top = big.most_common(3)
        solver_stats[name] = {"n": len(vals), "max": mx, "n_at_max": n_at_mx,
                              "top_big": [[k, c] for k, c in top]}
    entry["n_numeric_cols"] = len(numeric_cols)
    entry["solvers"] = solver_stats
    # hashes
    hashes = [r[0].strip() for r in rows]
    entry["n_hash"] = len(set(hashes))
    report[tag] = entry

# hash overlap
hs = {}
for tag, path in FILES.items():
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rd = csv.reader(fh)
        next(rd)
        hs[tag] = {r[0].strip() for r in rd if r}
    
for a in hs:
    for b in hs:
        if a < b:
            report.setdefault("overlap", {})[f"{a}~{b}"] = len(hs[a] & hs[b])

# solver name overlap between 2023 and 2024
def slv(tag):
    return set(report[tag]["solvers"].keys())
report["solver_overlap_2023_2024"] = sorted(slv("2023_main") & slv("2024_main"))
report["solver_overlap_2022_2023"] = sorted(slv("2022_main") & slv("2023_main"))

out = _CR_ROOT + "/code/results/_real_profile.json"
with open(out, "w", encoding="utf-8") as fh:
    json.dump(report, fh, ensure_ascii=False, indent=1)
print("written", out)
