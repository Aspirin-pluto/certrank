"""Quick feasibility checks: 2022 schemas, compilers, pycosat timing under caps."""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import os
import shutil
import subprocess
import sys
import time

ROOT = _CR_ROOT
RAW = os.path.join(ROOT, "data", "raw")

for f in ("sc2022/main-clo.csv", "sc2022/main-par.csv", "sc2022/main-seq.csv", "sc2022/bench_meta.csv"):
    p = os.path.join(RAW, f)
    with open(p, encoding="utf-8-sig", newline="") as fh:
        head = fh.readline().strip()
        row = fh.readline().strip()
    print(f, "|", head[:120], "|", row[:120])

for exe in ("cl", "gcc", "clang", "cc", "zig", "cmake", "make"):
    print(exe, "->", shutil.which(exe))

# pycosat run under a wall-clock cap
import threading
import pycosat

cnf_dir = os.path.join(ROOT, "data", "r3sat")


def parse(path):
    clauses = []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("c") or line.startswith("p"):
                continue
            lits = [int(x) for x in line.split() if x != "0"]
            if lits:
                clauses.append(lits)
    return clauses


files = sorted(os.listdir(cnf_dir))[:5]
for f in files:
    cl = parse(os.path.join(cnf_dir, f))
    t0 = time.perf_counter()
    res = pycosat.solve(cl, verbose=0)
    dt = time.perf_counter() - t0
    print(f, "vars/clauses", len(cl), "->", str(res)[:12], round(dt, 4), "s")
