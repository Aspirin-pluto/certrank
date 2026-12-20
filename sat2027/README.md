# How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?

Ruilin Li · Xinjiang University · F5

Open `main.tex` and select pdfLaTeX. The project contains the LIPIcs class, publishing resources, bibliography, ten vector figures and three tables. No external renderer or shell escape is needed.

Use TeX Live with the LIPIcs dependencies, booktabs and the plainurl bibliography style. From this directory run

~~~sh
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
~~~

The reference build has 20 pages. The main text ends on page 15. References occupy pages 16–17 and the three appendices occupy pages 18–20. All thirteen proofs appear in the main text.

Figure 1 compares five lists of 291 records. Figure 2 shows how Path and Window construct a shared list. The Satsuma example on page 15 concerns the separate Free protocol.

In the CertRank repository, see `rank_reversal/FIGURES.md` for the figure index, `rank_reversal/framework_src/` for Figure 2 and `rank_reversal/example_291/` for the certificate. The Overleaf project includes all ten compiled figures and builds independently of the experiment code.
