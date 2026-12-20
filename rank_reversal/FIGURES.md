# Figure sources

[F5 paper](../sat2027/manuscript.pdf) · [Figure 2 (PDF)](plots/framework.pdf) · [Editable SVG](framework_src/framework.svg) · [Source data](framework_src/flow.json)

Figure 1 uses Fixed. Figure 2 shows the search and the two Fixed objectives. Figure 5 uses Free. The separate Horizon example for the same configurations is documented in [ANCHORED.md](ANCHORED.md). The plots directory includes the ten vector figures, the Satsuma detail and an earlier Satsuma plot. Figures 1 and 3–10 have self-contained TikZ sources. Figure 2 has a data-driven SVG source. The article includes only the PDFs. To adjust an individual TikZ diagram, compile its TeX file with pdfLaTeX in a separate directory. To rebuild the nine TikZ plots from data, run the following commands at the root of this supplement with assertions enabled.

    python -B figures.py     # Figures 3–5 and the earlier Satsuma plot
    python -B plot.py        # Figures 3–10 and the earlier Satsuma plot
    python -B experiments/trace291.py > audit/trace291.json
    python -B experiments/record_plot.py  # Figure 1, compile plots/selection.tex

NumPy is required. Set TEX_ONLY=1 to emit just the TeX files. For the PDFs install pdfLaTeX with standalone, TikZ, Latin Modern, amsmath and booktabs. PyMuPDF is optional for exporting glyphs as paths in SVG. The tested versions were pdfTeX 1.40.26 and PyMuPDF 1.26.6. If a dependency is absent, do not assume any older files left in plots were updated. The numerical replay via run.py does not need TeX or PyMuPDF.

The drawing utilities in plate.py use PDF points. The source values remain in integer ticks until conversion to display units. Plot coordinates are rounded for typesetting. Computations use the underlying data rather than the rendered coordinates. For a fresh numerical check, keep the archived directory intact and regenerate artwork in a copy.

| Figure | File stem | Source and interpretation |
|---|---|---|
| 1 | selection | Fixed, 2026 entries 6 and 12. [Five lists](audit/trace291.json) and [independent exclusions](audit/case291.txt). |
| 2 | framework | The schematic is checked against direct PAR-2 scores. The bottom row uses the competition records in Table 2. |
| 3 | event | metric_alignment.load_year(2022) selects kissat-els-v1 and kissat-els-v3. The two columns contribute 497 distinct events in the window. Add both endpoints. The signed total is v3 minus v1. The positive interval is open at both ends. Its length is exactly 1,078,847/6 microseconds. |
| 4 | exchange | experiments/test_tails_gap.py supplies the construction for one weight 2 and target 1. The two six-variable sets differ by one exchange. At the open crossing s = 1 a fractional choice is needed. Only s = 0 and s = 2 are attainable with six variables hidden. The lead columns use B at the left limit of tau and A at H. Five common runs remain hidden in the last row. |
| 5 | margins | results/tails_costs.csv gives the 61 right-open pieces for the 2026 pair (9,10) at the 60-second checkpoint. Panel (a) subtracts the optimum. Panel (b) displays three actual sizes at a common scale, with coincident lower bounds. Dots mark the optima at mean margins 1.220 and 1.227 s. The shaded interval where Tails is optimal and all three bounds fall short is [1.22662512, 1.22811256) mean seconds. This is also [P48,I48) after conversion. The script checks both values and the six rows of the Satsuma comparison against results/path_caps.csv. |
| 6 | bands | results/tails_costs.csv and results/bands.csv. Absolute list sizes and tests for eight omissions restricted to the count interval [C₉,C₈), expressed in mean seconds. |
| 7 | intervals | The adjacent exchanges and attainable sums at the 2022 sites are reconstructed from the released inputs and interval witnesses by plot.py. Panel (a) marks the first hit at exchange 574. Exchanges 575–578 also hit. Panel (b) marks every hit. |
| 8 | reuse | The 2022 comparison and excesses across the 280 earlier pairs. Marker area distinguishes repeated coordinates. |
| 9 | case | results/case_curve.csv. Both panels use the same 533 candidate sites for A and fix the site for B. |
| 10 | excess | The 280 pairwise excesses for Peak, Separate, Reuse and Round. Each curve counts strict exceedances. |

## Framework

In the drawing, A wins at the earlier limit. The curves are affine in W at fixed counts. The two markers on the horizontal threshold delimit the interval where both wins hold. The picture traces one group. Each unit of W costs one unit of the first guarantee and restores one of the second.

The illustrative log has 21 rows, c = 19, p = 26, q = H = 268 and a required mean margin of two ticks. Both total guarantees must reach 43. Each solver has ten late solves. The four counts are (2, 1, 2, 2). The B solve hidden by p costs zero at that site. For the four early A solves, first losses in increasing order are 26, 28, 30, 32. Hence [M,N] = [54,62], whereas the target is [55,57]. The plot of the two leads zooms in on [54,58].

Path visits 54, 56, 58, 60, 62 within this group. The second selection gives 44 ticks on both sides and discloses 13 times. Window crosses the target in one move. Its two selections have a common solve. Retaining that omission and disclosing the others gives 72 and 48 ticks at length 14. These are example states on one split. Another split may yield a different Window result.

The bottom two masks illustrate two versus four blocks at the same length. Counts refer to 72 tasks on 49 pairs, independent of the synthetic example. See [the Fixed study](FIXED.md).

From the study root, run the following in a copy.

    python -B framework_src/check_example.py
    python -B framework_src/check_counts.py audit
    python -B framework_src/replay_fixed.py . --out /tmp/replay_fixed.csv
    bash check_figures.sh

Use Node.js 18 or later and Inkscape for editing. Install IBM Plex Sans and Lora from the fonts directory. Export with all glyphs converted to paths. The supplied framework_paths.svg and framework.pdf work without the typefaces.

    (cd framework_src && node draw.js)
    cp framework_src/framework.svg plots/framework.svg
    inkscape plots/framework.svg --export-text-to-path --export-filename=plots/framework.pdf
    cp plots/framework.pdf framework_src/framework.pdf
    cp plots/framework.pdf ../sat2027/framework.pdf

## Satsuma at the transition

[Worked example](plots/satsuma_detail.pdf) · [Coordinates and labels](satsuma_src/data.json) · [Raw score check](verify_switch.py)

This supplementary diagram shows why the path skips a feasible pair in Section 6.2. At a mean margin of 1.35355 seconds the total threshold is strictly above 541.42 seconds on 400 instances. The list of 257 times then stops working. The drawing can be regenerated with node draw.js stick from satsuma_src/.

## Repository preview

The front page uses [a vector copy of Figure 1](docs/selection.svg). Export the released selection.pdf with pdftocairo in SVG mode. The preview has a white background and a six-unit margin for display on light and dark themes. The [five witness lists](audit/trace291.json) contain the unrounded totals.
