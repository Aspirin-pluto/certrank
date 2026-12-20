import os, sys, json, subprocess, time, collections
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "run")
inst = {x["id"]: x for x in json.load(open(os.path.join(ROOT, "instances.json"), encoding="utf-8"))}
rows = [json.loads(l) for l in open(os.path.join(RUN, "runs.jsonl"), encoding="utf-8")]
errors = [r for r in rows if r.get("status") == "error"]
retries_path = os.path.join(RUN, "retries.jsonl")
previous = {}
if os.path.exists(retries_path):
    for l in open(retries_path, encoding="utf-8"):
        try:
            r = json.loads(l)
            previous[(r["instance_id"], r["solver"])] = r
        except Exception:
            pass
todo = [r for r in errors if (r["instance_id"], r["solver"]) not in previous]
print("errors", len(errors), "already retried", len(previous), "todo", len(todo), flush=True)
if not todo:
    sys.exit(0)

outdir = os.path.join(RUN, "retry")
os.makedirs(outdir, exist_ok=True)
used = set()


def run_one(orig):
    iid, solver = orig["instance_id"], orig["solver"]
    x = inst[iid]
    core = orig.get("core", 0)
    if core in used:
        core = next(c for c in range(32) if c not in used)
    used.add(core)
    tag = "%s_%s" % (iid, solver)
    specp = os.path.join(outdir, tag + ".spec.json")
    outp = os.path.join(outdir, tag + ".result.json")
    spec = dict(task_id=iid + "|" + solver, cnf=x["path"], solver=solver, core=core,
                limit_s=orig.get("limit_s", 5000.0), instance_id=iid)
    json.dump(spec, open(specp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    limit = float(orig.get("limit_s", 5000.0))
    t0 = time.time()
    timed_out = False
    try:
        p = subprocess.run([sys.executable, os.path.join(ROOT, "worker.py"), specp, outp],
                           cwd=ROOT, timeout=limit + 30.0)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        rc = None
    elapsed = time.time() - t0
    print("retry", iid, solver, "rc", rc, "elapsed", round(elapsed, 1), "timed_out", timed_out, flush=True)
    row = dict(task_id=orig["task_id"], instance_id=iid, kind=orig.get("kind"),
               source=orig.get("source"), year=orig.get("year"), hash=orig.get("hash"),
               bucket=orig.get("bucket"), solver=solver, core=core,
               limit_s=orig.get("limit_s"), attempt=2, original_error=orig.get("error", "")[:500],
               started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)),
               ended_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    if timed_out:
        row.update(status="timeout", solve_s=round(limit, 4), wall_s=round(elapsed, 3),
                   timed_out=True, error="retry killed after %.1fs (limit %.1fs + grace 30.0s)" % (elapsed, limit))
        print("retry timeout", iid, solver, round(elapsed, 1), flush=True)
    elif os.path.exists(outp):
        res = json.load(open(outp, encoding="utf-8"))
        row.update(res)
        print("retry result", res.get("status"), res.get("solve_s"), res.get("wall_s"), res.get("error"), flush=True)
    else:
        row.update(status="error", solve_s=round(elapsed, 4), wall_s=round(elapsed, 3),
                   timed_out=False, error="retry worker exited code %s without result" % rc)
        print("retry produced no result", iid, solver, "rc", rc, flush=True)
    with open(retries_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


with ThreadPoolExecutor(max_workers=min(4, len(todo))) as ex:
    list(ex.map(run_one, todo))
print("done", flush=True)
