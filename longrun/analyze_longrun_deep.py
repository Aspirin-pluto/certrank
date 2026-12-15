import json, os, itertools, statistics, csv
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "run")
rows = [json.loads(l) for l in open(os.path.join(RUN, "runs.jsonl"), encoding="utf-8")]
retries = []
rp = os.path.join(RUN, "retries.jsonl")
if os.path.exists(rp):
    retries = [json.loads(l) for l in open(rp, encoding="utf-8")]
# merge retries (latest per task) overriding original
r_by = {(r["task_id"]): r for r in retries}
merged = [r_by.get(r["task_id"], r) for r in rows]
# valid statuses
sols = ["cadical195", "mergesat3", "glucose4", "maplesat"]
by_inst = defaultdict(dict)
meta = {}
for r in merged:
    by_inst[r["instance_id"]][r["solver"]] = r
    meta[r["instance_id"]] = {k: r.get(k) for k in ("kind", "source", "year", "hash", "bucket")}
inst_ids = sorted(by_inst)
print("rows", len(rows), "retries", len(retries), "instances", len(inst_ids))

# 1 status consistency
conflicts = []
status_counts = defaultdict(int)
for iid, d in by_inst.items():
    solves = {r["status"] for r in d.values() if r["status"] in ("SAT", "UNSAT")}
    if len(solves) > 1:
        conflicts.append((iid, {s: d.get(s, {}).get("status") for s in sols}))
    for r in d.values():
        status_counts[r["status"]] += 1
print("status conflicts", len(conflicts), conflicts[:5])
print("status counts", dict(status_counts))

# 2 solver caps: solved -> min(wall? use solve_s), timeout -> limit; error -> None
def capped(r, h, use="wall"):
    if r["status"] in ("SAT", "UNSAT"):
        return min(r["solve_s"] if use == "solve" else r["wall_s"], h)
    if r["timed_out"]:
        return min(r["limit_s"], h)
    return None

def val(r, h, use="solve"):
    # cap any row at h; timeout -> h; error -> None
    if r["status"] in ("SAT", "UNSAT"):
        return min(r["solve_s"] if use == "solve" else r["wall_s"], h)
    if r["timed_out"] or r["status"] in ("UNKNOWN",):
        return h
    return None

for use in ("solve", "wall"):
    budgets = [1, 5, 10, 30, 60, 120, 300, 600, 1200, 2400, 5000]
    ranking = {}
    for h in budgets:
        means = {}
        for s in sols:
            xs = [val(by_inst[i][s], h, use) for i in inst_ids if s in by_inst[i]]
            xs = [x for x in xs if x is not None]
            means[s] = sum(xs) / len(xs)
        ranking[h] = means
    print("\n=== mean capped runtime (%s) ===" % use)
    print("budget " + " ".join("%10s" % s for s in sols))
    for h in budgets:
        m = ranking[h]
        order = sorted(sols, key=lambda s: (m[s], s))
        print("%6g " % h + " ".join("%10.1f" % m[s] for s in sols) + "   order=" + " < ".join(order))

# 3 pairwise sign reversals over log grid 0.001..5000
def grid():
    out = []
    v = 1e-3
    while v < 5000:
        out.append(v)
        v *= 1.08
    out.append(5000.0)
    return out
G = grid()

def pair_curves(use="solve", subset=None):
    ids = inst_ids if subset is None else [i for i in inst_ids if meta[i]["bucket"] in subset]
    res = {}
    for a, b in itertools.combinations(sols, 2):
        ds = []
        for h in G:
            xs = []
            ok = 0
            for i in ids:
                ra, rb = by_inst[i].get(a), by_inst[i].get(b)
                if ra is None or rb is None: continue
                va, vb = val(ra, h, use), val(rb, h, use)
                if va is None or vb is None: continue
                xs.append(va - vb); ok += 1
            ds.append(sum(xs) / len(xs) if xs else None)
        # sign changes ignoring zeros
        signs = [1 if d > 1e-12 else (-1 if d < -1e-12 else 0) for d in ds if d is not None]
        rev = 0; last = 0
        for sg in signs:
            if sg == 0: continue
            if last and sg != last: rev += 1
            last = sg
        res[(a, b)] = (ds, rev)
    return res

pairs = pair_curves("solve")
def near(h):
    # index of grid point closest to h
    return min(range(len(G)), key=lambda i: abs(G[i] - h))

print("\n=== pairwise reversals, 100 inst, budget 0.001..5000 (capped mean using solve_s) ===")
for (a, b), (ds, rev) in pairs.items():
    print("%-10s vs %-10s reversals=%d  D(1)=%.1f  D(100)=%.1f  D(1000)=%.1f  D(5000)=%.1f" % (
        a, b, rev, ds[near(1.0)], ds[near(100.0)], ds[near(1000.0)], ds[-1]))

print("\n=== pairwise reversals, hard subset (24 inst) ===")
pairs_h = pair_curves("solve", {"medium", "hard", "vhard"})
for (a, b), (ds, rev) in pairs_h.items():
    print("%-10s vs %-10s reversals=%d  D(1)=%.1f  D(1000)=%.1f  D(5000)=%.1f" % (a, b, rev, ds[near(1.0)], ds[near(1000.0)], ds[-1]))

# 4 summary per bucket: time percentiles (solve, wall)
print("\n=== percentiles wall_s solved only ===")
for b in ("easy", "medium", "hard", "vhard"):
    xs = sorted(r["wall_s"] for r in merged if r["bucket"] == b and r["status"] in ("SAT", "UNSAT"))
    if xs:
        def q(p):
            k = min(len(xs) - 1, int(round(p * (len(xs) - 1))))
            return xs[k]
        print("%6s solved=%3d n=%3d p50=%.2f p90=%.2f max=%.1f" % (b, len(xs), sum(1 for r in merged if r["bucket"] == b), q(0.5), q(0.9), xs[-1]))

# 5 solve counts matrix (instance-level)
print("\n=== instance-level patterns ===")
pat = defaultdict(int)
for iid, d in by_inst.items():
    solved = tuple(s for s in sols if d.get(s, {}).get("status") in ("SAT", "UNSAT"))
    pat[(len(solved), solved)] += 1
for (n, s), c in sorted(pat.items(), key=lambda x: (-x[0][0], x[0][1])):
    print("solved_by=%d %s count=%d" % (n, list(s), c))

# 6 hard-only pair D at final and sign changes in wider grid
print("\n=== hard subset solver mean capped runtime at 5000 ===")
for s in sols:
    xs = [val(by_inst[i][s], 5000, "wall") for i in inst_ids if meta[i]["bucket"] in ("medium", "hard", "vhard") and s in by_inst[i]]
    xs = [x for x in xs if x is not None]
    print(s, "n", len(xs), "mean", round(sum(xs) / len(xs), 1), "sum", round(sum(xs), 1))

# 7 per-pair D at multiple budgets including all 100 & hard
print("\n=== pair table (solve, n valid) ===")
for a, b in itertools.combinations(sols, 2):
    line = []
    for subset in (None, {"medium", "hard", "vhard"}):
        ids = inst_ids if subset is None else [i for i in inst_ids if meta[i]["bucket"] in subset]
        vals = {}
        for h in (1, 10, 100, 1000, 5000):
            xs = []
            for i in ids:
                ra, rb = by_inst[i].get(a), by_inst[i].get(b)
                if not ra or not rb: continue
                va, vb = val(ra, h, "solve"), val(rb, h, "solve")
                if va is None or vb is None: continue
                xs.append(va - vb)
            vals[h] = round(sum(xs) / len(xs), 2) if xs else None
        line.append(vals)
    print(a, b, line)

# 8 calibration: our 5000s solves vs competition metadata (hard selected only)
print("\n=== hard instance metadata ===")
sel_path = os.path.join(ROOT, "selection.json")
if os.path.exists(sel_path):
    sel = json.load(open(sel_path, encoding="utf-8"))
    for x in sel:
        iid = "hard_%s_%s" % (x.get("year"), x.get("hash", "")[:10])
        if iid in by_inst:
            d = by_inst[iid]
            print(iid, x.get("bucket"), "med_s=", x.get("median"), "statuses=", {s: d.get(s, {}).get("status") for s in sols})
