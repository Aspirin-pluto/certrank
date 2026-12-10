# -*- coding: utf-8 -*-
"""Child process: solve one CNF with one solver and print the solver's own time."""
import os
import sys

site, cnf, solver = sys.argv[3], sys.argv[1], sys.argv[2]
sys.path.insert(0, site)
os.environ["PATH"] = site + os.pathsep + os.environ.get("PATH", "")

from pysat.formula import CNF          # noqa: E402
from pysat.solvers import Cadical153, Glucose3   # noqa: E402

CLS = {"cadical153": Cadical153, "glucose3": Glucose3}

formula = CNF(from_file=cnf)
with CLS[solver](bootstrap_with=formula.clauses, use_timer=True) as s:
    s.solve()
    print(f"{s.time():.6f}")
