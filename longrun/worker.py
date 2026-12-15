import os, sys, json, time, traceback

def main():
    specp, outp = sys.argv[1], sys.argv[2]
    spec = json.load(open(specp, encoding="utf-8"))
    core = int(spec["core"])
    path = spec["cnf"]
    solver_name = spec["solver"]
    out = dict(task_id=spec["task_id"], solver=solver_name, core=core,
               started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    t0 = time.perf_counter()
    try:
        import psutil
        proc = psutil.Process()
        proc.cpu_affinity([core])
        try:
            proc.nice(psutil.HIGH_PRIORITY_CLASS)
        except Exception:
            pass
        from pysat.formula import CNF
        from pysat.solvers import Solver
        cnf = CNF(from_file=path)
        out["nvars"] = cnf.nv
        out["nclauses"] = len(cnf.clauses)
        with Solver(name=solver_name, bootstrap_with=cnf) as s:
            t0 = time.perf_counter()
            res = s.solve()
            dt = time.perf_counter() - t0
            try:
                out["stats"] = {k: int(v) if isinstance(v, (int, float)) else str(v)
                                for k, v in s.accum_stats().items()}
            except Exception:
                pass
        if res is True:
            out["status"] = "SAT"
        elif res is False:
            out["status"] = "UNSAT"
        else:
            out["status"] = "UNKNOWN"
        out["solve_s"] = round(dt, 4)
    except Exception:
        out["status"] = "error"
        out["solve_s"] = round(time.perf_counter() - t0, 4)
        out["error"] = traceback.format_exc()[-3000:]
    out["ended_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    tmp = outp + ".tmp.%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, outp)


if __name__ == "__main__":
    main()
