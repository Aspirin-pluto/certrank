"""Verify the horizon restriction on small synthetic logs by exhaustive search.

Every omitted subset is scored at the two adverse assignments. The comparison
covers all strict margins via exact threshold equality, with no margin grid.
"""
import random
import tempfile
from itertools import combinations

from anchored import C, ELL, H, S, caps, compile_scans, domain, one_win
from check_witnesses import START

ONE = 4*S


def direct(cols):
    """Recompute both guaranteed leads from the actual entries of each column."""
    deadlines = sorted({START, ELL, H}.union(
        t for col in cols for t in col if START <= t <= H))
    earlier = [(z, left) for z in deadlines for left in (True, False)
               if START <= z - left < H]
    late = [sorted((s, r) for r, t in enumerate(col) if C < t <= H)
            for s, col in enumerate(cols)]
    runs = late[0] + late[1]
    m = len(runs)

    def gap(hidden, first):
        def price(s, z, left):
            adverse = H if s == first else ELL
            t = [adverse if (s, r) in hidden else v
                 for r, v in enumerate(cols[s])]
            return sum(v if v <= z - left else 2*z for v in t)
        where = earlier if first == 0 else [(H, False)]
        return max(price(1-first, z, left) - price(first, z, left)
                   for z, left in where)

    exact = [0] * (m + 1)
    tails = [0] * (m + 1)
    F = max(0, gap(set(runs), 0), gap(set(runs), 1))
    costs = [m + 1, m + 1]
    for h in range(m + 1):
        exact[h] = F
        for hidden in combinations(runs, h):
            leads = [gap(set(hidden), s) for s in range(2)]
            exact[h] = max(exact[h], min(leads))
            for s in range(2):
                if leads[s] > ONE:
                    costs[s] = min(costs[s], m - h)
        tails[h] = F
        for s in (0, 1):
            seq = sorted(late[s], key=lambda k: cols[s][k[1]])
            for r in range(len(seq) - h + 1):
                prefix = gap(set(seq[r:]), s)
                both = gap(set(seq[r:r+h]), 1-s)
                tails[h] = max(tails[h], min(prefix, both))
    return F, exact, tails, costs


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    # Include start, checkpoint, horizon, ties and failures. Late times are
    # on the same centisecond grid as the two competition releases.
    rng = random.Random(407)
    times = [x*S for x in (1, 30, 45, 60, 61, 100, 200, 1600, 2500, 4999, 5000, 10000)]
    joint = single = interior = 0
    with tempfile.TemporaryDirectory() as tmp:
        compile_scans(tmp)
        for _ in range(800):
            raw = (rng.choices(times, k=4), rng.choices(times, k=4))
            q = domain(raw)
            if q is None:
                assert sum(raw[0]) == sum(raw[1])
                continue
            b, R, F, pa, pb, sites = q
            assert sum(raw[b]) < sum(raw[1-b])
            cols = (raw[1-b], raw[b])
            f, exact, tails, costs = direct(cols)
            assert F == f and max(F, R) == exact[0]
            if R > ONE and (pa > ONE) != (pb > ONE):
                s = int(pa > ONE)
                assert one_win(cols, s, bool(s), ONE) == costs[s]
                single += 1
            if R <= F:
                continue
            joint += 1
            records = caps(cols, sites, F, R)
            for h in range(len(exact)):
                if h >= len(records):
                    assert exact[h] == tails[h] == F
                else:
                    _, count, overlap, basic, path, opt, t = records[h]
                    assert F <= basic <= path <= exact[h] <= overlap <= count
                    assert opt == exact[h] and t == tails[h]
                    interior += int(F < opt < R)
    assert min(joint, single, interior) > 0
    print("PASS 800 synthetic logs,", joint, "joint domains,", interior,
          "interior exact thresholds,", single, "single-public checks")


if __name__ == "__main__":
    main()
