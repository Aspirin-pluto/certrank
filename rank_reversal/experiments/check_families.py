"""Check Theorems 2(ii) and 7 directly on synthetic PAR-2 logs, in integer ticks."""

from itertools import product


def check(n, c, H, fixed, groups, expected, expected_tails):
    # Solver 0 wins early, solver 1 at H. Each tuple is (solver, time, count).
    # Unlisted runs fail. A group contains identical late runs of one solver.
    sites = sorted({c, c + 1, H, *(t for _, t, _ in groups)})
    m = sum(b for _, _, b in groups)
    sizes = tuple(b for _, _, b in groups)
    for s in range(2):
        assert sum(b for i, _, b in fixed + groups if s == i) <= n

    def rows(s):
        # For a win by s, hidden s times move to H and the others to c+1.
        # At z^- a solve at z still pays 2z. Costs are affine between events.
        for z in sites:
            for left in ([True, False] if z > c else [False]):
                def gain(t):
                    return 2*z - t if t < z or (t == z and not left) else 0
                # Both solvers start at cost 2zn, so only solve gains matter.
                full = sum((1 if i == s else -1)*b*gain(t)
                           for i, t, b in fixed + groups)
                loss = tuple(gain(t) - gain(H) if i == s else gain(c + 1) - gain(t)
                             for i, t, _ in groups)
                yield full - n, loss  # strict one-second mean margin

    free = [list(rows(s)) for s in range(2)]
    horizon = [free[0][:-1], free[1][-1:]]  # retain H^- in the first list

    def wins(rows, hidden):
        return any(slack > sum(x*y for x, y in zip(loss, hidden))
                   for slack, loss in rows)

    def tails(allowed, s):
        # Disclose the other solver fully. Reveal s from the front for its
        # win, then from the back for the other win, trying both choices of s.
        order = sorted((t, j) for j, (i, t, b) in enumerate(groups)
                       if i == s for _ in range(b))
        h = [b if i == s else 0 for i, _, b in groups]
        for k in (s, 1-s):
            while not wins(allowed[k], h):
                _, j = order.pop(0 if k == s else -1)
                h[j] -= 1
        return m - sum(h)

    best = [m+1, m+1]
    for w in free:
        assert not wins(w, sizes)  # neither win is public
    # Enumerating every group count covers every list up to equal-time ties.
    cases = 0
    for h in product(*(range(b+1) for b in sizes)):
        cases += 1
        first = wins(horizon[0], h)
        last = wins(horizon[1], h)
        k = m - sum(h)
        if first and last:
            best[1] = min(best[1], k)
        if (first or wins(free[0][-1:], h)) and (last or wins(free[1][:-1], h)):
            best[0] = min(best[0], k)
    kt = [min(tails(w, s) for s in range(2)) for w in (free, horizon)]
    assert best == expected, (n, best, expected)
    assert kt == expected_tails, (n, kt, expected_tails)
    return cases


def main():
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    count = 0
    for m in range(4, 21, 2):
        n, c = 2*m+3, 6*m+10
        H = c + 2*m*m + 4*m + 3
        count += check(n, c, H, [(0, 4, m+2), (1, c, n)],
                       [(0, c+2, m-1), (0, H-1, 1)], [2, m], [2, m])
    print(f"Theorem 2(ii): Free = 2, Horizon = m ({count} grouped lists)")
    count = 0
    for r in range(1, 10, 2):
        # Swap the theorem's solver names to put the earlier winner first.
        count += check(15*r-1, 3, 15, [],
                       [(0, 10, 11*r), (1, 11, 11*r), (1, 14, 3*r)],
                       [18*r+1]*2, [25*r - (13*r)//2]*2)
    print(f"Theorem 7: Tails excess = (r-1)/2 in both models ({count} grouped lists)")


if __name__ == "__main__":
    main()
