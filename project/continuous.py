"""Continuous-bid analysis of the quadratic-bid market game.

Bids are coefficients h_i in H = [bid_min, bid_max], with bid_max = 10 * max(a)
(supervisor-approved cap). Two numbers are computed per market and cost case:

* ``poa_bound``: the course's Algorithm 1 (cutting planes over H, golden-section
  search over the reference scale omega). For every fixed reference r in H and
  every CCE q, E_q[Delta_r] >= 0, so ``c(h) + nu * Delta_r(h) <= rho * c*`` for
  all h implies PoA <= rho. The separation step (max over the 3-D box) is a
  numerical search, not a certified global optimum; it is attacked by three
  independent searches (a denser grid, fresh random profiles, differential
  evolution) and the bound is shifted by the largest violation any of them finds.
* ``empirical_poa``: worst-CCE estimate. The distribution is supported on a
  log-spaced grid, but fixed deviations are generated over the continuous bid
  interval until no generator gains more than ``tol_rel * c*``. The result is an
  estimate, not a provable bound on the PoA.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import differential_evolution, linprog, minimize, minimize_scalar

from project.model import Generator, block_optimal_dispatch

DEMAND_MWH = 1148.4
CAPACITY_MWH = 700.0
BLOCKS = 3
BID_MIN = 1e-3
CAP_MULTIPLE = 10.0
LP_OPTIONS = {"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9}


def clear(bids: np.ndarray, demand: float = DEMAND_MWH, capacity: float = CAPACITY_MWH):
    """Vectorised clearing of bids 0.5*h*q^2 with capacity limits (water filling).

    ``bids`` has shape (..., n). Returns dispatch (..., n) and price (...).
    """
    h = np.asarray(bids, dtype=float)
    inv = 1.0 / h
    free = np.ones(h.shape, dtype=bool)
    for _ in range(h.shape[-1]):
        remaining = demand - np.where(free, 0.0, capacity).sum(-1)
        price = remaining / np.where(free, inv, 0.0).sum(-1)
        newly_capped = free & (price[..., None] * inv >= capacity)
        if not newly_capped.any():
            break
        free &= ~newly_capped
    remaining = demand - np.where(free, 0.0, capacity).sum(-1)
    price = remaining / np.where(free, inv, 0.0).sum(-1)
    quantity = np.where(free, price[..., None] * inv, capacity)
    return quantity, price


@dataclass
class Market:
    """One market: true coefficients ``a`` and a true-cost shape ``kind``."""

    a: tuple[float, ...]
    kind: str  # "quadratic" or "block"
    demand: float = DEMAND_MWH
    capacity: float = CAPACITY_MWH
    blocks: int = BLOCKS
    bid_min: float = BID_MIN
    cap_multiple: float = CAP_MULTIPLE
    coeff: np.ndarray = field(init=False, repr=False)

    def __post_init__(self):
        if self.kind not in ("quadratic", "block"):
            raise ValueError("kind must be 'quadratic' or 'block'")
        self.coeff = np.asarray(self.a, dtype=float)
        self.n = len(self.coeff)
        self.bid_max = self.cap_multiple * float(self.coeff.max())
        self.knots = np.linspace(0.0, self.capacity, self.blocks + 1)
        if self.kind == "quadratic":
            q_opt, _ = clear(self.coeff[None, :], self.demand, self.capacity)
            self.q_opt = q_opt[0]
        else:
            generators = [Generator(float(x), self.capacity, self.blocks) for x in self.coeff]
            self.q_opt = np.array(block_optimal_dispatch(generators, self.demand))
        self.c_star = float(self.costs(self.q_opt[None, :]).sum())

    def costs(self, q: np.ndarray) -> np.ndarray:
        """True cost per generator for dispatch array (..., n)."""
        if self.kind == "quadratic":
            return 0.5 * self.coeff * q**2
        out = np.empty_like(q, dtype=float)
        for i in range(self.n):
            out[..., i] = np.interp(q[..., i], self.knots, 0.5 * self.coeff[i] * self.knots**2)
        return out

    def outcome(self, bids: np.ndarray):
        """Social cost (...) and profits (..., n) for bid profiles (..., n)."""
        q, price = clear(bids, self.demand, self.capacity)
        c = self.costs(q)
        return c.sum(-1), price[..., None] * q - c

    def ratio(self, bids) -> float:
        return float(self.outcome(np.asarray(bids, float)[None, :])[0][0] / self.c_star)

    def optimal_bids(self) -> np.ndarray | None:
        """Bids h* reproducing the optimal dispatch (h_i proportional to 1/q*_i).

        Scaled so that max(h*) = max(a). None if a generator is idle at the
        optimum (no positive quadratic bid reproduces q*_i = 0).
        """
        if np.any(self.q_opt <= 1e-9):
            return None
        h = 1.0 / self.q_opt
        return h * (self.coeff.max() / h.max())


# ---------------------------------------------------------------------------
# Upper bound: Algorithm 1 of the course notes.


def _delta(market: Market, bids: np.ndarray, ref: np.ndarray, profits: np.ndarray) -> np.ndarray:
    """Delta_ref(h) = sum_i [pi_i(h) - pi_i(ref_i, h_-i)]."""
    deviation = np.zeros(len(bids))
    for i in range(market.n):
        moved = bids.copy()
        moved[:, i] = ref[i]
        deviation += market.outcome(moved)[1][:, i]
    return profits.sum(1) - deviation


def _violation(market, bids, rho, nu, ref):
    cost, profits = market.outcome(bids)
    return nu * _delta(market, bids, ref, profits) + cost - rho * market.c_star


def _lp_rho_nu(market, constraint_bids, ref):
    cost, profits = market.outcome(constraint_bids)
    delta = _delta(market, constraint_bids, ref, profits)
    result = linprog(
        [1.0, 0.0],
        A_ub=np.column_stack([-market.c_star * np.ones(len(cost)), delta]),
        b_ub=-cost,
        bounds=[(1.0, None), (0.0, None)],
        method="highs",
        options=LP_OPTIONS,
    )
    if result.status != 0:
        raise RuntimeError(f"bound LP failed: {result.message}")
    return float(result.x[0]), float(result.x[1])


def _golden(f, lo, hi, tol):
    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    x1, x2 = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    f1, f2 = f(x1), f(x2)
    while hi - lo > tol:
        if f1 <= f2:
            hi, x2, f2 = x2, x1, f1
            x1 = hi - ratio * (hi - lo)
            f1 = f(x1)
        else:
            lo, x1, f1 = x1, x2, f2
            x2 = lo + ratio * (hi - lo)
            f2 = f(x2)
    return (x1, f1) if f1 <= f2 else (x2, f2)


class _GridSeparator:
    """Maximise the bound violation over H on a log grid (+ random points + Nelder-Mead)."""

    def __init__(self, market: Market, points: int, seed: int = 0, chunk: int = 400_000):
        self.market, self.points = market, points
        self.axis = np.geomspace(market.bid_min, market.bid_max, points)
        mesh = np.meshgrid(*([self.axis] * market.n), indexing="ij")
        self.bids = np.column_stack([x.ravel() for x in mesh])
        self.cost = np.empty(len(self.bids))
        self.profit_sum = np.empty(len(self.bids))
        for s in range(0, len(self.bids), chunk):
            cost, profits = market.outcome(self.bids[s : s + chunk])
            self.cost[s : s + chunk] = cost
            self.profit_sum[s : s + chunk] = profits.sum(1)
        self.rng = np.random.default_rng(seed)

    def grid_violation(self, rho, nu, ref):
        # pi_i(ref_i, h_-i) does not depend on h_i: evaluate on the (n-1)-dim grid.
        m, k = self.market, self.points
        deviation = np.zeros([k] * m.n)
        for i in range(m.n):
            others = np.meshgrid(*([self.axis] * (m.n - 1)), indexing="ij")
            cols = [x.ravel() for x in others]
            bids = np.column_stack(cols[:i] + [np.full(len(cols[0]), ref[i])] + cols[i:])
            shape = [k] * m.n
            shape[i] = 1
            deviation = deviation + m.outcome(bids)[1][:, i].reshape(shape)
        return nu * (self.profit_sum - deviation.ravel()) + self.cost - rho * m.c_star

    def random_bids(self, count):
        m = self.market
        lo, hi = np.log(m.bid_min), np.log(m.bid_max)
        half = count // 2
        return np.vstack(
            [
                np.exp(self.rng.uniform(lo, hi, (half, m.n))),
                self.rng.uniform(m.bid_min, m.bid_max, (count - half, m.n)),
            ]
        )

    def __call__(self, rho, nu, ref, top=5, random_points=200_000):
        m = self.market
        g = self.grid_violation(rho, nu, ref)
        grid_top = np.argpartition(-g, top)[:top]
        rand = self.random_bids(random_points)
        gr = _violation(m, rand, rho, nu, ref)
        rand_top = np.argpartition(-gr, top)[:top]
        starts = np.vstack([self.bids[grid_top], rand[rand_top]])
        values = np.concatenate([g[grid_top], gr[rand_top]])
        best_bids, best_value = starts[np.argmax(values)], float(values.max())
        lo, hi = np.log(m.bid_min), np.log(m.bid_max)
        found = []
        for start in starts:
            def objective(x):
                h = np.exp(np.clip(x, lo, hi))[None, :]
                return -float(_violation(m, h, rho, nu, ref)[0])

            res = minimize(objective, np.log(start), method="Nelder-Mead",
                           options={"xatol": 1e-7, "fatol": 1e-9, "maxiter": 2000})
            h = np.exp(np.clip(res.x, lo, hi))
            found.append(h)
            value = -objective(np.log(h))
            if value > best_value:
                best_bids, best_value = h, value
        return best_bids, best_value, np.array(found)


def _evolution_violation(market, rho, nu, ref, seeds=(11, 12)):
    """Independent attack on a candidate bound: differential evolution + Nelder-Mead."""
    lo, hi = np.log(market.bid_min), np.log(market.bid_max)

    def negative(x):  # x has shape (n,) or (n, population)
        bids = np.exp(np.clip(np.atleast_2d(x.T), lo, hi))
        return -_violation(market, bids, rho, nu, ref)

    best_bids, best_value = None, -np.inf
    for seed in seeds:
        res = differential_evolution(negative, [(lo, hi)] * market.n, vectorized=True,
                                     updating="deferred", popsize=120, maxiter=300, tol=1e-10,
                                     seed=seed, polish=False, init="sobol")
        res = minimize(lambda x: float(negative(x)[0]), res.x, method="Nelder-Mead",
                       options={"xatol": 1e-9, "fatol": 1e-10, "maxiter": 3000})
        if -res.fun > best_value:
            best_bids, best_value = np.exp(np.clip(res.x, lo, hi)), float(-res.fun)
    return best_bids, best_value


def _algorithm1(market, base, separator, eps, constraint_bids, omega_scan=25, gss_tol=1e-4, max_iter=200):
    lo = np.log(market.bid_min / base.min())
    hi = np.log(market.bid_max / base.max())
    for iteration in range(1, max_iter + 1):
        phi = lambda x: _lp_rho_nu(market, constraint_bids, np.exp(x) * base)[0]  # noqa: E731
        xs = np.linspace(lo, hi, omega_scan)
        scan = [phi(x) for x in xs]
        j = int(np.argmin(scan))
        x, value = _golden(phi, xs[max(j - 1, 0)], xs[min(j + 1, omega_scan - 1)], gss_tol)
        if scan[j] < value:
            x = xs[j]
        ref = np.exp(x) * base
        rho, nu = _lp_rho_nu(market, constraint_bids, ref)
        bids, violation, extra = separator(rho, nu, ref)
        if violation <= eps:
            return dict(rho=rho, nu=nu, omega=float(np.exp(x)), ref=ref, iterations=iteration,
                        violation=violation), constraint_bids
        constraint_bids = np.vstack([constraint_bids, bids, extra])
    raise RuntimeError("Algorithm 1 did not converge")


def poa_bound(market: Market, base, points: int = 150, check_points: int = 200,
              check_random: int = 1_000_000, eps_rel: float = 1e-4, max_rounds: int = 6,
              seed: int = 0) -> dict:
    """PoA upper bound with reference omega*base, omega chosen by Algorithm 1."""
    start = time.perf_counter()
    base = np.asarray(base, dtype=float)
    eps = eps_rel * market.c_star
    separator = _GridSeparator(market, points, seed=seed)
    checker = _GridSeparator(market, check_points, seed=seed + 1)
    rng = np.random.default_rng(seed)
    constraint_bids = np.vstack([
        np.exp(rng.uniform(np.log(market.bid_min), np.log(market.bid_max), (30, market.n))),
        market.coeff, np.full(market.n, market.bid_min), np.full(market.n, market.bid_max),
    ])
    iterations = 0
    for rounds in range(1, max_rounds + 1):
        res, constraint_bids = _algorithm1(market, base, separator, eps, constraint_bids)
        iterations += res["iterations"]
        # Independent checks: a denser grid, fresh random samples, and a global optimiser.
        g = checker.grid_violation(res["rho"], res["nu"], res["ref"])
        j = int(np.argmax(g))
        rand = checker.random_bids(check_random)
        gr = _violation(market, rand, res["rho"], res["nu"], res["ref"])
        k = int(np.argmax(gr))
        evolved, evolved_value = _evolution_violation(market, res["rho"], res["nu"], res["ref"])
        check_violation = float(max(g[j], gr[k], evolved_value))
        if check_violation <= eps:
            break
        constraint_bids = np.vstack([constraint_bids, checker.bids[j], rand[k], evolved])
    worst = max(eps, res["violation"], check_violation)
    return dict(
        bound=res["rho"] + worst / market.c_star, rho=res["rho"], nu=res["nu"],
        omega=res["omega"], reference=[float(x) for x in res["ref"]], iterations=iterations,
        rounds=rounds, converged=bool(check_violation <= eps),
        constraints=len(constraint_bids), eps_eur=eps,
        max_violation_found_eur=float(max(res["violation"], check_violation)),
        seconds=time.perf_counter() - start,
    )


# ---------------------------------------------------------------------------
# Empirical estimate: worst CCE on a grid, deviations over the continuous interval.


def log_grid(market: Market, k: int) -> np.ndarray:
    """2**k + 1 log-spaced bids over H (nested in k), plus a and the block-optimal h*.

    The grid depends only on the true coefficients, so the matched and mismatch
    cases of one market share exactly the same bid grid.
    """
    points = [np.geomspace(market.bid_min, market.bid_max, 2**k + 1), market.coeff]
    block = market if market.kind == "block" else Market(market.a, "block", market.demand,
                                                          market.capacity, market.blocks,
                                                          market.bid_min, market.cap_multiple)
    h_star = block.optimal_bids()
    if h_star is not None:
        points.append(h_star)
    # Clip instead of filtering: rounding must never drop the end points of H
    # (the cap bid carries most of the worst equilibrium).
    grid = np.sort(np.clip(np.concatenate(points), market.bid_min, market.bid_max))
    return grid[np.r_[True, np.diff(grid) > 1e-9 * grid[1:]]]


def _deviation_row(market, profiles, profit_i, i, bid):
    moved = profiles.copy()
    moved[:, i] = bid
    return market.outcome(moved)[1][:, i] - profit_i


def _best_deviation(market, profiles, weights, profit_i, i, scan_points=20_000, refine=5):
    """Max over continuous b of sum_p w_p [pi_i(b, h_-i^p) - pi_i(h^p)].

    The gain is piecewise smooth with kinks (capacity limits, block edges), so it
    is scanned on a log and a linear grid and refined around the best candidates.
    """
    def gain(b):
        b = np.atleast_1d(b)
        out = np.empty(len(b))
        for s in range(0, len(b), 5000):
            moved = np.repeat(profiles[None], len(b[s : s + 5000]), 0)
            moved[:, :, i] = b[s : s + 5000, None]
            out[s : s + 5000] = (market.outcome(moved)[1][..., i] - profit_i[None, :]) @ weights
        return out

    scan = np.unique(np.concatenate([np.geomspace(market.bid_min, market.bid_max, scan_points),
                                     np.linspace(market.bid_min, market.bid_max, scan_points)]))
    values = gain(scan)
    best_value, best_bid = -np.inf, None
    for j in np.argsort(-values)[:refine]:
        res = minimize_scalar(lambda b: -gain(b)[0], method="bounded",
                              bounds=(scan[max(j - 1, 0)], scan[min(j + 1, len(scan) - 1)]),
                              options={"xatol": 1e-13})
        value, bid = max((float(-res.fun), float(res.x)), (float(values[j]), float(scan[j])))
        if value > best_value:
            best_value, best_bid = value, bid
    return best_value, best_bid


def empirical_poa(market: Market, k: int = 4, tol_rel: float = 1e-7, max_iter: int = 200) -> dict:
    """Worst-CCE estimate with support on ``log_grid(market, k)`` and continuous deviations."""
    start = time.perf_counter()
    grid = log_grid(market, k)
    mesh = np.meshgrid(*([grid] * market.n), indexing="ij")
    profiles = np.stack(mesh, -1).reshape(-1, market.n)
    cost, profits = market.outcome(profiles)
    rows = [_deviation_row(market, profiles, profits[:, i], i, b)
            for i in range(market.n) for b in grid]
    tol = tol_rel * market.c_star
    for iteration in range(1, max_iter + 1):
        res = linprog(-cost, A_ub=np.array(rows), b_ub=np.zeros(len(rows)),
                      A_eq=np.ones((1, len(cost))), b_eq=[1.0], bounds=(0, None),
                      method="highs", options=LP_OPTIONS)
        if res.status != 0:
            raise RuntimeError(f"worst-CCE LP failed: {res.message}")
        sigma = np.maximum(res.x, 0.0)
        # Mass below 1e-12 is solver noise: it can shift a gain by at most
        # (#profiles * 1e-12) * profit range, i.e. < 1e-4 EUR, well below tol.
        support = sigma > 1e-12
        weights = sigma[support]
        gains = [_best_deviation(market, profiles[support], weights, profits[support, i], i)
                 for i in range(market.n)]
        new = [(i, b) for i, (g, b) in enumerate(gains) if g > tol]
        if not new:
            break
        rows += [_deviation_row(market, profiles, profits[:, i], i, b) for i, b in new]
    else:
        raise RuntimeError("deviation generation did not converge")
    order = np.argsort(-sigma)
    return dict(
        ratio=float(-res.fun / market.c_star), expected_cost_eur=float(-res.fun),
        grid_points=len(grid), profiles=len(profiles), deviation_rows=len(rows),
        iterations=iteration, max_deviation_gain_eur=float(max(g for g, _ in gains)),
        tolerance_eur=tol, seconds=time.perf_counter() - start,
        support=[dict(bids=[float(x) for x in profiles[j]], probability=float(sigma[j]),
                      ratio=float(cost[j] / market.c_star))
                 for j in order if sigma[j] > 1e-9],
    )
