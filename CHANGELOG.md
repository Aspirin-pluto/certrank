# Changelog

## F5 — 2026-12-21

- [Rebuild the main tables](rank_reversal/FIXED.md) with `make rebuild-fixed`. `make check` validates the release, including rejection tests for incomplete proofs and figure data. `make benchmark` keeps new CPU samples under `build/`.
- [Fixed results](rank_reversal/audit/report_records.txt) distinguish exchanges from Split and Two. The [Free explorer](rank_reversal/docs/margins.html) identifies the one-second subset separately from fixed timeouts.
- [Paper](sat2027/manuscript.pdf) and [sources](sat2027/SAT2027_F5_Overleaf.zip). The proof of Theorem 8 gives equality cases for the three-block bounds. Section 6 separates the two cohorts in the test of minimum total loss.
- [Figure 2](sat2027/framework.pdf) follows the same omissions through Path and Window. The [Satsuma diagram](rank_reversal/plots/satsuma_detail.pdf) accompanies the transition in Section 6.2.
- The [72-task comparison](rank_reversal/results/fixed_72.csv) groups the six selection rules by the number of disclosed times. The original competition tables and measurement files are unchanged.
- The mean-capped study now lives under [archive/fixed_archive/](archive/fixed_archive/). Its data and timing records moved together. The root verification commands still work.

## F4 — 2026-12-21

- Add the [manuscript](archive/sat2027_f4/manuscript.pdf) and [Overleaf sources](archive/sat2027_f4/SAT2027_F4_Overleaf.zip) on hidden blocks and the strongest lead a shared list can guarantee.
- Check 601 prescribed comparisons across six editions, with a separate raw-input audit of 72 later tasks. Compare two blocks on either solver with one per solver.
- Reproduce Figure 1 from five lists and verify the 291-record certificate without the omitted times. Include all 1,768 later task–budget combinations and the centisecond sensitivity test.

## F1 — 2026-12-19

- Publish the [PAR-2 manuscript](https://github.com/Aspirin-pluto/certrank/blob/489ada1829162069efd943df88717a0618b3b9d1/sat2027/manuscript.pdf) and its [Overleaf project](https://github.com/Aspirin-pluto/certrank/blob/489ada1829162069efd943df88717a0618b3b9d1/sat2027/SAT2027_F1_Overleaf.zip).
- Recompute the mean Tails excess from per-pair cost profiles. Check Figure 2 against the 2026 scores, the disclosed list and the SVG coordinates.
- Compare ten figures and four table bodies with the paper in CI.
- Move the earlier manuscript to [archive/fixed_archive/](archive/fixed_archive/). Historical references to `sat2027/` below refer to that study. Use `make archive-pdf` to rebuild it.

## PAR-2 experiment archive

- Add a self-contained PAR-2 study with six SAT Competition editions, a standard-library demonstration, an interactive margin explorer and checks against the corrected 2026 scores.
- Separate fixed-margin savings from the share of each pair’s margin range on which a minimum can be certified. Retain the [earlier fixed-archive study](archive/fixed_archive/) and all previous commands.
- Restore the original CRLF bytes of 161 generated CNF inputs and protect them on checkout. All archived hash manifests and measured results are unchanged.
- Run the rank-reversal demo as part of the existing verification command.
- Check the PAR-2 archive, small optimisation cases and offline explorer in a separate CI job. The replay now stops if the manifest is missing or empty.
- Allow the Satsuma boundary check to run from outside `rank_reversal/`.

## v1.6.0 — 2026-12-16

- The fixed-archive manuscript now separates the main results from the
  supplementary evidence. The revision preserves the theorems, tables and
  numerical results. The compiled version has 15 pages of main text, 37
  pages in total and 38 references.
- `06_experiments.tex`: experiments reorganized into protocol, main-track
  identification, two-track audits, sharing, live pause/resume and repeated
  runs; the fixed-budget versus window distinction is stated once in the
  opening paragraph. `09_appendix.tex` lists the one-cut verifier in the
  artifact commands.
- `experiments/audit_pair.py`, `examples/audit_example.csv`: a small
  command-line auditor for one pair archive, reporting the verdict, witnesses,
  cap bill and censored-record count.
- `README.md`: corrected the 2021 fixed-horizon audit to 267 cloud wins and
  3 undecided (unknown memout) or 267 wins and 3 main wins (at cap) at 1,000
  seconds, 186/84 at 5,000 seconds, and the 15-pair internal cloud order; added
  `audit_pair.py` and `verify_onecut.py`; layout now reports 37 pages.
- `experiments/verify_onecut.py`, `results/cross_onecut.csv`: one-cut sign
  checks for the 2021--2024 cloud--main comparisons at 30, 1,000 and 5,000
  seconds (268/268/229 decided; counts in the results directory).
- Validation: `run.py verify` passes all 64 checks and 62 unit tests; the
  LaTeX static check reports 0 errors and 0 warnings.

## v1.5.0 — 2026-12-16

The score comparison uses the 45 ranked 2021 main solvers and reports
PAR-2 alongside capped means. The 2021 and 2022 cloud--main comparisons
distinguish ranked entries from the HC sensitivity analysis.

- `main.tex`, `01_intro.tex`, `06_experiments.tex`, `07_discussion.tex`,
  `08_conclusion.tex`, `09_appendix.tex`: abstract, introduction and
  discussion now distinguish capped-mean what-if counts from official PAR-2,
  report 1,187/1,397/1,669 window reversals and 126/192/66 strict
  5,000-second disagreements over 3,167 pairs (45 ranked 2021 main solvers),
  and state that the 2022 cloud track's `2 000` entries are timeout penalties
  in `[1000,5000]`, not missing values. At the official `[30,1000]` window,
  267 of the 268 2022--2024 cloud--main comparisons are uniform cloud wins
  and one is a reversal; the 38 open cases appear only at 5,000 seconds.
  On the ranked 2021 archive, the official 1,000-second horizon gives 227
  wins, no reversal and 43 open under the conservative convention (227 wins,
  43 reversals and none open when charging `memout`), while the HC-inclusive
  7 × 46 totals are 208/0/114 and 208/44/70. Appendix B adds Table 9 (ranked
  cloud entries), the protocol-horizon comparisons and the natural union
  benchmark on 2021--2024 cloud--main archives (all hidden reversals
  one-sided; union equals optimum).
- `06_experiments.tex`, Table 3 in Appendix B, abstract: score comparison over
  3,167 pairs; six-budget reversing counts 1,133/1,157/1,243; continuous
  window 1,187/1,397/1,669; strict 5,000-second disagreements 126/192/66;
  Kendall tau 0.209--0.640; top solver changes between 30 and 5,000 s in 2022
  and 2023.
- `05_minimum.tex`, `02_related.tex`: added the reference to Sui and Tang's
  adaptive boundary and the common envelope proposition for fixed-budget
  PAR-2 and solved-count scores.
- `refs.bib`: added `data2021` and official protocol sources (2021 slides,
  2022 scoring README, 2026 track rules); 38 references.
- `experiments/sc2021.py`, `metric_alignment.py`, `audit2021.py`,
  `cross_protocol.py`, `natural_union.py`, `longrun/coarsening_audit.py`:
  ranked-field handling, 2021 score/top-line checks, official-horizon
  comparisons, natural union audit, and six-pair retrospective caps.
- `README.md`, `results/README.md`, `data/README.md`, `docs/derivations.md`,
  `CITATION.cff`: updated counts, 2021 ranked-field conventions and commands.
  36-page manuscript (15 pages of body, 38 references); 62 tests and static
  checks pass.

## v1.4.0 — 2026-12-16

The fixed-archive analysis now includes the 2021 cloud--main audit, the
2021 score comparison, a calibrated online band and a six-pair coarsening
audit with costs measured per record.

- `sat2027/main.tex`, `01_intro.tex`, `03_model.tex`, `04_certification.tex`,
  `06_experiments.tex`, `07_discussion.tex`, `08_conclusion.tex`: title is
  **Fixed-Archive Certification of Pairwise Order Reversals in Mean-Capped
  SAT Runtime**; Proposition 1 adds common one-sided score envelopes for PAR-2
  and solved count; the abstract and conclusion state the fixed-archive and
  named-score limits; additive query certificates are attributed to the
  adaptive boundary of Sui and Tang; long and repeated runs are labelled
  uniformly capped with heterogeneous censoring, and the robust contrast is
  60 versus 5,000 seconds.
- `06_experiments.tex`, Table 3: 2021--2024 score comparison on 3,212
  unordered solver pairs. The six-budget reversing counts are 1,153 (capped
  mean), 1,179 (PAR-2), 1,265 (solved count); the continuous window gives
  1,207/1,421/1,695; strict 5,000-second disagreements are 126/193/67 and
  Kendall tau is 0.209--0.639. For 2022--2024 alone the corresponding values
  are 868/872/926, 909 and 86/132/46 (tau 0.209--0.517).
- `06_experiments.tex`, Appendix B, Table 9: 2021 cloud--main audit over
  7 × 46 = 322 comparisons. Charging `memout` at the 1,000-second cloud cap
  gives 208 cloud wins, 44 reversals and 70 open; treating `memout` as unknown
  gives 208 wins, 0 reversals and 114 open.
- Appendix D, Tables 11--12: coverage of the empirical band on finite later
  updates (65.8--90.0%) and decision precision/recall with Wilson intervals,
  including the selection effect among the 28 conflict-free band claims.
- Appendix F: retrospective coarsening at six caps for all six solver pairs
  (36 pair--cap archives; 32 initially open, 5 pairs certified at c=100 s;
  Table 17). The bootstrap sentence, 5,000-second counts and the 100-second
  margin caveat are restated as record-level statements.
- `experiments/sc2021.py`, `experiments/audit2021.py`,
  `experiments/calibration_report.py` and `experiments/metric_alignment.py`
  extended; `data/raw/sc2021/r_main.csv` and `r_cloud.csv` added and pinned in
  `data_sha256.json` and `data/SHA256SUMS` (198 inputs). 36-page manuscript
  (15 pages of body, 35 references); `run.py verify` passes 62 tests and
  static checks.
- `README.md`, `results/README.md`, `longrun/README.md`, `data/README.md` and
  `CITATION.cff` updated.

## v1.3.5 — 2026-12-16

- `sat2027/`: title and abstract tightened to pairwise order in mean-capped
  runtime on a fixed archive; the abstract now reports the 5,000-second sweep
  and the 100-second repeats. Table 3 (`metric_alignment.py`) compares capped
  mean, PAR-2 and solved count over six budgets: 868/872/926 reversing pairs,
  strict disagreements at 5,000 s of 86/132/46 and Kendall tau 0.209–0.517.
  Table 13 adds stratified Glucose 4--MapleSAT margins (109.3 s on the easy
  formulas vs 696.0 s on the added 24 at 5,000 s). The query model is framed
  as a coarsened-log audit; the 38-open-pair audit is explicitly single-year,
  single-solver; a threat paragraph and a future-work paragraph are added;
  the long-run/scale floats move to Appendix B and the body returns to 15
  pages (33 pages total, 33 references). Related work adds SATzilla, the
  DPLL finite-amplification argument, Paracooba, Mallob and
  Schreiber--Sanders.
- `experiments/metric_alignment.py`: deterministic PAR-2/solved/mean order
  comparison on the released main-track tables; writes
  `results/metric_alignment.json` and `results/metric_alignment_rows.tex`.
- `longrun/analyze_strata.py`: class-stratified capped margins on the
  5,000-second sweep; writes `longrun/results/strata.json` and
  `longrun/results/strata_rows.tex`. Appendix F now adds an instance
  bootstrap for the 100-formula margin (95% intervals: 60 s
  [-1.19,-0.25], 100 s [-0.75,+1.67], 5,000 s [+66.1,+462.9]) and a
  retrospective-coarsening audit: at a 60-second cap, 64 of 198 records are
  censored and 57 reveals recover the Glucose 4--MapleSAT reversal.
- `longrun/coarsening_audit.py`, `longrun/bootstrap_strata.py` and
  `longrun/results/{coarsening,bootstrap}.json`; `longrun/README.md` and
  Appendix G commands updated.
- `README.md`, `results/README.md`, `longrun/README.md`, `CITATION.cff` and
  `sat2027/manuscript.pdf` updated; new `verify`/static checks pass.

## v1.3.4 — 2026-12-16

- `sat2027/`: Appendix F adds a `Repeatability` paragraph. Three 100-second
  repeats over the same 100 formulas (1,200 runs, no errors) preserve the
  sign of the 60/100-second Glucose 4--MapleSAT reversal, while its crossing
  moves from 88.7 s in the 5,000-second sweep to 95.3--99.6 s; the base
  crossing is now labelled as this sweep's. The Limits paragraph distinguishes
  the one-run 5,000-second sweep from the 100-second repeats and notes that
  only CaDiCaL exposes a seed in these builds. Layout is unchanged at 31
  pages (Appendix F on pp. 29--30; artifact Appendix G on pp. 30--31).
- `longrun/`: adds `repeat100_instances.json`, `repeat100_runner.py`,
  `repeat100_worker.py`, `repeat100/run/` (1,200 rows, no errors) and
  `repeat100/analyze_repeat.py` with `repeat_results.json`,
  `repeat_summary.md` and `fig_repeat_gap.{pdf,png}`. CaDiCaL 1.9.5 uses
  seeds 1--3; the other three builds expose no seed and repeat in fresh
  processes.
- `README.md`, `results/README.md`, `longrun/README.md` and
  `sat2027/manuscript.pdf` updated.

## v1.3.3 — 2026-12-16

- `longrun/`: new 5,000-second, four-solver, 100-formula sweep (52 SATLIB, 24
  live-competition and 24 harder main-track formulas), with portable CNFs,
  manifests, runner, retry and analysis scripts, logs, per-run results,
  milestones and the plotted figure. All 400 scheduled runs are recorded (226
  SAT, 123 UNSAT, 50 timeout, one worker error; the error pair was rerun and
  failed again), and common-panel statistics use the 99 fully valid formulas.
  See `longrun/README.md`.
- `sat2027/`: Appendix F "Long runs at a 5,000-second horizon" adds Table 10
  (solved runs by solver and class), Table 11 (mean capped solve time across
  budgets) and Figure 10, and reports an uncensored budget reversal between
  Glucose 4 and MapleSAT near 89 seconds. Section 6.5 points to it; Discussion
  is tightened. Body remains 15 pages, 31 pages in total (Appendix F on
  pp. 29–30, artifact appendix G on pp. 30–31).
- `README.md`, `results/README.md`, `longrun/README.md` and
  `sat2027/manuscript.pdf` updated.

## v1.3.2 — 2026-12-16

- `sat2027/`: Proposition 7 now states matching lower and upper bounds on the
  shared-query frontier (they coincide under the Corollary 3 separation); the
  previous exact-frontier wording was withdrawn after exhaustive checks found
  a continuous-answer counterexample. Appendix C includes the exact
  branch-and-bound rules, and Appendix F lists the verification commands
  accurately. The abstract and conclusion delimit the high-cap statement and
  the empirical scope; Table 2 and Figure 3 captions clarify aggregation and
  initial decisions. References now include the three SAT Competition
  proceedings reports (`proc2022`–`proc2024`, 28 references total).
- `experiments/shared_bounds.py`: checks both bounds, the mixed-answer
  construction attaining the lower bound, and the separated case.
- `experiments/live.py`: Windows cleanup path guarded; the shipped driver and
  archived runs are unchanged.
- `windows_replication/`, `README.md`, `docs/derivations.md` updated;
  `manuscript.pdf` rebuilt (15 pages of body, 29 pages including references
  and appendices).

## v1.3.1 — 2026-12-15

- `windows_replication/serial/`: single-worker repeat of the extended
  Windows panel (`live_pc2serial.zip`, comparison against both the 4-worker
  Windows run and the M1 baseline). In this run the tolerance band made four
  unsupported block claims among 401; the paper and README now state that the
  band is an empirical guard, not a guarantee.
- `sat2027/`: Proposition 7 gives the exact shared-query frontier for
  arbitrary thresholds (and bounds without threshold separation), moved to
  Appendix C; a corresponding sentence appears in the experiments;
  Appendix D adds the second-host and single-worker results; discussion and
  `manuscript.pdf` updated.
- `experiments/shared_bounds.py`, `run.py bounds`, `README.md` and
  `docs/derivations.md` document and check the shared frontier.
- `windows_replication/live_windows_cleanup.patch` regenerated against the
  shipped `experiments/live.py`; the shipped driver is unchanged so that all
  archived runs retain driver digest `6504befb…`.

## v1.3.0 — 2026-12-15

Long-paper revision and live evidence: the main-track reversal census, the
shared-record and query-order experiments, the scaled calibration study, the
five live acquisition arms, and an independent second-host timing
replication.

- `sat2027/`: manuscript rewritten for the long paper (27 pages; nine
  vector figures, 25 references); new sections cover the main-track census,
  the shared-record corollary and the live measurements; `manuscript.pdf`
  replaced.
- `experiments/`: `joint.py` with `joint.cpp` (exact search), `scale.py`,
  `shared_policy.py`, `census.py`, `verify_long.py`, `report.py`, `repeat.py`,
  `live.py`, `hold.py`, `hold_worker.py`, `external.py`, `competition.py`,
  `analyse_live.py`, `analyse_hold.py`, `compare_hosts.py`, `online_opt.py`,
  `timing_analysis.py`, and updated `plots.py`, `reproduce.py`,
  `bench_clock.py`; `run.py` and `replicate.py` as entry points.
- `code/certrank/`: interval branch-and-bound, exact search and witness
  handling added to the integer rule; 62 unit tests cover the new paths.
- `results/`: new `long/` tables (census, cap masks, scaling, shared cuts,
  fixed-prefix payment, repeated solves) and `live/` evidence (117 paused
  comparisons, 5,160 repeated observations, external status audit), with a
  new file-to-claim map in `results/README.md`.
- `data_sha256.json` and `live_sha256.json` pin the 196 released inputs and
  the live evidence.
- `live_inputs/`, `competition_inputs/` and `external_cssc/` added.
- `windows_replication/`: independent Windows 11 timing replication of the
  `public` and `extended` panels (raw archive, evaluation tables, host
  comparison and cleanup patch).
- `LIVE.md`, `README.md`, `docs/derivations.md`, `Makefile`, `CITATION.cff`
  and the CI workflow updated; `sat2027/` sources and figures replaced.

## v1.2.0 — 2026-12-14

Revision of the SAT 2027 manuscript: the decision rule carries a complete
proof set, minimum re-verification gets an exact integer algorithm and a
hardness result, the experiments are re-run on a fixed panel, and the
repository is organised around the new evidence.

- `sat2027/`: updated manuscript (19 pages; six vector figures, 18
  references), same source layout; `manuscript.pdf` replaced.
- `code/certrank/ticks.py`: canonical integer implementation of the decision
  rule, one-sided prefix minima, the union bound and the exact reversal
  dynamic programme.
- `code/tests/`: 62 unit tests, including the new certificate and lower-bound
  cases.
- `experiments/`: `audit.py` and `summarize.py` for the fixed-panel audit,
  `plots.py` for the six figures, `bench_clock.py` for fresh timing runs, and
  `reproduce.py` with 63 quick and 76 full checks.
- `results/`: fixed-panel outputs (`main_pairs.csv`, `cross_pairs.csv`,
  `elite.csv`, `other_years.csv`, `shared.csv`, `difficulty.csv`,
  `tie_order.csv`, `short_wall.csv`, `short_proxy.csv`, `clock.csv`,
  `summary.json`, `audit.json`, and the certificate tables), with a
  file-to-claim map in `results/README.md`.
- `data_sha256.json`: hashes for all 196 inputs.
- Removed the old `code/experiments/`, `code/results/`, `code/scripts/` and
  `docs/notes/` trees; every analysis now lives in `experiments/` with outputs
  in `results/`.
- `README.md`, `docs/derivations.md`, `docs/README.md`, `Makefile` and the CI
  workflow updated.

## v1.1.0 — 2026-12-14

SAT 2027 submission: LIPIcs manuscript, reproducibility harness for the
headline numbers, and the new data sets.

- `sat2027/`: LIPIcs (`lipics-v2021` v3.1.3) manuscript — `main.tex`,
  `refs.bib`, `sections/01–09`, vector figures, class file and compiled PDF;
  replaces `paper/`.
- `experiments/`: `reproduce.py` (22 headline checks; `--full` re-derives the
  268-pair two-cap table), paired bootstrap (`stats_ci.py`), elite-ten stress
  test (`stress_real.py`), wall-clock price study (`real_price_big.py`) and
  figure scripts (`fig_*.py`).
- `code/results/`: new outputs `fig_envelopes.json`, `stats_ci.json`,
  `stress_*.csv`, `real_price_big.*`, `reproduce_log.json`.
- `data/`: added `r3sat/` (40 CNFs) and `r3sat120/` (120 CNFs for the
  wall-clock study); `SHA256SUMS` covers every data file.
- `code/`: refreshed `certrank/` and experiment drivers; 48 unit tests.
- `Makefile`: `reproduce`, `reproduce-full`; `pdf` builds `sat2027/main.tex`
  with BibTeX.
- `docs/`: pointers updated to `sat2027/manuscript.pdf`.

## v1.0.0 — 2026-12-13

Initial public release, matching the manuscript as submitted.

- `code/certrank/`: envelopes over all completions, the four-state decision
  rule, minimum re-verification (`k*`, `k*_rev`), the price model and the five
  re-verification arms.
- `code/experiments/`: one script per experiment of the manuscript; `make tables`
  regenerates the cited CSV/JSON.
- `code/results/`: the outputs cited by the manuscript, with a mapping in
  `code/results/README.md`.
- `data/`: SAT Competition 2022–2024 main and cloud tracks in long format,
  with `SHA256SUMS`.
- `paper/`: LaTeX sources and the compiled manuscript.
- `docs/`: the reasoning behind the rules, plus the author's working notes.
- 48 unit tests, a CI workflow, and a `Makefile` with `test`, `tables`,
  `boards`, `pdf`, `clean`.
