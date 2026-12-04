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
| Mismatch cost | piecewise-linear interpolation of ½aq² at 0, 233.3, 466.7, 700 MWh | same cost at the knots, so only the shape differs (approved by supervisor) |
| Bound | course Algorithm 1, reference ω·a and (block) ω·h*, smaller one reported | any fixed admissible reference gives a valid bound; h* reproduces the block optimum |
| Empirical PoA | worst CCE supported on a log grid, continuous deviations generated to 1e-7·c* | supervisor-approved estimate; it is not a bound |
| Experiments | cost family a(s) = 0.04(1−s, 1, 1+s), s = 0…0.9; 30 random markets a_i ~ U[0.01, 0.07]; grid refinement check | the family plot was requested by the supervisor; random markets give a paired test |

## Code

| File | Purpose |
|---|---|
| `model.py` | scalar market clearing, block costs, physical optima (reference implementation) |
| `continuous.py` | vectorised clearing, Algorithm 1 bound, empirical worst-CCE estimate |
| `run_continuous.py` | all continuous-bid experiments → `results/continuous.json` (resumable, ~20 min) |
| `make_figures.py` | figure and all numbers used in the report → `report/figures`, `report/generated` |
| `run_pilot.py`, `run_cce.py` | earlier 7-bid pilot (finite grid); kept for the discretisation comparison |
| `tests/` | 30 tests: clearing vs scalar model, CCE validity against continuous deviations, bound ≥ estimate |

## Reproduce

Python 3.10+ from the repository root:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s project/tests
.venv/bin/python -m project.run_continuous      # writes project/results/continuous.json
.venv/bin/python -m project.make_figures        # writes report/figures and report/generated
cd report && latexmk -pdf main.tex
```

Peak memory is about 1.3 GB (the bound's separation grid).

## References

[Course paper](../references/how-inefficient-can-an-electricity-market-be.pdf),
[algorithm notes](../references/algorithm-explanation.pdf),
[Week 5 slides](../lectures/week-05-slides.pdf) (project idea 4, slide 24).
