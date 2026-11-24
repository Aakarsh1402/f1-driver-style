# 12 · Part 4: which approach? (slides 20–22 and backups, you present)

Q5 asked "classical or modern methods: which would we use, and why?". The answer has five sides (the "five
axes"): accuracy, data efficiency, transfer, interpretability, cost. Plus the honest negatives and the two
added questions that came back "no" (Q7, Q8).

---

## 1. Accuracy: tiers, not a ladder (slide 9, Aakarsh; the theory is yours)

**The problem with a ranking.** GRU 0.940, LSTM 0.939, LSTM 0.935, CNN 0.932… Differences in the third
decimal are mostly noise. Ranking them suggests a precision we don't have.

**The tier rule** (written in decisions.md on 16 Nov, *before* building the table):
1. A model's value is the mean over its seeds.
2. Two models **differ** if the paired 95% interval of their difference excludes 0 (for every pair of their
   seeds) **and** the difference is larger than the **seed noise floor** (0.0051, the biggest gap between two
   seeds of one model). Otherwise they're in the same tier.
3. Walk down the ranking: a model joins the current tier unless it differs from the tier's **first** model.

**The result** (`results/tables/tiers.md`):

| Tier | Models | R single |
|---|---|---|
| 1 | triplet embedding (M5); bidirectional GRU (3 seeds) | 0.947; 0.940 |
| 2 | LSTM no stem; LSTM stride-4 stem; **1D CNN** (3 seeds) | 0.939; 0.935; 0.932 |
| 3 | pretrained CNN fine-tuned; InceptionTime-lite; Transformer (every lap) | 0.915; 0.915; 0.912 |
| 4 | Transformer (≤ 25 laps per driver-session) | 0.899 |
| 5 | C1-LR + corner features | 0.884 |
| 6 | LDA; C1-LR | 0.874; 0.872 |
| 7 | RBF-SVM | 0.862 |
| 8 | random forest; C2 + corner features | 0.855; 0.854 |
| 9 | C2 (global masked LR) | 0.836 |
| 10 | pretrained CNN, linear probe | 0.690 |
| 11 | eigen-braking-zones | 0.663 |
| 12 | lap time only | 0.520 |

**The subtle point:** tiers are not perfectly clean. The GRU is in tier 1 because it doesn't differ from the
triplet model, yet **the GRU doesn't differ from the CNN either** (+0.008 [−0.003, +0.019]). Only the
**triplet model is clearly above the CNN** (+0.015 [+0.006, +0.023]). So the honest sentence is: "the GRU,
the LSTMs and the CNN are level; the triplet embedding is the only one clearly above; Inception and the
Transformer are clearly below; every deep model beats every classical one."

**Key paired differences against the CNN:** triplet +0.015 (above); GRU +0.008 (level); LSTM no-stem +0.007
(level); Transformer −0.020 (below); Inception −0.018 (below); pretrained fine-tuned −0.017 (below); best
classical −0.048 (below); C1-LR −0.061; C2 −0.097.

**The CNN with other inputs** (not ranked as models, they're inputs): team-centred +0.011 (just above),
+ corner features +0.007 (level), + pace +0.004 (level).

## 2. The RNN story (feedback point 1)

- They asked for an RNN. We built bidirectional LSTM and GRU (chapter 03 §5): a stride-4 conv stem, then the
  RNN over 256 steps, mean + max pooling, the masked head.
- Tuned on fold-0 validation: lr 0.002, 64 hidden units. "Last state" pooling (the textbook RNN classifier)
  lost 2–4 points.
- GRU chosen as the main RNN by the **5-fold validation mean** (0.948 vs 0.942), never by test.
- 5 folds: GRU 0.943 (seed 0), then seeds 1–2 (run on your laptop): **0.940 ± 0.003**. LSTM 0.935; LSTM with
  no stem 0.939.
- **Verdict:** level with the CNN. The RNN is a fine model for this data, but it doesn't beat the CNN, and it
  takes about twice the training time (87 vs 48 minutes for five folds).

> **If asked "why doesn't the RNN win if it suits sequences?":** "Within one lap, what identifies a driver
> is local: how he brakes into and exits each corner, about 300 m at a time. The CNN's windows are exactly
> that size. The RNN can carry information across the whole lap, but the lap-long context doesn't seem to
> add much."

## 3. The Transformer (feedback point 3b)

- Ours is an encoder-only patch Transformer (64 patches of 16 points, 3 layers, 4 heads). We asked the TA
  which type was meant; no answer, so no second type was built.
- Capped at 25 laps per driver-session (to keep epochs short before the mid-eval): 0.899. Uncapped: **0.912**.
  The cap cost 1.3 points, but even uncapped it is **clearly below the CNN** (−0.020 [−0.030, −0.011]), with
  4.5× the parameters and 4.8× the training time.
- **Why:** ~100,000 training laps per fold is modest for 635k parameters, and the CNN has locality built in.

## 4. Data efficiency: learning curves (E12, slide 21)

**Hypothesis H5 (8 Oct):** "with 10–50 laps per driver, hand-built features match or beat deep models";
classical models need less data.

**The experiment:** train every model on at most **k laps per driver per season**, k = 10, 25, 50, 100, 200,
all (~587). The same laps for every model. The small runs get as many training updates as a full run
("equal updates"), decided by a pilot, so a small-data model isn't simply under-trained.

| k (laps per driver-season) | 10 | 25 | 50 | 100 | 200 | all |
|---|---|---|---|---|---|---|
| C2 (12 lap features) | 0.781 | 0.811 | 0.819 | 0.831 | 0.832 | 0.836 |
| C2 + corner features | 0.788 | 0.820 | 0.829 | 0.846 | 0.852 | 0.854 |
| **CNN from scratch** | **0.844** | 0.900 | 0.920 | 0.922 | 0.926 | 0.930 |
| pretrained CNN, fine-tuned | 0.776 | 0.840 | 0.879 | 0.901 | 0.917 | 0.915 |
| pretrained CNN, frozen probe | 0.598 | 0.639 | 0.659 | 0.672 | 0.682 | 0.690 |

- **The curves never cross.** The CNN is above the classical model at every k, even with only 10 laps per
  driver (+0.063). **H5 data efficiency: not met.** A real surprise: the textbook expectation is that
  hand-built features win with little data.
- Why might the CNN win even at k = 10? It's a small CNN (140k weights) with strong built-in assumptions
  (local patterns, centring); and 10 laps per driver-*season* is still 10 × ~40 drivers' seasons of laps in a
  fold, all sharing one model.
- The CNN saturates early: k = 50 already gives 0.920 of its 0.930.

## 5. Pretraining (E11, E12) — a negative

- Masked reconstruction for 20 epochs, then probe or fine-tune (chapter 03 §8).
- Full data: fine-tuned **0.915** vs **0.932** from scratch (−0.017 [−0.033, −0.003]); probe 0.690.
- Learning curves: fine-tuned is **below** from scratch at **every k** (−0.068 at 10 laps, −0.015 with all).
- **H5 pretraining ("narrows the gap"): not met.** One seed (seeds 1–2 were cut to save ~14 h for other
  tests; E12's six data sizes agree).
- Why it may not help: every lap already has a label, so there's no shortage of supervised signal; and
  filling in masked traces teaches the network about circuits and physics (what laps look like), which is
  shared by both teammates, not about what separates them.

## 6. The triplet embedding (E13)

- 0.947, the highest single number (one seed), clearly above the CNN. See chapter 03 §9.
- **H5 representation ("a triplet embedding keeps the same driver close across seasons and teammates
  apart"): partly.** Teammates apart: yes. "Across seasons" wasn't tested as written (retrieval was within a
  fold's test laps).

## 7. Cost (E24, slide 20)

Training time for all five folds on our laptop (≤ 8 CPU threads), parameters, inference per lap:

| Model | Parameters | Train, 5 folds | Inference / lap | R single |
|---|---|---|---|---|
| C2 global masked LR | 12 per driver | **~15 s** | — | 0.836 |
| **1D CNN** | 140,064 | **48 min** | 0.19 ms | 0.932 |
| GRU | 59,808 | 87 min | 0.38 ms | 0.940 |
| LSTM, stride-4 stem | 72,352 | 66 min | 0.27 ms | 0.935 |
| LSTM, no stem | 58,112 | 292 min | 1.17 ms | 0.939 |
| Transformer, ≤ 25 laps | 634,624 | 125 min | 0.35 ms | 0.899 |
| Transformer, every lap | 634,624 | 230 min | 0.31 ms | 0.912 |
| InceptionTime-lite | 254,080 | 237 min | 0.81 ms | 0.915 |
| pretrained CNN (incl. pretraining) | 140,064 | 413 min | as the CNN | 0.915 |

- **The CNN is the best value:** the models level with or above it buy about a point for 2–6× the time.
- **Classical wins cost by ~200×** (seconds vs an hour), but the CNN is still under an hour on a laptop CPU.
- Every model infers in under ~1 ms per lap.

## 8. The five axes (Q5's answer)

| Axis | Classical | Modern | Winner |
|---|---|---|---|
| Accuracy (unseen circuits) | best 0.884 | CNN 0.932, GRU 0.940, triplet 0.947 | **modern**, by 5–10 points |
| Data efficiency | C2 0.781 at 10 laps | CNN 0.844 at 10 laps | **modern, at every k** |
| Transfer (later seasons, first-time pairings, 2026) | C2 0.751 / 0.694 / 0.667 | CNN 0.871 / 0.750 / 0.746 | **modern** (a tie car-agnostic on first-time pairings) |
| Weather (wet laps) | C2 0.792 | CNN 0.908 | **modern** on the level; neither loses much in rain |
| Interpretability | features *are* the explanation; sentences like "brakes 15 m later" | needs integrated gradients | **classical** |
| Cost | ~15 s | 48 min | **classical** |

> **Say it like this:** "Deep models win accuracy, data efficiency, transfer and weather; classical models
> win interpretability and cost. To explain a result to someone, show the classical model's sentences; for
> the best number, use the CNN, which is also the best value among the deep models."

## 9. The negatives (backup slide 26) — one line each

| What we tried | Result |
|---|---|
| Teammates converge over the years (E28, Q7) | 15 of 23 pairs move closer by distance; sign test p = 0.21: no evidence |
| A per-lap risk index (E29, Q8) | failed its own validation (deleted laps should score higher; AUC 0.307 in qualifying, below 0.5) |
| Eigen-braking-zones (E09) | 0.663, below every other classical model |
| Self-supervised pretraining (E11) | 0.915 vs 0.932; probe 0.690 |
| Letting corners shift (DTW, E15) | 0.612 → 0.561 at ±250 m |
| Transformer capped at 25 laps | 0.899 (0.912 uncapped) |

### Q7: do long-term teammates converge? (E28)
- 23 pairs that stayed together ≥ 2 seasons (e.g. HAM/BOT, VER/PER, LEC/SAI). Per pair, the slope of a
  measure against "seasons together"; convergence predicts slopes below 0 (harder to separate over time).
- Three measures: fixed-budget C1-LR accuracy (250 laps per driver, so a longer season doesn't help):
  13 of 23 down, p = 0.68; Mahalanobis distance between their mean styles: 15 of 23 down, p = 0.21; the CNN's
  accuracy: 10 of 23 down, p = 0.68.
- **No evidence of convergence.** Individual pairs go both ways (PER/VER harder, LEC/SAI easier). Years
  together also bring car changes and experience, so one pair proves nothing; only the test over pairs counts.

### Q8: is the faster teammate more consistent? A risk index? (E29)
- **Consistency:** per driver-session, the spread of lap times after removing tyre-age effects. The faster
  teammate is steadier in 45 of 81 pair-seasons (p = 0.37): **no**. Corner to corner: 51 of 85 (p = 0.08): no.
- **Risk index:** per lap, C = how committed (late braking, high apex speed, early throttle, as percentiles
  within the session) and K = atypical lifts; risk = their average z-score.
- **Validation (written beforehand):** laps deleted for track limits should have higher risk. They don't: in
  qualifying AUC **0.307** (below 0.5!), because most deleted qualifying laps are abandoned (the driver knows
  the lap is gone and backs off). On at-pace deleted laps AUC 0.497: no relation.
- So the index **failed its own validation**, and we **don't claim** the risk result (even though the faster
  driver had the *higher* risk index in 75 of 91 pair-seasons: an index that can't spot a risky lap can't
  tell us who takes more risk).

## 10. The hypothesis scorecard (backup slide 24)

Every hypothesis written on 8 Oct, with its threshold, scored by code from the results:
**14 met, 5 not met**, the rest partial or descriptive.
- **Met:** H1 (one lap works, lap time doesn't), H1′ traffic, race context, the car, H2 (circuits, later
  seasons), H3 (first-time pairings, car-agnostic), H3′ (2026, continuing pairs), H4 where, H4 agreement
  (weakly), H4 readable, H4 DTW, H5 accuracy, H5 architecture, Q6 (a) drift.
- **Not met:** H5 data efficiency, H5 pretraining, Q6 (c), Q7, Q8.
- "As expected": H1′ N-way (the car shows), H3 first attempt (E18 fails as expected).

## 11. The questions slide (slide 22)

"Style is real, lives in the braking zones and mostly travels; the extra questions came back no."
- **Yes:** Q1, Q1′, Q2, Q4. **Partly:** Q3 (above chance, far from intact), Q6 (a small drift). **No:** Q7, Q8, Q9.
  **Q5:** deep, the plain CNN.
- It's clickable (press **Q** from any slide, ↑ ↓ to pick a question); each answer links to its evidence slide.

---

## Check yourself

1. State the tier rule. Why is the GRU in tier 1 but "level with the CNN"?
2. What did the RNN experiment conclude?
3. Why is the Transformer below the CNN, and was the cap the reason?
4. What did the learning curves show, and why is it surprising?
5. Did pretraining help? Give the numbers.
6. Fill in the five axes.
7. Why don't we claim anything from the risk index?
8. What does Q7 conclude, and why can't one pair prove convergence?

### Answers (try first, then look)

1. Two models differ if the paired interval excludes 0 and the gap exceeds the seed noise floor (0.005);
   walking down, a model joins a tier unless it differs from the tier's first model. The GRU doesn't differ
   from the triplet model (tier 1's first) and doesn't differ from the CNN either: tiers aren't transitive.
2. GRU 0.940 (3 seeds), level with the CNN, at twice the training time; last-state pooling loses 2–4 points.
3. Too many parameters for the data and no built-in locality. Not only the cap: uncapped it's 0.912, still
   −0.020 below.
4. The CNN beats the classical models at every data size, even 10 laps per driver; we expected classical to
   win with little data (H5 not met).
5. No: fine-tuned 0.915 vs 0.932 from scratch; below at every k (−0.068 at 10 laps); probe 0.690.
6. Accuracy, data efficiency, transfer, weather → modern; interpretability, cost → classical.
7. It failed the validation written in advance (deleted laps don't score higher: AUC 0.307 in Q, 0.497 at
   pace).
8. No evidence (13/23, 15/23, 10/23; p ≥ 0.21). Years together also bring car changes and experience; only a
   test over many pairs separates a trend from noise.
