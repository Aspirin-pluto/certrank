# How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?

Ruilin Li · Xinjiang University · F4

Open `main.tex` and select pdfLaTeX. The project contains the LIPIcs class, publishing resources, bibliography, ten vector figures and three tables. No external renderer or shell escape is needed.

Use TeX Live with the LIPIcs dependencies, booktabs and the plainurl bibliography style. From this directory run

~~~sh
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
~~~

The reference build has 20 pages. The main text ends on page 15. References occupy pages 16–17 and the three appendices occupy pages 18–20. All thirteen proofs appear in the main text.

In the full distribution, `rank_reversal/` contains the data, editable artwork, numerical checks and replay instructions. `rank_reversal/FIGURES.md` maps each figure to its source. This TeX project can be built on its own.
