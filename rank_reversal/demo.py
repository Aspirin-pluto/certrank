"""Read-only tour of the SAT Competition results. Run python -B demo.py."""
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import excess
from experiments.path_summary import ONE, measures, rows, selected, thresholds

ROOT = Path(__file__).resolve().parent
SATSUMA = (2026, 9, 10)


def one_second(fixed, widths):
    joint = [r for r in rows("results/heldout_exact") if int(r["initial_signs"]) == 0]
    pairs = {(int(r["year"]), int(r["i"]), int(r["j"])) for r in joint}
    assert pairs == fixed and len(joint) == len(pairs)
    restricted = sum(min(int(r["peak"]), int(r["separate"])) for r in joint)
    tails = sum(int(r["tails"]) for r in joint)
    exact = sum(int(r["free"]) for r in joint)
    hits = sum(int(r["tails"]) == int(r["free"]) for r in joint)
    assert (restricted, tails, exact, hits) == (12001, 10731, 10724, 35)
    restricted_hits = sum(min(int(r["peak"]), int(r["separate"])) == int(r["free"])
                          for r in joint)
    gaps = sorted(int(r["tails"]) - int(r["free"]) for r in joint
                  if r["tails"] != r["free"])
    all_leads = {key for key in fixed
                 if widths[key]["Tails_optimal"] == widths[key]["domain"]}
    assert restricted_hits == 8 and gaps == [1, 1, 5] and len(all_leads) == 12
    print(f"At a 1 s margin, Tails is optimal on {hits}/{len(pairs)} eligible pairs.")
    print(f"Tails remains optimal across the whole margin range for {len(all_leads)} of those {hits} pairs.")
    print(f"Disclosed times | better of Peak and Separate per pair {restricted:,} | Tails {tails:,} | "
          f"optimum {exact:,} ({tails - exact} fewer than Tails).")


def switch(costs):
    # Check both wins from the public checkpoint, then replay the full raw scores.
    def run(*args):
        subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True,
                       stdout=subprocess.DEVNULL)

    run("examples/verify.py")
    with TemporaryDirectory() as folder:
        copy = Path(folder) / "replay.json"
        run("verify_switch.py", "--export", copy)
        saved = ROOT / "examples/Satsuma_1.352.json"
        assert json.loads(copy.read_bytes()) == json.loads(saved.read_bytes())

    print("\nSatsuma 9 vs 10 (2026) | required mean PAR-2 lead in seconds")
    print("  Margin   Count   LP   Quota   Path   Tails   Minimum")
    for margin in ("1.352", "1.35355", "1.354"):
        # Thresholds are total microseconds. Equality fails a strict win.
        eta = Fraction(margin) * ONE

        def size(field):
            return min(k for k, r in costs.items() if eta < r[field])

        item, = (r for pair, r in selected("results/tails_costs")
                 if pair == SATSUMA and r["low"] <= eta < r["high"])
        cut, = (r for pair, r in selected("lp/breaks")
                if pair == SATSUMA and r["low"] <= eta < r["high"])
        count, quota, path, exact = map(size, ("count", "overlap", "path", "exact"))
        lp, tails = cut["kI"] - int(eta < cut["split"]), item["tails"]
        assert (count, lp, quota, path, tails) == (257, 257, 257, 258, 258)
        assert exact == item["optimum"] == (257 if margin == "1.352" else 258)
        print(f"{margin:>8} {count:7} {lp:4} {quota:7} {path:6} {tails:7} {exact:9}")
    window, = (r for pair, r in selected("results/decision_windows")
               if pair == SATSUMA and r["kT"] == 258)
    assert window["cutoff"] == Fraction("1.35355") * ONE
    assert (window["low"], window["cutoff"], window["high"]) == (
        costs[257]["path"], costs[257]["exact"], costs[257]["overlap"]
    )
    print("The minimum changes at equality. All three bounds and both list lengths stay fixed.")


def all_margins(widths):
    # Each solver pair has equal weight, even when its margin range is short.
    def percent(field):
        shares = (Fraction(w[field], w["domain"]) for w in widths.values())
        return float(sum(shares) * 100 / len(widths))

    certified, decided = percent("path"), percent("path_decided")
    summary, = (r for r in rows("results/decision_rates") if r["sample"] == "All")
    assert len(widths) == int(summary["pairs"]) == 102
    assert round(certified, 8) == float(summary["certified_pct"])
    assert round(decided, 8) == float(summary["tails_decided_pct"])
    print(f"\nMean share of the eligible margin range across {len(widths)} pairs")
    print(f"  {certified:.2f}%  Path and quota bound certify a minimum.")
    print(f"  {decided:.2f}%  We can decide whether a shorter list than Tails exists.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run Python without -O to enable the checks.")
    caps = thresholds()
    widths, _, fixed = measures(caps)
    print("SAT Competition 2025 and 2026 | 60 s checkpoint")
    one_second(fixed, widths)
    switch(caps[SATSUMA])
    all_margins(widths)
    print()
    excess.report()
    print("\nPASS  Archived profiles, public certificates and the raw-score replay agree.")
