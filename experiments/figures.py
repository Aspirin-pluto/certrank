# -*- coding: utf-8 -*-
"""Build the two new figures for the SAT 2027 paper.

fig_framework.pdf  : schematic of the pipeline (log -> envelopes -> rule -> purchase loop)
fig_realprice.pdf  : billed cap vs realised wall clock on the 40 PicoSAT instances
"""
import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import csv
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

FIG = _CR_ROOT + "/sat2027/figs"
RES = _CR_ROOT + "/code/results"
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif"],
    "font.size": 7.2,
    "axes.linewidth": 0.6,
})

BLUE = "#0072B2"
ORANGE = "#D55E00"
GREY = "#7a7a7a"
LIGHT = "#eef3f7"


def framework():
    fig = plt.figure(figsize=(5.6, 2.25))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def box(x0, x1, y0, y1, fc="white"):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                    boxstyle="round,pad=0.004,rounding_size=0.012",
                                    lw=0.6, ec="#444444", fc=fc))

    def arrow(x1, y1, x2, y2, color="#444444", ls="-", rad=0.0):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", ls=ls,
                                     lw=0.7, color=color, mutation_scale=6,
                                     connectionstyle=f"arc3,rad={rad}"))

    y0, y1 = 0.30, 0.90
    # (a) log
    box(0.015, 0.225, y0, y1, LIGHT)
    ax.text(0.120, 0.845, "(a) published log", ha="center", fontsize=6.2)
    for k, (yy, lab, col) in enumerate([(0.735, "A", BLUE), (0.645, "B", GREY)]):
        ax.plot([0.045, 0.135], [yy, yy], color=col, lw=2.2, solid_capstyle="butt")
        ax.plot([0.045, 0.083], [yy, yy], color="#222222", lw=3.0, solid_capstyle="butt")
        ax.plot([0.083, 0.083], [yy - 0.022, yy + 0.022], color="#222222", lw=0.5)
        ax.text(0.152, yy, lab, fontsize=6, va="center")
    ax.text(0.083, 0.782, "$c_i$", ha="center", fontsize=5.2, color="#222222")
    ax.text(0.137, 0.782, "$H$", ha="center", fontsize=5.2, color="#222222")
    ax.text(0.120, 0.545, "known below $c_i$;", ha="center", fontsize=5.4, color="#444444")
    ax.text(0.120, 0.495, "censored on $[c_i,H]$", ha="center", fontsize=5.4, color="#444444")
    ax.text(0.120, 0.415, r"record $i$: $[c_i,\,H]$", ha="center", fontsize=6.0)
    ax.text(0.120, 0.350, "caps differ across runs", ha="center", fontsize=5.4, color="#444444")

    # (b) envelopes
    box(0.250, 0.475, y0, y1)
    ax.text(0.362, 0.845, "(b) envelopes", ha="center", fontsize=6.2)
    mini = fig.add_axes([0.272, 0.375, 0.180, 0.360])
    h = np.linspace(0, 1, 100)
    L = -0.40 - 0.06 * h              # lower envelope, always below U
    U = 0.40 - 0.52 * h               # upper envelope
    D = 0.10 - 0.36 * h               # point estimate, crosses zero inside
    mini.fill_between(h, L, U, color=BLUE, alpha=0.10, lw=0)
    mini.plot(h, L, color=BLUE, lw=0.8)
    mini.plot(h, U, color=ORANGE, lw=0.8)
    mini.plot(h, D, color="#333333", lw=0.7, ls=(0, (2, 1.5)))
    mini.axhline(0, color="#555555", lw=0.5, ls="--")
    mini.set_xticks([]); mini.set_yticks([])
    mini.set_xlim(0, 1); mini.set_ylim(-0.55, 0.55)
    for s in mini.spines.values():
        s.set_linewidth(0.4)
    mini.text(0.05, 0.42, "$U(h)$", fontsize=5.0, color=ORANGE)
    mini.text(0.68, -0.46, "$L(h)$", fontsize=5.0, color=BLUE)
    mini.text(0.70, 0.24, "$D(h)$", fontsize=5.0, color="#333333")

    # (c) rule
    box(0.500, 0.740, y0, y1)
    ax.text(0.620, 0.845, "(c) four-state rule", ha="center", fontsize=6.2)
    chips = [("A wins", 0.560, 0.725, BLUE), ("B wins", 0.682, 0.725, ORANGE),
             ("reversal", 0.560, 0.605, "#444444"), ("undecided", 0.682, 0.605, "#888888")]
    for lab, cx, cy, col in chips:
        ax.add_patch(FancyBboxPatch((cx - 0.048, cy - 0.035), 0.096, 0.070,
                                    boxstyle="round,pad=0.002,rounding_size=0.010",
                                    lw=0.45, ec=col, fc="white"))
        ax.text(cx, cy, lab, ha="center", va="center", fontsize=5.4, color=col)
    ax.text(0.620, 0.465, "exact on the bounds", ha="center", fontsize=5.6, color="#444444")

    # (d) verdict
    box(0.765, 0.985, y0, y1)
    ax.text(0.875, 0.845, "(d) verdict", ha="center", fontsize=6.2)
    ax.text(0.875, 0.720, "A wins / B wins /\nreversal", ha="center", fontsize=5.8)
    ax.text(0.875, 0.560, "undecided $\\Rightarrow$ abstain:", ha="center",
            fontsize=5.6, color="#666666")
    ax.text(0.875, 0.470, "buy the cheapest censored\nrecord (price = old cap)",
            ha="center", fontsize=5.6, color=ORANGE)

    for xa, xb in ((0.228, 0.248), (0.478, 0.498), (0.743, 0.763)):
        arrow(xa, 0.60, xb, 0.60)

    ax.plot([0.875, 0.875], [0.295, 0.215], color=ORANGE, lw=0.7, ls="--")
    ax.plot([0.875, 0.362], [0.215, 0.215], color=ORANGE, lw=0.7, ls="--")
    arrow(0.362, 0.215, 0.362, 0.292, color=ORANGE, ls="--")
    ax.text(0.620, 0.165, "repeat until decided", ha="center", fontsize=5.8, color=ORANGE)

    fig.savefig(os.path.join(FIG, "fig_framework.pdf"), bbox_inches="tight", pad_inches=0.01)
    fig.savefig(os.path.join(FIG, "fig_framework.png"), dpi=300, bbox_inches="tight", pad_inches=0.01)
    plt.close(fig)


def realprice():
    path = os.path.join(RES, "real_price.csv")
    if not os.path.exists(path):
        print("no real_price.csv yet")
        return
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8"))]
    cens = [r for r in rows if r["resolved"] == "1" and float(r["T"]) >= float(r["cap"])]
    x = np.array([float(r["cap"]) for r in cens])
    y = np.array([float(r["T"]) for r in cens])
    ratio = y / x

    fig, axes = plt.subplots(1, 2, figsize=(5.6, 2.1), gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axes[0]
    ax.scatter(x, y, s=9, color=BLUE, edgecolor="white", linewidth=0.3, zorder=3)
    lo, hi = 0.06, 12.0
    ax.plot([lo, hi], [lo, hi], color=GREY, lw=0.7, ls="--")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(0.06, 6); ax.set_ylim(0.06, 55)
    ax.set_xlabel("billed price $c$ (s)")
    ax.set_ylabel("realised wall clock (s)")
    ax.text(0.075, 22, "realised / billed\nmedian %.1f, max %.0f" % (np.median(ratio), ratio.max()),
            fontsize=6.3, color="#333333")
    ax.tick_params(labelsize=6)

    ax = axes[1]
    ks = np.arange(1, len(cens) + 1)
    order = np.argsort(x)
    acc_b = np.cumsum(x[order]); acc_r = np.cumsum(y[order])
    ax.plot(ks, acc_r / acc_b, color=ORANGE, lw=1.0)
    ax.axhline(1, color=GREY, lw=0.6, ls=":")
    ax.set_xlabel("records bought, cheapest first")
    ax.set_ylabel("realised / billed")
    ax.set_ylim(0.7, max(1.25, float((acc_r / acc_b).max()) * 1.05))
    ax.tick_params(labelsize=6)
    fig.tight_layout(pad=0.4)
    fig.savefig(os.path.join(FIG, "fig_realprice.pdf"), bbox_inches="tight", pad_inches=0.02)
    fig.savefig(os.path.join(FIG, "fig_realprice.png"), dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("realprice figure done; censored", len(cens))


if __name__ == "__main__":
    framework()
    realprice()
