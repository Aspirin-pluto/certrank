# certrank

Code, data, and the SAT 2027 (LIPIcs) manuscript for

**Certifying Cross-Budget Solver Comparisons from Heterogeneous Capped Logs:
Minimum Re-Verification and the Price of a Record** — Ruilin Li,
Xinjiang University.

A solver comparison read off a time-capped log is not a sample of runtimes: a
record cut at a cap $c$ is known only on $[c,H]$, and when caps differ across
runs the log can fail to decide a comparison — or decide it differently at
different budgets. This repository treats the log as a constraint system: it
computes envelopes $L,U$ over all consistent completions, a four-state rule
that is exact on those bounds, the minimum re-verification $k^\ast$, a price
model in cap-seconds, and blind purchasing policies evaluated on real SAT
Competition archives.

## Results at a glance

- **Certified comparisons.** On the 2023 main track (400 instances, shared
  5,000 s cap) the headline pair has $D(5000)=+165.4$ s and $D(766.3)=-32.3$ s,
  reversing at 1,557 s; the rule certifies the reversal and $k^\ast=0$.
- **Cheapest-first.** 60/60 synthetic heterogeneous scenarios decided with no
  wrong decision; the $k^\ast$ bracket coincides with the exact value in all 60
  scenarios. Mean records bought 36.10 / 74.40 / 91.75 against offline minima
  18.05 / 44.85 / 57.65 (2022/2023/2024); cap-seconds saved against full replay
  99.1% / 83.1% / 74.5%.
- **Elite ten (all 45 pairs × 4 cap draws = 180 scenarios).** Cheapest-first
  settles 148 (32 are information-theoretically undecided), with no false
  conclusion. Paired over the 40 pairs needing at least one record: 3.8% fewer
  records than round-robin (95% CI [2.6, 4.8]%, Wilcoxon $p=3\times10^{-6}$) and
  8.7% fewer cap-seconds ([6.3, 10.9]%, $p=2\times10^{-6}$); against random,
  19.7% fewer records and 41.4% fewer cap-seconds.
- **Real two-cap archive (2023 main vs cloud, 268 paired records).** The rule
  decides 230 (214 A-wins, 15 B-wins, 1 reversal), abstains on 38 (all
  involving *paracooba*), and the single reversal needs $k^\ast=4$.
- **Wall-clock price (120 CNFs).** Realised/billed ratio about 6 at a 0.05 s
  cap and 1.5 at 4 s: a cap-second is an ex-ante commitment unit, not a
  wall-clock forecast.
- `python experiments/reproduce.py` re-derives **22 headline numbers** and
  checks them against the paper (22/22 passed).

## Layout

| Path | Contents |
|---|---|
| `sat2027/` | LIPIcs manuscript: `main.tex`, `refs.bib`, `sections/01–09`, `figs/`, `lipics-v2021.cls` (v3.1.3), `tools/static_check.py`, `manuscript.pdf` |
| `code/certrank/` | library: archive, envelopes, four-state rule, minimum cover/re-verification, price model, policies |
| `code/experiments/` | experiment drivers for the paper's tables and the extra binding domains |
| `code/results/` | shipped outputs and the mapping to the paper (see `code/results/README.md`) |
| `code/scripts/`, `code/tests/` | data conversion scripts (2023) and 48 unit tests |
| `experiments/` | reproduction harness, paired bootstrap, elite stress test, wall-clock study, figure scripts |
| `data/` | SAT Competition 2022–2024 tables, two CNF sets, checksums |
| `docs/` | reasoning and derivations behind the rules |

## Quick start

Python 3.10+; NumPy 2.x (developed on Python 3.14.7 / NumPy 2.5.3).

```bash
pip install -r requirements.txt
python -m unittest discover -s code/tests -q   # 48 tests, a few seconds
python experiments/reproduce.py                 # 22/22 checks, a few seconds
python experiments/reproduce.py --full          # also re-derives the 268-pair table (~1 min)
```

Or with `make`: `make test`, `make reproduce`, `make reproduce-full`,
`make tables` (about 16 min), `make boards`. The extra binding domains need
`pip install -r requirements-extra.txt`.

## Manuscript

The sources are in `sat2027/` and use the official `lipics-v2021.cls` v3.1.3.
Upload the directory to Overleaf with `main.tex` as the main document and
compile pdfLaTeX → BibTeX → pdfLaTeX twice; `make pdf` runs the same locally
with a TeX Live installation. `sat2027/manuscript.pdf` was compiled on
Overleaf on 2026-12-14. The paper is single-blind.

## Data

`data/raw/` holds the 2022–2024 SAT Competition result tables in long format
with metadata; `data/r3sat/` holds 40 random 3-SAT CNFs and `data/r3sat120/`
the 120 CNFs of the wall-clock study. `data/README.md` gives the file map and
conventions; `data/SHA256SUMS` checks every data file.

## Licence

MIT (see `LICENSE`). The competition data are distributed for research use;
cite the corresponding SAT Competition reports.

## Citation

```bibtex
@article{Li2026certifying,
  title  = {Certifying Cross-Budget Solver Comparisons from Heterogeneous Capped Logs: Minimum Re-Verification and the Price of a Record},
  author = {Li, Ruilin},
  year   = {2026},
  note   = {Preprint; code at https://github.com/Aspirin-pluto/certrank}
}
```
