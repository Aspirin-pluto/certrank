import unittest

import numpy as np

from certrank import (
    REVERSAL,
    UNDECIDED,
    WIN_A,
    case5_archive,
    certify,
    complete_to_archive,
    crossing_archive,
    four_instance_checks,
    k_star_at,
    k_star_bruteforce,
    k_star_chain,
    k_star_reversal,
    k_star_reversal_lb,
    k_star_reversal_ub_union,
    k_star_side_l_items,
    k_star_side_u_items,
    random_archive,
    run,
    policy_adaptive,
    policy_hardness,
    policy_random,
    policy_round_robin,
    policy_subsample_replay,
    policy_widest,
    total_diff,
)
from certrank.cover import items_of, k_star_reversal_bruteforce
from certrank.archive import from_complete
from certrank.certify import truth_decision


class TestCounterexample(unittest.TestCase):
    def test_four_instance_diffs(self):
        d = four_instance_checks()
        self.assertEqual(d[5.0], 2.0)
        self.assertEqual(d[14.0], -1.0)
        self.assertEqual(d[20.0], 1.0)

    def test_two_endpoints_miss_the_dip(self):
        # 只看 5 与 20 都判 A 胜，但 14 处已经反转
        self.assertGreater(total_diff([14, 1, 1, 17], [19, 11, 1, 3], 5.0), 0)
        self.assertLess(total_diff([14, 1, 1, 17], [19, 11, 1, 3], 14.0), 0)
        self.assertGreater(total_diff([14, 1, 1, 17], [19, 11, 1, 3], 20.0), 0)


class TestCertify(unittest.TestCase):
    def test_full_archive_a_wins(self):
        tA = np.array([1.0, 2.0, 3.0, 4.0])
        tB = np.array([2.0, 3.0, 4.0, 5.0])
        # 部署区间要落在平局区之上：预算低于最小用时处，双方都被截到同一值，D 恒为 0
        dec = certify(complete_to_archive(tA, tB, 1.5, 6.0))
        self.assertEqual(dec.kind, WIN_A)
        self.assertGreater(dec.min_l, 0)

    def test_crossing_is_reversal(self):
        dec = certify(crossing_archive())
        self.assertEqual(dec.kind, REVERSAL)
        self.assertGreater(dec.max_l, 0)
        self.assertLess(dec.min_u, 0)

    def test_fully_censored_is_undecided(self):
        from certrank import Archive
        arc = Archive(np.array([5.0, 5.0]), np.array([100.0, 100.0]),
                      np.array([5.0, 5.0]), np.array([100.0, 100.0]), 5.0, 100.0)
        self.assertEqual(certify(arc).kind, UNDECIDED)

    def test_envelope_contains_truth(self):
        tA = np.array([6.0, 14.0, 4.0, 9.0])
        tB = np.array([9.0, 19.0, 17.0, 18.0])
        arc = complete_to_archive(tA, tB, 5.0, 20.0)
        from certrank.certify import d_lower, d_upper
        for h in arc.fold_points():
            self.assertLessEqual(d_lower(arc, h), d_upper(arc, h) + 1e-12)

    def test_fold_points_stay_inside_domain(self):
        # 验证报告反例：a=1.0000000004 时 round(...,9) 会把部署下端变成域外的 1.0，
        # 使 L/U 在域外求值（L(1)=0），把严格全胜误判成未决。
        tA = np.array([1.0])
        tB = np.array([2.0])
        arc = from_complete(tA, tB, np.array([1e9]), np.array([1e9]), 1.0000000004, 3.0)
        self.assertTrue((arc.fold_points() >= arc.a - 1e-15).all())
        self.assertTrue((arc.fold_points() <= arc.H + 1e-15).all())
        self.assertEqual(certify(arc).kind, WIN_A)


class TestCover(unittest.TestCase):
    def test_chain_equals_bruteforce(self):
        for seed in range(8):
            arc, tA, tB = random_archive(n=4, seed=seed)
            a = k_star_chain(arc, tA, tB)
            b = k_star_bruteforce(arc, tA, tB)
            self.assertEqual(a, b, msg=f"seed={seed} chain={a} brute={b}")

    def test_case5_single_leq_two_joint_leq_three(self):
        arc = case5_archive()
        tA = np.array([6.0, 14.0, 4.0, 9.0])
        tB = np.array([9.0, 19.0, 17.0, 18.0])
        k5 = k_star_at(arc, tA, tB, 5.0)
        k20 = k_star_at(arc, tA, tB, 20.0)
        kj = k_star_chain(arc, tA, tB)
        self.assertLessEqual(k5, 2)
        self.assertLessEqual(k20, 2)
        # 审计 §4 的手算结果：单点至多 2，联合最少 3（2 条时最高预算点上余量恰好为 0，不算严格胜出）
        self.assertEqual(kj, 3)
        self.assertGreaterEqual(kj, max(k5, k20))

    def test_revealing_everything_decides(self):
        arc, tA, tB = random_archive(n=3, seed=11)
        cur = arc
        for (i, s) in arc.censored():
            cur = cur.reveal(i, s, min(float((tA if s == "A" else tB)[i]), arc.H))
        self.assertEqual(len(items_of(cur)), 0)
        self.assertEqual(certify(cur).kind, certify(complete_to_archive(tA, tB, arc.a, arc.H)).kind)


class TestPolicies(unittest.TestCase):
    def test_run_terminates(self):
        arc, tA, tB = random_archive(n=6, seed=3)
        for pol in (policy_random, policy_widest):
            res = run(pol, arc, tA, tB, seed=1)
            self.assertIsNotNone(res.decision)
            self.assertLessEqual(res.cost, 2 * arc.n + 2)


class TestBaselines(unittest.TestCase):
    def _reversal_archive(self):
        tA = np.array([1, 1, 1, 1, 30, 30, 30, 30], float)
        tB = np.array([2, 2, 2, 2, 20, 20, 20, 20], float)
        r = np.random.default_rng(0)
        capsA = r.choice([0.5, 1.5, 10.0, 25.0, 35.0], size=8)
        capsB = r.choice([0.5, 1.5, 10.0, 25.0, 35.0], size=8)
        arc = from_complete(tA, tB, capsA, capsB, 1.0, 40.0)
        return arc, tA, tB

    def test_round_robin_terminates_and_decides(self):
        arc, tA, tB = self._reversal_archive()
        res = run(policy_round_robin(), arc, tA, tB, seed=1)
        self.assertIsNotNone(res.decision)
        self.assertLessEqual(res.cost, len(items_of(arc)) + 2)

    def test_subsample_replay_may_abstain_without_error(self):
        arc, tA, tB = self._reversal_archive()
        res = run(policy_subsample_replay(0.5), arc, tA, tB, seed=1)
        # 子集外缺决定性记录时弃权（undecided），但不得报错、不得超预算
        self.assertIsNotNone(res.decision)
        self.assertLessEqual(res.cost, len(items_of(arc)) + 2)

    def test_hardness_easy_picks_easiest_first(self):
        arc, tA, tB = self._reversal_archive()
        hardness = np.linspace(1.0, 0.0, arc.n)  # 第 0 例最易（值 1.0）
        pol = policy_hardness(hardness, "easy")
        its = items_of(arc)
        self.assertEqual(pol(arc, its, np.random.default_rng(1), tA, tB).i, 0)

    def test_hardness_hard_picks_hardest_first(self):
        arc, tA, tB = self._reversal_archive()
        hardness = np.linspace(1.0, 0.0, arc.n)  # 第 0 例最易 → hard 优先选最难（末例）
        pol = policy_hardness(hardness, "hard")
        its = items_of(arc)
        self.assertEqual(pol(arc, its, np.random.default_rng(1), tA, tB).i, arc.n - 1)

    def test_adaptive_decides_and_zero_error(self):
        arc, tA, tB = self._reversal_archive()
        hardness = np.linspace(1.0, 0.0, arc.n)
        res = run(policy_adaptive(hardness), arc, tA, tB, seed=1)
        self.assertIsNotNone(res.decision)
        self.assertTrue(res.correct)
        self.assertLessEqual(res.cost, len(items_of(arc)) + 2)


class TestReversalLowerBound(unittest.TestCase):
    def test_lb_leq_brute_leq_greedy(self):
        # 干净反转构造：前 4 例 A 快（低限时被截）、后 4 例 B 快（高限时被截）
        tA = np.array([1, 1, 1, 1, 30, 30, 30, 30], float)
        tB = np.array([2, 2, 2, 2, 20, 20, 20, 20], float)
        tested = 0
        for seed in range(40):
            r = np.random.default_rng(seed)
            capsA = r.choice([0.5, 1.5, 10.0, 25.0, 35.0], size=8)
            capsB = r.choice([0.5, 1.5, 10.0, 25.0, 35.0], size=8)
            arc = from_complete(tA, tB, capsA, capsB, 1.0, 40.0)
            if truth_decision(tA, tB, 1.0, 40.0).kind != REVERSAL:
                continue
            lb = k_star_reversal_lb(arc, tA, tB)
            brute = k_star_reversal_bruteforce(arc, tA, tB)
            greedy = k_star_reversal(arc, tA, tB)
            if lb is None or brute is None or greedy is None:
                continue
            tested += 1
            self.assertLessEqual(lb, brute, msg=f"seed={seed} lb={lb} brute={brute}")
            self.assertLessEqual(brute, greedy, msg=f"seed={seed} brute={brute} greedy={greedy}")
        self.assertGreater(tested, 0)

    def test_union_upper_bound_tight_and_feasible(self):
        # 并集上界：下界 <= 精确 <= 并集，且并集揭示后确实认证反转
        tA = np.array([1, 1, 1, 1, 30, 30, 30, 30], float)
        tB = np.array([2, 2, 2, 2, 20, 20, 20, 20], float)
        tested = 0
        for seed in range(40):
            r = np.random.default_rng(seed)
            capsA = r.choice([0.5, 1.5, 10.0, 25.0, 35.0], size=8)
            capsB = r.choice([0.5, 1.5, 10.0, 25.0, 35.0], size=8)
            arc = from_complete(tA, tB, capsA, capsB, 1.0, 40.0)
            if truth_decision(tA, tB, 1.0, 40.0).kind != REVERSAL:
                continue
            lb = k_star_reversal_lb(arc, tA, tB)
            brute = k_star_reversal_bruteforce(arc, tA, tB)
            union = k_star_reversal_ub_union(arc, tA, tB)
            if lb is None or brute is None or union is None:
                continue
            tested += 1
            self.assertLessEqual(lb, brute, msg=f"seed={seed} lb={lb} brute={brute}")
            self.assertLessEqual(brute, union, msg=f"seed={seed} brute={brute} union={union}")
            # 可行性：揭示并集后判定应为反转
            cur = arc.copy()
            sL = k_star_side_l_items(arc, tA, tB)
            sU = k_star_side_u_items(arc, tA, tB)
            seen = set()
            for it in list(sL) + list(sU):
                if it.key() in seen:
                    continue
                seen.add(it.key())
                t = min(float((tA if it.solver == "A" else tB)[it.i]), arc.H)
                cur = cur.reveal(it.i, it.solver, t)
            from certrank.certify import certify
            self.assertEqual(certify(cur, 1e-9).kind, REVERSAL, msg=f"seed={seed}")
        self.assertGreater(tested, 0)


if __name__ == "__main__":
    unittest.main()
