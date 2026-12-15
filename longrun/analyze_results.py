import os, json, collections, statistics, csv

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "run")
inst = json.load(open(os.path.join(ROOT, "instances.json"), encoding="utf-8"))
rows = [json.loads(l) for l in open(os.path.join(OUT, "runs.jsonl"), encoding="utf-8")]
retries_path = os.path.join(OUT, "retries.jsonl")
if os.path.exists(retries_path):
    r_by = {r["task_id"]: r for r in (json.loads(l) for l in open(retries_path, encoding="utf-8"))}
    rows = [r_by.get(r["task_id"], r) for r in rows]
solvers = ["cadical195", "mergesat3", "glucose4", "maplesat"]
by = {(r["instance_id"], r["solver"]): r for r in rows}
missing = [(x["id"], s) for x in inst for s in solvers if (x["id"], s) not in by]
print("instances", len(inst), "rows", len(rows), "missing", len(missing), "errors", sum(1 for r in rows if r.get("status") == "error"), "timeouts", sum(1 for r in rows if r.get("timed_out")))
if missing:
    print("MISSING", missing[:20])


def summ(xs):
    if not xs:
        return {}
    w = [r["wall_s"] for r in xs]
    st = [r["solve_s"] for r in xs if not r.get("timed_out")]
    return dict(n=len(xs),
                solved=sum(1 for r in xs if r["status"] in ("SAT", "UNSAT")),
                sat=sum(1 for r in xs if r["status"] == "SAT"),
                unsat=sum(1 for r in xs if r["status"] == "UNSAT"),
                timeout=sum(1 for r in xs if r.get("timed_out")),
                error=sum(1 for r in xs if r.get("status") == "error"),
                med_wall=round(statistics.median(w), 1),
                mean_wall=round(statistics.mean(w), 1),
                max_wall=round(max(w), 1))


summary = {"total": summ(rows), "by_solver": {}, "by_kind": {}, "by_bucket": {}, "by_year": {}}
for s in solvers:
    summary["by_solver"][s] = summ([r for r in rows if r["solver"] == s])
for k in ("easy", "hard"):
    summary["by_kind"][k] = summ([r for r in rows if r.get("kind") == k])
for b in sorted(set(str(r.get("bucket")) for r in rows)):
    summary["by_bucket"][b] = summ([r for r in rows if str(r.get("bucket")) == b])
for y in sorted(set(str(r.get("year")) for r in rows)):
    summary["by_year"][y] = summ([r for r in rows if str(r.get("year")) == y])

print("\n== by kind ==")
for k, v in summary["by_kind"].items(): print(k, v)
print("\n== by solver ==")
for k, v in summary["by_solver"].items(): print(k, v)
print("\n== by bucket ==")
for k, v in summary["by_bucket"].items(): print(k, v)
print("\n== by year ==")
for k, v in summary["by_year"].items(): print(k, v)

# per-instance agreement table
print("\n== per-instance ==")
for x in inst:
    st = [by.get((x["id"], s), {}).get("status", "-") for s in solvers]
    solved = sum(1 for z in st if z in ("SAT", "UNSAT"))
    print(x["id"], x.get("kind"), x.get("bucket"), st, "solved=%d" % solved)

json.dump(summary, open(os.path.join(ROOT, "results_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, "results_summary.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["instance_id", "kind", "bucket", "year", "median_s", "solver", "status", "solve_s", "wall_s", "timed_out"])
    for x in inst:
        for s in solvers:
            r = by.get((x["id"], s), {})
            w.writerow([x["id"], x.get("kind"), x.get("bucket"), x.get("year"), x.get("manifest_median_s"), s,
                        r.get("status"), r.get("solve_s"), r.get("wall_s"), r.get("timed_out")])
print("wrote", os.path.join(ROOT, "results_summary.json"), "and results_summary.csv")
