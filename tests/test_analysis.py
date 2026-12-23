import unittest

import numpy as np
import pandas as pd

from src.evaluate import adjusted, estimate, evaluate
from src.train import FEATURES


class Experiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = pd.read_csv("outputs/cells.csv")
        cls.a = pd.read_csv("outputs/adjusted_cells.csv")
        cls.p = pd.read_csv("outputs/policies.csv")
        cls.raw = pd.read_csv("outputs/experiment.csv")

    def test_release(self):
        self.assertEqual(self.raw.users.sum(), 13979592)
        self.assertEqual(self.raw.conversions.sum(), 40774)
        self.assertEqual(self.raw.visits.sum(), 656929)
        self.assertEqual(self.raw.query("arm==0").exposed.sum(), 0)

    def test_no_post_assignment_features(self):
        self.assertEqual(FEATURES, [f"f{i}" for i in range(12)])

    def test_rank_consistency(self):
        self.assertEqual(self.c.users.sum(), 5588314)
        joint = self.c.groupby(["uplift", "response"]).users.sum()
        pd.testing.assert_series_equal(
            joint, self.a.set_index(["uplift", "response"]).n, check_names=False
        )
        for key in ["uplift", "response"]:
            sizes = self.c.groupby(key).users.sum()
            self.assertEqual(len(sizes), 20)
            self.assertLessEqual(sizes.max() - sizes.min(), 1)
        self.assertLessEqual(self.a.clipped.sum(), self.a.n.sum())
        self.assertTrue((self.a.squares * self.a.n + 1e-7 >= self.a.total**2).all())

    def test_estimator_example(self):
        counts = pd.DataFrame(
            {
                "uplift": [1, 1],
                "users": [100, 100],
                "arm": [1, 0],
                "conversions": [20, 10],
            }
        )
        stats, _ = estimate(counts, "conversions", 4, "uplift")
        self.assertAlmostEqual(stats["incremental"], 2000.0)

    def test_reproduce(self):
        simple = evaluate(self.c)
        computed = pd.concat([simple, adjusted(self.a, simple)], ignore_index=True)
        self.assertEqual(len(computed), 180)
        pd.testing.assert_frame_equal(computed, self.p, atol=1e-7, check_dtype=False)

    def test_invalid_counts(self):
        with self.assertRaises(ValueError):
            evaluate(self.c.assign(conversions=self.c.users + 1))

    def test_full_coverage_equivalence(self):
        all_users = self.p.query("reach==100")
        self.assertTrue(np.allclose(all_users.vs_random, 0))
        self.assertTrue(np.allclose(all_users.vs_response_high, 0))

    def test_intervals(self):
        for key in ["estimate", "vs_random", "vs_response"]:
            self.assertTrue((self.p[key + "_low"] <= self.p[key]).all())
            self.assertTrue((self.p[key + "_high"] >= self.p[key]).all())
        row = self.p.query(
            "metric=='adjusted' and policy=='uplift' and reach==20"
        ).iloc[0]
        self.assertAlmostEqual(row.vs_response, -16.401364, places=3)
        self.assertLess(row.vs_response_high, 0)
