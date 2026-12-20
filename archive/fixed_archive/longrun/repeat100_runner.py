import os, sys, json, time, subprocess, argparse, signal, hashlib

ROOT = os.path.dirname(os.path.abspath(__file__))
SOLVERS = ["cadical195", "mergesat3", "glucose4", "maplesat"]
CORES = [0, 2, 4, 6, 8, 10, 12, 14] + list(range(16, 32))


def utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    for attempt in range(240):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.25)
    os.replace(tmp, path)


def safe_key(s):
    return "".join(ch if (ch.isalnum() or ch in "-_.") else "_" for ch in s)


class Runner:
    def __init__(self, args):
        self.args = args
        self.out = os.path.abspath(args.out)
        self.workdir = os.path.join(self.out, "work")
        self.logdir = os.path.join(self.out, "logs")
        self.mildir = os.path.join(self.out, "milestones")
        for d in (self.out, self.workdir, self.logdir, self.mildir):
            os.makedirs(d, exist_ok=True)
        self.instances = json.load(open(args.instances, encoding="utf-8"))
        if args.only:
            want = set(x.strip() for x in args.only.split(",") if x.strip())
            self.instances = [x for x in self.instances if x["id"] in want]
        if args.max_instances and args.max_instances > 0:
            self.instances = self.instances[: args.max_instances]
        self.inst_by_id = {x["id"]: x for x in self.instances}
        self.limit = float(args.limit)
        self.grace = float(args.grace)
        self.runs_path = os.path.join(self.out, "runs.jsonl")
        self.state_path = os.path.join(self.out, "state.json")
        self.active_pids_path = os.path.join(self.out, "active_pids.json")
        self.log_path = os.path.join(self.out, "runner.log")
        self.total_tasks = len(self.instances) * len(SOLVERS)
        self.total_easy = sum(len(SOLVERS) for x in self.instances if x.get("kind") == "easy")
        self.total_hard = self.total_tasks - self.total_easy
        self.done = set()
        self.rows = 0
        self.dur_easy = []
        self.dur_hard = []
        self.completed_easy = 0
        self.completed_hard = 0
        self.load_done()
        self.queue = [(x, s) for x in self.instances for s in SOLVERS if (x["id"], s) not in self.done]
        self.slots = []
        for c in CORES:
            self.slots.append(dict(core=c, inst=None, solver=None, proc=None, logf=None, logp=None,
                                   outp=None, core_set=c, start=0.0, start_utc=None))
        self.start_mono = time.monotonic()
        self.start_utc = utcnow()
        self.stop = False
        self.last_state = 0.0
        self.last_log = 0.0
        self.last_time_snapshot = time.monotonic()
        self.milestones_done = set()
        for r in (25, 50, 75, 100):
            if self.total_tasks and self.rows / self.total_tasks * 100 >= r:
                self.milestones_done.add(r)
        self.steps_done = set()
        self.milestone_step = args.milestone_step
        if self.rows == 0:
            self.snapshot("000pct", 0)

    def log(self, msg):
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (utcnow(), msg))

    def load_done(self):
        if not os.path.exists(self.runs_path):
            return
        with open(self.runs_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                self.done.add((r["instance_id"], r["solver"]))
                self.rows += 1
                d = float(r.get("wall_s", 0.0))
                if r.get("kind") == "easy":
                    self.dur_easy.append(d)
                    self.completed_easy += 1
                else:
                    self.dur_hard.append(d)
                    self.completed_hard += 1

    def clean_stale(self):
        if not os.path.exists(self.active_pids_path):
            return
        try:
            pids = json.load(open(self.active_pids_path, encoding="utf-8"))
        except Exception:
            pids = []
        try:
            import psutil
        except Exception:
            psutil = None
        for item in pids:
            pid = item.get("pid") if isinstance(item, dict) else item
            if not pid:
                continue
            try:
                p = psutil.Process(int(pid))
                cmd = " ".join(p.cmdline())
                if "repeat100_worker.py" in cmd and ROOT.lower() in cmd.lower():
                    p.kill()
            except Exception:
                pass
        try:
            os.remove(self.active_pids_path)
        except Exception:
            pass
        # Also catch workers left behind by a dead runner whose pid file lagged.
        if psutil is not None:
            for p in psutil.process_iter(["cmdline"]):
                try:
                    cmd = " ".join(p.info.get("cmdline") or [])
                    if "repeat100_worker.py" in cmd and ROOT.lower() in cmd.lower():
                        p.kill()
                except Exception:
                    pass

    def write_active_pids(self):
        pids = []
        for sl in self.slots:
            if sl["proc"] is not None and sl["proc"].poll() is None:
                pids.append({"pid": sl["proc"].pid, "core": sl["core"],
                             "instance_id": sl["inst"]["id"], "solver": sl["solver"]})
        write_json_atomic(self.active_pids_path, pids)

    def snapshot(self, tag, pct):
        ts = time.strftime("%Y%m%d_%H%M%S")
        try:
            with open(self.runs_path, "rb") as f:
                data = f.read()
            with open(os.path.join(self.mildir, "runs_at_%s_%s.jsonl" % (tag, ts)), "wb") as f:
                f.write(data)
        except Exception:
            pass
        try:
            write_json_atomic(os.path.join(self.mildir, "state_at_%s_%s.json" % (tag, ts)), self.build_state())
        except Exception:
            pass
        self.log("snapshot %s pct=%d rows=%d/%d" % (tag, pct, self.rows, self.total_tasks))

    def build_state(self):
        elapsed = time.monotonic() - self.start_mono
        pct = (100.0 * self.rows / self.total_tasks) if self.total_tasks else 0.0
        active = []
        for sl in self.slots:
            if sl["inst"] is not None:
                active.append(dict(core=sl["core"], instance_id=sl["inst"]["id"], solver=sl["solver"],
                                   elapsed_s=round(elapsed - 0.0, 1) if False else round(time.monotonic() - sl["start"], 1),
                                   running=True))
        rem_easy = self.total_easy - self.completed_easy
        rem_hard = self.total_hard - self.completed_hard
        mean_easy = sum(self.dur_easy) / len(self.dur_easy) if self.dur_easy else 20.0
        mean_hard = sum(self.dur_hard) / len(self.dur_hard) if self.dur_hard else self.limit
        work = rem_hard * mean_hard + rem_easy * mean_easy
        eta_est = work / 24.0
        eta_max = (rem_easy + rem_hard) * self.limit / 24.0
        return dict(updated_utc=utcnow(), started_utc=self.start_utc, elapsed_s=round(elapsed, 1),
                    total_tasks=self.total_tasks, completed_tasks=self.rows, percent=round(pct, 3),
                    remaining_easy=rem_easy, remaining_hard=rem_hard,
                    active=active, active_workers=len(active),
                    completed_easy=self.completed_easy, completed_hard=self.completed_hard,
                    mean_easy_wall_s=round(mean_easy, 3), mean_hard_wall_s=round(mean_hard, 3),
                    eta_est_s=round(max(0.0, eta_est), 1), eta_max_s=round(eta_max, 1),
                    limit_s=self.limit, solvers=SOLVERS, cores=CORES)

    def start_task(self, sl, inst, solver):
        task_id = inst["id"] + "|" + solver
        sk = safe_key(task_id) + "_" + hashlib.md5(task_id.encode()).hexdigest()[:8]
        specp = os.path.join(self.workdir, sk + ".spec.json")
        outp = os.path.join(self.workdir, sk + ".result.json")
        try:
            os.remove(outp)
        except Exception:
            pass
        spec = dict(task_id=task_id, cnf=inst["path"], solver=solver, core=sl["core"],
                    limit_s=self.limit, instance_id=inst["id"])
        write_json_atomic(specp, spec)
        logp = os.path.join(self.logdir, sk + ".log")
        logf = open(logp, "ab")
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "repeat100_worker.py"), specp, outp],
                                stdout=logf, stderr=subprocess.STDOUT, cwd=ROOT, env=env)
        sl.update(inst=inst, solver=solver, proc=proc, logf=logf, logp=logp, outp=outp,
                  start=time.monotonic(), start_utc=utcnow())
        self.log("START core=%s inst=%s solver=%s" % (sl["core"], inst["id"], solver))
        self.write_active_pids()

    def record_row(self, inst, solver, core, status, solve_s, wall_s, timed_out, started_utc, ended_utc,
                   pid=None, error=None, extra=None):
        row = dict(task_id=inst["id"] + "|" + solver, instance_id=inst["id"], kind=inst.get("kind"),
                   source=inst.get("source"), year=inst.get("year"), hash=inst.get("hash"),
                   bucket=inst.get("bucket"), solver=solver, core=core, status=status,
                   solve_s=round(float(solve_s), 4), wall_s=round(float(wall_s), 3),
                   timed_out=bool(timed_out), limit_s=self.limit, started_utc=started_utc,
                   ended_utc=ended_utc, pid=pid)
        if error:
            row["error"] = str(error)[-2000:]
        if extra:
            row.update(extra)
        line = json.dumps(row, ensure_ascii=False)
        with open(self.runs_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.done.add((inst["id"], solver))
        self.rows += 1
        d = float(wall_s)
        if inst.get("kind") == "easy":
            self.dur_easy.append(d)
            self.completed_easy += 1
        else:
            self.dur_hard.append(d)
            self.completed_hard += 1
        self.log("DONE %s|%s status=%s solve=%.3f wall=%.3f core=%s" % (inst["id"], solver, status, solve_s, wall_s, core))

    def poll_slots(self):
        now = time.monotonic()
        changed = False
        for sl in self.slots:
            if sl["inst"] is None:
                continue
            c = sl
            inst = sl["inst"]
            solver = sl["solver"]
            res = None
            if os.path.exists(c["outp"]):
                try:
                    res = json.load(open(c["outp"], encoding="utf-8"))
                except Exception:
                    res = None
            if res is not None:
                wall = now - c["start"]
                self.record_row(inst, solver, c["core"], res.get("status", "error"),
                                float(res.get("solve_s", wall)), wall, False, c["start_utc"], utcnow(),
                                c["proc"].pid, res.get("error"),
                                dict(nvars=res.get("nvars"), nclauses=res.get("nclauses"), stats=res.get("stats"),
                                     seed=res.get("seed"), repeat=inst.get("repeat"), orig_id=inst.get("orig_id")))
                self.finish_slot(sl)
                changed = True
                continue
            if c["proc"].poll() is not None:
                wall = now - c["start"]
                err = "worker exited code %s without result" % c["proc"].returncode
                try:
                    tail = open(c["logp"], "rb").read()[-1000:].decode("utf-8", "replace")
                    err += " | log: " + tail
                except Exception:
                    pass
                self.record_row(inst, solver, c["core"], "error", wall, wall, False,
                                c["start_utc"], utcnow(), c["proc"].pid, err, None)
                self.finish_slot(sl)
                changed = True
                continue
            elapsed = now - c["start"]
            if elapsed > self.limit + self.grace:
                try:
                    c["proc"].kill()
                except Exception:
                    pass
                try:
                    c["proc"].wait(timeout=5)
                except Exception:
                    pass
                err = "killed after %.1fs (limit %.1fs + grace %.1fs)" % (elapsed, self.limit, self.grace)
                self.record_row(inst, solver, c["core"], "timeout", self.limit, elapsed, True,
                                c["start_utc"], utcnow(), c["proc"].pid, err, None)
                self.finish_slot(sl)
                changed = True
        if changed:
            self.write_active_pids()

    def finish_slot(self, sl):
        try:
            sl["logf"].close()
        except Exception:
            pass
        sl.update(inst=None, solver=None, proc=None, logf=None, logp=None, outp=None, start=0.0, start_utc=None)

    def run(self):
        self.clean_stale()
        self.log("RUNNER START out=%s tasks=%d done=%d limit=%.1f grace=%.1f instances=%d" %
                 (self.out, self.total_tasks, self.rows, self.limit, self.grace, len(self.instances)))

        def handle_sig(signum, frame):
            self.stop = True
        signal.signal(signal.SIGINT, handle_sig)
        try:
            signal.signal(signal.SIGTERM, handle_sig)
        except Exception:
            pass
        self.last_state = 0.0
        while True:
            now = time.monotonic()
            for sl in self.slots:
                if sl["inst"] is None and self.queue:
                    while self.queue:
                        inst, solver = self.queue.pop(0)
                        if (inst["id"], solver) not in self.done:
                            self.start_task(sl, inst, solver)
                            break
            self.poll_slots()
            if now - self.last_state >= 2.0 or self.rows >= self.total_tasks:
                st = self.build_state()
                write_json_atomic(self.state_path, st)
                self.last_state = now
                pct = st["percent"]
                for r in (25, 50, 75, 100):
                    if pct >= r and r not in self.milestones_done:
                        self.milestones_done.add(r)
                        self.snapshot("%03dpct" % r, r)
                if self.milestone_step:
                    step = int(pct // self.milestone_step) * self.milestone_step
                    if step >= self.milestone_step and step not in self.steps_done:
                        self.steps_done.add(step)
                        self.snapshot("step%d" % step, int(pct))
                if now - self.last_log >= 30.0:
                    self.last_log = now
                    self.log("PROGRESS pct=%.2f done=%d/%d elapsed=%.1fh eta_est=%.1fh eta_max=%.1fh active=%d" % (
                        pct, self.rows, self.total_tasks, st["elapsed_s"] / 3600.0,
                        st["eta_est_s"] / 3600.0, st["eta_max_s"] / 3600.0, st["active_workers"]))
                if now - self.last_time_snapshot >= 1800.0:
                    self.last_time_snapshot = now
                    self.snapshot("time", int(pct))
            if self.rows >= self.total_tasks:
                self.snapshot("100pct", 100)
                write_json_atomic(self.state_path, self.build_state())
                self.log("RUNNER COMPLETE rows=%d/%d" % (self.rows, self.total_tasks))
                return 0
            if self.stop:
                self.log("STOP signal; terminating children")
                for sl in self.slots:
                    if sl["inst"] is not None and sl["proc"] is not None:
                        try:
                            sl["proc"].kill()
                        except Exception:
                            pass
                write_json_atomic(self.state_path, self.build_state())
                return 2
            time.sleep(0.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", default=os.path.join(ROOT, "repeat100_instances.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "repeat100", "run"))
    ap.add_argument("--limit", type=float, default=100.0)
    ap.add_argument("--grace", type=float, default=30.0)
    ap.add_argument("--only", default="")
    ap.add_argument("--max-instances", type=int, default=0)
    ap.add_argument("--milestone-step", type=int, default=10)
    args = ap.parse_args()
    r = Runner(args)
    sys.exit(r.run())


if __name__ == "__main__":
    main()
