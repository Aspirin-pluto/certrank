# -*- coding: utf-8 -*-
"""Paired, pair-clustered statistics for the 45-pair elite study.

Reads code/results/stress_pairs.csv (45 pairs x 4 seeds). For each pair we average
the four draws, then compare arms with a paired bootstrap over pairs (10,000
resamples, clustered by pair) and a Wilcoxon signed-rank test. Writes
stats_ci.json and prints a compact table.
"""
from __future__ import annotations

import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import json
import statistics
from collections import defaultdict

SRC = _CR_ROOT + "/code/results/stress_pairs.csv"
OUT = _CR_ROOT + "/code/results/stats_ci.json"
RNG_SEED = 20261214
B = 10000


def boot_ci(vals, n_boot=B, seed=RNG_SEED, lo=2.5, hi=97.5):
    import random
    rng = random.Random(seed)
    n = len(vals)
    means = []
    for _ in range(n_boot):
        means.append(sum(vals[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    return means[int(lo / 100 * (n_boot - 1))], means[int(hi / 100 * (n_boot - 1))]


def wilcoxon(x, y):
    """Two-sided Wilcoxon signed-rank, normal approximation (no scipy)."""
    import math
    d = [a - b for a, b in zip(x, y)]
    d = [v for v in d if v != 0]
    n = len(d)
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(d[order[j + 1]]) == abs(d[order[i]]):
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    w_plus = sum(r for r, v in zip(ranks, d) if v > 0)
    mu = n * (n + 1) / 4
    sd = math.sqrt(n * (n + 1) * (2 * n + 1) / 24)
    z = (w_plus - mu) / sd if sd else 0.0
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    return float(z), float(min(1.0, p))


def main() -> None:
    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    by_pair = defaultdict(list)
    for r in rows:
        by_pair[r["pair"]].append(r)
    arms = ["cheapest", "round_robin", "random"]
    per_pair = {a: {"records": [], "billed": []} for a in arms}
    for pair, rs in by_pair.items():
        for a in arms:
            per_pair[a]["records"].append(statistics.mean(float(r[a]) for r in rs))
            per_pair[a]["billed"].append(statistics.mean(float(r[a + "_billed"]) for r in rs))
    out = {"pairs": len(by_pair), "seeds": len(rows) // max(1, len(by_pair)), "arms": {}}
    for a in arms:
        rec, bil = per_pair[a]["records"], per_pair[a]["billed"]
        out["arms"][a] = {
            "records_mean": statistics.mean(rec),
            "records_ci": boot_ci(rec),
            "billed_mean": statistics.mean(bil),
            "billed_ci": boot_ci(bil),
        }
    # paired contrasts vs round_robin (pairs already decided at k*=0 are excluded)
    keep = [i for i, p in enumerate(by_pair) if per_pair["round_robin"]["records"][i] > 0]
    out["pairs_decided"] = len(by_pair) - len(keep)
    out["pairs_counted"] = len(keep)
    out["vs_round_robin"] = {}
    for a in ("cheapest", "random"):
        rec_a = [per_pair[a]["records"][i] for i in keep]
        rec_b = [per_pair["round_robin"]["records"][i] for i in keep]
        bil_a = [per_pair[a]["billed"][i] for i in keep]
        bil_b = [per_pair["round_robin"]["billed"][i] for i in keep]
        rec_ratio = [x / y for x, y in zip(rec_a, rec_b)]
        bil_ratio = [x / y for x, y in zip(bil_a, bil_b)]
        z1, p1 = wilcoxon(bil_a, bil_b)
        z2, p2 = wilcoxon(rec_a, rec_b)
        out["vs_round_robin"][a] = {
            "records_ratio_mean": statistics.mean(rec_ratio),
            "records_ratio_ci": boot_ci(rec_ratio),
            "records_pairs_better": sum(1 for x, y in zip(rec_a, rec_b) if x < y),
            "wilcoxon_billed_z": z1,
            "wilcoxon_billed_p": p1,
            "wilcoxon_records_z": z2,
            "wilcoxon_records_p": p2,
            "billed_ratio_mean": statistics.mean(bil_ratio),
            "billed_ratio_ci": boot_ci(bil_ratio),
            "billed_pairs_better": sum(1 for x, y in zip(bil_a, bil_b) if x < y),
        }
    # cheapest against random, same paired treatment
    out["cheapest_vs_random"] = {}
    a, b = "cheapest", "random"
    rec_a = [per_pair[a]["records"][i] for i in keep]
    rec_b = [per_pair[b]["records"][i] for i in keep]
    bil_a = [per_pair[a]["billed"][i] for i in keep]
    bil_b = [per_pair[b]["billed"][i] for i in keep]
    rec_ratio = [x / y for x, y in zip(rec_a, rec_b)]
    bil_ratio = [x / y for x, y in zip(bil_a, bil_b)]
    z1, p1 = wilcoxon(bil_a, bil_b)
    z2, p2 = wilcoxon(rec_a, rec_b)
    out["cheapest_vs_random"] = {
        "records_ratio_mean": statistics.mean(rec_ratio),
        "records_ratio_ci": boot_ci(rec_ratio),
        "records_pairs_better": sum(1 for x, y in zip(rec_a, rec_b) if x < y),
        "wilcoxon_billed_z": z1,
        "wilcoxon_billed_p": p1,
        "wilcoxon_records_z": z2,
        "wilcoxon_records_p": p2,
        "billed_ratio_mean": statistics.mean(bil_ratio),
        "billed_ratio_ci": boot_ci(bil_ratio),
        "billed_pairs_better": sum(1 for x, y in zip(bil_a, bil_b) if x < y),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)


if __name__ == "__main__":
    main()
