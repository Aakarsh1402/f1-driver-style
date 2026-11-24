# 06 · How we score a model (the benchmark)

The evaluators trusted our numbers at the mid-eval because the scoring is strict and the same for every
model. This chapter explains it. If you can explain this chapter on a whiteboard, half the viva is safe.

---

## 1. The main test: T1, "unseen circuit"

**Every headline number is measured on circuits the model never trained on.**

We split the **31 circuit groups** into **5 folds**. For each fold k:
- **test** = the circuits of fold k;
- **validation** = 3 circuits taken from the next fold (k+1), used only to stop training and choose
  settings;
- **training** = all the other circuits.

We train 5 models (one per fold), each tests its own fold's circuits, and the five sets of predictions are
pooled. **Every lap is tested exactly once, by a model that never saw its circuit.**

The folds (fold numbers as on the deck, 1–5):

| Fold | Circuits |
|---|---|
| 1 | Hockenheim, Jeddah, Montréal, Sochi, Spielberg, Yas Island |
| 2 | Budapest, Istanbul, Melbourne, Miami, Silverstone, Singapore |
| 3 | Barcelona, Las Vegas, Le Castellet, Mexico City, Sakhir (+ Sakhir Outer), Suzuka |
| 4 | Austin, Baku, Lusail, Mugello, Nürburgring, São Paulo, Zandvoort |
| 5 | Imola, Monaco, Monza, Portimão, Shanghai, Spa-Francorchamps |

(In the code and the result files the folds are numbered 0–4.) The folds were balanced by expected lap count
and written to `splits/t1_folds.json` on day 1; they are **never regenerated**.

**What trains and what tests:**
- training and validation use clean **race and sprint** laps;
- the test is on clean **race** laps (the headline, "R"), and secondarily clean **qualifying** laps ("Q":
  the model never trained on any qualifying lap, so it's a transfer test), and the race laps in **clean air**.

**Why by circuit, not a random split of laps?** Laps of the same race look alike: same weather, same grip,
same fuel phase, same traffic. If lap 30 of a race were in training and lap 31 in testing, the model could
recognise "that race's conditions" and score well without learning anything general. Splitting by whole
circuits closes that door: every circuit, with all its seasons, is either in training or in testing.

> **Say it like this:** "The folds are whole circuits. A random lap split would put laps of the same race in
> training and test, and they share weather, grip and traffic, so the number would be inflated. With
> circuit folds, every lap is scored by a model that has never seen that track."

## 2. The other test designs

| Name | Train | Test | Question |
|---|---|---|---|
| **T1** unseen circuit | other circuits, 2018–25 | the fold's circuits | Q1, Q2 (main benchmark) |
| **T2a** unseen circuit **and** future season | T1's training circuits, 2018–23 only | T1's test circuits, 2024–25 only | Q2, the hard version (E16) |
| **T2b** same circuit, next season | a pair at circuit c in year y | the same pair at c in y+1 | DTW and 1-NN (E15) |
| **T3** first-time pairing | everything before season s | pairings in s that never existed before | Q3 (E17) |
| **T4** car confound | as T1, but all drivers | as T1 | how much the car shows (E10, E10b) |
| **T5** 2026 reset | all of 2018–25 | 2026 pairs | Q3′ (E25) |

## 3. Which laps are scored (the "scored set")

A test lap is scored if:
1. it belongs to a **pair-season** (two regular teammates; substitutes don't count), and
2. that pair-season has **at least 100 clean training laps in that fold**, so a per-pair classifier can exist.

That gives **126,343 race laps in 86 pair-seasons** and **10,896 qualifying laps in 73 pair-seasons**. Then,
to be counted in an average, a pair-season needs **≥ 20 scored laps per driver**.

**Every model is scored on exactly this set** (`evaluate.scored_laps`). A model that can't score a lap (e.g.
no per-pair classifier) scores it as a tie (half right). That is how we can put 15 models in one table.

## 4. The score s and the metrics

Every model writes a **prediction file**: one row per scored lap with its score **s = score(A) −
score(B)**, A the alphabetically first driver. Then one evaluator (`f1style/evaluate.py`) computes, for
every model, the same things (chapter 04 explains each):
- **single-lap accuracy:** balanced accuracy per pair-season, then the macro mean over pair-seasons;
- **same-lap pair accuracy:** within each team-session, A's and B's laps with the same lap number form a pair;
  right if s(A's lap) > s(B's lap) (qualifying: the k-th clean lap of each);
- **macro-F1** (added after the mid-eval);
- a **95% interval** from 1000 bootstrap draws of circuits;
- a **permutation p-value** from 1000 label shuffles within team-sessions.

These go into one file, `results/summary.csv` (one row per experiment, model, variant, seed, split and metric;
about 1,250 rows). Every table, figure and slide reads that file. **No number is typed by hand.**

## 5. Why two headline numbers?

- **Single-lap** is the honest, hard one: one lap, no context. It is our headline.
- **Same-lap pair** answers a practical version: "here are both drivers' lap 51; which is which?" Same
  conditions for both, so it's a ranking task, and higher (CNN 0.987). At the mid-eval we couldn't define it
  on the spot; now slide 6 explains it with a picture.

## 6. The rules that keep the numbers honest

1. **Splits are frozen.** Written once, never regenerated.
2. **Validation only for choices.** Learning rates, model sizes, which RNN is "the main one", the C2
   penalty: all chosen on validation circuits, never on test results.
3. **One evaluator, one scored set** for every model.
4. **Pilot first.** Every script runs on the pilot subset and its numbers are compared with expected values
   before the full run.
5. **Seeds recorded.** Deep models: seed 0 by default, the main ones at 0, 1, 2; the seed is in every row.
6. **Predictions written down before reading.** For every hypothesis (8 Oct) and every new test since the
   mid-eval, the reading rule ("if X, it means Y") was written in the plan before the number existed.
7. **Every result is reported**, including the failures.

## 7. The parameters of the main training recipe (for reference)

- Optimiser AdamW, learning rate 0.002 (CNN, RNNs), 0.00025 (Transformer), weight decay 0.01, batches of 256.
- At most 15 epochs; early stopping on validation accuracy with patience 2.
- Normalisation statistics from 5,000 training laps of the fold (never from test laps).
- 8 CPU threads on a laptop; no GPU. The CNN takes ~10 minutes a fold, 48 minutes for all five.

---

## Check yourself

1. In fold 1, which laps train, which validate, which test?
2. Why are qualifying laps a transfer test in T1?
3. What two conditions make a test lap "scored"?
4. Why is it important that every model is scored on the same set?
5. What does one row of a prediction file contain?
6. Name four of our seven honesty rules.

### Answers (try first, then look)

1. Test: fold 1's circuits (Hockenheim, Jeddah, Montréal, Sochi, Spielberg, Yas Island). Validation: 3
   circuits from fold 2. Training: everything else. Train and validation use clean R+S laps; the test uses
   clean R laps (and Q, and clean-air R).
2. The models only ever train on race and sprint laps; qualifying laps are different (low fuel, new tyres,
   maximum attack), so scoring them tests whether style carries over.
3. It belongs to a pair-season (two regular teammates), and that pair-season has ≥ 100 clean training laps in
   the fold.
4. Otherwise differences between models could come from different laps (easier pairs, fewer circuits), not
   from the models.
5. lap_uid, the score s, the model, the variant, the fold, the seed and the split.
6. Frozen splits; validation-only choices; one evaluator and scored set; pilot first; seeds recorded;
   reading rules written before results; every result reported.
