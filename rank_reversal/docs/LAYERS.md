# Exchange layers at a fixed omission count

For each size with a nonempty interval [P_h, I_h), consider only splits with I above b, initially b = P_h. The path visits the extremes M and N. Therefore such a split has 2M < f−g < 2N. Complement both quotas if f−g > M+N. With total weight V, replace (f,g,M,N) by (V+g,f−V,V−N,V−M) and swap selected with unselected records in each solved group. The score at V−W is unchanged. Remove fixed lists, accounting for their constant values in M. Write F = f−M, G = g+M. The remaining score at displacement x = W−M is min(F−x,G+x).

Starting from the two least-cost prefixes, let t be the total number replaced. For a sorted group v with quota k, exactly r replacements cost at least

    d(r) = sum_{j=1}^r (v[k+j] − v[k+1−j])

with one-based ranks. Taking the cheapest r unused entries in place of the dearest r selected entries attains equality. The increments are nondecreasing. Thus the sum D(t) of the t smallest increments across both groups is the least possible displacement at layer t, with ties taken in prefix order. A strict improvement requires

    b−G < x < F−b.

Consequently D(t) ≥ F−b rules out all layers t and higher, regardless of how many records the split hides. A matching upper cutoff uses the greatest possible displacement at a specified allocation of replacements. If this maximum is at most b−G, skip that allocation. Let δ be the gcd of within-list differences on active lists. All displacements are multiples of δ, so reaching the score at the multiple nearest (F−G)/2 finishes the split immediately. The lattice check yields an upper bound, not a feasibility guarantee.

For each allocation r and t−r, assign penalty v[k]−v[j] to deleting j ≤ k, and v[j]−v[k] to adding j > k in each group. Form separate lists of summed deletion and addition penalties with the prescribed counts. Deduplicate within each list. Trim each side to F−b−1 minus the minimum of its partner. Matching arbitrary halves respects the quotas because the pools are disjoint. Scan from opposite ends as in the two-choice proof. After orienting the split, let s be the number of selected records in its active lists and n their total size. At layer t, before any filtering, the combined number of half subsets over all allocations is at most binom(s,t)+binom(n−s,t). Each side's subset fixes the allocation. Explicit generation through fixed depth d followed by sorting and scanning requires O_d((n+1)^d log(n+2)) arithmetic operations for d≥1. It does not require a table indexed by time. For unrestricted d, the method can be exponential.

A separation from the existing full-offset bitset follows from the last-record construction with three weights 1, 2u, 2u+2 and target 2u+1, u≥1. The relevant quota selects 18 of 27 variables, 24 of them zero. A single replacement cannot attain the target. Two attain it, and the lattice upper bound stops the search immediately. The full reachable offset vector still spans 4u+4 positions after gcd scaling. The argument is specific to that bitset implementation. The reduction does not preclude other pruning rules, and no fixed exchange depth is sufficient in general.

## Reproduction

From the supplement root run

~~~sh
python -B experiments/check_layers.py
python -B experiments/exchange_layers.py --repeat 3
~~~

The main command computes P and I, then all candidate splits by two C++ scans of the original logs. It reads archived reference thresholds and interval membership only after both exact searches. The optional repetition count times only the two searches on identical inputs, with common candidate preparation and file I/O excluded. Each timed search traverses the same splits in decreasing lattice-bound order, starting at P_h and skipping a split once its bound cannot improve the incumbent. The bitset implementation uses the same within-group gcd, quota complementation, and offset calculation as the original search. Both find the same value and examine the same number of splits. The optional timings stay out of the CSV.

The test set comprises every omission count with P_h < I_h. These are across-margin intervals, not independent benchmark pairs. The 'open' stratum denotes intervals from two_windows.csv where the two-early-omission test still leaves a nonempty interval. 'closed' denotes the other rows of that file. 'other' covers the remaining P_h < I_h cases. Reported depth is the largest layer actually paired over all searched splits, not a lower bound on necessary depth or a claim that no higher layer is feasible. A depth of zero means bounds suffice. The code tests quota-specific minimum and maximum displacements and stops when no allocation at that layer fits the upper cutoff. This is equivalent to the D(t) stopping rule, possibly delayed by an incumbent improvement within the layer.

The CSV reports the sum of lengths of sorted, deduplicated half lists passed to the two-pointer search and, separately, the sum of bit lengths of completed reachable-offset vectors in the baseline. Neither field measures peak storage or elapsed time. The two model columns count uncompressed half subsets, before value filtering. The first includes all compatible half subsets up to the largest layer paired for each searched split. The second models a balanced division of each active list into halves, allowing each partial quota that the other half could complete. It models an enumeration count for this particular meet-in-the-middle strategy, not an executed run nor a lower bound on other methods.
