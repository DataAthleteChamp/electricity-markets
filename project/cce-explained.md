# How the CCE Works in Our Market

This document explains the coarse correlated equilibrium (CCE) step by step,
using only numbers from our own game. All numbers are for the **smooth-cost
case** unless stated otherwise. The staircase case works the same way; only
the profits are different (Section 9).

**Reminder of the game.** Three plants (G1, G2, G3) each choose one bid from
the list 0.01, 0.02, 0.04, 0.06, 0.08, 0.16, 0.32. The market takes the three
bids, sets a price and splits the 1,148.4 MWh. Each plant earns
**profit = price × its MWh − its true cost**. There are 7 × 7 × 7 = 343
possible bid combinations, and we know the price, production, cost and
profits for every one of them.

---

## 1. The idea in one paragraph

A **Nash equilibrium** is *one* bid combination where every plant is happy
with its own bid. A **CCE** is a *pattern* of combinations over many days,
for example "65.6% of days this combination, 17% that one, …", where every
plant is happy to keep following the pattern rather than using one fixed bid
of its own every day. The first checks each day on its own. The second checks
only the average over all days. That's the whole difference, and everything
below follows from it.

---

## 2. Start with Nash: one combination, checked on its own

Our Nash equilibrium is **(0.06, 0.08, 0.08)**. To check it, we take each
plant, keep the other two fixed, and try all 7 of its possible bids:

| Plant's own bid → | 0.01 | 0.02 | 0.04 | 0.06 | 0.08 | 0.16 | 0.32 |
|---|---|---|---|---|---|---|---|
| G1 profit (others: 0.08, 0.08) | 7,655 | 7,655 | 9,891 | **10,551** ← its bid | 10,258 | 7,913 | 5,047 |
| G2 profit (others: 0.06, 0.08) | 962 | 962 | 5,619 | 6,976 | **7,122** ← its bid | 5,750 | 3,705 |
| G3 profit (others: 0.06, 0.08) | −3,938 | −3,938 | 2,809 | 5,232 | **5,935** ← its bid | 5,339 | 3,582 |

Each plant's current bid gives its highest profit, so **nobody wants to
move**: it's a Nash equilibrium. The total cost is 8,044.82 € (1.118 × the
optimum).

**A combination that fails.** Honest bids (0.02, 0.04, 0.06) are *not* a Nash
equilibrium: G1 earns 3,924 € there, but 5,564 € if it switches to 0.04
(+1,640 €). So honest bidding is not stable.

**Key point:** Nash is a very strict test. *Every* plant must be happy *in
that one combination*. In our game only one of the 343 combinations passes.

---

## 3. From one combination to a pattern over days

Now imagine the market runs **every day for 1,000 days**. The bids don't have
to be the same every day. Suppose that, looking back, this is what happened:

| Bids (G1, G2, G3) | Number of days | Share of days |
|---|---|---|
| (0.16, 0.06, 0.06) | 656 | 65.6% |
| (0.32, 0.02, 0.32) | 170 | 17.0% |
| (0.04, 0.32, 0.32) | 108 | 10.8% |
| (0.32, 0.32, 0.02) | 35 | 3.5% |
| (0.16, 0.08, 0.08) | 32 | 3.2% |
| **Total** | **1,000** | **100%** |

This list of combinations with their shares of days is what we call a
**lottery** (or "distribution"). The word "lottery" is used because you can
also think of it as: each morning, a combination is drawn at random with
these probabilities.

**So yes: 65.6% means that on 65.6% of the days the plants bid
(0.16, 0.06, 0.06), on 17% of the days (0.32, 0.02, 0.32), and so on.**

What happens on these days:

| Bids | Price (€/MWh) | Production G1 / G2 / G3 (MWh) | Total cost (€) | Cost / optimum |
|---|---|---|---|---|
| (0.16, 0.06, 0.06) | 29.01 | 181 / 484 / 484 | 12,019 | 1.671 |
| (0.32, 0.02, 0.32) | 71.74 | 224 / **700** / 224 | 11,811 | 1.642 |
| (0.04, 0.32, 0.32) | 71.74 | **700** / 224 / 224 | 7,413 | 1.031 |
| (0.32, 0.32, 0.02) | 71.74 | 224 / 224 / **700** | 16,208 | 2.253 |
| (0.16, 0.08, 0.08) | 36.75 | 230 / 459 / 459 | 11,078 | 1.540 |

The average cost over all days is **11,602 €**, which is **1.613 × the
optimum** of 7,193.58 €.

---

## 4. Where do the probabilities come from?

This is the most confusing part, so let's be precise.

**We did not observe them, and they are not a prediction.** Nobody ran the
market for 1,000 days. The probabilities are the answer to a question we ask
the computer:

> "Of all possible lotteries that pass the CCE test (Section 5), which one
> gives society the **highest average cost**?"

The computer (a linear program) is free to choose **any** probabilities for
the 343 combinations, as long as:

1. they are all zero or positive;
2. they add up to 100%;
3. the lottery passes the CCE test.

It then picks the probabilities that make the average cost as high as
possible. The result is the table above. The 338 other combinations got 0%.

So 65.6% is **not** "what the market will do". It is "the most damaging
pattern the market *could* settle into, without any plant wanting to leave
it". That's why it's called the **worst** CCE.

**Then where would a real pattern come from?** In reality, plants adjust
their bids day by day based on experience: "Bidding high worked yesterday, so
I'll try it again", and so on. A known result in game theory says that if
every plant adjusts in a sensible way, meaning it makes sure that, looking
back, no single fixed bid would have earned it more, then the record of what
happened becomes a CCE over time. **Which** CCE you end up in depends on how
the plants learn, so we can't predict it. That's why we look at the worst one:
it's a guarantee that covers all of them.

---

## 5. The CCE test: 21 checks

A lottery passes the test if **no plant could have earned more on average by
ignoring the pattern and using one fixed bid every day**, while the other two
keep following the pattern.

- Each plant has 7 possible fixed bids, and there are 3 plants, so there are
  **3 × 7 = 21 checks**.
- Each check compares two averages: following the pattern vs. always bidding b.

### One check done fully by hand: "should G1 always bid 0.06?"

On each day, G1's profit if it follows the pattern, and if it bids 0.06
instead (the other two plants keep their bids):

| Day type | Share | G1 follows | G1 bids 0.06 | Difference | × share |
|---|---|---|---|---|---|
| (0.16, 0.06, 0.06) | 65.6% | 4,932 | 7,327 | **+2,395** | +1,570 |
| (0.32, 0.02, 0.32) | 17.0% | 15,582 | 7,129 | −8,453 | −1,436 |
| (0.04, 0.32, 0.32) | 10.8% | 45,321 | 45,321 | 0 | 0 |
| (0.32, 0.32, 0.02) | 3.5% | 15,582 | 7,129 | −8,453 | −292 |
| (0.16, 0.08, 0.08) | 3.2% | 7,913 | 10,551 | **+2,638** | +85 |
| **Average gain from always bidding 0.06** | | | | | **−73 €** |

Look at what happens:

- On the most common day (65.6%), G1 **does regret** its bid: 0.06 would have
  earned 2,395 € more. That day is **not** a Nash equilibrium.
- But on the (0.32, …) days, bidding 0.06 would **lose** G1 8,453 €, because
  there G1 benefits from the high price.
- G1 can't use 0.06 only on the days where it helps. A fixed bid means
  **every day**. On average, 0.06 loses 73 €, so G1 has no reason to leave
  the pattern.

**Check passed** (the average gain is ≤ 0).

### All 21 checks

Average daily profit if the plant follows the pattern, or if it uses one fixed
bid every day:

| | Follow | 0.01 | 0.02 | 0.04 | 0.06 | 0.08 | 0.16 | 0.32 |
|---|---|---|---|---|---|---|---|---|
| G1 | **11,555** | 8,295 | 8,874 | 10,939 | 11,482 | 11,555 | 11,555 | 10,210 |
| G2 | **15,552** | 9,658 | 9,792 | 12,591 | 14,359 | 14,836 | 15,552 | 14,268 |
| G3 | **10,213** | −1,239 | −272 | 4,305 | 7,426 | 8,739 | 10,213 | 10,014 |

In every row, no fixed bid gives more than following. Some fixed bids give
**exactly the same** (G1: 0.08 and 0.16; G2: 0.16; G3: 0.16). These are the
checks that are "just barely" passed. That's typical of a worst case: the
computer pushes the pattern as far as it can until some checks are right at
the limit. One more step towards a worse pattern, and a plant would leave.

---

## 6. There are many CCEs, and the worst one is just one of them

**Your question: "Other scenarios have different probabilities?"**
**Yes.** Any lottery that passes the 21 checks is a CCE, and there are
infinitely many of them. Here are four, all computed from our game:

| CCE | What it looks like | Cost / optimum |
|---|---|---|
| **Best CCE** (cheapest possible) | 43.6% honest bids (0.02, 0.04, 0.06), the rest spread over 5 other combinations | **1.016** |
| **Nash equilibrium** | 100% on (0.06, 0.08, 0.08) | **1.118** |
| **Half Nash, half worst** | 50% (0.06, 0.08, 0.08) + 50% the worst pattern | **1.366** |
| **Worst CCE** | The table in Section 3 | **1.613** |

What this shows:

1. **A Nash equilibrium is a special CCE**: a "lottery" that puts 100% on one
   combination. It passes all 21 checks automatically.
2. **Mixing two CCEs gives another CCE.** If both patterns pass every check
   on average, any mix of them does too. So between 1.016 and 1.613 there is a
   whole range of possible stable patterns.
3. **CCE can be better than Nash too.** The best CCE (1.016) is cheaper than
   the Nash equilibrium (1.118). A CCE isn't always bad; the set just contains
   many outcomes, from very good to very bad.
4. **Not every lottery is a CCE.** For example, "100% honest bids" fails,
   because G1 gains 1,640 € by always bidding 0.04.

Picture it as a range of possible outcomes:

```
 cost / optimum:  1.00     1.016        1.118            1.366          1.613
                  |  best CCE |   Nash   |  50/50 mix      |   worst CCE  |
                  |<------------------ all CCE outcomes ----------------->|
```

---

## 7. Why we use the worst CCE

We can't predict **which** CCE the plants will end up in. That depends on how
they learn and adjust. So we ask the safe question:

> "What is the **worst** that can happen, as long as the plants are in some
> stable pattern?"

The answer is the worst CCE: **1.613**. It is a guarantee: **no matter which
CCE the market settles into, society pays at most 61.3% more than
necessary.** This number is the **Price of Anarchy (PoA)**.

If we used the Nash equilibrium (1.118) instead, we'd be assuming the plants
settle exactly on that one combination. Learning plants don't necessarily do
that, so the guarantee would be wrong.

---

## 8. The real difference between Nash and CCE

| | Nash equilibrium | CCE |
|---|---|---|
| What it is | One combination, played every day | A pattern: different combinations on different days, with shares |
| What is checked | **Each day on its own**: in that combination, no plant gains by changing its bid | **The average over all days**: no plant gains by always using one fixed bid |
| Can a plant regret its bid on some day? | No, never | Yes, as long as it gains on other days |
| How many in our game | 1 | Infinitely many |
| Range of costs | 1.118 | From 1.016 to 1.613 |
| How we find it | Check all 343 combinations | A linear program chooses the probabilities |
| Where it comes from in reality | Assumes plants find one stable point and stay | The natural result of plants learning over time |

**Why the CCE can be much worse than Nash.** For a single combination to be
stable, every plant must be happy *in it*. Bad combinations, where the
cheapest plant overbids, always leave some plant wanting to move, so they
can't be Nash equilibria. A pattern can contain those bad combinations,
because each plant's bad days are paid for by its good days:

- On (0.16, 0.06, 0.06), G1 loses out, but G2 and G3 earn well.
- On (0.04, 0.32, 0.32), G1 earns 45,321 €, its best day.
- On (0.32, 0.02, 0.32) and (0.32, 0.32, 0.02), G2 and G3 take turns producing
  at full capacity at a price of 71.74 €/MWh.

The plants effectively **take turns** having good days, and the price is
high on every day. They all earn more than at the Nash equilibrium (G1: 11,555
vs 10,551 €; G2: 15,552 vs 7,122 €; G3: 10,213 vs 5,935 €). Society pays for
this: 11,602 € instead of 8,045 € at Nash, or 7,194 € at the optimum.

Nobody needs to coordinate this. It's just a pattern that **no plant has a
reason to break**, because no fixed bid would do better on average.

---

## 9. The staircase case

Everything works exactly the same, with one difference: the plants' **true
costs** are the staircase, so their **profits** are different, and therefore
the 21 checks are different. The computer finds a different worst pattern:

| Share | Bids (G1, G2, G3) | Cost / optimum |
|---|---|---|
| 48.7% | (0.16, 0.08, 0.08) | 1.507 |
| 20.3% | (0.32, 0.02, 0.32) | 1.605 |
| 17.6% | (0.32, 0.08, 0.08) | 1.854 |
| 9.7% | (0.32, 0.32, 0.02) | 2.196 |
| 3.8% | (0.04, 0.32, 0.32) | 1.014 |
| **Worst CCE** | | **1.636** |

The idea is the same: G1 often overbids, and the plants take turns being the
low bidder. The worst pattern is slightly more costly (1.636 vs 1.613).
Comparing these two numbers is RQ1.

---

## 10. Summary

1. **Lottery = pattern over days.** 65.6% means on 65.6% of the days the
   plants bid (0.16, 0.06, 0.06).
2. **CCE test (21 checks):** no plant earns more on average by using one fixed
   bid every day instead of following the pattern.
3. **The probabilities are chosen by the computer**, not observed: it picks
   the pattern with the **highest average cost** that still passes all 21
   checks. That's the worst CCE.
4. **There are infinitely many CCEs** (in our game from 1.016 to 1.613). The
   Nash equilibrium (1.118) is one of them.
5. **Nash checks each day on its own; CCE checks only the average.** That
   looser test lets bad combinations into the pattern, because bad days are
   paid for by good days.
6. **PoA = worst CCE ÷ optimum** = 1.613 (smooth) and 1.636 (staircase). It is
   a guarantee for any stable pattern the plants could learn their way into.
