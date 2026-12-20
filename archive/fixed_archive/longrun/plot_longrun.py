"""Regenerate the two-panel long-run figure from run/runs.jsonl (and retries)."""
import json
import os
import math
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "run")
FIGPDF = os.path.join(ROOT, "figures", "fig_longrun.pdf")
FIGPNG = os.path.join(ROOT, "figures", "fig_longrun.png")
SOLS = ["cadical195", "mergesat3", "glucose4", "maplesat"]
DISPLAY = {"cadical195": "CaDiCaL 1.9.5", "mergesat3": "MergeSat 3",
           "glucose4": "Glucose 4", "maplesat": "MapleSAT"}
COLORS = {"cadical195": "#1f4e79", "mergesat3": "#c0392b",
          "glucose4": "#2a9d8f", "maplesat": "#7b2cbf"}


def load_rows():
    rows = [json.loads(line) for line in open(os.path.join(RUN, "runs.jsonl"), encoding="utf-8")]
    rp = os.path.join(RUN, "retries.jsonl")
    if os.path.exists(rp):
        r_by = {r["task_id"]: r for r in
                (json.loads(line) for line in open(rp, encoding="utf-8"))}
        rows = [r_by.get(r["task_id"], r) for r in rows]
    return rows


def valid(r):
    return r is not None and r.get("status") in ("SAT", "UNSAT", "timeout") and r.get("solve_s") is not None


def capped(r, h):
    if r["status"] in ("SAT", "UNSAT"):
        return min(r["solve_s"], h)
    if r["status"] == "timeout" or r.get("timed_out"):
        return h
    return None


def main():
    rows = load_rows()
    by = defaultdict(dict)
    meta = {}
    for r in rows:
        by[r["instance_id"]][r["solver"]] = r
        meta[r["instance_id"]] = r
    ids = sorted(by)
    common = [i for i in ids if all(valid(by[i].get(s)) for s in SOLS)]
    hard = [i for i in ids if meta[i].get("bucket") != "easy"]

    def curve(s, subset, hgrid):
        return [float(np.mean([capped(by[i][s], h) for i in subset])) for h in hgrid]

    def valid_pair(a, b, subset):
        return [i for i in subset if valid(by[i].get(a)) and valid(by[i].get(b))]

    gm_ids = valid_pair("glucose4", "maplesat", ids)
    gm_hard = [i for i in hard if i in gm_ids]
    hgrid = np.logspace(math.log10(1), math.log10(5000), 250)

    def D(h, subset):
        return float(np.mean([capped(by[i]["glucose4"], h) - capped(by[i]["maplesat"], h)
                              for i in subset]))

    # root of the all-formula difference on the log grid
    vals = [(h, D(h, gm_ids)) for h in hgrid]
    cross = None
    for (h0, v0), (h1, v1) in zip(vals, vals[1:]):
        if v0 <= 0 <= v1:
            cross = h0 + (h1 - h0) * (-v0) / (v1 - v0) if v1 != v0 else h1
            break

    plt.rcParams.update({
        "font.family": "DejaVu Serif", "font.size": 8.5,
        "mathtext.fontset": "dejavuserif", "axes.linewidth": 0.7,
        "axes.labelsize": 8.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5, "pdf.fonttype": 42, "ps.fonttype": 42,
    })
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.65), sharey=False)
    ax = axes[0]
    for s in SOLS:
        ax.plot(hgrid, curve(s, common, hgrid), color=COLORS[s], linewidth=1.35, label=DISPLAY[s])
    if cross is not None:
        ax.axvline(cross, color="0.45", linewidth=0.6, linestyle=(0, (2, 2)))
        ax.text(cross * 1.08, 0.55, "order flips", rotation=90, va="bottom", ha="left",
                fontsize=6.3, color="0.35")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(1, 5000); ax.set_ylim(0.4, 2500)
    ax.set_xlabel("time budget $h$ (s)")
    ax.set_ylabel("mean capped runtime (s)")
    ax.set_title("(a) all 100 formulas", fontsize=8.5, pad=4)
    ax.grid(color="0.9", linewidth=0.5); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left", handlelength=1.6)

    ax = axes[1]
    ax.plot(hgrid, [D(h, gm_ids) for h in hgrid], color="#2a9d8f", linewidth=1.35,
            label="all 100 formulas")
    ax.plot(hgrid, [D(h, gm_hard) for h in hgrid], color="#7b2cbf", linewidth=1.35,
            label="24 hard formulas")
    ax.axhline(0.0, color="0.3", linewidth=0.7, linestyle=(0, (3, 2)))
    if cross is not None:
        ax.axvline(cross, color="0.45", linewidth=0.6, linestyle=(0, (2, 2)))
        ax.plot([cross], [0.0], marker="o", markersize=3.5, color="0.2")
        ax.annotate("sign change at %.0f s" % cross, xy=(cross, 0.0),
                    xytext=(cross * 1.5, 140), fontsize=6.5, color="0.25",
                    arrowprops=dict(arrowstyle="-", color="0.45", linewidth=0.5))
    ax.set_xscale("log"); ax.set_xlim(1, 5000)
    ax.set_xlabel("time budget $h$ (s)")
    ax.set_ylabel("mean capped difference (s)")
    ax.set_title("(b) Glucose 4 minus MapleSAT", fontsize=8.5, pad=4)
    ax.grid(color="0.9", linewidth=0.5); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left", handlelength=1.6)

    os.makedirs(os.path.dirname(FIGPDF), exist_ok=True)
    fig.tight_layout(pad=0.4)
    fig.savefig(FIGPDF, bbox_inches="tight")
    fig.savefig(FIGPNG, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print("wrote", FIGPDF, FIGPNG)


if __name__ == "__main__":
    main()
