import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from itertools import product
from pathlib import Path

from project.run_cce import (
    FiniteGame,
    cce_violation,
    pure_nash,
    run_cce,
    solve_reference_bound,
    solve_worst_cce,
)
from project.run_pilot import run_pilot


CONFIG = Path(__file__).resolve().parents[1] / "pilot.json"


def prisoners_dilemma() -> FiniteGame:
    # Actions: 0 = cooperate, 1 = defect. Defecting strictly dominates.
    payoff = {(0, 0): (3, 3), (0, 1): (0, 5), (1, 0): (5, 0), (1, 1): (1, 1)}
    cost = {(0, 0): 1.0, (0, 1): 2.0, (1, 0): 2.0, (1, 1): 4.0}
    profiles = tuple(product(range(2), repeat=2))
    return FiniteGame(
        action_counts=(2, 2),
        profiles=profiles,
        costs=tuple(cost[p] for p in profiles),
        profits=tuple(tuple(float(v) for v in payoff[p]) for p in profiles),
    )


class FiniteGameTests(unittest.TestCase):
    def test_dominant_strategy_game_has_unique_cce(self):
        game = prisoners_dilemma()
        sigma = solve_worst_cce(game)
        defect_both = game.profiles.index((1, 1))
        self.assertAlmostEqual(sigma[defect_both], 1.0, places=9)
        self.assertLessEqual(cce_violation(game, sigma), 1e-9)
        self.assertEqual(pure_nash(game, 1e-9), [defect_both])

    def test_non_equilibrium_distribution_is_detected(self):
        game = prisoners_dilemma()
        cooperate_both = [1.0 if p == (0, 0) else 0.0 for p in game.profiles]
        self.assertAlmostEqual(cce_violation(game, cooperate_both), 2.0)

    def test_incomplete_game_is_rejected(self):
        with self.assertRaises(ValueError):
            FiniteGame((2, 2), ((0, 0), (0, 1), (1, 0)), (1.0,) * 3, ((0.0, 0.0),) * 3)


class ReferenceBoundTests(unittest.TestCase):
    def test_bound_dominates_every_cce_in_small_game(self):
        game = prisoners_dilemma()
        # Optimum 1.0 at (cooperate, cooperate); the only CCE costs 4.0.
        rho, nu, excess = solve_reference_bound(game, (0, 0), 1.0)
        self.assertLessEqual(excess, 1e-9)
        self.assertGreaterEqual(rho, 4.0 - 1e-9)


class PilotCceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as temporary, redirect_stdout(io.StringIO()):
            results = Path(temporary)
            run_pilot(CONFIG, results)
            run_cce(CONFIG, results)
            cls.output = json.loads((results / "cce.json").read_text())

    def test_worst_cce_is_a_valid_distribution_and_cce(self):
        for case in self.output["cases"].values():
            mass = sum(record["probability"] for record in case["worst_cce_support"])
            self.assertAlmostEqual(mass, 1.0, delta=1e-8)
            self.assertLessEqual(case["diagnostics"]["max_cce_deviation_gain_eur"], 1e-6)
            expected = sum(
                record["probability"] * record["cost_eur"]
                for record in case["worst_cce_support"]
            )
            self.assertAlmostEqual(expected, case["worst_cce_cost_eur"], delta=1e-4)

    def test_inefficiency_chain(self):
        for case in self.output["cases"].values():
            self.assertGreaterEqual(case["grid_attainability_ratio"], 1.0 - 1e-12)
            self.assertGreaterEqual(case["worst_pure_nash_ratio"], case["grid_attainability_ratio"])
            self.assertGreaterEqual(case["worst_cce_ratio"], case["worst_pure_nash_ratio"] - 1e-9)

    def test_bound_is_valid_and_above_worst_cce(self):
        expected = {"quadratic": 2.4262, "block": 2.3857}
        for kind, case in self.output["cases"].items():
            bound = case["poa_bound"]
            self.assertLessEqual(bound["max_constraint_excess_eur"], 1e-6)
            self.assertGreaterEqual(bound["nu"], 0.0)
            self.assertGreaterEqual(bound["rho"], case["worst_cce_ratio"])
            self.assertAlmostEqual(bound["rho"], expected[kind], places=4)

    def test_pilot_pure_nash_equilibrium(self):
        for kind, case in self.output["cases"].items():
            bids = [record["bids_eur_per_mwh2"] for record in case["pure_nash_equilibria"]]
            self.assertEqual(bids, [[0.06, 0.08, 0.08]], kind)


if __name__ == "__main__":
    unittest.main()
