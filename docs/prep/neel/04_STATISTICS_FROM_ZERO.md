# 04 · Statistics from zero: how we measure and how sure we are

Every result in the talk is a number with an interval and sometimes a p-value. This chapter explains
each kind of number. The professor *will* ask what an interval means or why a test is the right one.

---

## 1. Accuracy, and why plain accuracy isn't enough

**Accuracy** = correct predictions / all predictions.

Problem: if driver A has 900 laps and driver B has 100, a model that always says "A" is 90% accurate
while knowing nothing. Our pairs often have unequal lap counts (a driver missed races, crashed out, was
replaced mid-season).

### Balanced accuracy (our "single-lap accuracy")
For one pair-season:
- **recall of A** = A's laps that the model called A / all of A's laps;
- **recall of B** = the same for B;
- **balanced accuracy** = (recall A + recall B) / 2.

The always-"A" model gets (1.0 + 0.0) / 2 = **0.5**, exactly chance, as it should. A tie (s exactly 0)
counts as half right.

### Then average over pair-seasons ("macro mean")
We compute balanced accuracy for each pair-season separately, then take the plain average over all pair-
seasons. Each pair counts once, however many laps it has. (A "micro" average would pool all laps and let
pairs with many laps dominate.) A pair-season needs **at least 20 scored laps per driver** to count.

**That number is what every table calls "R single" or "single-lap accuracy".** For the race test laps it
is averaged over **86** pair-seasons and **126,343** laps.

### Precision, recall, F1 and macro-F1 (added after the mid-eval)
The evaluators asked for an F1 score. For driver A:
- **precision** = of the laps the model *called* A, the share that really were A;
- **recall** = of A's real laps, the share the model called A;
- **F1** = 2·precision·recall / (precision + recall), their harmonic mean. It is high only if both are
  high.
- **Macro-F1** = (F1 for A + F1 for B) / 2, then averaged over pair-seasons like balanced accuracy.

**What it showed:** for every model that really uses the telemetry, macro-F1 equals balanced accuracy to
the third decimal (CNN 0.932 / 0.932, C1-LR 0.872 / 0.872). It only differs for the **lap-time model**:
balanced accuracy 0.520, macro-F1 **0.501**. The lap-time model leans towards calling one driver of a pair
more often than the other; F1 punishes that lopsidedness. So F1 made the lap-time baseline look even
weaker, as expected for a model that is guessing.

### Same-lap pair accuracy (the second headline metric)
Take lap 51 of LEC and lap 51 of SAI in the same race. Both went through the model. The pair is right if
**s(LEC's lap) > s(SAI's lap)** (with LEC as A). It's a **two-way forced choice under identical
conditions** (same lap, same fuel, same track state), so it's easier than a single lap on its own:
- CNN: **0.987** on same-lap pairs against 0.932 single-lap.
- In qualifying, "the same lap" means the k-th clean lap of each driver in the session (`push_k`).

---

## 2. Confidence intervals: "how sure are we?"

A **95% confidence interval (CI)** such as 0.932 [0.924, 0.941] is a range that would contain the true value
95% of the time if we repeated the study. Wide interval = unsure; narrow = sure.

### The bootstrap
We can't repeat the study (there is only one 2018–25 F1). The **bootstrap** fakes repeats:
1. Resample the data **with replacement** (some items picked twice, some not at all), same size as before.
2. Recompute the number.
3. Do this **1000** times. The middle 95% of the 1000 values (the 2.5th to 97.5th percentile) is the
   interval.

### The cluster bootstrap over circuits (what we do)
Laps from the same circuit are **not independent**: they share the track layout, the weather of those
weekends, the rubber. Resampling individual laps would pretend we have 126,000 independent facts and give a
fake-narrow interval. So we resample **whole circuits** (31 fold groups): each draw picks 31 circuits with
replacement and recomputes the accuracy from their laps. The interval then reflects "what if we'd had a
different set of circuits", which is the uncertainty that matters for "unseen circuits".

> **Say it like this:** "The interval is a bootstrap over circuits, because laps at one circuit are
> correlated. It answers: how much would the number move with a different set of tracks?"

**Note:** the CNN's three seeds give 0.930, 0.933, 0.933 (spread 0.003), but its interval is
[0.924, 0.941] (width 0.017). So **circuits, not seeds, are the main source of uncertainty**.

---

## 3. The permutation test: "is it better than chance?"

**Question:** could a model get this accuracy if drivers and laps had nothing to do with each other?

1. **Shuffle the driver labels** within each team-session (so the shuffle keeps the same number of laps per
   driver per race).
2. Recompute the accuracy with the shuffled labels. Do this **1000** times. That gives the **null
   distribution**: what accuracy looks like when there is no real link.
3. **p-value** = (1 + number of shuffles that scored at least the real accuracy) / 1001.

With 1000 shuffles the smallest possible p is 1/1001 ≈ **0.001**, so we report "p ≤ 0.001". Every
model's single-lap accuracy, even the lap-time model's 0.520, has p ≤ 0.001: real but tiny for lap time.

**What a p-value is:** the probability of a result at least this extreme *if the null hypothesis
(no effect) were true*. Small p = the result is hard to explain by chance. It is **not** the probability
that the hypothesis is true.

---

## 4. Comparing two models: paired differences

"Is the GRU (0.940) better than the CNN (0.932)?" Their two intervals overlap, but that's the wrong test:
the two models are tested on the **same laps**, so their errors are linked (a hard circuit is hard for
both).

**Paired bootstrap** (`evaluate.paired_diff`): in each of the 1000 draws, pick the circuits **once**, compute
**both** models' accuracy on them, and record the **difference**. The 95% interval of those differences is
the answer.
- If it **excludes 0** (e.g. +0.006 to +0.023), the models really differ.
- If it **includes 0** (e.g. −0.003 to +0.019), we can't tell them apart: they are **"level"** or in the
  same **tier**.

Results: GRU − CNN = +0.008 [−0.003, +0.019] → **level**. Triplet − CNN = +0.015 [+0.006, +0.023] →
**really above**. Transformer − CNN = −0.020 [−0.030, −0.011] → **really below**.

### Seeds and the "seed noise floor"
Training the same model with a different seed moves its accuracy a little. The largest difference between
two seeds of one model was **0.0051** (the GRU). So a difference smaller than ~0.005 between two models is
within seed noise, whatever the interval says. Our tier rule uses both (chapter 12).

---

## 5. Sign tests and sign-flip tests: "does it go the same way for most pairs?"

Some questions are about many pairs, e.g. "do teammates converge?" For each of 23 pairs we get one slope,
up or down.

**Sign test:** if there were no effect, each pair would go up or down with probability ½, like a coin. Count
how many go down. 13 of 23 going down is what a fair coin does easily: **p = 0.68**, no evidence. 63 of 81
going one way is very unlikely for a coin: **p < 0.001**.

**Sign-flip test** (used for Q3, first-time pairings): for each pairing we have (accuracy − 0.5). Under the
null, each of those differences is equally likely to be positive or negative. Flip their signs at random in
every possible way and see how often the average is as large as the real one. With 11 pairings it is
exact (2¹¹ = 2,048 combinations).

**Two-sided** = we count extreme results in either direction.

**The smallest possible p depends on how many items you have.** With 6 team-years (the seat placebo), even
6 out of 6 in the same direction gives p = 0.031 (2 × (½)⁶); it can't go lower.

---

## 6. Correlation: Spearman's ρ

**Correlation** measures how strongly two quantities move together, from −1 (opposite) through 0 (no
relation) to +1 (perfectly together).

**Spearman's ρ (rho)** first replaces each value by its **rank** (1st, 2nd, …), then correlates the ranks.
So it asks "when one is higher, is the other higher?" without caring about straight lines or outliers.

Ours:
- the lap-time model's accuracy vs the pair's pace gap: **ρ = +0.71** (lap time works when one driver is
  much faster);
- the CNN's accuracy vs the pace gap: **ρ = −0.21** (the CNN doesn't need a pace gap);
- E22, per (pair-season, circuit): the CNN's attention per corner vs how well that corner alone separates
  the pair: median **ρ = +0.184** (positive but weak).

---

## 7. Other tools you'll hear about

- **Standard error (SE):** how uncertain an average is: the standard deviation divided by √n. "Two SE
  apart" is a rough rule for "clearly different". We used a "2 SE" rule, fixed before looking, for the
  2026 vs earlier seasons comparison (2026 was only 1.1 SE below the lowest other season → "no clear
  change").
- **Welch's t-test:** compares two means (e.g. LEC's and SAI's mean braking point at one corner) without
  assuming equal spread. |t| > 3 means the difference is about 3 standard errors from 0: very unlikely by
  chance. Used for the "readable differences" (chapter 10).
- **AUC (area under the ROC curve):** for a score that should be higher for one group than another, AUC
  is the probability that a random member of group 1 scores higher than a random member of group 2. 0.5 =
  no relation, 1 = perfect. Used to validate the risk index (it failed: 0.497).
- **OLS slope:** the slope of the best-fitting straight line (ordinary least squares). Used per pair for
  "accuracy against years together" (Q7).
- **Mahalanobis distance:** distance between two average feature vectors, measured in units of the data's
  spread (and accounting for correlated features). Used in Q7 as a second measure of how different two
  teammates' styles are.

---

## 8. Rules we followed (they make the numbers trustworthy)

1. **One evaluator for every model.** `f1style/evaluate.py` computes every metric, interval and p-value.
   No number is computed in a notebook by hand.
2. **Every model is scored on exactly the same laps** (the "scored set", chapter 06).
3. **Thresholds are written before the result.** For each hypothesis we wrote what would count as a yes on
   8 Oct (the scorecard), and for each new test since the mid-eval we wrote "how to read it" before
   running it.
4. **Report every result, including bad ones.** Our backup slide "what didn't work" exists on purpose.
5. **Seeds:** main deep models at 3 seeds; everything else at seed 0, and we say "one seed" next to it.

---

## Check yourself

1. Why balanced accuracy and not plain accuracy?
2. What does "macro mean over pair-seasons" mean, and why do we use it?
3. Why is same-lap pair accuracy higher than single-lap accuracy?
4. Why do we bootstrap over circuits rather than over laps?
5. Explain the permutation test and why our smallest p is 0.001.
6. The GRU is 0.940 and the CNN 0.932. Is the GRU better? How do you know?
7. What did macro-F1 change, and why?
8. With 6 team-years all in one direction, why is p only 0.031?

### Answers (try first, then look)

1. Lap counts differ between teammates; a model that always says the driver with more laps would look good.
   Balanced accuracy averages the two recalls, so guessing gives 0.5.
2. Compute the number for each pair-season, then average them equally, so each pair counts once however
   many laps it has.
3. Two laps from the same lap of the same race share the conditions, so the model only has to rank them:
   a forced choice. Single laps must be judged alone.
4. Laps at one circuit are correlated; treating them as independent gives a falsely narrow interval. The
   uncertainty we care about is "a different set of circuits".
5. Shuffle drivers within each team-session 1000 times, recompute accuracy each time; p = (1 + shuffles
   ≥ real) / 1001. With 1000 shuffles the minimum is 1/1001.
6. Not shown. The paired difference is +0.008 [−0.003, +0.019], which includes 0, and it is near the seed
   noise. They're level.
7. Only the lap-time baseline: 0.520 → 0.501, because it calls one driver more often than the other, which
   F1 punishes. For telemetry models F1 equals balanced accuracy.
8. Under the null each direction is a coin flip: P(all 6 the same way) = 2 × (½)⁶ = 0.031. It can't go lower
   with 6 items.
