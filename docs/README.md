# Documentation

For the PAR-2 experiments, see the [rank reversal guide](../rank_reversal/) and [reproduction commands](../rank_reversal/REPRODUCING.md).

## Earlier fixed-archive study

`derivations.md` is a short account of the reasoning behind the decision rule,
the sharp thresholds, the shared-record corollary, the offline union bound,
the hardness proof, the integer dynamic programme and the blind-search lower
bound, with pointers to the corresponding sections and theorems of the
manuscript. The manuscript (`sat2027/manuscript.pdf`) is the authority for
every statement and number; the code implements the rules, and
`code/certrank/ticks.py` is the canonical integer implementation.

`windows_replication/` records the independent second-host timing replication
(Windows 11, 2026-12-15): the raw archive, the comparison tables and the
analysis script. The manuscript's archived measurements remain the Apple M1
baseline (see `LIVE.md`).
