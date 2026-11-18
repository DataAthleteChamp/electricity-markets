# Progress Update: Bidding-Language Restrictions and the Price of Anarchy

Supervisor meeting, 13 November 2026

## The project in two sentences

Generators can only send **smooth (quadratic) bids**. We compare two cases: in
one their real costs are smooth too, and in the other their real costs are a
**staircase**. In both cases we want to know how much money strategic bidding
wastes, and how good the course's upper bound on that waste is.

## What we have done

**1. Built the market.** A Python program with 3 generators (700 MWh each) and
a demand of 1,148.4 MWh. It takes the bids and finds the price and how much
each generator produces.

**2. Built the two cost cases.**

- **Smooth:** ½·a·q² with a = (0.02, 0.04, 0.06).
- **Staircase:** made from the same curves, with 3 blocks per generator and a flat cost per MWh in each block. The staircase matches the curve at 0, 233, 467 and 700 MWh, so the only difference between the two cases is the shape.

**3. Found the cheapest possible cost** in each case, using the true costs:

- Smooth: 7,193.58 €
- Staircase: 7,409.11 €

This is the target we compare against.

**4. Computed every bid combination.** Each generator picks one of 7 bid
values, which gives 343 combinations. For each one we stored the price, the
production, the real total cost and each generator's profit, in both cases.
The program is checked by 15 automated tests.

**5. First result: with staircase costs, the bid format itself wastes money.**

| | Smooth costs | Staircase costs |
|---|---|---|
| Everyone bids honestly | 0% above the cheapest cost | 4.1% above |
| Best bid combination on our 7-value list | 0% above | 0.575% above |

A smooth bid can't describe a staircase, so honest bidding is no longer
optimal. The optimum can still be reached, but only with "dishonest" bids:
(0.020536, 0.06, 0.06) gives exactly the cheapest cost. Our list doesn't
contain 0.020536, which is why the best on the list is 0.575% above.

**6. Early check, not final.** The only Nash equilibrium is the same bid
combination in both cases. It wastes **11.8%** with smooth costs and **18.0%**
with staircase costs.

**Next step (by 27 Nov):** compute the worst-case equilibrium (CCE) and the
upper bound for both cases.

## Three questions

### 1. In the staircase case, what should the bound compare against?

The course method works by comparing every bid combination with **honest
bidding**, because with smooth costs honest bidding gives the cheapest
production. With staircase costs this is no longer true: honest bids waste
4.1%. The cheapest cost is only reached with bids that don't match the true
costs, such as (0.020536, 0.06, 0.06), and that profile is not on our list.

**Our options:** (a) compare against the best combination on the list and
accept a slightly larger bound (× 1.00575), or (b) add the optimal bid
0.020536 to the list, so the bound can compare against a truly optimal
profile.

**Question:** which is the better way to adapt the method? Or do you have a
different approach in mind?

### 2. Is a fixed list of 7 bid values acceptable, or do you expect continuous bids?

We let each generator choose from 7 values (0.01 to 0.32). This makes the
game small, so we can compute the **exact** worst equilibrium and compare the
bound against it. The course algorithm (cutting planes) is designed for
continuous bids, where the exact equilibrium can't be computed.

**Question:** is the fixed-list approach fine for the main results, with a
finer list as a robustness check? Or should we also run the continuous-bid
algorithm?

### 3. Which cost settings make the comparison meaningful?

We plan 3 settings × 2 cases = 6 games:

- equal costs;
- moderately different costs, e.g. our current (0.02, 0.04, 0.06);
- very different costs.

We build each staircase from its smooth curve so that only the shape differs.

**Question:** is this the right way to pair the two cases, and which cost
values would best show the effect of the mismatch?
