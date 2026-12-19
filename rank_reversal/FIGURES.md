# Figure sources

The plots directory contains nine self-contained TikZ documents and their PDF and SVG exports. The article includes only the PDFs. To adjust an individual diagram, compile its TeX file with pdfLaTeX in a separate directory. To rebuild all figures from data, run the following commands at the root of this supplement with assertions enabled.

    python -B figures.py     # Figures 1–4
    python -B plot.py        # Figures 1–9

NumPy is required. Set TEX_ONLY=1 to emit just the TeX files. For the PDFs install pdfLaTeX with standalone, TikZ, Latin Modern, amsmath and booktabs. PyMuPDF is optional for exporting glyphs as paths in SVG. The tested versions were pdfTeX 1.40.26 and PyMuPDF 1.26.6. If a dependency is absent, do not assume any older files left in plots were updated. The numerical replay via run.py does not need TeX or PyMuPDF.

The drawing utilities in plate.py use PDF points. The source values remain in integer ticks until conversion to display units. Plot coordinates are rounded for typesetting. Computations use the underlying data rather than the rendered coordinates. For a fresh numerical check, keep the archived directory intact and regenerate artwork in a copy.

| Figure | File stem | Source and interpretation |
|---|---|---|
| 1 | witnesses | 2026 configurations 9 and 10. experiments/check_satsuma.py reads the scores. results/heldout_witnesses.jsonl identifies the records kept free. Times are in seconds on a log scale. The two labels identify the guaranteed winners at the left limits. |
| 2 | event | metric_alignment.load_year(2022) selects kissat-els-v1 and kissat-els-v3. The two columns contribute 497 distinct events in the window. Add both endpoints. The signed total is v3 minus v1. The positive interval is open at both ends. Its length is exactly 1,078,847/6 microseconds. |
| 3 | exchange | experiments/test_tails_gap.py supplies the construction for one weight 2 and target 1. The two six-variable sets differ by one exchange. At the open crossing s = 1 a fractional choice is needed. Only s = 0 and s = 2 are attainable with six variables hidden. The lead columns use B at the left limit of tau and A at H. Five common runs remain hidden in the last row. |
| 4 | margins | results/tails_costs.csv gives the 61 right-open pieces for the 2026 pair (9,10) at the 60-second checkpoint. Panel (a) subtracts the optimum. Panel (b) displays three actual sizes at a common scale, with coincident lower bounds. Dots mark the optima at mean margins 1.220 and 1.227 s. The shaded interval where Tails is optimal and all three bounds fall short is [1.22662512, 1.22811256) mean seconds. This is also [P48,I48) after conversion. The script checks both values and the six rows of the introductory comparison against results/path_caps.csv. |
| 5 | bands | results/tails_costs.csv and results/bands.csv. Absolute list sizes and three thresholds for eight hidden runs. |
| 6 | intervals | The adjacent exchanges and attainable sums at the 2022 sites are reconstructed from the released inputs and interval witnesses by plot.py. |
| 7 | reuse | The 2022 comparison and excesses across the 280 earlier pairs. Marker area distinguishes repeated coordinates. |
| 8 | case | results/case_curve.csv. Both panels use the same 533 candidate sites for A and fix the site for B. |
| 9 | excess | The 280 pairwise excesses for Peak, Separate, Reuse and Round. Each curve counts strict exceedances. |
