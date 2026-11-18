"""Compute the worst-case CCE and a PoA upper bound for the pilot game.

Reads the payoff table written by ``project.run_pilot`` and, for each true-cost
case (quadratic and block), solves the linear program

    maximise   sum_p sigma(p) * cost(p)
    subject to sum_p sigma(p) * [profit_i(b, p_-i) - profit_i(p)] <= 0
                   for every generator i and every grid bid b,
               sum_p sigma(p) = 1,  sigma >= 0.

It also computes the PoA upper bound of Lemma 2 in the course algorithm notes,
restricted to the finite grid and to a single reference profile r (no scaling):

    minimise   rho
    subject to cost(p) + nu * Delta(p) <= rho * optimum   for every profile p,
               rho >= 1,  nu >= 0,

where Delta(p) = sum_i [profit_i(p) - profit_i(r_i, p_-i)] is the sum of loss
changes when every generator alone switches to its reference bid. For any CCE
the expected Delta is non-negative, so the expected cost is at most rho times
the optimum. The reference is the cheapest profile on the grid.

Every returned distribution is re-checked against the CCE inequalities with an
independent pure-Python computation. Pure Nash equilibria are enumerated as a
cross-check: every pure Nash equilibrium is a CCE, so the worst CCE cost must be
at least the worst pure Nash cost.
"""

import argparse
import csv
import hashlib
import json
import subprocess
from dataclasses import dataclass
from math import fsum
from pathlib import Path
from time import perf_counter

import numpy as np
import scipy
from scipy.optimize import linprog

from project.run_pilot import ROOT, load_config


CASES = ("quadratic", "block")
SOURCE_FILES = ("project/model.py", "project/run_pilot.py", "project/run_cce.py")
SOLVER_OPTIONS = {
    "primal_feasibility_tolerance": 1e-9,
    "dual_feasibility_tolerance": 1e-9,
}
SUPPORT_THRESHOLD = 1e-9


@dataclass(frozen=True)
class FiniteGame:
    """A finite normal-form game with a social cost per action profile.

    ``profiles[p]`` is a tuple of action indices, one per player.
    ``profits[p][i]`` is player i's payoff and ``costs[p]`` the social cost.
    """

    action_counts: tuple[int, ...]
    profiles: tuple[tuple[int, ...], ...]
    costs: tuple[float, ...]
    profits: tuple[tuple[float, ...], ...]

    def __post_init__(self) -> None:
        if not (len(self.profiles) == len(self.costs) == len(self.profits)):
            raise ValueError("profiles, costs and profits must have equal length")
        if len(set(self.profiles)) != len(self.profiles):
            raise ValueError("duplicate action profile")
        expected = 1
        for count in self.action_counts:
            expected *= count
        if len(self.profiles) != expected:
            raise ValueError("the game must list every action profile exactly once")

    def index(self) -> dict[tuple[int, ...], int]:
        return {profile: p for p, profile in enumerate(self.profiles)}

    def deviation_gain(self, p: int, player: int, action: int, lookup) -> float:
        """Profit change for ``player`` switching alone to ``action`` at profile p."""
        deviated = list(self.profiles[p])
        deviated[player] = action
        q = lookup[tuple(deviated)]
        return self.profits[q][player] - self.profits[p][player]


def solve_worst_cce(game: FiniteGame) -> np.ndarray:
    """Return a CCE distribution that maximises expected social cost."""
    lookup = game.index()
    rows = []
    for player, count in enumerate(game.action_counts):
        for action in range(count):
            rows.append(
                [
                    game.deviation_gain(p, player, action, lookup)
                    for p in range(len(game.profiles))
                ]
            )
    result = linprog(
        c=-np.asarray(game.costs),
        A_ub=np.asarray(rows),
        b_ub=np.zeros(len(rows)),
        A_eq=np.ones((1, len(game.profiles))),
        b_eq=[1.0],
        bounds=(0, None),
        method="highs",
        options=SOLVER_OPTIONS,
    )
    if result.status != 0:
        raise ValueError(f"worst-CCE LP failed: {result.message}")
    return result.x


def solve_reference_bound(game: FiniteGame, reference: tuple[int, ...], optimum: float):
    """Return (rho, nu): the Lemma 2 PoA bound for one reference profile."""
    lookup = game.index()
    delta = [
        -fsum(game.deviation_gain(p, i, reference[i], lookup) for i in range(len(reference)))
        for p in range(len(game.profiles))
    ]
    count = len(game.profiles)
    result = linprog(
        c=[1.0, 0.0],
        A_ub=np.column_stack([-optimum * np.ones(count), delta]),
        b_ub=-np.asarray(game.costs),
        bounds=[(1, None), (0, None)],
        method="highs",
        options=SOLVER_OPTIONS,
    )
    if result.status != 0:
        raise ValueError(f"bound LP failed: {result.message}")
    rho, nu = (float(v) for v in result.x)
    # Independent check of every constraint.
    excess = max(c + nu * d - rho * optimum for c, d in zip(game.costs, delta))
    return rho, nu, excess


def cce_violation(game: FiniteGame, sigma) -> float:
    """Largest expected gain from any fixed deviation (<= 0 means a CCE)."""
    lookup = game.index()
    worst = -float("inf")
    for player, count in enumerate(game.action_counts):
        for action in range(count):
            gain = fsum(
                weight * game.deviation_gain(p, player, action, lookup)
                for p, weight in enumerate(sigma)
            )
            worst = max(worst, gain)
    return worst


def pure_nash(game: FiniteGame, tolerance: float) -> list[int]:
    """Indices of profiles where no player gains more than ``tolerance`` by deviating."""
    lookup = game.index()
    return [
        p
        for p in range(len(game.profiles))
        if all(
            game.deviation_gain(p, player, action, lookup) <= tolerance
            for player, count in enumerate(game.action_counts)
            for action in range(count)
        )
    ]


def load_games(payoffs_path: Path, bid_values: tuple[float, ...], players: int):
    with payoffs_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    position = {value: k for k, value in enumerate(bid_values)}
    profiles = tuple(
        tuple(position[float(row[f"bid_{i}_eur_per_mwh2"])] for i in range(1, players + 1))
        for row in rows
    )
    games = {
        kind: FiniteGame(
            action_counts=(len(bid_values),) * players,
            profiles=profiles,
            costs=tuple(float(row[f"{kind}_cost_eur"]) for row in rows),
            profits=tuple(
                tuple(float(row[f"{kind}_profit_{i}_eur"]) for i in range(1, players + 1))
                for row in rows
            ),
        )
        for kind in CASES
    }
    return rows, games


def _profile_record(row: dict, players: int, cost: float, optimum: float) -> dict:
    return {
        "profile_id": int(row["profile_id"]),
        "bids_eur_per_mwh2": [float(row[f"bid_{i}_eur_per_mwh2"]) for i in range(1, players + 1)],
        "price_eur_per_mwh": float(row["price_eur_per_mwh"]),
        "cost_eur": cost,
        "cost_ratio": cost / optimum,
    }


def _source_hashes() -> dict[str, str]:
    return {
        path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in SOURCE_FILES
    }


def run_cce(config_path: Path, results_dir: Path) -> dict:
    timer = perf_counter()
    config = load_config(config_path)
    players = len(config.generators)
    payoffs_path = results_dir / "payoffs.csv"
    benchmarks = json.loads((results_dir / "benchmarks.json").read_text(encoding="utf-8"))
    rows, games = load_games(payoffs_path, config.bid_coefficients, players)
    tolerance = config.cost_tolerance_eur

    cases = {}
    for kind, game in games.items():
        optimum = benchmarks["cases"][kind]["physical_optimum"]["total_cost_eur"]
        attainability = benchmarks["cases"][kind]["attainability_ratio"]
        sigma = solve_worst_cce(game)

        # Independent checks on the returned distribution.
        if min(sigma) < -SUPPORT_THRESHOLD:
            raise ValueError(f"{kind}: negative probability {min(sigma)}")
        mass_error = abs(fsum(sigma) - 1.0)
        if mass_error > 1e-9:
            raise ValueError(f"{kind}: probabilities sum to {fsum(sigma)}")
        violation = cce_violation(game, sigma)
        if violation > tolerance:
            raise ValueError(f"{kind}: CCE constraint violated by {violation} EUR")
        worst_cost = fsum(w * c for w, c in zip(sigma, game.costs))
        ratio = worst_cost / optimum

        nash = pure_nash(game, tolerance)
        nash_records = [
            _profile_record(rows[p], players, game.costs[p], optimum) for p in nash
        ]
        worst_nash_ratio = max((r["cost_ratio"] for r in nash_records), default=None)
        if ratio < attainability - tolerance / optimum:
            raise ValueError(f"{kind}: worst CCE below the grid-attainable cost")
        if worst_nash_ratio is not None and ratio < worst_nash_ratio - tolerance / optimum:
            raise ValueError(f"{kind}: worst CCE below the worst pure Nash equilibrium")

        position = {value: k for k, value in enumerate(config.bid_coefficients)}
        reference_bids = benchmarks["cases"][kind]["grid_attainable"]["bids_eur_per_mwh2"]
        reference = tuple(position[b] for b in reference_bids)
        bound, nu, excess = solve_reference_bound(game, reference, optimum)
        if excess > tolerance:
            raise ValueError(f"{kind}: bound constraint violated by {excess} EUR")
        if bound < ratio - tolerance / optimum:
            raise ValueError(f"{kind}: PoA bound below the worst CCE")

        support = [
            {
                **_profile_record(rows[p], players, game.costs[p], optimum),
                "probability": float(weight),
            }
            for p, weight in enumerate(sigma)
            if weight > SUPPORT_THRESHOLD
        ]
        support.sort(key=lambda record: -record["probability"])
        cases[kind] = {
            "physical_optimum_eur": optimum,
            "grid_attainability_ratio": attainability,
            "worst_cce_cost_eur": worst_cost,
            "worst_cce_ratio": ratio,
            "worst_cce_support": support,
            "pure_nash_equilibria": nash_records,
            "worst_pure_nash_ratio": worst_nash_ratio,
            "poa_bound": {
                "reference_bids_eur_per_mwh2": reference_bids,
                "rho": bound,
                "nu": nu,
                "max_constraint_excess_eur": excess,
            },
            "diagnostics": {
                "max_cce_deviation_gain_eur": violation,
                "probability_mass_error": mass_error,
                "min_probability": float(min(sigma)),
            },
        }

    revision = subprocess.run(
        ["git", "-C", str(ROOT), "log", "-1", "--format=%H", "--", *SOURCE_FILES],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    output = {
        "scope": "exact_worst_cce_and_reference_bound_on_finite_bid_grid",
        "cases": cases,
        "settings": {
            "solver": "scipy.optimize.linprog (HiGHS)",
            "scipy_version": scipy.__version__,
            "solver_options": SOLVER_OPTIONS,
            "cce_check_tolerance_eur": tolerance,
            "nash_check_tolerance_eur": tolerance,
            "support_threshold": SUPPORT_THRESHOLD,
            "deviation_constraints_per_case": players * len(config.bid_coefficients),
            "profile_count": len(rows),
        },
        "provenance": {
            "payoffs_sha256": hashlib.sha256(payoffs_path.read_bytes()).hexdigest(),
            "configuration_sha256": hashlib.sha256(config.source_bytes).hexdigest(),
            "code_revision": revision,
            "source_sha256": _source_hashes(),
        },
    }
    (results_dir / "cce.json").write_text(
        json.dumps(output, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    elapsed = perf_counter() - timer
    print(f"Solved worst-CCE LPs in {elapsed:.3f}s: {results_dir / 'cce.json'}")
    for kind, case in cases.items():
        nash = case["worst_pure_nash_ratio"]
        print(
            f"{kind}: grid={case['grid_attainability_ratio']:.6f}, "
            f"worst pure Nash={nash:.6f}, worst CCE={case['worst_cce_ratio']:.6f}, "
            f"bound={case['poa_bound']['rho']:.6f} "
            f"(max deviation gain {case['diagnostics']['max_cce_deviation_gain_eur']:.2e} EUR)"
        )
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "project/pilot.json")
    parser.add_argument("--results-dir", type=Path, default=ROOT / "project/results")
    args = parser.parse_args()
    try:
        run_cce(args.config, args.results_dir)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
