"""Join the 72 fixed-timeout comparisons at their minimum disclosure counts.

Run without arguments to verify the shipped CSV. --write replaces only that CSV.
All decisions use integer total microseconds before conversion to seconds per instance.
"""
import argparse
import csv
import io
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/fixed_72.csv"
METHODS = ("Split", "Two", "Swap", "Window", "Path", "Exact")
KEY = ("year", "i", "j", "p")


def index(name, extra=None, margin=None):
    keys = KEY + ((extra,) if extra else ())
    found = {}
    with (ROOT / "audit" / (name + ".csv")).open(newline="", encoding="utf-8") as src:
        for row in csv.DictReader(src):
            if row["year"] not in ("2025", "2026"):
                continue
            if margin is not None and int(row["margin"]) != margin:
                continue
            key = tuple(int(row[x]) for x in keys)
            if key in found:
                raise ValueError(f"{name}: duplicate {key}")
            found[key] = row
    return found


def collect():
    direct = index("direct_fixed")
    curve = index("record_curve", "h")
    flexible = index("flexible", "h")
    blocks = index("three_blocks", margin=1)
    ceilings = index("fragmentation", "h")
    assert direct.keys() == blocks.keys() and len(direct) == 72
    assert len({k[:3] for k in direct}) == 49
    for key, d in sorted(direct.items()):
        n, m, k = map(int, (d["n"], d["m"], d["exact1"]))
        ref = key + (m-k,)
        c, f, b, top = curve[ref], flexible[ref], blocks[key], ceilings[ref]
        assert n == 400 and int(top["k"]) == int(c["k"]) == int(b["exact"]) == k
        assert {int(d["A"]), int(d["B"])} == set(key[1:3])
        values = (c["blocks"], f["two"], f["local"], c["window"], c["path"], c["exact"])
        scores = tuple(map(int, values))
        assert max(scores) == int(top["exact"]) == scores[-1]
        one, best = int(b["min_blocks"]), int(top["segments"])
        assert (one <= 2) == (scores[1] > n*10**6)
        assert (best <= 2) == (scores[1] == scores[-1])
        yield (key[0], d["A"], d["B"], key[3], m, k, one, best), scores


def summary(rows):
    result = []
    for i, method in enumerate(METHODS):
        passing = sum(scores[i] > 400_000_000 for _, scores in rows)
        matches = sum(scores[i] == scores[-1] for _, scores in rows)
        result.append((method, passing, matches))
    return result


def render(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["year", "winner_at_p", "winner_at_5000", "p_s", "late", "K",
                     "blocks_1s", "blocks_ceiling", *(m.lower()+"_s" for m in METHODS)])
    for fields, scores in rows:
        writer.writerow([*fields, *(format(Decimal(v) / 400_000_000, "f") for v in scores)])
    return out.getvalue().encode("ascii")


def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="regenerate results/fixed_72.csv")
    args = ap.parse_args()
    rows = list(collect())
    output = render(rows)
    if args.write:
        OUT.write_bytes(output)
    if OUT.read_bytes() != output:
        raise SystemExit("The 72-task CSV differs from the five underlying tables.")
    print("SAT Competition 2025 and 2026 | 72 fixed comparisons on 49 pairs")
    print(f"Disclosed at >1 s: {sum(row[5] for row,_ in rows):,} of {sum(row[4] for row,_ in rows):,} late solves")
    print("Rule      >1 s   Best at K")
    for method, passing, matches in summary(rows):
        print(f"{method:8} {passing:4} {matches:10}")
    print("PASS  72 rows match the archived tables at the same K.")


if __name__ == "__main__":
    main()
