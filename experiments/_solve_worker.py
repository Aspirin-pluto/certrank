# -*- coding: utf-8 -*-
"""Solve one CNF and write {status, dt} to a JSON file (no pipes: sandbox-safe)."""
import json
import sys
import time

import pycosat


def parse(path):
    clauses = []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line[0] in "cp":
                continue
            lits = [int(x) for x in line.split() if x != "0"]
            if lits:
                clauses.append(lits)
    return clauses


def main():
    cnf, out = sys.argv[1], sys.argv[2]
    clauses = parse(cnf)
    t0 = time.perf_counter()
    res = pycosat.solve(clauses, verbose=0)
    dt = time.perf_counter() - t0
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"status": str(res)[:8], "dt": dt}, fh)


if __name__ == "__main__":
    main()
