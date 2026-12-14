# -*- coding: utf-8 -*-
"""Measure the wall-clock constant of a real re-verification.

A re-verification is a process that starts a solver and gives it a cap.  Its
measured cost is (process start + library import) + min(t, cap).  This script
measures the constant on this machine with a real installed solver, so the
paper can quote a measured number instead of an assumption.
"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import os
import subprocess
import sys
import time

PY = sys.executable
SITE = _CR_ROOT + "/_site"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SITE)

CHILD = os.path.join(HERE, "_child_solve.py")
CNF_DIR = os.path.join(HERE, "..", "..", "data", "raw", "r3sat")

TINY = """p cnf 3 2
1 2 -3 0
-1 3 0
"""


def write_tiny():
    os.makedirs(CNF_DIR, exist_ok=True)
    p = os.path.join(CNF_DIR, "tiny.cnf")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(TINY)
    return p


def run_once(cnf, solver, cap=None, reps=1):
    """Return list of wall-clock seconds for `reps` runs of one (cnf, solver)."""
    out = []
    for _ in range(reps):
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                [PY, CHILD, cnf, solver, SITE],
                capture_output=True, text=True,
                timeout=(cap if cap else 600),
            )
            wall = time.perf_counter() - t0
            inner = float(proc.stdout.strip().split()[-1]) if proc.stdout.strip() else float("nan")
            out.append((wall, inner))
        except subprocess.TimeoutExpired:
            wall = time.perf_counter() - t0
            out.append((wall, float("nan")))  # censored: the cap is what you paid
    return out


def main():
    tiny = write_tiny()
    print("interpreter:", PY)
    for solver in ("cadical153", "glucose3"):
        runs = run_once(tiny, solver, reps=5)
        walls = [w for w, _ in runs]
        inners = [i for _, i in runs if i == i]
        print(f"{solver:12s} wall={[round(w, 4) for w in walls]} "
              f"inner={[round(i, 5) for i in inners]}")
        if inners:
            print(f"{solver:12s} overhead estimate = "
                  f"{round(sum(walls) / len(walls) - sum(inners) / len(inners), 4)} s")


if __name__ == "__main__":
    main()
