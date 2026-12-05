# Bidding-Language Mismatch and the Price of Anarchy

Generators with three-block (stepwise) true costs may only submit quadratic bids.
We compare them with generators whose true costs are quadratic, under the same
bid format, market and cost level, and ask how worst-case equilibrium
inefficiency (PoA) and the course's PoA bound change. The final report is
[`report/main.pdf`](../report/main.pdf).

## Research questions

1. **RQ1:** How does worst-case CCE inefficiency differ between quadratic and
   block true costs when only quadratic bids are allowed?
2. **RQ2:** Do valid PoA bounds carry over to the mismatch case, and how closely
   do they track the worst-case inefficiency?

## Design

| Choice | Value | Why |
|---|---|---|
| Market | 3 generators × 700 MWh, demand 1148.4 MWh, one hour | DK1 setting of the course paper |
| Bids | coefficient h in [1e-3, 10·max a], continuous | supervisor: remove discretisation as a driver; cap rule from the paper |
| Mismatch cost | piecewise-linear interpolation of ½aq² at 0, 233.3, 466.7, 700 MWh | no free parameter, approved by supervisor; equal at the block edges and up to a·w²/8 above the quadratic in between, so the optimum also rises |
| Bound | course Algorithm 1, reference ω·a and (block) ω·h*, smaller one reported; checked by a denser grid, random profiles and differential evolution | any fixed admissible reference gives a valid bound; h* reproduces the block optimum; the bound is numerically checked, not certified |
| Empirical PoA | worst CCE supported on a log grid, continuous deviations generated to 1e-7·c* | supervisor-approved estimate; it is not a bound |
| Experiments | cost family a(s) = 0.04(1−s, 1, 1+s), s = 0…0.9; 60 random markets a_i ~ U[0.01, 0.07]; sensitivity of the pilot to blocks, demand, bid cap and bid floor; grid refinement on six markets | the family plot was requested by the supervisor; random markets give a paired test; sensitivity shows which results belong to this design |

## Main results

- Truthful-looking bids (h = a) are inefficient under block costs, by up to 7.8%.
- The estimated PoA changes by at most 7.8% under mismatch, with no consistent sign (60 random markets: 31 higher, 29 lower), while the PoA itself ranges from 1.22 to 4.39.
- The staircase raises the worst equilibrium cost by 2.6–4.4% and the optimal cost by 0.6–12.3%; the PoA only sees their ratio.
- All 140 bounds lie above their estimates; the bound is not looser under mismatch.

## Code

| File | Purpose |
|---|---|
| `model.py` | scalar market clearing, block costs, physical optima (reference implementation) |
| `continuous.py` | vectorised clearing, Algorithm 1 bound, empirical worst-CCE estimate |
| `run_continuous.py` | all continuous-bid experiments → `results/continuous.json` (resumable, about 15 min on 4 cores) |
| `make_figures.py` | figure and all numbers used in the report → `report/figures`, `report/generated` |
| `run_pilot.py`, `run_cce.py` | earlier 7-bid pilot (finite grid); kept for the discretisation comparison |
| `tests/` | 31 tests: clearing vs scalar model, bid grid contains both ends of the bid interval, CCE validity against continuous deviations, bound ≥ estimate |

## Reproduce

Python 3.10+ from the repository root:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s project/tests
.venv/bin/python -m project.run_continuous      # writes project/results/continuous.json
.venv/bin/python -m project.make_figures        # writes report/figures and report/generated
cd report && latexmk -pdf main.tex
```

Peak memory is about 1.3 GB per worker (the bound's separation grid); use `--workers 1` on a small machine.

## References

[Course paper](../references/how-inefficient-can-an-electricity-market-be.pdf),
[algorithm notes](../references/algorithm-explanation.pdf),
[Week 5 slides](../lectures/week-05-slides.pdf) (project idea 4, slide 24).
