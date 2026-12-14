import os as _cr_os  # noqa: E402
_CR_ROOT = _cr_os.path.dirname(_cr_os.path.abspath(__file__))
_CR_ROOT = _cr_os.path.dirname(_CR_ROOT)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif"],
    "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
    "xtick.labelsize": 6.5, "ytick.labelsize": 6.5, "legend.fontsize": 6.2,
    "axes.linewidth": 0.5, "xtick.major.width": 0.45, "ytick.major.width": 0.45,
    "xtick.major.size": 2.2, "ytick.major.size": 2.2, "savefig.dpi": 300,
})

BLUE, ORANGE, GREY = "#2166ac", "#c0392b", "#777777"
OUT = _CR_ROOT + "/sat2027/figs"

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.4, 2.35),
                               gridspec_kw={"width_ratios": [1.05, 1.0]})

ax1.set_xlim(0, 10); ax1.set_ylim(0, 10.6); ax1.axis("off")
ax1.text(0.35, 10.45, "(a) the family", fontsize=7.5, va="top")
rows = [
    (8.2, "easy records ($m$)", "both completed, $t=1$", "#d9e4ee"),
    (5.9, "hidden pairs ($N$)", "adversary: $A$ answers $30$, $B$ answers $100$", "#f6ddd6"),
    (3.6, "noise ($q$)", "runtimes $100$, below any threshold", "#e6e6e6"),
    (1.4, "optimum", "$m+N+q$ records", "#ffffff"),
]
for y, name, note, col in rows:
    ax1.add_patch(FancyBboxPatch((0.35, y - 0.72), 9.2, 1.5,
                                 boxstyle="round,pad=0.06,rounding_size=0.12",
                                 fc=col, ec="#555555", lw=0.45))
    ax1.text(0.75, y + 0.30, name, fontsize=6.8, va="center")
    ax1.text(0.75, y - 0.30, note, fontsize=6.1, color="#333333", va="center")
ax1.text(0.35, 0.02, "blind replay of the whole family: $m+2N+q$ records",
         fontsize=5.9, color=ORANGE, va="bottom")

N = np.array([4, 8, 16, 32, 64, 128, 256])
m, q = 4, 1
blind = m + 2 * N + q
opt = m + N + q
ax2.plot(N, blind / opt, "o-", color=ORANGE, lw=0.9, ms=2.6)
ax2.axhline(2.0, ls=":", lw=0.6, color="#444444")
ax2.text(4.3, 1.965, r"limit $2$", fontsize=6.2, color="#444444")
ax2.set_xscale("log", base=2)
ax2.set_xticks(N); ax2.set_xticklabels([str(x) for x in N])
ax2.set_xlabel("family size $N$")
ax2.set_ylabel(r"blind cost / optimum")
ax2.set_ylim(1.0, 2.08)
ax2.set_title(r"(b) price of blindness, $m{=}4$, $q{=}1$", fontsize=7.5)
for lab in ax2.get_xticklabels():
    lab.set_fontsize(6.0)
for a in [ax2]:
    a.spines["top"].set_visible(False); a.spines["right"].set_visible(False)

fig.tight_layout(pad=0.35)
fig.savefig(OUT + r"\fig_blindness.pdf", bbox_inches="tight")
fig.savefig(OUT + r"\fig_blindness.png", bbox_inches="tight")
print("ok")
