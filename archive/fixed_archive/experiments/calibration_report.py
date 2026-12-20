"""Summarise empirical coverage and decision precision/recall.

Reads the archived Windows replication aggregates (summary.json and
serial/summary.json) and writes results/calibration.json plus LaTeX row files
used by Appendix D.  Coverage is for the band interval on finite later
updates.  A claimed strict decision is correct when it equals the pass-zero
reference label; its recall denominator is the number of settings with a
strict reference label.  Wilson score intervals are reported as descriptive
uncertainty measures for the dependent settings.

    python experiments/calibration_report.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WR = ROOT / "windows_replication"


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def row_stats(row):
    n = int(row["n"])
    claims = int(row["claims"])
    wrong = int(row["wrong"])
    ref_open = int(row["ref_open"])
    correct = claims - wrong
    ref_strict = n - ref_open
    precision = wilson(correct, claims)
    recall = wilson(correct, ref_strict)
    return {
        "n": n, "claims": claims, "unsupported": wrong,
        "correct": correct, "ref_strict": ref_strict,
        "abstain": int(row["abstain"]),
        "precision": correct / claims if claims else None,
        "precision_ci": precision,
        "recall": correct / ref_strict if ref_strict else None,
        "recall_ci": recall,
    }


def main():
    base = json.loads((WR / "summary.json").read_text())
    serial = json.loads((WR / "serial" / "summary.json").read_text())
    out = {"coverage": {}, "decisions": {}}

    coverage_rows = []
    for panel, coverage, hosts in (
        ("public", base["coverage_public"], [("M1 1w", "m1"), ("Win 4w", "second")]),
        ("extended", base["coverage_extended"], [("M1 4w", "m1"), ("Win 4w", "second")]),
    ):
        for label, key in hosts:
            r = coverage["band/finite"][key]
            n, k = int(r["n"]), int(r["covered"])
            lo, hi = wilson(k, n)
            out["coverage"][f"{panel}/{label}"] = {
                "n": n, "covered": k, "ratio": k / n,
                "ci": (lo, hi), "conflict": int(r["conflict"]),
            }
            coverage_rows.append(
                f"{panel} & {label} & {k}/{n} & {100*k/n:.1f}\\% "
                f"[{100*lo:.1f}, {100*hi:.1f}] & {r['conflict']} \\\\")
    r = serial["coverage_extended"]["band/finite"]["second"]
    n, k = int(r["n"]), int(r["covered"])
    lo, hi = wilson(k, n)
    out["coverage"]["extended/Win 1w"] = {
        "n": n, "covered": k, "ratio": k / n, "ci": (lo, hi),
        "conflict": int(r["conflict"]),
    }
    coverage_rows.append(
        f"extended & Win 1w & {k}/{n} & {100*k/n:.1f}\\% "
        f"[{100*lo:.1f}, {100*hi:.1f}] & {r['conflict']} \\\\")

    decision_rows = []
    for panel, source, runs in (
        ("public", base, [("M1 1w", "m1"), ("Win 4w", "second")]),
        ("extended", base, [("M1 4w", "m1"), ("Win 4w", "second")]),
    ):
        for label, key in runs:
            for method in ("point", "band"):
                name = f"{method}/blocks/grid"
                st = row_stats(source["totals_" + panel][name][key])
                out["decisions"][f"{panel}/{label}/{method}"] = st
                nc = st["claims"]
                nref = st["n"] - int(source["totals_" + panel][name][key]["ref_open"])
                precision, recall = st["precision"], st["recall"]
                pi, ri = st["precision_ci"], st["recall_ci"]
                if method == "point":
                    prec = f"{100*precision:.1f}\\% [{100*pi[0]:.1f}, {100*pi[1]:.1f}]"
                    rec = f"{100*recall:.1f}\\% [{100*ri[0]:.1f}, {100*ri[1]:.1f}]"
                else:
                    prec = "---" if precision is None else (
                        f"{100*precision:.1f}\\% [{100*pi[0]:.1f}, {100*pi[1]:.1f}]")
                    rec = "---" if recall is None else (
                        f"{100*recall:.1f}\\% [{100*ri[0]:.1f}, {100*ri[1]:.1f}]")
                decision_rows.append(
                    f"{panel} & {label} & {method} & {st['claims']} & "
                    f"{st['unsupported']} & {prec} & {rec} & {st['abstain']} \\\\")
    # Win 1w extended from serial summary
    for method in ("point", "band"):
        name = f"{method}/blocks/grid"
        st = row_stats(serial["totals_extended"][name]["second"])
        out["decisions"][f"extended/Win 1w/{method}"] = st
        pi, ri = st["precision_ci"], st["recall_ci"]
        prec = f"{100*st['precision']:.1f}\\% [{100*pi[0]:.1f}, {100*pi[1]:.1f}]"
        rec = f"{100*st['recall']:.1f}\\% [{100*ri[0]:.1f}, {100*ri[1]:.1f}]"
        decision_rows.append(
            f"extended & Win 1w & {method} & {st['claims']} & "
            f"{st['unsupported']} & {prec} & {rec} & {st['abstain']} \\\\")

    result_dir = ROOT / "results"
    (result_dir / "calibration.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8")
    (result_dir / "coverage_rows.tex").write_text(
        "\n".join(coverage_rows) + "\n", encoding="utf-8")
    (result_dir / "decision_rows.tex").write_text(
        "\n".join(decision_rows) + "\n", encoding="utf-8")
    print("coverage:")
    print("\n".join(coverage_rows))
    print("decisions:")
    print("\n".join(decision_rows))
    print("wrote results/calibration.json, coverage_rows.tex, decision_rows.tex")


if __name__ == "__main__":
    main()
