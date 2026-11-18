# Project Guide: Bidding-Language Restrictions and the Price of Anarchy

A plain-language guide to the whole project: what it studies, how each piece
works (with worked numbers), what is already built, and what is left.
Status as of **12 November 2026**.

Contents

1. [The project in one page](#1-the-project-in-one-page)
2. [Glossary](#2-glossary)
3. [Step 1: the physical market and the best possible dispatch](#3-step-1-the-physical-market-and-the-best-possible-dispatch)
4. [Step 2: bids and market clearing](#4-step-2-bids-and-market-clearing)
5. [Step 3: profits, and why this is a game](#5-step-3-profits-and-why-this-is-a-game)
6. [Step 4: block costs and the mismatch](#6-step-4-block-costs-and-the-mismatch)
7. [Step 5: the bid grid and the payoff table](#7-step-5-the-bid-grid-and-the-payoff-table)
8. [Step 6: the worst-case CCE](#8-step-6-the-worst-case-cce)
9. [Step 7: the Price of Anarchy bound](#9-step-7-the-price-of-anarchy-bound)
10. [Step 8: main experiments and the report](#10-step-8-main-experiments-and-the-report)
11. [Status: done and to do](#11-status-done-and-to-do)
12. [Open decisions](#12-open-decisions)
13. [Timeline](#13-timeline)
14. [Briefing for the supervisor meeting](#14-briefing-for-the-supervisor-meeting)
15. [Files and commands](#15-files-and-commands)

---

## 1. The project in one page

**Setting.** In an electricity market, generators (power plants) tell the
market operator what their production costs are by submitting **bids**. The
operator uses the bids to decide who produces how much and at what price.

**Problem 1: generators can lie.** A generator's true cost is private. It can
claim to be more expensive than it really is in order to push the price up and
earn more. When generators do this, the market produces electricity more
expensively than necessary. This waste is called **inefficiency**.

**Problem 2: the bid format may not fit reality.** The market only accepts bids
of one shape, a smooth quadratic curve. Real plants often have costs that rise
in **steps** (a staircase). A staircase cannot be described exactly by a smooth
curve, so the market works from a wrong picture of costs even when generators
are honest. This is the **cost-bid mismatch**.

**What the project measures.** It compares two worlds that are identical except
for the shape of the true cost:

| Case | True production cost | Bids allowed |
|---|---|---|
| Matched (baseline) | Quadratic (smooth) | Quadratic |
| Mismatch | Block-form (staircase) | The same quadratic bids |

For each world it computes:

- how bad the outcome can get when generators bid strategically (the **worst-case equilibrium cost**), and
- a guaranteed **upper bound** on that badness (the **Price of Anarchy bound**).

**Research questions** (from [README.md](README.md)):

- **RQ1:** Does the worst-case inefficiency change when true costs are staircase-shaped but bids must be quadratic?
- **RQ2:** How do the PoA bounds differ between the two worlds, and how close is each bound to the true worst case?

**Important:** the project does **not** assume that the mismatch makes things
worse. Whatever comes out, including "no difference", is a valid result.

---

## 2. Glossary

| Term | Meaning |
|---|---|
| **MWh** | Megawatt-hour, a unit of energy. Here the market covers one hour, so quantities are in MWh. |
| **Generator Gᵢ** | Power plant number i (G1, G2, G3). |
| **qᵢ** | How much electricity generator i produces, in MWh. |
| **Demand D** | Total electricity needed: 1,148.4 MWh. Supply must equal demand: q₁ + q₂ + q₃ = D. |
| **Capacity** | Maximum a generator can produce: 700 MWh each. |
| **True cost Cᵢ(q)** | What it really costs generator i to produce q MWh, in €. Private: only the generator (and we, as researchers) know it. |
| **aᵢ** | The true cost coefficient in the quadratic case: Cᵢ(q) = ½·aᵢ·q². |
| **Marginal cost** | The cost of producing one more MWh. For ½·a·q², the marginal cost is a·q. |
| **Bid hᵢ** | The coefficient a generator *claims*. The market believes its cost is ½·hᵢ·q². |
| **Truthful bid** | hᵢ = aᵢ (claiming the real coefficient). |
| **Price λ** | Market price in €/MWh. All generators are paid the same price for every MWh (uniform pricing). |
| **Dispatch** | The list of quantities (q₁, q₂, q₃) the operator assigns. |
| **Social cost** | Total true cost of a dispatch: C₁(q₁) + C₂(q₂) + C₃(q₃). This is what society actually pays to produce the power. |
| **Optimum c\*** | The lowest possible social cost (the best dispatch if the true costs were known). |
| **Profit** | Price × quantity − true cost. Each generator maximises its own profit. |
| **Bid profile** | One bid per generator, e.g. (0.02, 0.06, 0.06). |
| **Game** | A situation where several players each choose an action, and each player's payoff depends on everyone's actions. |
| **Nash equilibrium** | A bid profile where no generator can earn more by changing only its own bid. |
| **CCE** | Coarse Correlated Equilibrium: a broader kind of equilibrium (section 8). |
| **PoA** | Price of Anarchy = worst equilibrium cost ÷ optimum cost. 1.00 means no waste; 1.10 means 10% waste. |
| **PoA bound** | A number guaranteed to be at least the PoA, computed without finding the equilibria (section 9). |
| **LP** | Linear program: optimising a linear objective under linear inequality constraints. Solved by standard software. |
| **Block / staircase cost** | A cost whose marginal cost is flat within each block and jumps between blocks. |
| **Merit order** | Using the cheapest production first, then the next cheapest, and so on. |
| **Grid** | The finite list of allowed bid values: {0.01, 0.02, 0.04, 0.06, 0.08, 0.16, 0.32}. |

**A note on the "½".** The code writes the quadratic cost as ½·a·q². The course
notes write a·q². That only rescales all costs, prices and profits by the same
factor, so dispatches, equilibria and every ratio (PoA, bounds) are unchanged.

---

## 3. Step 1: the physical market and the best possible dispatch

**Status: implemented.**

### Setup ([pilot.json](pilot.json))

- 3 generators, 700 MWh capacity each (2,100 MWh in total).
- Demand D = 1,148.4 MWh, about 54.7% of total capacity.
- True cost coefficients a = (0.02, 0.04, 0.06), so G1 is cheapest and G3 most expensive.
- One hour, one location (no network).

D = 1,148.4 is said to follow the paper's setup (Section IV-A); this still
needs to be checked against the paper.

### The best dispatch (the optimum)

**Rule:** total cost is lowest when all generators have the **same marginal
cost**. If one generator's next MWh were cheaper than another's, moving
production to it would save money, so at the optimum no such saving is left.

Call that common marginal cost λ. Then aᵢ·qᵢ = λ, so qᵢ = λ / aᵢ, and:

λ·(1/0.02 + 1/0.04 + 1/0.06) = λ·(50 + 25 + 16.67) = 91.67·λ = 1,148.4, so **λ = 12.528 €/MWh**

| | aᵢ | qᵢ = λ/aᵢ | Cost ½·aᵢ·qᵢ² |
|---|---|---|---|
| G1 | 0.02 | 626.4 | 3,923.77 |
| G2 | 0.04 | 313.2 | 1,961.88 |
| G3 | 0.06 | 208.8 | 1,307.92 |
| **Total** | | **1,148.4** | **c\* = 7,193.58 €** |

This is the benchmark for the matched case. No market outcome can cost less.

---

## 4. Step 2: bids and market clearing

**Status: implemented** (`clear_market` in [model.py](model.py)).

The operator does **not** know the true aᵢ. Each generator submits a bid hᵢ,
and the operator acts as if the bids were true:

- it sets every **claimed** marginal cost equal: h₁·q₁ = h₂·q₂ = h₃·q₃ = λ;
- it picks λ so that q₁ + q₂ + q₃ = D;
- **λ is the market price**, and every generator is paid λ per MWh.

A higher bid means a smaller quantity (qᵢ = λ/hᵢ).

**Example A: truthful bids** h = (0.02, 0.04, 0.06). This is exactly the Step 1
calculation: λ = 12.528 and q = (626.4, 313.2, 208.8). **Truthful bidding
reproduces the optimum** in the matched case.

**Example B: G2 exaggerates** h = (0.02, **0.06**, 0.06):

λ·(50 + 16.67 + 16.67) = 83.33·λ = 1,148.4, so λ = 13.781. That gives q = (689.04, 229.68, 229.68).

The price went up, G2 produces less, and the others produce more at a higher
true cost.

**Example C: capacity limit** h = (0.01, 0.04, 0.04):

- First try: λ·(100 + 25 + 25) = 1,148.4, so λ = 7.656 and q₁ = 765.6. That is more than 700, which isn't possible.
- Fix G1 at 700. The remaining 448.4 MWh go to G2 and G3: λ·(25 + 25) = 448.4, so λ = 8.968.
- q = (700, 224.2, 224.2).

The code repeats this "compute price → cap anyone above 700 → recompute for the
rest" loop. This is called **water-filling**.

**Key point:** clearing uses **only the bids**. The true costs never enter it.

---

## 5. Step 3: profits, and why this is a game

**Status: implemented** (profit columns in the payoff table).

Each generator maximises

  **Profitᵢ = λ·qᵢ − true costᵢ(qᵢ)**

It is revenue minus the **real** cost, not the bid.

**Should G2 lie?** G1 bids 0.02 and G3 bids 0.06, both fixed. G2 tries each bid
(matched case, from [results/payoffs.csv](results/payoffs.csv)):

| G2 bids | Price | q₂ | G2 profit | Social cost |
|---|---|---|---|---|
| 0.02 | 9.84 | 492.2 | 0.00 | 8,074.42 |
| **0.04 (truth)** | 12.53 | 313.2 | 1,961.88 | **7,193.58 (optimum)** |
| 0.06 | 13.78 | 229.7 | 2,110.12 | 7,385.41 |
| **0.08** | 15.37 | 192.2 | **2,215.79 (best for G2)** | 7,608.19 |
| 0.16 | 19.57 | 122.3 | 2,093.71 | 8,389.52 |
| 0.32 | 22.66 | 70.8 | 1,503.79 | 9,277.71 |

Bidding twice its true coefficient earns G2 €254 more than telling the truth.
It sells less, but at a higher price. This is **withholding** (exercising
market power). Society pays 5.8% more.

**Why it is a game:**

| Ingredient | In this project |
|---|---|
| Players | The 3 generators |
| Actions | A bid from the grid (7 choices each) |
| Payoffs | Profit, which depends on everyone's bids through price and dispatch |

Since truthful bidding is not stable, we need to know where self-interested
bidding ends up (an **equilibrium**) and how costly that is (the **PoA**).

---

## 6. Step 4: block costs and the mismatch

**Status: implemented** (`block_segments`, `block_cost`,
`block_optimal_dispatch` in [model.py](model.py)).

### 6.1 What the mismatch is

- In the mismatch world, a generator's **true cost is a staircase**: the marginal cost is flat over each block of production and jumps at block edges.
- The market still accepts **only quadratic bids**: one number h, meaning "my marginal cost is h·q", a straight line through zero.
- A straight line cannot describe a staircase, so the market always works from a wrong picture of costs.

Generators never submit staircases. They still submit one number h.

### 6.2 How the staircases are built, and why from the quadratic

We have no real staircase data (the costs are synthetic), so we must create
staircases. To make the comparison fair, each staircase is **built from the
same generator's quadratic**:

1. Take 4 equally spaced points on the quadratic curve: q = 0, 233.33, 466.67 and 700 MWh.
2. Join them with straight lines. The slope of each line is the flat marginal cost of that block.
3. **Declare the staircase to be the true cost** in the mismatch world. From here on, the quadratic plays no role in that world.

Example for G1 (½·0.02·q² = 0.01·q²):

| q | Cost on the curve | Block slope |
|---|---|---|
| 0 | 0 | |
| 233.33 | 544.44 | 544.44 / 233.33 = **2.33 €/MWh** |
| 466.67 | 2,177.78 | (2,177.78 − 544.44) / 233.33 = **7.00** |
| 700 | 4,900.00 | (4,900 − 2,177.78) / 233.33 = **11.67** |

All three generators (€/MWh):

| | Block 1 (0–233) | Block 2 (233–467) | Block 3 (467–700) |
|---|---|---|---|
| G1 | 2.33 | 7.00 | 11.67 |
| G2 | 4.67 | 14.00 | 23.33 |
| G3 | 7.00 | 21.00 | 35.00 |

**Why build it this way?** If we invented staircases freely (say G1 = 1 / 3 / 5),
the plants would simply be cheaper or dearer, and any difference in results
could come from that rather than from the **shape**. Built from the same
quadratic, both worlds have the **same cost at 0, 233, 467 and 700 MWh** and
the same overall level. **Only the shape differs.** This makes it a controlled
experiment.

Because a straight chord lies above a convex curve, the staircase cost is
equal to the quadratic at the 4 points and slightly higher in between.

### 6.3 One market run, two ways of measuring it

The price and dispatch depend only on the bids, so they are **the same in both
worlds**. Only the measurement afterwards differs:

- **Stage 1 (shared):** clear the market with the bids. This gives λ, q₁, q₂, q₃.
- **Stage 2 (different):** compute true costs and profits with:
  - (a) the quadratic, for the matched case, or
  - (b) the staircase, for the mismatch case.

**Example:** truthful bids (0.02, 0.04, 0.06) give λ = 12.528 and q = (626.4, 313.2, 208.8) in both worlds.

| | Matched (quadratic) | Mismatch (staircase) |
|---|---|---|
| G1 cost | ½·0.02·626.4² = 3,923.77 | 233.33·2.33 + 233.33·7.00 + 159.73·11.67 = 4,041.36 |
| G2 cost | ½·0.04·313.2² = 1,961.88 | 233.33·4.67 + 79.87·14.00 = 2,207.00 |
| G3 cost | ½·0.06·208.8² = 1,307.92 | 208.8·7.00 = 1,461.60 |
| **Social cost** | **7,193.58** | **7,709.96** |
| G2 profit (revenue 3,923.77) | 1,961.88 | 1,716.75 |

Analogy: the same meal ordered at two restaurants with different menus. What
was eaten (the dispatch) is the same, but the bill (the true cost) is
different.

### 6.4 The best dispatch with staircases: merit order

With flat steps, the cheapest way to meet demand is to use the cheapest blocks
first:

| Order | Block | €/MWh | MWh used | Running total |
|---|---|---|---|---|
| 1 | G1 block 1 | 2.33 | 233.33 | 233.33 |
| 2 | G2 block 1 | 4.67 | 233.33 | 466.67 |
| 3 | G1 block 2 | 7.00 | 233.33 | 700.00 |
| 4 | G3 block 1 | 7.00 | 233.33 | 933.33 |
| 5 | G1 block 3 | 11.67 | 215.07 | 1,148.40 |

**Block optimum: q = (681.73, 233.33, 233.33), c\* = 7,409.11 €.** This is the
benchmark for the mismatch case. (G1 block 2 and G3 block 1 tie at 7.00; the
code breaks ties by generator order, but both are fully used anyway.)

### 6.5 Honest bidding is no longer efficient

Truthful bids cost 7,709.96 under staircase costs, which is **4.06% above** the
block optimum. Why:

- G2 produces 79.87 MWh in its 14.00 € block, when G1 could make them at 11.67 €.
- G3 leaves 24.5 MWh of its cheap 7.00 € block unused.

A smooth bid cannot say "I am cheap up to 233 MWh, then suddenly expensive."

**The best any grid profile can do:** h = (0.02, 0.06, 0.06) gives 7,451.73 €,
which is **0.575% above the optimum**. This **attainability ratio, 1.00575**, is
the loss caused by our **7-value bid list**, before any strategic behaviour.

**Important:** this gap is not forced by the mismatch itself. With the bids
(0.020536, 0.06, 0.06), the market gives exactly the optimal split and cost
7,409.11 € (rule: bid = price ÷ desired production, with price 14). The value
0.020536 is just not on the list. What the mismatch does is make the optimal
bids differ from the true costs, so honest bidding wastes 4.1%.

### 6.6 The mismatch changes what generators want to bid

Same setting as section 5 (G1 = 0.02, G3 = 0.06 fixed), now comparing G2's
profit in both worlds:

| G2 bids | q₂ | Profit (matched) | Profit (mismatch) |
|---|---|---|---|
| 0.04 | 313.20 | 1,961.88 | 1,716.75 |
| 0.06 | 229.68 | 2,110.12 | **2,093.33 (best)** |
| 0.08 | 192.17 | **2,215.79 (best)** | 2,057.59 |
| 0.16 | 122.29 | 2,093.71 | 1,822.12 |

Going from 0.06 to 0.08, G2 produces 37.5 MWh less and loses €210.79 of revenue
in both worlds. The cost it saves differs:

- **Matched:** the MWh given up were its most expensive ones (about 7.7–9.2 €/MWh each). It saves €316.46, a net gain of **+€105.67**, so withholding pays.
- **Mismatch:** every MWh below 233 costs a flat 4.67 €. It saves only €175.04, a net change of **−€35.75**, so withholding does not pay.

**This is how the mismatch reaches the final result.** The market rules are
the same, but the profit calculation differs, so the generators' choices
differ. This example moves only one generator; the full answer needs all three
at once (section 8).

### 6.7 Two layers of inefficiency

  worst-equilibrium cost / optimum = (best grid cost / optimum) × (worst-equilibrium cost / best grid cost)

- The first factor is **grid (attainability) loss**: the best the bid list can reach. It is 1.000 for matched and 1.00575 for mismatch. With continuous bids it would be 1.000 in both.
- The second factor is **strategic loss**: generators bid for profit.

---

## 7. Step 5: the bid grid and the payoff table

**Status: implemented** ([run_pilot.py](run_pilot.py)).

### Why a grid

Allowing any real number as a bid gives infinitely many choices. Allowing a
fixed list makes the game **finite**, so equilibria can be computed exactly by
LP. The grid is

  **{0.01, 0.02, 0.04, 0.06, 0.08, 0.16, 0.32}**

- It includes every true coefficient, so truthful bidding is possible.
- It includes lower bids and bids up to 8× G2's true value, so under-bidding and strong withholding are possible.
- It is the same for every generator and both worlds.

Results are therefore about this grid, not about continuous bidding.

### 343 profiles

7 × 7 × 7 = 343 bid profiles, numbered 0–342 like an odometer (G3 changes
fastest):

  profile_id = 49 × (position of G1's bid) + 7 × (position of G2's) + (position of G3's)

Positions count from 0 (0.01 → 0, 0.02 → 1, 0.04 → 2, …).

- Truthful (0.02, 0.04, 0.06) = 49·1 + 7·2 + 3 = **66**
- (0.02, 0.06, 0.06) = **73**
- (0.06, 0.08, 0.08) = **179**

### What the program does

```
for each of the 343 profiles:
    clear the market with the bids           -> price, q1, q2, q3
    check: supply = demand, no one above 700, marginal costs = price
    matched case:  quadratic true costs      -> social cost, 3 profits
    mismatch case: staircase true costs      -> social cost, 3 profits
    write one row
```

### Output files ([results/](results/))

| File | Contents |
|---|---|
| [payoffs.csv](results/payoffs.csv) | 343 rows: profile_id, price, each bid and output, social cost and 3 profits **for both cases**. This table **is the game**. |
| [benchmarks.json](results/benchmarks.json) | Optimum, best grid profile and attainability ratio for both cases, plus the largest numerical errors found (all about 10⁻¹³, i.e. rounding). |
| [metadata.json](results/metadata.json) | Exact configuration, code commit and file fingerprints (provenance). It states `"equilibria_computed": false` and `"solver": null`. |

Benchmark numbers:

| | Matched | Mismatch |
|---|---|---|
| Optimum c\* | 7,193.58 | 7,409.11 |
| Best grid profile | #66 → 7,193.58 | #73 → 7,451.73 |
| Attainability ratio | 1.000 | 1.00575 |
| Truthful bids (#66) | 7,193.58 | 7,709.96 |

### Testing

There are 15 automated tests in [tests/](tests/), all passing. Among other
things they check that:

- truthful bids reproduce the optimum,
- the capacity cap works,
- staircases match the quadratic at the knots,
- the merit order is correct,
- every one of the 343 rows has consistent costs and profits,
- rerunning gives identical files.

Numerical tolerances: supply/demand 10⁻⁸ MWh, cost 10⁻⁶ €, marginal price
10⁻⁹ €/MWh.

---

## 8. Step 6: the worst-case CCE

**Status: NOT implemented.** Next milestone (27 November).

### 8.1 Nash equilibrium: a first look

A Nash equilibrium is a profile where no generator can earn more by changing
only its own bid.

**Preliminary check (not part of the pipeline):** a one-off scan of all 343
profiles in `payoffs.csv` finds exactly **one** pure Nash equilibrium, the same
in both worlds:

  **h = (0.06, 0.08, 0.08), profile 179, price 27.56 €/MWh**

Every generator over-bids: G1 by 3×, G2 by 2× and G3 by 1.33×.

G1's check (G2 = G3 = 0.08, matched case):

| G1 bids | Price | q₁ | G1 profit |
|---|---|---|---|
| 0.02 (truth) | 17.94 | 700.0 | 7,655.20 |
| 0.04 | 22.97 | 574.2 | 9,891.17 |
| **0.06** | 27.56 | 459.4 | **10,550.58** |
| 0.08 | 30.62 | 382.8 | 10,257.51 |
| 0.16 | 36.75 | 229.7 | 7,912.94 |

| | Equilibrium cost | Optimum | Ratio |
|---|---|---|---|
| Matched | 8,044.82 | 7,193.58 | **1.118** |
| Mismatch | 8,740.39 | 7,409.11 | **1.180** |

### 8.2 Why the project uses CCE instead of Nash

1. There may be several equilibria, or none in pure bids, in other cost cases.
2. The market runs every day and generators **learn** from experience. Simple learning rules ("no-regret learning") lead to the set of CCE, not to a Nash equilibrium.
3. The PoA bound of section 9 is built to cover exactly the CCE.

### 8.3 What a CCE is

Picture a **lottery over bid profiles**, e.g. "40% profile A, 60% profile B".
A mediator draws a profile and tells each generator its bid. **Before** the
draw, each generator decides: follow the lottery, or ignore it and always bid
one fixed value b?

The lottery is a **CCE** if, for every generator and every fixed b, following
gives **at least as much expected profit** as always bidding b.

- A Nash equilibrium is a lottery with 100% on one profile, so **every Nash equilibrium is a CCE**.
- The set of CCE is larger, so the worst CCE is **at least as bad** as the worst Nash equilibrium.
- Therefore we already know: **worst-CCE ratio ≥ 1.118 (matched) and ≥ 1.180 (mismatch).**

### 8.4 Finding the worst CCE with a linear program

- **Unknowns:** σ(p) = probability of profile p, for all 343 profiles.
- **Maximise** expected social cost: Σₚ σ(p)·cost(p).
- **Subject to:**
  - σ(p) ≥ 0 and Σₚ σ(p) = 1 (a valid lottery);
  - for each generator i and each fixed bid b (3 × 7 = **21 constraints**):

    Σₚ σ(p)·[profitᵢ(p) − profitᵢ(p with i's bid replaced by b)] ≥ 0

    In words: on average, following beats always bidding b.

All numbers come from `payoffs.csv`. Solve it twice: once with the quadratic
columns (matched) and once with the block columns (mismatch).

**Output:** worst-CCE cost / optimum for each case, and the lottery σ that achieves it.

### 8.5 What must be built

- **An LP solver.** The project currently uses only standard-library Python. scipy (version 1.17.1 is installed on this machine) provides `scipy.optimize.linprog`. Adding it is a decision to confirm.
- A script (e.g. `run_cce.py`) that reads `payoffs.csv`, solves both LPs and saves results and metadata.
- **Independent checks:**
  - recompute all 21 deviation gains from the CSV for the returned σ;
  - check the result is ≥ 1.118 / 1.180;
  - check the result is ≥ the attainability ratio.

---

## 9. Step 7: the Price of Anarchy bound

**Status: NOT implemented.** Also due for the 27 November pilot.

### 9.1 What a bound is for

The worst-CCE LP gives the exact answer for our small grid. In larger or
continuous settings, computing equilibria is impossible. The course method
(**generalized smoothness**, Chandan et al.) gives a **guaranteed ceiling** on
the PoA **without computing any equilibrium**. RQ2 asks how good that ceiling
is in each world, i.e. how close it is to the exact worst CCE.

### 9.2 The idea in plain words

Pick a **reference profile** a′, one bid per generator. For any profile p,
imagine each generator **alone** switches from its bid in p to its reference
bid a′ᵢ, and add up how much profit each would lose by switching:

  Δ(p) = Σᵢ [ profitᵢ(p) − profitᵢ(a′ᵢ, others as in p) ]

**Fact from the CCE definition:** at any CCE, no fixed bid is better than
following, so **on average Δ ≥ 0**.

Now suppose we find numbers ν ≥ 0 and ρ such that for **every** profile p:

  **ν·Δ(p) + cost(p) ≤ ρ·cost(a′)**   (*)

Then, at any CCE: expected cost ≤ expected[ν·Δ + cost] ≤ ρ·cost(a′). The first
"≤" holds because the average Δ is ≥ 0; the second is (*) applied to every
profile.

So **every CCE costs at most ρ·cost(a′)**. Dividing by the optimum:

  **PoA ≤ ρ · cost(a′) / c\***

### 9.3 Computing it

For a fixed reference a′, this is a tiny LP:

- **Unknowns:** ρ and ν (just two numbers).
- **Minimise** ρ.
- **Subject to:** ν·Δ(p) + cost(p) ≤ ρ·cost(a′) for all 343 profiles, with ν ≥ 0.

Everything again comes from `payoffs.csv`. The course notes (Algorithm 1) also
use cutting planes and a golden-section search, because there the bids are
continuous (infinitely many constraints). **Our game is finite**, so all 343
constraints can be written down directly. No cutting planes are needed.

### 9.4 Matched vs mismatch: the adaptation

- **Matched case.** The course notes (Lemma 1) show that bidding a scaled version of the truth, h = ω·a, gives the optimal dispatch. With a′ = truthful (0.02, 0.04, 0.06), cost(a′) = c\*, so the bound is just ρ. (On our grid, ω = 1 is the only scaled-truthful profile available. For example, 0.5·a needs a 0.03 bid, which is not on the grid.)
- **Mismatch case.** Scaled-truthful bids are no longer optimal, so Lemma 1 fails. An optimal profile still exists, e.g. (0.020536, 0.06, 0.06), but it is not on our grid. Two options: (a) use a non-optimal grid reference, giving PoA ≤ ρ·cost(a′)/c\*, with the extra factor 1.00575 for a′ = #73; or (b) add 0.020536 to the grid, so cost(a′) = c\*.
- **Reference-selection rule (open decision).** Options:
  - use the best grid profile (#73), or
  - try **all 343 profiles as references** and keep the smallest valid bound. This is cheap: 343 tiny LPs.

  Every choice gives a valid bound; the rule only affects how tight it is.

### 9.5 The final consistency check

For each case the results must satisfy

  **1 ≤ best grid cost / c\* ≤ worst CCE cost / c\* ≤ bound**

Equivalently: optimum ≤ attainable ≤ worst equilibrium ≤ guaranteed ceiling.
A valid but loose bound is a reportable result, not a failure.

---

## 10. Step 8: main experiments and the report

**Status: NOT started.**

### Experiments ([work-plan.md](work-plan.md))

- **Main comparison:** three synthetic cost configurations (symmetric, moderately asymmetric, strongly asymmetric) × {matched, mismatch} = **6 games**. The pilot's (0.02, 0.04, 0.06) may count as one of them. The exact coefficients are **not fixed yet**.
- **Robustness:** a finer grid between the same bounds, then wider bounds, keeping the original bids and truthful bids in the grid.
- **Not included:** mismatch severity, number of blocks, scarcity sweeps.

### Report

At most **8 LaTeX pages** (excluding the title page). The focus is setup,
graphs and interpretation, with algorithms explained only briefly.

| Section | Pages |
|---|---|
| Motivation and research questions | 0.5 |
| Market, setup, method summary | 1.5 |
| Results, figures, interpretation | 4.5 |
| Limitations and conclusion | 1.0 |
| References | 0.5 |

Three key figures:

1. Paired inefficiency comparison: matched vs mismatch for each cost configuration.
2. Decomposition: representation loss vs strategic loss.
3. Bound vs exact worst CCE (scatter).

The setup must state tolerances, grid sizes, solver settings and other
numerical choices.

---

## 11. Status: done and to do

| Step | What | Status |
|---|---|---|
| 1 | Market model and quadratic optimum | ✅ Done and tested |
| 2 | Market clearing with capacity limits | ✅ Done and tested |
| 3 | Profits for both cases | ✅ Done and tested |
| 4 | Staircase costs and merit-order optimum | ✅ Done and tested |
| 5 | 343-profile payoff table, benchmarks, provenance | ✅ Done and tested (pilot only) |
| 6 | Worst-CCE LP | ❌ To do |
| 7 | PoA bound LP and reference rule | ❌ To do |
| 8a | Other cost configurations, 4-generator run, robustness | ❌ To do (configurations not chosen yet) |
| 8b | Figures and report | ❌ To do |

The pure Nash equilibrium in section 8.1 was a one-off check, not saved in the
project.

---

## 12. Open decisions

1. **LP solver:** add scipy as a dependency (recommended; simplest), or use another solver.
2. **Reference-selection rule** for the mismatch bound: best grid profile, or the best over all 343 references.
3. **The other two cost configurations:** the exact coefficients for "symmetric" and "strongly asymmetric".
4. **Robustness settings:** the finer grid and the wider bounds.
5. **Source of D = 1,148.4:** confirm in the paper (Section IV-A).

---

## 13. Timeline

| Date | Milestone | Status |
|---|---|---|
| 13 Nov | Agreed mathematical specification | In progress (decisions above) |
| 20 Nov | Verified market and benchmark calculations | ✅ Already done |
| 27 Nov | Pilot: worst CCE + bound, with residual checks | Next |
| 4 Dec | Main experiments and robustness | |
| 11 Dec | Figures and full draft | |
| 13 Dec | Reproducibility and page-limit review | |
| 14 Dec, 23:59:59 | Submission | |

---

## 14. Briefing for the supervisor meeting

**One-minute summary.** We study whether a mismatch between staircase-shaped
true costs and a quadratic-only bid format changes market inefficiency and the
quality of PoA bounds. Both worlds share the same market, bids and clearing;
only the true-cost shape differs. Staircases are built by chord interpolation
of the same quadratics, so the cost levels match and only the shape changes.

**Done:**

- A tested market model (15 tests) with capacity-constrained clearing.
- Physical optima for both cost models.
- The full 343-profile payoff table for the three-generator pilot, with costs and profits in both cases, plus provenance records.

**Key numbers so far:**

| | Matched | Mismatch |
|---|---|---|
| Optimum | 7,193.58 € | 7,409.11 € |
| Truthful bids | 7,193.58 € (ratio 1.000) | 7,709.96 € (ratio 1.041) |
| Best grid profile | ratio 1.000 | ratio 1.00575 |
| Pure Nash (0.06, 0.08, 0.08), preliminary | ratio 1.118 | ratio 1.180 |

**Observations worth mentioning:**

- With staircase costs, even honest bidding wastes 4%. The best grid bids still waste 0.575%, but that comes from the 7-value list: the optimum is reachable with bids (0.020536, 0.06, 0.06).
- The mismatch changes incentives. With rivals truthful, G2's best bid is 0.08 in the matched case but 0.06 in the mismatch case, because withholding saves only flat block costs.
- The only pure Nash equilibrium is the same profile in both worlds, but it is costlier relative to the optimum in the mismatch world (1.180 vs 1.118). The worst-CCE ratios can only be at least as large.

**Next (by 27 Nov):** the worst-CCE LP and the bound LP for the pilot, with
independent residual checks; then fix the remaining cost configurations.

**Questions to ask:**

1. Is adding scipy for the LPs acceptable?
2. For the mismatch bound, is a non-optimal grid reference with the factor cost(a′)/c\* acceptable, and which selection rule (best grid profile vs best over all references)?
3. Are the planned cost configurations (symmetric / moderate / strong asymmetry) fine? Any preferred coefficients?
4. Is it confirmed that D = 1,148.4 MWh matches the paper's setup?
5. Is reporting the pure Nash equilibrium alongside the worst CCE useful?

---

## 15. Files and commands

| Path | What it is |
|---|---|
| [README.md](README.md) | Project brief: objective, research questions, design |
| [work-plan.md](work-plan.md) | Milestones, experiment set, report structure |
| [pilot.json](pilot.json) | Pilot configuration (demand, capacities, costs, grid, tolerances) |
| [model.py](model.py) | Market model: costs, staircases, clearing, optima |
| [run_pilot.py](run_pilot.py) | Builds the 343-profile payoff table and benchmarks |
| [tests/](tests/) | 15 automated tests |
| [results/](results/) | `payoffs.csv`, `benchmarks.json`, `metadata.json` |
| [../references/](../references/) | Research paper and course algorithm notes |

Run from the repository root:

```bash
python3 -m unittest discover -s project/tests -v   # run the tests
python3 -m project.run_pilot                       # regenerate results
```
