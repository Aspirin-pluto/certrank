"""Stratified long-run margins between Glucose 4 and MapleSAT.

Reads the curated longrun data in this directory, combines retries with the
base sweep, and writes results/strata.json plus a LaTeX table body. The
timeout or error value at budget h is h when it is censored at h; an error
row removes that instance for the affected solver.
"""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "run")
BUDGETS = [60, 100, 1000, 5000]
SOLVERS = ("glucose4", "maplesat")


def load_rows():
    rows = [json.loads(line) for line in
            open(os.path.join(OUT, "runs.jsonl"), encoding="utf-8")]
    retries_path = os.path.join(OUT, "retries.jsonl")
    if os.path.exists(retries_path):
        retry = {r["task_id"]: r for r in
                 (json.loads(line) for line in open(retries_path, encoding="utf-8"))}
        rows = [retry.get(r["task_id"], r) for r in rows]
    return {(r["instance_id"], r["solver"]): r for r in rows}


def capped_time(row, h):
    if row.get("status") in ("SAT", "UNSAT"):
        return min(float(row["solve_s"]), float(h))
    if row.get("status") == "error":
        return None
    return float(h)


def margin(by, ids, h):
    vals = []
    for i in ids:
        a = capped_time(by[(i, SOLVERS[0])], h)
        b = capped_time(by[(i, SOLVERS[1])], h)
        if a is None or b is None:
            continue
        vals.append(a - b)
    return sum(vals) / len(vals) if vals else None


def main():
    inst = json.load(open(os.path.join(ROOT, "instances.json"), encoding="utf-8"))
    by = load_rows()
    groups = {
        "all100": [x["id"] for x in inst],
        "easy76": [x["id"] for x in inst if x.get("kind") == "easy"],
        "added24": [x["id"] for x in inst if x.get("kind") == "hard"],
    }
    results = {name: {str(h): round(margin(by, ids, h), 3) for h in BUDGETS}
               for name, ids in groups.items()}
    # count of instances with both solver rows valid for G/M
    results["_valid_counts"] = {
        name: sum(1 for i in ids
                  if (i, SOLVERS[0]) in by and (i, SOLVERS[1]) in by
                  and by[(i, SOLVERS[0])].get("status") != "error"
                  and by[(i, SOLVERS[1])].get("status") != "error")
        for name, ids in groups.items()}
    for h in BUDGETS:
        print(f"h={h}: " + "  ".join(
            f"{name}={results[name][str(h)]:+.3f}" for name in groups))
    print("valid:", results["_valid_counts"])
    out = os.path.join(ROOT, "results")
    os.makedirs(out, exist_ok=True)
    json.dump(results, open(os.path.join(out, "strata.json"), "w",
                            encoding="utf-8"), indent=2, sort_keys=True)
    labels = {"all100": "All 100", "easy76": "Easy 76", "added24": "Added 24"}
    lines = []
    for name in ("all100", "easy76", "added24"):
        vals = " & ".join(f"{results[name][str(h)]:+.3f}".replace(".", ".", 1)
                          for h in BUDGETS)
        lines.append(f"{labels[name]} & {vals} \\\\")
    open(os.path.join(out, "strata_rows.tex"), "w", encoding="utf-8").write(
        "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
