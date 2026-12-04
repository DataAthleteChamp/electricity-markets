"""Run the continuous-bid experiments and write ``results/continuous.json``.

Experiments (all with 3 generators, 700 MWh each, demand 1148.4 MWh,
bids in [1e-3, 10 * max a]):

* ``family``: a(s) = 0.04 * (1 - s, 1, 1 + s), s = 0, 0.1, ..., 0.9.
* ``random``: 30 markets with a_i ~ U[0.01, 0.07] (seed 2026), for a paired
  matched-vs-mismatch comparison.
* ``convergence``: the empirical estimate on the next finer grid for selected s.

Each market is evaluated with quadratic and block (3-step) true costs under the
same quadratic bids. Results are cached per run, so the script can be resumed.

    python -m project.run_continuous            # all experiments
    python -m project.run_continuous --quick    # family only, 5 points
"""

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import scipy

from project.continuous import Market, empirical_poa, poa_bound

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "project/results/continuous.json"
FAMILY_S = [round(0.1 * j, 1) for j in range(10)]
RANDOM_MARKETS, RANDOM_SEED, RANDOM_RANGE = 30, 2026, (0.01, 0.07)
CONVERGENCE_S = [0.5, 0.9]


def evaluate(a, k=4, with_bound=True):
    record = {"a": [float(x) for x in a]}
    for kind in ("quadratic", "block"):
        m = Market(tuple(a), kind)
        entry = {
            "c_star_eur": m.c_star,
            "q_opt_mwh": [float(x) for x in m.q_opt],
            "honest_ratio": m.ratio(m.coeff),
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
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    results = json.loads(OUTPUT.read_text()) if OUTPUT.exists() else {}
    results.setdefault("runs", {})
    results["settings"] = {
        "demand_mwh": 1148.4, "capacity_mwh": 700.0, "blocks": 3, "bid_min": 1e-3,
        "bid_max": "10 * max(a)", "bound": "Algorithm 1; separation 150^3 log grid + 2e5 random "
        "+ Nelder-Mead; independent check 200^3 grid + 1e6 random; eps = 1e-4 c*",
        "empirical": "worst CCE on 2^k+1 log grid (+a, h*), continuous deviations to 1e-7 c*",
        "random": {"markets": RANDOM_MARKETS, "seed": RANDOM_SEED, "a_range": RANDOM_RANGE},
        "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
    }
    jobs = [(f"family/s={s}", 0.04 * np.array([1 - s, 1, 1 + s]), 4, True)
            for s in (FAMILY_S[::2] if args.quick else FAMILY_S)]
    if not args.quick:
        rng = np.random.default_rng(RANDOM_SEED)
        draws = rng.uniform(*RANDOM_RANGE, (RANDOM_MARKETS, 3))
        jobs += [(f"random/{j:02d}", a, 4, True) for j, a in enumerate(draws)]
        jobs += [(f"convergence/s={s}", 0.04 * np.array([1 - s, 1, 1 + s]), 5, False)
                 for s in CONVERGENCE_S]
    for label, a, k, with_bound in jobs:
        if label in results["runs"]:
            continue
        start = time.perf_counter()
        record = evaluate(a, k=k, with_bound=with_bound)
        record["k"] = k
        results["runs"][label] = record
        OUTPUT.write_text(json.dumps(results, indent=1) + "\n")
        q, b = record["quadratic"], record["block"]
        print(f"{label:18s} emp {q['empirical']['ratio']:.4f}/{b['empirical']['ratio']:.4f} "
              f"bound {q.get('bound', float('nan')):.4f}/{b.get('bound', float('nan')):.4f} "
              f"({time.perf_counter() - start:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
