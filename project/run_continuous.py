"""Run the continuous-bid experiments and write ``results/continuous.json``.

Baseline market: 3 generators, 700 MWh each, demand 1148.4 MWh, bids in
[1e-3, 10 * max a], block costs with 3 blocks. Experiments:

* ``family``: a(s) = 0.04 * (1 - s, 1, 1 + s), s = 0, 0.1, ..., 0.9.
* ``random``: 60 markets with a_i ~ U[0.01, 0.07] (seed 2026), for a paired
  matched-vs-mismatch comparison.
* ``convergence``: the empirical estimate on the next finer grid (k = 5) for
  two family markets and four random markets.
* ``sensitivity``: the pilot market a = (0.02, 0.04, 0.06) with one design
  choice changed at a time (number of blocks, demand, bid cap, bid floor), and
  the two ends of the family with a bid cap that does not grow with s.

Each market is evaluated with quadratic and block true costs under the same
quadratic bids. Results are cached per run, so the script can be resumed.

    python -m project.run_continuous               # all experiments (~15 min on 4 cores)
    python -m project.run_continuous --quick       # family only, 5 points
"""

import argparse
import json
import platform
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import scipy

from project.continuous import Market, empirical_poa, poa_bound

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "project/results/continuous.json"
FAMILY_S = [round(0.1 * j, 1) for j in range(10)]
RANDOM_MARKETS, RANDOM_SEED, RANDOM_RANGE = 60, 2026, (0.01, 0.07)
CONVERGENCE_S, CONVERGENCE_RANDOM = [0.5, 0.9], [0, 1, 2, 3]
PILOT = (0.02, 0.04, 0.06)
SENSITIVITY = {  # label -> (true coefficients, Market keyword arguments)
    "blocks=2": (PILOT, {"blocks": 2}),
    "blocks=5": (PILOT, {"blocks": 5}),
    "blocks=10": (PILOT, {"blocks": 10}),
    "blocks=30": (PILOT, {"blocks": 30}),
    "demand=900": (PILOT, {"demand": 900.0}),
    "demand=1400": (PILOT, {"demand": 1400.0}),
    "demand=1700": (PILOT, {"demand": 1700.0}),
    "cap=5x": (PILOT, {"cap_multiple": 5.0}),
    "cap=20x": (PILOT, {"cap_multiple": 20.0}),
    "floor=1e-4": (PILOT, {"bid_min": 1e-4}),
    "floor=1e-2": (PILOT, {"bid_min": 1e-2}),
    # Same absolute cap (0.6, the pilot's) at both ends of the family.
    "fixedcap/s=0.0": ((0.04, 0.04, 0.04), {"cap_multiple": 0.6 / 0.04}),
    "fixedcap/s=0.9": ((0.004, 0.04, 0.076), {"cap_multiple": 0.6 / 0.076}),
}


def family(s):
    return 0.04 * np.array([1 - s, 1, 1 + s])


def evaluate(a, k=4, with_bound=True, **market_kwargs):
    start = time.perf_counter()
    record = {"a": [float(x) for x in a], "k": k, "market": market_kwargs}
    for kind in ("quadratic", "block"):
        m = Market(tuple(float(x) for x in a), kind, **market_kwargs)
        entry = {
            "c_star_eur": m.c_star,
            "q_opt_mwh": [float(x) for x in m.q_opt],
            "honest_ratio": m.ratio(m.coeff),
            "bid_max": m.bid_max,
            "empirical": empirical_poa(m, k=k),
        }
        if with_bound:
            bounds = {"omega_a": poa_bound(m, m.coeff)}
            h_star = m.optimal_bids()
            if kind == "block" and h_star is not None and not np.allclose(
                h_star / h_star.max(), m.coeff / m.coeff.max()
            ):
                bounds["omega_h_star"] = poa_bound(m, h_star)
            entry["bounds"] = bounds
            entry["bound"] = min(b["bound"] for b in bounds.values())
        record[kind] = entry
    record["seconds"] = time.perf_counter() - start
    return record


def jobs(quick):
    out = [(f"family/s={s}", family(s), 4, True, {}) for s in (FAMILY_S[::2] if quick else FAMILY_S)]
    if quick:
        return out
    draws = np.random.default_rng(RANDOM_SEED).uniform(*RANDOM_RANGE, (RANDOM_MARKETS, 3))
    out += [(f"random/{j:02d}", a, 4, True, {}) for j, a in enumerate(draws)]
    out += [(f"sensitivity/{label}", a, 4, False, kw) for label, (a, kw) in SENSITIVITY.items()]
    out += [(f"convergence/s={s}", family(s), 5, False, {}) for s in CONVERGENCE_S]
    out += [(f"convergence/random/{j:02d}", draws[j], 5, False, {}) for j in CONVERGENCE_RANDOM]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    results = json.loads(OUTPUT.read_text()) if OUTPUT.exists() else {}
    results.setdefault("runs", {})
    results["settings"] = {
        "demand_mwh": 1148.4, "capacity_mwh": 700.0, "blocks": 3, "bid_min": 1e-3,
        "bid_max": "10 * max(a)", "bound": "Algorithm 1; separation 150^3 log grid + 2e5 random "
        "+ Nelder-Mead; independent checks: 200^3 grid, 1e6 random, differential evolution; "
        "eps = 1e-4 c*",
        "empirical": "worst CCE on 2^k+1 log grid (+a, h*), continuous deviations to 1e-7 c*",
        "random": {"markets": RANDOM_MARKETS, "seed": RANDOM_SEED, "a_range": RANDOM_RANGE},
        "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
    }
    todo = [job for job in jobs(args.quick) if job[0] not in results["runs"]]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(evaluate, a, k, with_bound, **kw): label
                   for label, a, k, with_bound, kw in todo}
        for future in as_completed(futures):
            label, record = futures[future], future.result()
            results["runs"][label] = record
            results["runs"] = dict(sorted(results["runs"].items()))
            OUTPUT.write_text(json.dumps(results, indent=1) + "\n")
            q, b = record["quadratic"], record["block"]
            print(f"{label:26s} emp {q['empirical']['ratio']:.4f}/{b['empirical']['ratio']:.4f} "
                  f"bound {q.get('bound', float('nan')):.4f}/{b.get('bound', float('nan')):.4f} "
                  f"({record['seconds']:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
