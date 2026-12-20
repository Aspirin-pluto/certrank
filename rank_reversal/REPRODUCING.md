# How Many Solve Times Certify a Rank Reversal Between Two SAT Solvers?

[F5 manuscript](../sat2027/manuscript.pdf) · [Quick start](README.md) · [中文导读](GUIDE.zh-CN.md)

We measure certificate size by counting the exact runtimes needed to force two opposite strict PAR-2 orders. On six main-track releases we construct partial releases retrospectively, taking the recorded statuses and the exact values supplied in a certificate as given. A separate replay of the [2021 Cloud correction](docs/CLOUD.md) distinguishes specified from free time limits. The Cloud pair is excluded from all main-track totals.

Run all commands here from `rank_reversal/`. See [the supporting analyses](docs/) for individual methods. To check the figures separately, install the [Python requirements](requirements.txt) and run `bash check_figures.sh`. The [figure index](FIGURES.md) maps each plot to its source.

| Paper | Rows or files |
|---|---|
| Figures 1–5 | plots/selection.pdf, framework.pdf, event.pdf, exchange.pdf and margins.pdf |
| Tables 1–2 | [Fixed replication](FIXED.md) · [Check tables](experiments/check_paper.py) |
| Figures 6–10 | plots/bands.pdf, intervals.pdf, reuse.pdf, case.pdf and excess.pdf |
| Search breakdown | [tables/search.tex](tables/search.tex) · [Theorem 11 breakdown](tables/two.tex) · Theorems [11](docs/TWO_EARLY.md), [12](docs/FOLD.md) and [13](docs/LAYERS.md) |
| Endpoint and timing comparison | [All ceilings](results/min_total.csv) · [Reproduction commands](docs/FOLD.md#reproduce) |
| Table 3 | tables/joint.tex |

[TAILS_PROFILE.md](docs/TAILS_PROFILE.md) links the running example, the Tails algorithm and the comparison of list lengths to the underlying records.

Start with [MARGINS.md](docs/MARGINS.md) for the exact cost profiles, matched 280 comparisons and later editions. The 2025 observations are individual solve occurrences in the official plots. The 2026 input is the corrected score table. We charge single records with no order constraint. The first four editions form the development data.

See [INTERVALS.md](docs/INTERVALS.md) for the count bound, interval test, sharpness examples and independent census. See [REUSE.md](docs/REUSE.md) for the main matched comparisons, lower bounds, programs and file formats.

To reproduce the supplementary mean excess under Free, run `python -B excess.py`. It integrates each pair's excess over its joint domain before averaging over pairs. The input is results/tails_costs.csv. The independent summary in results/tails_summary.csv is used for cross-checking.

The [middle-solves test](docs/ANCHORED.md#when-tails-is-shortest) in Section 6.2 uses `python -B experiments/horizon_middle.py`. The comparison uses all 108 joint domains and labels the 60 that include one second. See [per-pair widths and labels](results/horizon_middle.csv).

The supplementary [equal-length comparison](docs/ANCHORED.md#equal-length-comparisons) uses `experiments/horizon_budget.py`. The [reader's check](examples/check_horizon.py) and [independent example](experiments/check_equal_length.py) use only the Python standard library.

## Reproduce

Install `python -m pip install -r requirements.txt` in the active environment. Use Python 3.12 on Linux or WSL with a C++17 compiler. Keep assertions enabled. The replays use stored competition observations and run offline after setup.

### Fixed timeouts · Tables 1 and 2

~~~sh
python -B rebuild_fixed.py
~~~

This program reconstructs the main numerical results and Figure 1 in an empty working directory. [Fixed](FIXED.md) explains the outputs, the independent candidate verifier and the separate benchmark. Use `python -B experiments/check_paper.py` for the original timing sample and table entries. The [CPU benchmark](experiments/measure_fixed.py) writes fresh measurements under `build/benchmark/` at the repository root.

### Variable timeouts · Section 6.2, Table 3 and supporting searches

Run the next four components offline in order. [Horizon](docs/ANCHORED.md) fixes the final win and compares both protocols on matched pairs. The last two replays evaluate the [two-omission test](docs/TWO_EARLY.md) and the [exact reduction](docs/FOLD.md) on both protocols.

```sh
python -B run.py --workers 4
python -B run_horizon.py
python -B run_two.py --workers 4
python -B run_fold.py
```

The first command checks the SHA-256 inventory, copies the package into a temporary working directory, builds C++ libraries there, recomputes the numerical results and compares them with the archived outputs. It runs the Free study and the supplementary certificate checks. This Free run ends in `PASS Free and supplementary comparisons`. It leaves the original files in place. The record order and solver column order are significant.

The tested environment was x86-64 Linux, Python 3.12.16, NumPy 2.3.5 and GCC 14.2. The checks need Python 3.11 or later with assertions enabled and a C++17 compiler supporting signed 128-bit integers. Set CXX to the compiler executable if necessary. Use a Linux environment on Windows, for example WSL. Only the Linux combination above was tested. To prepare a Python environment with the tested NumPy version, run `python -m pip install -r requirements.txt`. For optional figure regeneration, see FIGURES.md. The C++ kernels are built locally in temporary directories. The replays require no network, external optimiser or SAT solver runs.

| Command | Scope |
|---|---|
| `python -B par2/check_witnesses.py --root .` | Standard-library check of the full PAR-2 population and 3,519 archived selections at 7,038 rational budgets. This checks feasibility. |
| `python -B run.py --smoke` | Figure checks, regression cases, archived witnesses and a limited optimisation run. |
| `python -B run.py --path --workers 4` | Rebuild the exchange paths from the two later competition releases, verify their witnesses and regenerate the path comparison. |
| `python -B run.py --core --workers 4` | Recompute the Free results including optimality exclusions, the individually cheapest budget comparator, the heuristic comparisons and rounding. |
| `python -B run.py --workers 4` | Also run the distinct supplementary panels in DISCLOSURE.md. |
| `python -B run_fold.py` | Check reduced quotas and exchange layers, regenerate [exact thresholds](results/fold.csv) and [matched comparisons](results/exchange_layers.csv), and regenerate the [supplementary search breakdown](tables/search.tex). |
| `python -B plot.py` | Regenerate Figure 1 and Figures 3–10. For Figure 2 and the separate Satsuma example see [Figure sources](FIGURES.md). |

The elapsed times in `par2/results/timing.json` describe a particular exact-search run. Timing is excluded from equality comparisons. The replay checks the archived results. The plotting scripts also check the new event and exchange examples before drawing them. PDF rendering depends on the font and plotting environment.

## Integral quotas and the last record

Use [LP.md](docs/LP.md) for the linear comparison, independent boundary check and exact table generation. Run the additional checks alone with `python -B run.py --bounds --workers 4`. The full and core runs include them. The smoke test checks archived boundaries and the new examples without recomputing the LP profile.

## Exchange paths

For a reader-side check, copy only [examples/](examples/) and run python -B verify.py inside it. The checker sees the 60-second partial table and one list at a time. It checks the two strict wins. The first two lists correspond to Figure 5(b). The third uses a choice missed by the path. For a curator-side calculation, run python -B experiments/export_path.py 2026 9 10 1.220 from this supplement root. The exporter computes the path from the recorded times, gives physical budgets and identifies whether the quota bound proves minimum length. The corresponding 2025 keys are within-solver ranks. See [examples/README.md](examples/README.md).

Run `python -B run.py --path --workers 4` for the path calculations alone. The full and core runs include these checks. The smoke test checks indexing, the two three-row families and the summary using the archived thresholds.

* `experiments/path_caps.py` builds `experiments/path_caps.cpp`, reconstructs both solvers’ PAR-2 costs at events and left limits, and scans the 2025 and 2026 comparisons at the 60-second checkpoint. The scan uses the raw observations without consulting the exact thresholds, Tails or the linear programme. It searches the earlier winner’s sorted list first and then the later winner’s list. For every threshold strictly above the public lead, the program reconstructs one maximising hidden set and checks both adverse completions directly.
* `results/path_caps.csv` has 11,576 rows across 102 solver pairs. A row gives the year, solver indices, checkpoint in seconds, instance count, late record count, hidden count and four total leads in microseconds. `F` is the public lead. `base` combines the single-entry and spacing tests, `path` uses the exchange path and `overlap` allows all intermediate sums. All three are clipped below at F. The table retains each hidden count whose two-count threshold exceeds F. The remaining values equal F. The 11,562 path values above F have witnesses.
* `experiments/path_summary.py` uses the resulting thresholds to regenerate `results/path_summary.csv` and `tables/path.tex`. The summary joins the path thresholds with the exact costs and LP boundaries, using integer endpoints. The 38 pairs labelled Free (1 s) are a subset of the 102. The columns prior and path report the share of each entire domain on which the corresponding test proves that the four-group lower bound is attainable. The counts of positive and complete coverage refer to the improvable side of each interior change, indexed by solver pair and Tails cost.
* `experiments/check_path_index.py` checks all 34,616 path states on sorted lists of lengths one through seven with values from zero through four. `experiments/check_half.py` checks two families of three-row inputs. `experiments/test_path_gap.py` enumerates site pairs, quotas and adjacent exchanges in the transformed subset-sum construction.

## When the bounds leave one record undecided

The path and full commands above include all three checks below. They use the same data as the main text.

* Run `python -B verify_switch.py --export example.json` to reconstruct the Satsuma example at 1.352 seconds. Without the export option the programme needs only the corrected 2026 score file. It eliminates site pairs by the count test and examines the two remaining quota splits at the only surviving pair. The path, optimum and quota thresholds are measured at left limits. The exported list states physical budgets slightly below the two events and the corresponding exact guarantees.
* Run `python -B experiments/decision_windows.py` to reproduce results/decision_rates.csv and results/decision_windows.csv. Each window has all three lower bounds equal to Tails minus one, and path size equal to Tails. The optimum is one smaller on [low,cutoff) and equals Tails on [cutoff,high), in total microseconds. Divide by 400,000,000 to obtain seconds per instance. Mixed windows have an interior cutoff. The script obtains the same intervals by two decompositions. It averages length fractions over pairs. d2 means a gap of at least two, certified means the path attains the quota bound and tails_decided means Tails is certified or the path gives a shorter list. The stored sample key `Fixed` selects the 38 Free pairs requiring both wins at one second. Both limits are free to move.
* Run `python -B experiments/check_combined.py` to check the eight-instance separation in Section 5 at integer parameters 2 through 101 by explicit enumeration. The proof in the paper covers every integer parameter at least two.

## Main results and checks

* Figure 1 uses the 2026 score table and audit/trace291.json. See [fixed-timeout replication](FIXED.md). Figure 2 illustrates both constructions with a synthetic log and compares the two criteria on the 72 later Fixed tasks. The separate Satsuma diagram follows both losses through the 36 candidate pairs for Satsuma using verify_switch.py. Figure 3 rescans both 2022 solver columns, including the left limits at their solve times. Figure 4 instantiates Theorem 4 with weight 2 and target 1, checks all 84 choices of six hidden variables and evaluates the five-run intersection directly. Figure 5 uses exact step endpoints in results/tails_costs.csv.
* Use `TEX_ONLY=1 python -B plot.py` for Figures 1 and 3–10, `python -B figures.py` for Figures 3–5 alone and `python -B figures.py --satsuma` for the supplementary Free example. Figure 2 has a separate SVG builder. See [the figure index](FIGURES.md) for inputs and commands.
* `python -B verify_inset.py` verifies the two thresholds for 48 hidden records directly from raw scores. `python -B numbers9.py` also checks the 6 s and 7.75 s cases, the 38-pair Free subset, the 102-pair Free sample, and the sites used after selecting the Reuse lists.
* `python -B decision_table.py` regenerates the separate Tails decision breakdown by exact rational averaging over pair-specific domains, including all three values or ranges of d. `tables/tails.tex` supplies an additional breakdown by edition for the later pairs.
* `python -B experiments/test_tails_gap.py` checks the Tails separation on 2,333 small or structured inputs. `python -B experiments/check_list.py` checks two additional eight-record examples and the two sites at the horizon. These finite checks complement the general proofs.
* Units in the CSV files are total microseconds unless indicated otherwise. For n rows, divide by n times one million to get mean seconds. A row [low, high) includes its left endpoint only. Tables use full precision before rounding.

## Reading the evidence

| Source field | Meaning in this repository |
|---|---|
| `flexible.csv: local` | Table 1 Swap, initialised with Two. The reader-facing column is `swap_s` in [fixed_72.csv](results/fixed_72.csv). |
| `local_records.csv: swap` | Exchange from Split at the same budget. [swap_budget.csv](audit/swap_budget.csv) evaluates that starting rule at the separate Tails budget. |
| `decision_rates.csv: Fixed` and `fixed38` in the path and LP summaries | Free (1 s), the 38-pair subset. [Fixed](FIXED.md) prescribes both timeouts and has 72 later tasks. |
| `Two` in [search.tex](tables/search.tex) | Theorem 11 tests two early omissions. The Fixed rule Two permits two contiguous hidden blocks. |

The original machine-readable column names are retained so earlier analysis scripts still work.

| Paper location | Numerical source | Main computation |
|---|---|---|
| Horizon and matched pairs | results/anchored.csv, anchor_reference.csv, anchor_widths.csv, horizon_misses.csv | [Horizon replay](docs/ANCHORED.md) |
| Strong list rules and timing choices | results/tails_costs.csv, tails_summary.csv, compare.csv, heldout_exact.csv | [TAILS_PROFILE.md](docs/TAILS_PROFILE.md) gives the sweep, thresholds and per-pair checks. |
| Costs at all margins and the one-second comparison | results/bands.csv, caps.csv, costs.csv, matched.csv, coverage.csv and boundary_checks.csv | [MARGINS.md](docs/MARGINS.md) gives the sources, analytic sweep, integer checks and table fields. |
| When the count bound is attained | results/intervals.csv, interval_sites.csv, interval_blocks.csv, sides.csv and interval_witnesses.jsonl | [INTERVALS.md](docs/INTERVALS.md) explains prediction before construction, the independent audit and table generation. |
| The 2021 example | `results/case_curve.csv` | `par2/case_curve.py` solves each of 533 positive sites at a common negative site for the 2021 pair (38, 42). |
| §2, the short lead | `results/background.json` under example | `experiments/check_background.py` |
| General theory and solved count | Arithmetic and exhaustive regression tests | `experiments/test_theory.py`, `experiments/test_window.py`, experiments/test_checkpoint.py, experiments/separate_verify.py and experiments/count_sweep.py |
| Shared prefixes | `results/sharing_example.json` | `sharing_example.py` reconstructs four prefixes, checks costs against the exact optima and verifies the common list. |
| Development grid and release | `results/metric_alignment.json`, `results/shortlist.json`, `results/background.json`, `results/checkpoints.csv` | [Grid results](docs/GRID.md), `par2/checkpoints.py` and `paper_data.py` |
| Yearly joint totals and excess plot | `results/paired.csv`, `results/comparisons.json` | `par2/continuous.py`, `experiments/window_round.py` and `paper_data.py` |
| All-pair totals | `par2/results/pairs.csv`, `summary.json` and `witnesses.jsonl` in the same directory | `par2/par2_exact.py` and `par2/check_witnesses.py` |
| Historical Cloud replay | `results/cloud_correction.json` | `experiments/cloud_correction.py` applies the two historical scoring cutoffs and then computes a conditional minimum by sorted losses. |
| Additional checks | `results/disclosure/summary.json` and its three adjacent CSVs | `experiments/check_disclosure.py` |

The LaTeX project includes three tables and ten vector figures. The other TeX tables here are supplementary breakdowns. The additional grid rows are in `tables/grid.tex` here. The solved-count implementation in the supplementary experiments evaluates the closed-form binary optimum. The separate implementation in experiments/count_sweep.py runs the single sweep for solved count and checks its decisions against exhaustive search. An additional tightness example for Separate is tested by grouping interchangeable records at all relevant budgets for k = 1 through 20, 32, 64, 128 and 256. Regression tests provide consistency checks for the constructions and do not replace the proofs.

## Development data and population

The four files below are under `data/raw/`. Times are seconds, parsed as integer microseconds. Each table has 400 instance hashes. Columns are counted after removing metadata and unranked entries. The last three fields count entries through 60 seconds, later successes, and failures by 5,000 seconds, respectively.

| Competition and file | Solver columns | Ignored columns | Early | Late | Failed |
|---|---:|---|---:|---:|---:|
| [2021](https://satcompetition.github.io/2021/results/r_main.csv) · sc2021/r_main.csv | 45 | hash, result, filename, CaDiCaL_Stability_HC | 1,270 | 10,418 | 6,312 |
| [2022](https://satcompetition.github.io/2022/downloads/sc2022-detailed-results.zip) · sc2022/main-seq.csv | 50 | hash, benchmark, verified-result, claimed-result | 2,082 | 11,346 | 6,572 |
| [2023](https://satcompetition.github.io/2023/downloads/sc2023-detailed-results.zip) · sc2023/results_main_detailed.csv | 42 | hash, vresult | 2,981 | 6,873 | 6,946 |
| [2024](https://satcompetition.github.io/2024/downloads/detailed_results.zip) · sc2024/detailed_main.csv | 14 | hash, vresult | 639 | 3,134 | 1,827 |

The 2022 detailed table excludes two MergeSat candidates appearing on the score page. The 2021 tokens timeout and unverified denote an unfinished run. Later years encode a failure with 10,000, the penalty at the horizon. A hypothetical success exactly at the horizon is distinct. The table does not support inference of the execution duration of a failure. The four main-track populations above exclude the separate Cloud case.

With 400 instances a strict one-second mean lead is a total gap greater than 400,000,000 microseconds. Each unordered pair has a key (year,i,j), with zero-based solver column indices after exclusions. Record IDs are 2r and 2r+1 for those two solvers on zero-based instance row r. A selected ID costs one, even when it helps both directions. Totals charge a recurring entry once per pair. Solvers and instances recur, so comparisons within a year are dependent.

## The three budget domains

* Peak optimises the shared disclosure list over all combinations of full-table extrema. A left limit represents a strict sign attained just inside an interval. Ties are kept.
* Separate uses every actual budget where the one-sided minimum is achievable. It optimises the shared list over both such domains, including the clipped intervals explained in [continuous.md](par2/continuous.md).
* Free jointly optimises sites and records over the original window. See [par2/README.md](par2/README.md) for the exact exclusion algorithm and witness format.

In `results/paired.csv`, initial_signs is the number of signs forced by the partial archive, m is the number of withheld entries, kpos and kneg are the one-sided minima. The paper labels Peak, Separate, Union, Reuse, Round and Free map to peak, individual, independent, reuse, rounded and free. Saving is peak minus free. If only one sign is missing, individually cheapest budgets attain Free directly. Separate is searched explicitly on the 280 cases with no sign forced. Of these, Free beats both restricted optima simultaneously on 228. The sum of the two cheaper choices taken pair by pair is 96,749. Free uses 88,249 of the 125,020 withheld pair-entries.

The heuristic witness file `results/window_round.csv` gives IDs and actual budgets for three strategies. Divide the p801 and q801 fields by 801 to obtain microseconds. Equal gains use ascending record order and ties in prefix length use the earliest site. Union joins two independent prefixes. Reuse credits the first set at every opposite site and tries both orders. Round uses rectangular relaxation and the two-row fractional test. All three sets are replayed directly against the source table and checked against the exact per-pair optima.

## Common-checkpoint reduction

Theorem 4 uses a common checkpoint. The file `experiments/test_checkpoint.py` instantiates the same one-second threshold and a common checkpoint with all uncertain times on one side. It calculates raw PAR-2 sums at events, left limits and an ordinary rational budget using integer arithmetic. It groups identical times when enumerating sets, with a multiplicity check. The test covers 383 source instances and 38,525 grouped patterns. Here the checkpoint and horizon are input parameters. The final group solves at H minus three ticks, strictly before the horizon. The test also checks the two-site identity, the size K+1 witness, and the fractional solution with value K in the general rounding theorem by evaluating costs in integer multiples of the common denominator. The fractional check verifies feasibility. The lower bound follows from the proof.

## Secondary data

[DISCLOSURE.md](docs/DISCLOSURE.md) describes the separate mixed-checkpoint comparisons, the solved-count release and the feasible shared plan. These panels use different information states and tolerances from the main one-second comparisons. Their totals are kept separate. The code license in LICENSE applies to the supplied project code. The competition data are attributed to their respective providers above.

## Does the relaxation lose the last record?

For each of the 280 pairs needing both wins we test feasibility of the two-row relaxation with exactly Free minus one disclosures. The integer threshold is applied first. The lower bound is the ceiling of the best fractional value over the finite family of eligible site pairs. The general rounding theorem ensures that only two answers are possible. A feasible segment proves that the ceiling is Free minus one. An exclusion proves that the ceiling equals Free.

The column **gap** in results/last_record.csv is Free minus ceiling. The column **excess** is Round minus Free. There are 92 positive gaps, 96 positive excesses and 92 pairs with both quantities zero. This follows from per-pair evidence in results/last_record.json.gz and the separate optimum files. The archived Round is the search started at Reuse. Its stopping rule ensures a one-entry guarantee against Free. A positive excess cannot occur with a positive gap since a feasible LP at Free minus one prevents stopping at Free plus one.

Run the independent verifier from the supplement root with

    python -B experiments/check_last_record.py --workers 4

It reconstructs sites and gains from the separate raw-table loader and jump sweep in par2/check_witnesses.py. The full command also runs this check. To regenerate the evidence with a different implementation of the score curves, run the same command with --make in a working copy. Alternative tie choices can give different valid proof objects.

Each key is year-i-j. Eligible sites follow chronological order, with a left limit just before its event. Items index withheld records in ascending ID order. A segment [p,q,A,B,t,D] gives the convex combination (t A + (D-t) B)/D of two incidence vectors, stored as lists. An exclusion is a preorder binary tree. A p or q splits that range at its midpoint (lower half first). At a leaf [u,v], the sum of the cheapest required number of hidden records at weights u,v strictly exceeds the weighted allowances of the entire rectangle. The checker verifies full coverage and all inequalities with integers, with no optimisation calls.
