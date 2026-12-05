import unittest

import numpy as np

from project.continuous import Market, clear, empirical_poa, log_grid, poa_bound
from project.model import Generator, clear_market

PILOT = (0.02, 0.04, 0.06)


class ClearingTests(unittest.TestCase):
    def test_vectorised_clearing_matches_scalar_model(self):
        rng = np.random.default_rng(0)
        bids = np.exp(rng.uniform(np.log(1e-3), np.log(0.6), (300, 3)))
        q, price = clear(bids)
        for row, qq, p in zip(bids, q, price):
            ref = clear_market(list(row), [700.0] * 3, 1148.4)
            self.assertAlmostEqual(ref.price_eur_per_mwh, p, places=9)
            np.testing.assert_allclose(ref.quantities_mwh, qq, atol=1e-8)

    def test_block_costs_match_scalar_model(self):
        m = Market(PILOT, "block")
        rng = np.random.default_rng(1)
        q = rng.uniform(0, 700, (200, 3))
        generators = [Generator(a, 700.0, 3) for a in PILOT]
        expected = [[g.block_cost(x) for g, x in zip(generators, row)] for row in q]
        np.testing.assert_allclose(m.costs(q), expected, atol=1e-9)


class BenchmarkTests(unittest.TestCase):
    def test_optima_and_honest_bids(self):
        quad, block = Market(PILOT, "quadratic"), Market(PILOT, "block")
        self.assertAlmostEqual(quad.c_star, 7193.58, places=1)
        self.assertAlmostEqual(block.c_star, 7409.11, places=1)
        self.assertAlmostEqual(quad.ratio(quad.coeff), 1.0, places=12)
        self.assertAlmostEqual(block.ratio(block.coeff), 1.0406, places=4)

    def test_optimal_bids_reproduce_block_optimum(self):
        block = Market(PILOT, "block")
        q, _ = clear(block.optimal_bids()[None, :])
        np.testing.assert_allclose(q[0], block.q_opt, atol=1e-8)
        self.assertAlmostEqual(block.ratio(block.optimal_bids()), 1.0, places=12)

    def test_grid_is_shared_and_inside_bid_space(self):
        quad, block = Market(PILOT, "quadratic"), Market(PILOT, "block")
        np.testing.assert_array_equal(log_grid(quad, 3), log_grid(block, 3))
        grid = log_grid(block, 3)
        self.assertGreaterEqual(grid.min(), block.bid_min)
        self.assertLessEqual(grid.max(), block.bid_max)

    def test_grid_always_contains_both_ends_of_the_bid_interval(self):
        # Regression: 10 * 0.056 = 0.5599999999999999 once lost the cap bid to rounding.
        rng = np.random.default_rng(3)
        markets = [(0.024, 0.04, 0.056)] + [tuple(a) for a in rng.uniform(0.01, 0.07, (200, 3))]
        for a in markets:
            for kind in ("quadratic", "block"):
                m = Market(a, kind)
                grid = log_grid(m, 4)
                self.assertEqual(grid[0], m.bid_min)
                self.assertEqual(grid[-1], m.bid_max)
                self.assertGreaterEqual(len(grid), 17)
                self.assertTrue(np.all(np.diff(grid) > 0))


class EquilibriumTests(unittest.TestCase):
    def test_empirical_support_is_a_continuous_cce(self):
        m = Market(PILOT, "block")
        result = empirical_poa(m, k=2)
        bids = np.array([s["bids"] for s in result["support"]])
        weights = np.array([s["probability"] for s in result["support"]])
        weights /= weights.sum()
        _, profits = m.outcome(bids)
        for i in range(3):
            for b in np.geomspace(m.bid_min, m.bid_max, 500):
                moved = bids.copy()
                moved[:, i] = b
                gain = (m.outcome(moved)[1][:, i] - profits[:, i]) @ weights
                self.assertLessEqual(gain, 1e-6 * m.c_star)

    def test_bound_dominates_empirical_estimate(self):
        for kind in ("quadratic", "block"):
            m = Market(PILOT, kind)
            bound = poa_bound(m, m.coeff, points=40, check_points=50, check_random=20_000)
            estimate = empirical_poa(m, k=2)
            self.assertGreaterEqual(bound["bound"], estimate["ratio"], kind)
            self.assertLessEqual(bound["max_violation_found_eur"], bound["eps_eur"] + 1e-9)


if __name__ == "__main__":
    unittest.main()
