# 02 · Your part: Part 1 since the mid-eval, and the decisions behind your slides

Four things we did after the mid-eval belong to your slides. Learn them properly. Then the design decisions
your slides rest on, because the evaluators asked for design decisions and the first ones come up during your
slides.

---

## 1. The mid-eval feedback, and the short answer to each (for the "since the mid-eval" slide)

At the mid-eval (Wed 4 Nov) Prof. Sai Kiran Bulusu and Sai Aditya gave three points. You'll build a slide on
this (chapter 04, task 4) and may present it, so know all three at this level. Neel knows the details of 1
and 3.

| They said | What we did | What we found |
|---|---|---|
| **Try an RNN** | bidirectional LSTM and GRU over the lap | GRU **94.0%** (3 seeds), level with the CNN (93.2%), not better |
| **The 52% lap-time baseline doesn't make sense; use F1; show where lap time works** | macro-F1 everywhere; explained the baseline; two stronger pace baselines; the big-gap pairs | lap time F1 **50.1%**; works only with a big gap (TSU–VER 2025: 66% single, 92% pairs) — **your part** |
| **Weather properly: a classifier per condition, route rain laps to the rain model** | wet label from tyres; dry, wet, pooled and fine-tuned models; each lap routed | routing **adds nothing** (+0.5 points, inside noise); rain doesn't change how separable teammates are |
| (and) **the right type of Transformer** | reran ours on every lap (it had been capped at 25 laps per driver-session) | **91.2%** (was 89.9%), still below the CNN |

Plus our own points: the deck now explains itself (same-lap pair, folds, metrics slides), and the braking-zone
features are on a slide.

---

## 2. Item T02: the F1 score (macro-F1)

**What F1 is.** For driver A:
- **precision** = of the laps the model *called* A, the share that really were A's;
- **recall** = of A's actual laps, the share the model called A;
- **F1** = 2 × precision × recall / (precision + recall): high only if both are high.
- **Macro-F1** = the average of A's F1 and B's F1, then averaged over pair-seasons like our main metric.

**What it showed:** for every model that uses the telemetry, macro-F1 equals balanced accuracy to three
decimals (CNN 0.932 / 0.932; LR 0.872 / 0.872). **Only lap time changes: 0.520 → 0.501.** The lap-time model
leans towards calling one driver of each pair more often; F1 punishes that lopsidedness. So F1 makes the
lap-time baseline look even weaker, which is right for a model that is mostly guessing.

**Where it is in the deck:** backup slide 25 ("Balanced accuracy and macro-F1 agree everywhere except where a
model is guessing"), with both formulas.

> **Say it like this:** "We added macro-F1 for every model, as you asked. It agrees with balanced accuracy
> everywhere except the lap-time model, which drops to 50%, because it leans towards one driver."

---

## 3. Item T03: why lap time fails, and where it works

**The evaluators' point:** "52% doesn't make sense as shown." Teammates *do* have different pace, so why can't
lap time tell them apart?

**The answer, in three numbers:**
1. Within **one race**, one driver's clean lap times vary with a typical spread of **0.89 s** (fuel burning
   off, tyres wearing, traffic).
2. Half of all teammate pairs differ by only **0.06 to 0.28 s per lap** on average.
3. So the pace gap is buried in the lap-to-lap noise. A single lap's time can't say who drove it.

**Evidence it's about the gap:** lap-time accuracy follows the size of the pair's pace gap (Spearman
correlation **0.71**). Only **3 of 86** pair-seasons reach 0.60; **24 are below 0.5**.

**Where lap time does work** (the evaluators asked for a "Verstappen–Hadjar type" pair):

| Pair | Gap (s/lap) | Lap time, single | Lap time, same-lap pairs |
|---|---|---|---|
| TSU–VER 2025 | 1.01 | 0.660 | **0.915** |
| GAS–VER 2019 | 0.88 | 0.635 | 0.819 |
| PER–VER 2024 | 0.61 | 0.592 | 0.776 |
| HAD–VER 2026 | 0.83 | 0.653 | — |

It works much better on **same-lap pairs**, because comparing both drivers' lap n removes the race's drift
(same fuel, same tyre phase): only the gap is left.

**Stronger pace baselines barely help:**
- lap time + top speed + mean speed: **0.540**;
- lap time corrected for fuel, tyre age and compound (a per-session fit over every driver's laps, no names
  used): **0.538**. For TSU–VER, where the gap is big, the correction helps a lot (0.660 → 0.830).

**And the telemetry doesn't need a gap.** Slide 8 puts one dot per pair-season: lap-time accuracy against the
pace gap (rising with the gap), and the CNN on the same pairs (high everywhere). The CNN's accuracy vs pace
gap: correlation **−0.21**; its error rate is flat across fast and slow laps. "Pairs with identical pace are
told apart almost as well as pairs a second apart."

> **Say it like this:** "Lap time moves by almost a second within a race from fuel, tyres and traffic, but
> most teammates are only a tenth or two apart. So lap time only works when one driver is much faster, like
> Tsunoda next to Verstappen. The telemetry doesn't need that gap."

---

## 4. Item T24 (E10b): the team-ID CNN

- The same CNN as our main model, but asked **"which team?"** among the 10 teams of that season.
- On circuits it never trained on: **94.6%** [92.8%, 96.1%]; top-3 99.2%; chance 10%.
- **Why it matters:** it's the cleanest demonstration of "the trap": the car is extremely visible in the data.
  Which is exactly why every other result separates teammates, who share the car.
- It isn't on a slide yet; chapter 04 adds it to slide 4's speaker notes.

> **Say it like this:** "A model asked for the team gets 95% from one lap. The car is the loudest signal in
> the data, so we never ask a question the car can answer."

---

## 5. Item T34 (E33): how many laps does it take?

**Question:** if we pool several laps of the same driver in the same race (average their scores, decide once),
how much better does it get?

| Model | 1 lap | 3 laps | 10 laps | 20 laps |
|---|---|---|---|---|
| lap time | 0.520 | 0.521 | 0.521 | 0.523 |
| logistic regression | 0.872 | 0.901 | 0.921 | 0.934 |
| CNN | 0.930 | **0.946** | 0.954 | 0.961 |
| GRU | 0.943 | **0.961** | 0.970 | 0.971 |

(Laps in a row, one race; seed 0 for the CNN and GRU.)

**Three readings:**
1. **Three laps already give most of the gain** (the GRU: 94.3% → 96.1%).
2. **Lap time stays at 52% however many laps you pool:** the information isn't there, so averaging doesn't
   create it.
3. **It saturates, and that tells us something.** If every lap were an independent vote right 93% of the
   time, a majority of 10 laps would be right **99.98%** of the time. Ten *consecutive* laps give only 95.4%.
   If we shuffle each driver's laps across the season first (so a block mixes different races), ten laps give
   **99.6%**. So the errors aren't random: they **cluster in particular races** (some races, a pair just looks
   different from usual). Laps in a row share fuel, tyres and traffic, so they're correlated.

**Why the slide uses consecutive laps, not shuffled ones:** shuffled would look better, but in practice you'd
have laps from one race.

> **Say it like this:** "Pool three laps from one race and the best model goes from 94 to 96%. It saturates
> because the mistakes come in whole races, not single laps. Lap time stays at 52% however many laps you
> pool."

**Also from E33: difficulty isn't pace.** Which pairs are hard? Lap-time accuracy rises with the pace gap
(ρ = +0.71), but the CNN's doesn't (ρ = −0.21). The hardest pairs for the CNN are about how similarly they
drive, not how fast they are (e.g. GAS/KVY at Toro Rosso, ~0.75).

---

## 6. The design decisions behind your slides

These are the ones the evaluators may ask during slides 1–10. One line of "why" each.

| Decision | Why | Evidence |
|---|---|---|
| **Teammates only** | a model for all drivers learns the car | 46% of errors to the teammate (4.9% chance); team-ID 94.6% |
| **One lap per decision** | the hardest, cleanest test; ~126k test laps | pooling studied separately (E33) |
| **Laps on distance** | the same index = the same place on track | — |
| **1024 points, not 200** | 200 points is coarser than the data in slow corners | CNN 86.6% at 200 vs 93% at 1024 |
| **Session centring** | removes the day's shared conditions; uses no names | worth 5–6 points |
| **No practice sessions** | unknown fuel loads and programmes | — |
| **Drop DRS** | in races it opens only within 1 s of the car ahead: it encodes traffic | — |
| **Folds by circuit** | random lap splits leak race conditions | every number on unseen circuits |
| **Balanced accuracy, per pair, averaged** | unequal lap counts; each pair counts once | — |
| **Same-lap pairs as a second metric** | the "same conditions" version, a ranking | CNN 98.7% |
| **Macro-F1 added** | asked at the mid-eval | only lap time moves |
| **Lap time as a baseline in every table** | "is it just pace?" | 52%, corrected 53.8% |
| **Bootstrap over circuits** | laps at one circuit are correlated | — |

---

## Check yourself

1. What did each of the three feedback points lead to, in one line each?
2. What is F1, and why does it only change the lap-time model?
3. Explain in three numbers why lap time fails.
4. Why does lap time work better on same-lap pairs?
5. What does the team-ID CNN show?
6. Why does pooling laps saturate?
7. Why folds by circuit?

### Answers (try first, then look)

1. RNN → GRU level with the CNN (94.0 vs 93.2); lap time → F1 50.1%, works only with a big gap (TSU–VER);
   weather → routing by tyres adds nothing.
2. The harmonic mean of precision and recall; macro = averaged over both drivers and then pairs. Only lap time
   leans towards one driver, which F1 punishes; telemetry models are balanced, so F1 = balanced accuracy.
3. 0.89 s lap-to-lap spread within a race; half of teammate gaps 0.06–0.28 s; only 3 of 86 pairs reach 0.60.
4. Same lap of the same race = same fuel and tyre phase, so the race's drift cancels and only the gap is left.
5. 94.6% for the team (10% chance): the car is very visible, so we only compare teammates.
6. Errors cluster in particular races; consecutive laps are correlated. Independent votes would give 99.98% at
   10 laps; we get 95.4% (99.6% if shuffled across races).
7. Laps of one race share conditions; a random split would let the model recognise the race.
