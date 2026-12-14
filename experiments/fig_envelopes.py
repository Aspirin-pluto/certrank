# -*- coding: utf-8 -*-
"""Envelope figure: D(h) with L(h)/U(h) on the headline pair, SAT 2023 subsample.

Two panels, same instances and pair:
  (a) caps drawn per record from [1, 5000] s  (heterogeneous, the paper's setting)
  (b) every record capped at 5000 s            (shared cap, tight envelopes)
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
from certrank.certify import certify, d_lower, d_upper  # noqa: E402
from certrank.sat2023 import Sat2023  # noqa: E402

A = "SBVA-sbva_cadical"
B = "Kissat_MAB_prop"
SEED = 0
N = 80
A_LOW = 1.0
H = 5000.0

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.5,
    "axes.linewidth": 0.6, "pdf.fonttype": 42, "ps.fonttype": 42,
})
BLUE, GREY = "#1f5fa8", "#333333"


def curve(s, arc, tA, tB, grid):
    D = np.array([np.mean(np.minimum(tB, x) - np.minimum(tA, x)) for x in grid])
    L = np.array([d_lower(arc, x) for x in grid])
    U = np.array([d_upper(arc, x) for x in grid])
    return D, L, U


def crossing(h, D):
    out = []
    for i in range(len(h) - 1):
        if D[i] == 0 or D[i + 1] == 0:
            continue
        if D[i] * D[i + 1] < 0:
            out.append(h[i] + (h[i + 1] - h[i]) * (-D[i]) / (D[i + 1] - D[i]))
    return [float(x) for x in out]


def panel(ax, s, idx, tA, tB, capsA, capsB, a, title, ylim=None, note=None):
    arc, _, _ = s.make_archive(A, B, capsA, capsB, a=a, idx=idx)
    dec = certify(arc, eps=0.0)
    h = np.geomspace(a, H, 400)
    D, L, U = curve(s, arc, tA, tB, h)
    hB = h[U < 0.0]
    hA = h[L > 0.0]
    if len(hB):
        ax.axvspan(hB.min(), hB.max(), color="#b03030", alpha=0.09, lw=0)
    if len(hA):
        ax.axvspan(hA.min(), hA.max(), color=BLUE, alpha=0.09, lw=0)
    ax.fill_between(h, L, U, color=BLUE, alpha=0.16, lw=0, label=r"$[L(h),U(h)]$")
    ax.plot(h, L, color=BLUE, lw=0.7)
    ax.plot(h, U, color=BLUE, lw=0.7)
    ax.plot(h, D, color=GREY, lw=0.9, label=r"$D(h)$")
    ax.axhline(0.0, color="#aaaaaa", lw=0.5, ls=(0, (2, 2)))
    for x0 in crossing(h, D):
        ax.axvline(x0, color="#b03030", lw=0.55, ls=(0, (4, 2)))
        ax.annotate(f"{x0:.0f} s", xy=(x0, 0), xytext=(x0 * 1.12, 0.80 * D.max()),
                    fontsize=5.6, color="#b03030", va="center")
    ax.set_xscale("log")
    ax.set_xlim(a, H)
    if ylim is not None:
        ax.set_ylim(*ylim)
    if note:
        ax.text(0.03, 0.94, note, transform=ax.transAxes, ha="left", va="top",
                fontsize=6, color="#444444")
    ax.set_xlabel("budget $h$ (s)")
    ax.set_title(title, fontsize=7, pad=2)
    ax.tick_params(pad=1.5)
    return {"kind": dec.kind, "min_l": dec.min_l, "max_l": dec.max_l,
            "min_u": dec.min_u, "max_u": dec.max_u,
            "h_max_l": dec.h_max_l, "h_min_u": dec.h_min_u,
            "crossings": crossing(h, D),
            "band_max_width": float(np.max(U - L)),
            "n_cert_A": int(len(hA)), "n_cert_B": int(len(hB))}


def main():
    s = Sat2023()
    rng = np.random.default_rng(SEED)
    idx = np.sort(rng.choice(s.n_inst, N, replace=False))
    tA, tB = s.T[idx, s.solvers.index(A)], s.T[idx, s.solvers.index(B)]
    capsA, capsB = s.loguniform_caps(SEED, a=A_LOW, idx=idx)
    caps = np.full(len(idx), H)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.45), sharey=False)
    i1 = panel(ax1, s, idx, tA, tB, capsA, capsB, A_LOW,
               "(a) caps differ across records",
               ylim=(-300, 300), note="band clipped; $L(h)$ reaches $-3{,}402$ s")
    i2 = panel(ax2, s, idx, tA, tB, caps, caps, A_LOW,
               "(b) one shared cap at 5,000 s",
               note=r"$L(h)\equiv U(h)$: intervals are exact")
    ax1.set_ylabel(r"$D(h)$ (s)")
    ax1.legend(loc="lower right", frameon=False, handlelength=1.4)
    fig.tight_layout(pad=0.3, w_pad=1.6)
    out = os.path.join(ROOT, "sat2027", "figs", "fig_envelopes")
    fig.savefig(out + ".pdf")
    fig.savefig(out + ".png", dpi=200)

    info = {"A": A, "B": B, "n": N, "seed": SEED, "H": H,
            "hetero": i1, "shared": i2}
    print(json.dumps(info, indent=1))
    with open(os.path.join(ROOT, "code", "results", "fig_envelopes.json"), "w",
              encoding="utf-8") as fh:
        json.dump(info, fh, indent=1)


if __name__ == "__main__":
    main()
