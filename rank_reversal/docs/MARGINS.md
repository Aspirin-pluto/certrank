# Later competitions and continuous margins

## Reproduction

Run from `rank_reversal/` with Python assertions enabled. The [environment notes](../README.md) cover NumPy and the C++17 compiler. The full replay verifies every file in `SHA256SUMS`, runs in a temporary copy and checks regenerated outputs against the archive.

```sh
sha256sum -c --quiet SHA256SUMS
python -B run.py --workers 4
```

To inspect just these analyses, use the following commands in a **working copy**. They replace their corresponding outputs. Keep the archived 2021–24 results for the final comparison.

```sh
python -B experiments/profiles.py
python -B experiments/check_domain.py
python -B experiments/check_frontier.py
python -B experiments/domain.py
python -B experiments/frozen.py --workers 4
python -B experiments/faces.py
python -B experiments/frontier.py --workers 4
python -B experiments/heldout_exact.py --workers 4
python -B experiments/summary7.py
python -B experiments/check_examples.py --workers 4
python -B experiments/costs.py
python -B experiments/matched.py --workers 4
python -B experiments/measure.py
```

The two small-instance checks compare the release calculation and the margin bands against direct enumeration. They cover event values, left limits, the horizon, hidden subsets and strict thresholds. The bitset check compares fixed-cardinality offsets with explicit sums, including ties and complements. The optional `faces.py` diagnostic is independent of the band computation.

## Published data

All inputs are local. The manifest records SHA-256 digests for the source files and outputs. The links below identify the public sources. For 2021–24 see [README.md](../README.md).

**2025.** The [organisers' slides](https://satcompetition.github.io/2025/satcomp25slides.pdf) report 400 instances. The 22 configurations plotted on the sequential track supply the timing profiles. Under `data/raw/sc2025/`, [main-ALL.tex](https://satcompetition.github.io/2025/slides/plots/main-ALL.tex), [main-SAT.tex](https://satcompetition.github.io/2025/slides/plots/main-SAT.tex) and [main-UNSAT.tex](https://satcompetition.github.io/2025/slides/plots/main-UNSAT.tex) give CPU times and cumulative solve ranks. The parser follows legend order, checks successive ranks, drops each terminal horizontal extension at 10,000 seconds and retains the 6,676 solves at published precision, including six zeros. It fills each column to 400 with failures. Each full curve agrees exactly with the sorted union of its SAT and UNSAT curves. The first three award scores and solve counts agree at the displayed precision.

These profiles lack instance identifiers. Within each solver the row number labels an occurrence, with no ranking constraint on its hidden time. Independent row permutations preserve each score sum, the public intervals up to relabelling, and the cost and validity of every corresponding disclosure set. The profiles therefore support the pairwise minimum. They cannot recover the original instance attached to a time, or support filtering by instance hash. An index-based tie rule uses the published order.

**2026.** Under `data/raw/sc2026/`, [scores.csv](https://satcompetition.github.io/2026/downloads/scores.csv) includes both Guo entries added in the [10 August correction](https://satcompetition.github.io/2026/). The exact suffix `[main]` selects 19 configurations and 7,600 unique solver–instance keys. The [other categories](https://satcompetition.github.io/2026/tracks.html) have distinct suffixes. The 4,445 runs marked `sat-verified` or `unsat-verified` have score equal to runtime. Every remaining run carries the 10,000-second penalty, including checker failures and six timeouts with runtime exactly 5,000. Solver names and instance hashes are sorted independently.

**Overlap.** The [2025](https://satcompetition.github.io/2025/downloads/SC2025.uri) and [2026](https://satcompetition.github.io/2026/downloads/track_main_2026.uri) benchmark lists are archived with their editions. Of 1,559 distinct hashes in 2021–24, 29 recur in 2025 and 52 in 2026. Eight hashes occur in both later years. Code `20260` denotes the 340 rows of 2026 absent from all five preceding editions. This subset is reported separately and never added to the full 2026 counts. Shared solvers and instances make comparisons dependent.

## Free at a one-second margin

Both timeouts are chosen by the search. The 38 pairs selected here are the Free (1 s) subset. See [Fixed](../FIXED.md) for the separate experiment with two preassigned timeouts.

Each result uses zero-based solver indices `i,j` within `year`. The scoring window is 30–5,000 seconds. The public archive keeps final outcomes and solves through the checkpoint. Each later solve can move independently from one microsecond after the checkpoint through the horizon. Microseconds are the analysis unit. Source precision is unchanged.

At the 60-second checkpoint and a strict mean margin of one second, `frozen.py` applies the original four-group test using only timing profiles. In `results/`, `frozen_pairs.csv`, `frozen_triples.csv`, `frozen_blocks.csv` and `frozen_witnesses.jsonl` follow the [interval file conventions](INTERVALS.md). Each joint comparison needs evidence for both wins. A witness line with stage `unknown` records the test's abstention. The block and exact checks remain separate. The endpoint or spacing test certifies 25 of 25 joint comparisons in 2025 and 12 of 13 in 2026. The exception is solver pair (16,17).

The independent search in `heldout_exact.py` uses the two loss constraints and rechecks exclusion of a shorter list in reverse site order. It uses no predicted count. `heldout_exact.csv` covers every strict reversal in the full later editions. `initial_signs` counts public wins, `m` counts uncertain runs and `free` is the joint minimum. `kp,kq` are the one-sided minima. The remaining rule costs follow [REUSE.md](REUSE.md). `heldout_witnesses.jsonl` stores the corresponding certificates. `heldout_filtered.jsonl` stores Free results for the 340-row subset, using a strict total margin of 340 seconds. Disclosure ID `2*r+s` means zero-based row `r` and solver position `s` in the pair. Divide `budget_num`, `gap_sum_num`, `p801` and `q801` by 801 to obtain microseconds.

## Reading the continuous-margin results

For mean margin ε in seconds on n instances let η = n × 1,000,000 × ε. A win must strictly exceed η in total microseconds. The software works with integer lead thresholds floor(η) + 1.

* `domains.csv` records every comparison. `R` is the smaller of the two best realised leads. `F60,P60` are the larger and smaller best public leads at 60 seconds, with analogous columns at other releases. The joint domain is F ≤ η < R. `first_one` gives the first checkpoint in microseconds forcing a win at the one-second margin. `first_any` gives the first checkpoint closing the joint domain for all nonnegative margins. A value of −1 indicates no qualifying realised reversal.
* `bands.csv` partitions each nonempty joint domain at checkpoints `c` of 60 and 300 **seconds**. On `low ≤ η < high`, the count bound permits at most `h` of `m` times to stay hidden. Each method column is an exclusive upper endpoint starting from `low`. Equality to `low` means no coverage. `extreme` uses attainable extreme sums. `spacing` adds the adjacent-gap test. `single` adds to extremes an exact search for a single chosen or omitted early entry. `overlap` is the necessary range test. `exact` gives the attainable endpoint for later editions and −1 for the earlier ones. For residual splits, `capacity.py` uses bitsets of attainable offsets from minimum sums, scaled by their common divisor.
* The supporting split for `spacing` has earlier winner `first`, sites `p,q` in microseconds and left-limit flags `lp,lq`. Its four hidden counts are `na, nb, h-e-nb, e-na` in the order of [INTERVALS.md](INTERVALS.md). Missing support fields are −1.
* `coverage.csv` gives each eligible solver pair equal weight. For each pair sum the covered lengths across its bands and divide by R−F. Average the resulting fractions as percentages. `end,one` denote extreme and single. `combined` uses the larger of the spacing and single endpoints per band. `adds_end,adds_one` count pairs gaining length from spacing over extremes and from combined over single. `fail,below` count pairs with incomplete exact and overlap coverage, respectively. The summary also checks the one-second slice against the independent search and writes `tables/later.tex` and `tables/bands.tex`.

For the optional one-second Free diagnostic, `faces.csv` examines minimum total loss at each maximising triple. `X,N` bound first loss among minimum-total choices, `Y` is the minimum second loss, and `common` indicates Y is attained on that face. `ticks` and `delta` record inclusive interval width and largest active tie gap. `feasible` is 1 for a certificate, 0 for exclusion and −1 for an unresolved case. The direct tie enumeration is limited to one million choices.

## Exact costs and matched comparisons

* For the later profiles, including the subset, `caps.csv` gives all h with count ceiling above F. The three integer ceilings are C, I and Z, floored at F. A test permits h hidden entries precisely when η is strictly below the corresponding ceiling. In contrast, method endpoints in `bands.csv` are clipped to the bottom of each count interval. They should not be used alone to recover costs outside that interval.
* `costs.py` merges the breakpoints. For each interval [low, high) the file `costs.csv` records the count bound, four-quota overlap bound and true minimum. The 9,480 rows include the 340-instance subset and both checkpoints. `measure.py` checks the integral identity for both bounds by summing the areas from the step functions and the ceiling differences independently.
* `check_examples.py` recomputes 158 selected optima and replays each witness. Of these, 153 use integer exclusion with the loss rows, the other five use a direct rounding argument near the boundary in the figure. The field `theta` in `boundary_checks.csv` is the least required integer lead. The two ordinary budgets are p/801 and q/801 in microseconds. The hidden field lists free record indices. Selection includes four points of maximum shortfall. These targeted checks address implementation correctness, and are not an additional evaluation sample.
* `matched.py` retains exactly the 280 development pairs that required both wins at one second. At a fixed h, it suffices to test the highest integer threshold in each count interval. An overlap failure is marked `range`. With full overlap, an unattainable threshold is marked `discrete`. The file records one failure per such pair. In the other two categories, all thresholds work. `covered` means endpoints, single choice and spacing suffice. `exhaustive` uses additional fixed-quota decisions at interval tops. Residual search branches on inclusion with exact prefix, suffix and gcd pruning. The node limit would give `open`. No pair was left open. The procedure decides whether equality holds everywhere, without measuring the exact width of every failure in the development editions.
* `measure.py` also checks the Free cohort at the 60-second checkpoint, computes the separate mean lengths and reports which original and later pairs gain coverage from spacing. All comparisons are deterministic finite-population descriptions.
