import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from certrank import (  # noqa: E402
    UNDECIDED,
    certify,
    certify_under_noise,
    crossing_archive,
    predict,
    random_archive,
    run,
)
from certrank.cover import items_of  # noqa: E402
from certrank.audit import audit_counts  # noqa: E402
import numpy as np  # noqa: E402


class TestNoise(unittest.TestCase):
    def test_large_noise_forces_abstain(self):
        arc = crossing_archive()
        self.assertNotEqual(certify(arc).kind, UNDECIDED)
        self.assertEqual(certify_under_noise(arc, 100.0).kind, UNDECIDED)

    def test_small_noise_keeps_decision(self):
        arc = crossing_archive()
        self.assertEqual(certify_under_noise(arc, 1e-3).kind, certify(arc).kind)

    def test_negative_noise_rejected(self):
        arc = crossing_archive()
        with self.assertRaises(ValueError):
            certify_under_noise(arc, -1.0)


class TestPredict(unittest.TestCase):
    def test_table_and_policy(self):
        train = []
        for seed in range(6):
            arc, tA, tB = random_archive(n=8, seed=100 + seed)
            train.append((arc, tA, tB))
        table = predict.value_table(train)
        self.assertTrue(table)
        self.assertTrue(all(v >= 0 for v in table.values()))

        arc, tA, tB = random_archive(n=8, seed=1)
        res = run(predict.make_policy(table), arc, tA, tB, seed=1)
        self.assertGreater(res.cost, 0)
        self.assertLessEqual(res.cost, len(arc.censored()))

    def test_policy_prefers_unrevealed(self):
        train = []
        for seed in range(4):
            a, x, y = random_archive(n=6, seed=200 + seed)
            train.append((a, x, y))
        table = predict.value_table(train)
        pol = predict.make_policy(table)
        arc, _, _ = random_archive(n=6, seed=7)
        item = pol(arc, items_of(arc))
        self.assertIsNotNone(item)
        self.assertIn((item.i, item.solver), set(arc.censored()))


class TestAudit(unittest.TestCase):
    def test_endpoint_miss_detected(self):
        arc = crossing_archive()
        tA = np.array([1.0] * 5 + [30.0] * 5)
        tB = np.array([2.0] * 5 + [20.0] * 5)
        c = audit_counts([(arc, tA, tB)])
        self.assertEqual(c["truth_reversal"], 1)
        self.assertEqual(c["endpoint_miss"], 1)
        self.assertEqual(c["surface_win"], 0)


if __name__ == "__main__":
    unittest.main()
