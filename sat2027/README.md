# How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?

Ruilin Li · Xinjiang University · F1 manuscript

**[Read the paper](manuscript.pdf)** · [Download the Overleaf project](https://github.com/Aspirin-pluto/certrank/raw/refs/heads/main/sat2027/SAT2027_F1_Overleaf.zip) · [中文导读](../rank_reversal/GUIDE.zh-CN.md) · [Reproduction guide](../rank_reversal/REPRODUCING.md)

## Reading the paper

| Pages | Question | Evidence |
|---|---|---|
| 1–2 | Which two limits give a short shared list? | [Satsuma timings](witnesses.pdf) · [Figure 2](framework.pdf) |
| 3–7 | What can a partially disclosed log prove? | [PAR-2 event](event.pdf) · [Single-checkpoint tests](../rank_reversal/experiments/test_checkpoint.py) |
| 8–12 | When is the last record necessary? | [Exchange example](exchange.pdf) · [Quota and LP bounds](../rank_reversal/LP.md) · [Path thresholds](../rank_reversal/results/path_caps.csv) |
| 13–15 | How often do the bounds certify a minimum? | [Fixed-margin costs](../rank_reversal/results/heldout_exact.csv) · [Coverage](../rank_reversal/results/decision_rates.csv) · [Mean excess](../rank_reversal/excess.py) |
| 16–20 | References and worked examples | [Bibliography](refs.bib) · [Appendices](appendices.tex) |

## Figure 2 · A change of one record

[![Among 36 pairs of omissions, the exchange path visits 15 and misses the only feasible pair at a margin of 1.352 seconds. At 1.354 seconds none of the 36 pairs are feasible.](../rank_reversal/plots/framework.svg)](framework.pdf)

[Vector PDF](framework.pdf) · [Drawing source](../rank_reversal/framework_src/draw.js) · [Input values](../rank_reversal/framework_src/data.json) · [Rebuild and check](../rank_reversal/FIGURES.md#framework)

## Build and verify

Upload [the ZIP](SAT2027_F1_Overleaf.zip) to Overleaf, select [main.tex](main.tex) and use pdfLaTeX. The project includes the LIPIcs class, bibliography, ten vector figures and four table bodies.

For a local TeX Live installation with `latexmk`, `booktabs` and `plainurl.bst`, run these commands from the repository root.

~~~sh
make paper-check
make pdf
~~~

The first command checks the published files against [SHA256SUMS](SHA256SUMS), the Overleaf inputs against the TeX project, and the figures and table rows against [the experiment archive](../rank_reversal/). It does not require TeX. The second builds `sat2027/main.pdf` without replacing the published `manuscript.pdf`.

The earlier [mean-capped study](../archive/fixed_archive/) uses its own source tree and bibliography.
