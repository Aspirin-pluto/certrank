"""Independent re-derivation of the paper's headline numbers.

Run from anywhere:  python experiments/reproduce.py [--full]

Every check recomputes a number from the raw competition tables (or the
committed result CSV where the raw run is too slow) and compares it with the
value printed in the paper. Exit code is 0 only if all checks pass.
"""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
sys.path.insert(0, os.path.join(ROOT, "code", "experiments"))

from certrank.archive import Archive, complete_to_archive  # noqa: E402
from certrank.certify import certify, WIN_A, WIN_B, REVERSAL, UNDECIDED  # noqa: E402
from certrank.sat2023 import Sat2023  # noqa: E402

RES = os.path.join(ROOT, "code", "results")
RAW = os.path.join(ROOT, "data", "raw")
checks = []


def check(name, got, want, tol):
    ok = abs(float(got) - float(want)) <= tol
    checks.append({"check": name, "got": round(float(got), 6),
                   "want": want, "tol": tol, "pass": bool(ok)})
    print(("PASS " if ok else "FAIL ") + f"{name}: got {got:.6g} want {want}")


def check_eq(name, got, want):
    ok = got == want
    checks.append({"check": name, "got": got, "want": want, "pass": bool(ok)})
    print(("PASS " if ok else "FAIL ") + f"{name}: got {got} want {want}")


def read_price():
    path = os.path.join(RES, "real_price_big.csv")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    # 1. headline 2023 reversal and exactness of the shared-cap log
    sat = Sat2023(limit=5000.0)
    A, B = "SBVA-sbva_cadical", "Kissat_MAB_prop"
    arc, ta, tb = sat.make_archive(A, B, np.full(sat.n_inst, 5000.0),
                                   np.full(sat.n_inst, 5000.0), 30.0)
    d = certify(arc, eps=0.5)
    D5000 = float(np.mean(np.minimum(tb, 5000) - np.minimum(ta, 5000)))
    D766 = float(np.mean(np.minimum(tb, 766.3) - np.minimum(ta, 766.3)))
    check("2023 pair D(5000)", D5000, 165.4, 0.1)
    check("2023 pair D(766.3)", D766, -32.3, 0.1)
    check_eq("2023 pair rule state", d.kind, REVERSAL)

    # 2. two-cap archive at full scale (2022-2024, 268 pairs, 400 instances)
    import real_hetero  # noqa: F401  (module runs nothing on import)

    with open(os.path.join(RES, "real_hetero.json"), encoding="utf-8") as f:
        het = json.load(f)["_overall"]
    if "--full" in sys.argv:
        # recompute from raw tables
        import importlib
        rh = importlib.import_module("real_hetero")
        rh.main()
        with open(os.path.join(RES, "real_hetero.json"), encoding="utf-8") as f:
            het = json.load(f)["_overall"]
    check_eq("two-cap pairs", het["n_pairs"], 268)
    check_eq("two-cap A-wins", het["kinds"][WIN_A], 229)
    check_eq("two-cap reversals", het["kinds"][REVERSAL], 1)
    check_eq("two-cap abstentions", het["kinds"][UNDECIDED], 38)
    check_eq("two-cap naive unsupported", het["naive_unsupported"], 39)
    check("two-cap abstain rate", het["abstain_rate"], 0.142, 0.002)

    # 3. paired statistics at full scale (45 pairs, 4 cap draws)
    import stats_ci  # noqa: F401

    with open(os.path.join(RES, "stats_ci.json"), encoding="utf-8") as f:
        st = json.load(f)
    v = st["vs_round_robin"]["cheapest"]
    check("stats records ratio", v["records_ratio_mean"], 0.9622, 0.002)
    check("stats billed ratio", v["billed_ratio_mean"], 0.9130, 0.003)
    check_eq("stats pairs counted", st["pairs_counted"], 40)

    # 4. wall-clock price per tier (120 instances, one uncapped run each);
    # the published ratio is the true runtime over the cap, among censored records.
    rows = read_price()
    by_cap = {}
    for r in rows:
        if int(r["censored"]) and int(r["resolved"]):
            by_cap.setdefault(float(r["cap"]), []).append(float(r["T"]) / float(r["cap"]))
    med = {c: float(np.median(v)) for c, v in by_cap.items()}
    want = {0.05: 6.1, 0.1: 3.2, 0.2: 4.8, 0.5: 3.1, 1.0: 2.4, 2.0: 2.5, 4.0: 1.5}
    for c in sorted(by_cap):
        check(f"wall-clock ratio at {c:g}s", med[c], want[c], 0.06)
    check_eq("wall-clock instances", len({r["inst"] for r in rows}), 120)

    # 5. toy examples from the text
    toy = Archive(np.array([2.0, 10.0]), np.array([10.0, 10.0]),
                  np.array([2.0, 10.0]), np.array([10.0, 10.0]), 2.0, 10.0)
    check_eq("toy undecided example", certify(toy, eps=0.0).kind, UNDECIDED)
    rev = Archive(np.array([5.0]), np.array([5.0]),
                  np.array([10.0]), np.array([10.0]), 6.0, 10.0)
    check_eq("toy one-sided example", certify(rev, eps=0.0).kind, WIN_A)

    n_fail = sum(1 for c in checks if not c["pass"])
    out = {"n_checks": len(checks), "n_fail": n_fail, "checks": checks}
    with open(os.path.join(RES, "reproduce_log.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"\n{len(checks) - n_fail}/{len(checks)} checks passed")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
