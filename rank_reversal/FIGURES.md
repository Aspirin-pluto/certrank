# Figure sources

[F4 paper](../sat2027/manuscript.pdf) · [Figure 2 (PDF)](plots/framework.pdf) · [Editable SVG](framework_src/framework.svg) · [Source data](framework_src/data.json)

Figure 1 uses Fixed. Figures 2 and 5 use Free. The separate Horizon example for the same configurations is documented in [ANCHORED.md](ANCHORED.md). The plots directory includes the ten vector figures and an earlier Satsuma plot. Figures 1 and 3–10 have self-contained TikZ sources. Figure 2 has a data-driven SVG source. The article includes only the PDFs. To adjust an individual TikZ diagram, compile its TeX file with pdfLaTeX in a separate directory. To rebuild the nine TikZ plots from data, run the following commands at the root of this supplement with assertions enabled.

    python -B figures.py     # Figures 3–5 and the earlier Satsuma plot
    python -B plot.py        # Figures 3–10 and the earlier Satsuma plot
    python -B experiments/trace291.py > audit/trace291.json
    python -B experiments/record_plot.py  # Figure 1, compile plots/selection.tex

NumPy is required. Set TEX_ONLY=1 to emit just the TeX files. For the PDFs install pdfLaTeX with standalone, TikZ, Latin Modern, amsmath and booktabs. PyMuPDF is optional for exporting glyphs as paths in SVG. The tested versions were pdfTeX 1.40.26 and PyMuPDF 1.26.6. If a dependency is absent, do not assume any older files left in plots were updated. The numerical replay via run.py does not need TeX or PyMuPDF.

The drawing utilities in plate.py use PDF points. The source values remain in integer ticks until conversion to display units. Plot coordinates are rounded for typesetting. Computations use the underlying data rather than the rendered coordinates. For a fresh numerical check, keep the archived directory intact and regenerate artwork in a copy.

| Figure | File stem | Source and interpretation |
|---|---|---|
| 1 | selection | Fixed, 2026 entries 6 and 12. [Five lists](audit/trace291.json) and [independent exclusions](audit/case291.txt). |
| 2 | framework | Satsuma 2026, pair (9,10). The 36 combinations and two quota splits are checked by verify_switch.py and figure_checks/. The coordinates of the diagram and the loss intervals are generated from framework_src/data.json. |
| 3 | event | metric_alignment.load_year(2022) selects kissat-els-v1 and kissat-els-v3. The two columns contribute 497 distinct events in the window. Add both endpoints. The signed total is v3 minus v1. The positive interval is open at both ends. Its length is exactly 1,078,847/6 microseconds. |
| 4 | exchange | experiments/test_tails_gap.py supplies the construction for one weight 2 and target 1. The two six-variable sets differ by one exchange. At the open crossing s = 1 a fractional choice is needed. Only s = 0 and s = 2 are attainable with six variables hidden. The lead columns use B at the left limit of tau and A at H. Five common runs remain hidden in the last row. |
| 5 | margins | results/tails_costs.csv gives the 61 right-open pieces for the 2026 pair (9,10) at the 60-second checkpoint. Panel (a) subtracts the optimum. Panel (b) displays three actual sizes at a common scale, with coincident lower bounds. Dots mark the optima at mean margins 1.220 and 1.227 s. The shaded interval where Tails is optimal and all three bounds fall short is [1.22662512, 1.22811256) mean seconds. This is also [P48,I48) after conversion. The script checks both values and the six rows of the introductory comparison against results/path_caps.csv. |
| 6 | bands | results/tails_costs.csv and results/bands.csv. Absolute list sizes and tests for eight omissions restricted to the count interval [C₉,C₈), expressed in mean seconds. |
| 7 | intervals | The adjacent exchanges and attainable sums at the 2022 sites are reconstructed from the released inputs and interval witnesses by plot.py. Panel (a) marks the first hit at exchange 574. Exchanges 575–578 also hit. Panel (b) marks every hit. |
| 8 | reuse | The 2022 comparison and excesses across the 280 earlier pairs. Marker area distinguishes repeated coordinates. |
| 9 | case | results/case_curve.csv. Both panels use the same 533 candidate sites for A and fix the site for B. |
| 10 | excess | The 280 pairwise excesses for Peak, Separate, Reuse and Round. Each curve counts strict exceedances. |

## Framework

Run these commands from `rank_reversal/` in a working copy. Regenerate the SVG with Node.js 18 or later and export with Inkscape. Install IBM Plex Sans (regular and bold), Lora (bold italic) and DejaVu Serif (including italic) before exporting the SVG. The supplied PDFs already embed the fonts.

    (cd framework_src && node draw.js stick)
    cp framework_src/framework.svg plots/framework.svg
    inkscape plots/framework.svg --export-filename=plots/framework.pdf

From `rank_reversal/`, use Bash and Python 3.12 with the [pinned NumPy version](requirements.txt) to check the archived figures. This step requires no TeX installation or renderer.

    bash check_figures.sh

The two entries 1.352 and 1.354 use a strict inequality. A guaranteed lead of 541.42 total seconds on 400 instances ceases to suffice exactly at a mean margin of 1.35355 seconds.
