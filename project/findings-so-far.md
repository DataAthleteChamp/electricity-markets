# What We Have Found So Far

Three power plants (G1, G2, G3) must together produce **1,148.4 MWh**. Each
plant can produce up to **700 MWh**. We study two worlds that differ only in
the shape of the plants' **real** costs:

| World | Real cost of the plants | What the plants can bid |
|---|---|---|
| **Smooth (matched)** | A smooth curve: the cost per MWh rises gradually | A smooth curve |
| **Staircase (mismatch)** | A staircase: the cost per MWh is flat, then jumps | A smooth curve, the same as above |

The **mismatch** is that in the staircase world the plants must describe a
staircase using a smooth curve, which is impossible to do exactly.

---

## Step 1: The optimal cost, and what the mismatch does

### 1.1 The optimal cost (the target)

We imagine a **planner who knows every plant's real cost** and splits the
1,148.4 MWh so that the total cost is as low as possible. There are no bids
and no market. This gives the **optimal social cost**: the least money society
must spend.

**Smooth world.** Real cost = ½·a·q², with a = 0.02 (G1), 0.04 (G2) and 0.06 (G3).

- The cheapest split is where every plant's **marginal cost** (the cost of one more MWh) is equal. If one plant's next MWh were cheaper than another's, moving production to it would save money.
- Solving 0.02·q₁ = 0.04·q₂ = 0.06·q₃ with q₁ + q₂ + q₃ = 1,148.4 gives a common marginal cost of **12.528 €/MWh**.

| | Production | Real cost |
|---|---|---|
| G1 | 626.4 MWh | 3,923.77 € |
| G2 | 313.2 MWh | 1,961.88 € |
| G3 | 208.8 MWh | 1,307.92 € |
| **Total** | **1,148.4 MWh** | **7,193.58 €** |

**Staircase world.** Each plant's 700 MWh is cut into 3 blocks of 233.33 MWh,
each with a flat price per MWh. The blocks are built from the same smooth
curves (they match at 0, 233, 467 and 700 MWh), so only the shape differs.

| €/MWh | Block 1 (0–233) | Block 2 (233–467) | Block 3 (467–700) |
|---|---|---|---|
| G1 | 2.33 | 7.00 | 11.67 |
| G2 | 4.67 | 14.00 | 23.33 |
| G3 | 7.00 | 21.00 | 35.00 |

The cheapest split is to use the **cheapest blocks first** until 1,148.4 MWh is reached:

| Order | Block | €/MWh | MWh used | Running total |
|---|---|---|---|---|
| 1 | G1 block 1 | 2.33 | 233.33 | 233.33 |
| 2 | G2 block 1 | 4.67 | 233.33 | 466.67 |
| 3 | G1 block 2 | 7.00 | 233.33 | 700.00 |
| 4 | G3 block 1 | 7.00 | 233.33 | 933.33 |
| 5 | G1 block 3 | 11.67 | 215.07 | 1,148.40 |

| | Production | Real cost |
|---|---|---|
| G1 | 681.73 MWh | 4,686.89 € |
| G2 | 233.33 MWh | 1,088.89 € |
| G3 | 233.33 MWh | 1,633.33 € |
| **Total** | **1,148.4 MWh** | **7,409.11 €** |

**Results of 1.1:**

- **Optimal cost:** 7,193.58 € in the smooth world and 7,409.11 € in the staircase world. Every later result is compared with these targets.
- **The best split differs.** With staircases, G2 and G3 stop **exactly at the end of their cheap first block** (233.33 MWh), because their next block jumps to 14 € and 21 €.
- **The staircase target is about 3% higher.** The staircase lies slightly above the smooth curve between the matching points. That's why each world is compared with **its own** target.

### 1.2 What the mismatch does when plants bid honestly

Now there is **no planner**. A **market** decides, and it only sees the bids.
Suppose every plant is **honest** and bids its true smooth value: 0.02, 0.04
and 0.06.

The market thinks every cost rises smoothly, so it picks the same split as
the smooth planner: **G1 = 626.4, G2 = 313.2, G3 = 208.8**.

- **Smooth world:** this split *is* the optimum. Real cost = **7,193.58 €**, **0% extra**.
- **Staircase world:** we price the same split with the **staircase** costs:

| Block | €/MWh | Planner's split (optimal) | Market's split (honest bids) |
|---|---|---|---|
| G1 block 1 | 2.33 | 233.33 MWh → 544.44 € | 233.33 MWh → 544.44 € |
| G1 block 2 | 7.00 | 233.33 → 1,633.33 | 233.33 → 1,633.33 |
| G1 block 3 | 11.67 | **215.07** → 2,509.11 | **159.73** → 1,863.56 |
| G2 block 1 | 4.67 | 233.33 → 1,088.89 | 233.33 → 1,088.89 |
| G2 block 2 | **14.00** | **0** → 0 | **79.87** → 1,118.13 |
| G3 block 1 | 7.00 | **233.33** → 1,633.33 | **208.80** → 1,461.60 |
| **Total** | | **7,409.11 €** | **7,709.96 €** |

**The extra 300.84 € (4.1%)** comes from three differences:

| What the market does differently | MWh | €/MWh | Effect |
|---|---|---|---|
| G2 produces in its **expensive** block 2 | +79.87 | 14.00 | +1,118.13 € |
| G1 produces less in its block 3 | −55.33 | 11.67 | −645.56 € |
| G3 leaves part of its **cheap** block 1 unused | −24.53 | 7.00 | −171.73 € |
| **Net** | | | **+300.84 €** |

**Why it happens:** G2's real cost **jumps** from 4.67 € to 14 € per MWh at
233 MWh. Its smooth bid (0.04) can't show a jump: it tells the market that
G2's 240th MWh costs about 9.6 €, when it really costs 14 €. The market
believes the bid, sends G2 past its jump, and society pays more.

**Results of 1.2:**

| World | Optimal cost | Market with honest bids | Extra cost |
|---|---|---|---|
| Smooth | 7,193.58 € | 7,193.58 € | **0%** |
| Staircase | 7,409.11 € | 7,709.96 € | **4.1%** |

The plants are honest, so this 4.1% is caused **entirely by the mismatch**.
The optimal cost stays 7,409.11 €; 7,709.96 € is what the market actually
costs.

---

## Step 2: All bid combinations, and what we noticed

### 2.1 What we did

In reality the plants don't have to be honest. Each chooses its bid to make
the most **profit**. To know what they will do, we first need the result of
**every possible choice**.

- Each plant may bid one of **7 values**: 0.01, 0.02, 0.04, 0.06, 0.08, 0.16 or 0.32. These include the honest values, lower values, and much higher values.
- That gives **7 × 7 × 7 = 343 combinations**.
- For every combination the program:
  1. runs the market using only the bids, giving the price and each plant's production;
  2. computes the real total cost and each plant's profit (price × production − real cost), **in both worlds**.
- The results are saved in `results/payoffs.csv` (343 rows), and the best combination per world in `results/benchmarks.json`. The program is checked by 15 automated tests.

### 2.2 What we noticed

Finding 1 is saved by the program. Findings 2–5 come from our own analysis
of the table and are not yet produced by the program.

**Finding 1: In the staircase world, honest bids are not optimal, and our bid list can't reach the optimum.**

| | Smooth | Staircase |
|---|---|---|
| Optimal cost | 7,193.58 € | 7,409.11 € |
| Honest bids | 0% extra | 4.1% extra |
| **Best combination** | (0.02, 0.04, 0.06), the honest one: **0% extra** | **(0.02, 0.06, 0.06): 0.575% extra** |

- **Smooth world:** honest bidding is perfect.
- **Staircase world:** the best result on the list needs G2 to **over-state** its cost (0.06 instead of 0.04), so it stops near its jump (229.68 MWh instead of 313.2). It is still 0.575% above the optimum.
- **The 0.575% comes from our list of 7 values, not from the mismatch itself.** With the bids **(0.020536, 0.06, 0.06)** the market gives exactly the optimal split (681.73, 233.33, 233.33) and the optimal cost of 7,409.11 €. (Rule: bid = price ÷ desired production, here 14 ÷ 681.73 and 14 ÷ 233.33.) The value 0.020536 is just not on our list.
- **What the mismatch really does:** the optimum can only be reached with bids that **do not match the true costs**. Honest bids waste 4.1%.

**Finding 2: Bids change the result a lot.**

- The **price** ranges from **3.83 to 122.50 €/MWh**, depending only on the bids.
- The **real cost** ranges from the optimum up to **2.54 × the optimum**. The worst case is (0.32, 0.02, 0.01): the cheapest plant claims to be the most expensive and vice versa, so production goes to the wrong plants.

**Finding 3: Good outcomes are rarer in the staircase world.**

| Combinations whose cost is… | Smooth | Staircase |
|---|---|---|
| within 1% of the optimum | 1 | 1 |
| within 5% of the optimum | **40** | **18** |

With staircase costs, fewer bid combinations give a good result.

**Finding 4: The mismatch usually increases the waste, but not always.**

- In **227 of the 343** combinations (66%), the waste is higher in the staircase world.
- In the other 116 it is lower. For example, in the worst combination the cost is 2.54× the optimum in the smooth world and 2.50× in the staircase world.

So the answer depends on **which combination the plants actually choose**.
That is what the next step (the equilibrium) will tell us.

**Finding 5: Scaling all bids together doesn't change production.**

(0.01, 0.02, 0.04), (0.02, 0.04, 0.08), (0.04, 0.08, 0.16) and
(0.08, 0.16, 0.32) all give the **same production and the same cost**
(1.0102 × the optimum in the smooth world). If every plant multiplies its bid
by the same number, the market's split stays the same and only the price
changes. The course's upper-bound method (Lemma 1) relies on this property.

### 2.3 Summary

| Question | Answer so far |
|---|---|
| Optimal cost | 7,193.58 € (smooth), 7,409.11 € (staircase) |
| Waste with honest bids | 0% (smooth), **4.1%** (staircase), caused by the mismatch |
| Minimum waste on our 7-value list | 0% (smooth), **0.575%** (staircase) |
| Minimum waste with any bid value | 0% in both: the staircase optimum needs "dishonest" bids such as (0.020536, 0.06, 0.06) |
| Does the mismatch always increase waste? | No: in 66% of combinations, so it depends on what the plants choose |

**Next step:** find which combination the plants **actually choose** when
each one maximises its profit (the equilibrium, CCE). Then measure its waste
in both worlds and compare.
