# 07 · Our models, one by one

Chapters 02 and 03 explained the methods in general. This chapter is about **our** versions: the one
idea they all share (the teammate-masked head), then a card per model with its settings and number, and
the naming scheme you'll see in tables (E-codes and variants).

---

## 1. The idea every model shares: the teammate-masked head

**Every** model in the project, classical or deep, ends the same way:

  encoder → a vector z describing the lap → **one weight row per driver** → a score per driver

- For **C2** (classical), z is the 12 standardised lap features, and the "encoder" does nothing.
- For the **CNN, GRU, Transformer, …**, z is the 64-number embedding the network learned.

There are about 43 drivers in 2018–25, so the head has ~43 rows. But when we train on a lap, we only let the
model choose between **the drivers in that lap's team-session** (normally the two teammates). Technically:
before the softmax, every other driver's score is set to −∞ (masked out), so the loss is just "LEC or SAI?"
for a Ferrari lap.

With two drivers, the softmax becomes a logistic regression on the difference (chapter 02):

  **s = score(A) − score(B) = (W_A − W_B) · z**

**Why do it this way, rather than one classifier per pair?**
1. **One model for every pair.** It is trained on all teams' laps at once, so it can learn patterns shared
   across pairs (more data per weight).
2. **It makes Q3 possible.** Each driver has *one* weight row, learned against all of his past teammates.
   So for a pairing that has never happened, say HAM with LEC in 2025, we can still compute W_HAM − W_LEC.
   A per-pair classifier can't exist for a pair that never raced together.
3. **The two branches differ only in z.** C2 and the CNN have exactly the same head and loss, so "classical
   vs deep" compares the representation (12 numbers vs learned features), not the classifier.

**A subtle point the professor might ask (identifiability).** Because the model only ever compares
teammates, adding the same vector to *every* driver's row changes no comparison at all. So individual rows
are not pinned down, only **differences between drivers connected by the teammate graph**. HAM and LEC
had never been teammates before 2025, but the graph links them through a chain of past teammates (six
steps), so W_HAM − W_LEC is meaningful. Two drivers with no path between them could not be compared. That's why Q3
only tests "predictable" first-time pairings: both drivers linked in the graph and each with ≥ 200 earlier
clean laps.

> **Say it like this:** "Every model has one weight vector per driver, and the softmax only runs over the
> two teammates of each lap, so the score is W_A minus W_B times the lap's representation. That gives one
> model for all pairs, and it's what lets us score teammates who have never been paired before."

**The per-pair models (C0, C1)** are the exception: one small classifier per pair-season, trained on that
pair's laps only, applied only to that pair's test laps. They are the classical accuracy reference.

---

## 2. Model cards

### C0: lap time only (the pace baseline)
- LR per pair-season on the session-centred lap time. Variants after the mid-eval: `pace3` (+ top speed,
  mean speed) and `pace_adj` (lap time corrected for fuel, tyre age and compound with a per-session fit).
- **0.520** (macro-F1 0.501); pace3 0.540; pace_adj 0.538. A mandatory row in every table.

### C1: per-pair classical models on the 12 lap features
- LR (C = 0.3), LDA, RBF-SVM (C = 1, gamma "scale"), random forest (300 trees, min leaf 5). Features centred
  per session, then standardised on the training part.
- **LR 0.872, LDA 0.874, SVM 0.862, RF 0.855.** With the 10 corner features added (E08): **LR 0.884**, the
  best classical number.

### C2: the global teammate-masked logistic regression
- The masked head on the 12 standardised features. Fitted with L-BFGS (an optimiser for smooth problems).
  Penalty λ chosen on fold 0's validation circuits from {0, 1e-5, 1e-4, 1e-3}: λ = 0.
- **0.836**; with corner features 0.854. Costs 3.6 points against per-pair LR but serves every pair and makes
  Q3 possible. Trains in ~15 seconds for all five folds.

### C3: eigen-braking-zones (PCA)
- Speed, throttle, brake windows (centred per session and zone), PCA with 8 components on 50,000 training
  windows, average each lap's scores over its zones, LR per pair. **0.663**. Backup result.

### C4: 1-NN with Euclidean distance and DTW (E15, T2b only)
- Same circuit, next season. Speed trace: **0.612** without warping → **0.561** with ±250 m warping. Speed,
  throttle and brake: 0.672 → 0.649.

### M1: the 1D CNN (E03; main model)
- 5 convolution blocks (kernels 9, 7, 5, 5, 3; strides 2, 2, 1, 2, 1; widths 32, 64, 64, 128, 128), global
  average pooling, 64-d embedding, masked head. 140,064 parameters.
- lr 0.002 and width 32. Fold-0 tuning over lr {0.001, 0.002} × width {32, 64} had width 64 / lr 0.001 on
  top (validation 0.952 against 0.939). We kept 0.002 / 32 because width 64 took ~1 h a fold instead of ~9
  minutes (4× the parameters), and its 1.3-point lead was smaller than the epoch-to-epoch swings of the
  validation accuracy (3–6 points). Decided on validation and cost only (decisions, 22 Oct).
- **0.932 ± 0.002** (seeds 0.930, 0.933, 0.933); same-lap pairs **0.987**; Q **0.863**; ~10 min a fold.

### M1b: InceptionTime-lite (E04)
- Stride-4 stem, 3 inception blocks (kernels 9, 19, 39 + max-pool branch, 1×1 bottleneck), one residual.
  254,080 parameters. lr 0.002. **0.915**.

### M2: patch Transformer (E04)
- 64 patches of 16 points, d = 128, 3 layers, 4 heads, learned positions, mean pooling. 634,624 parameters.
  lr 0.00025 with a one-epoch warm-up (the learning rate rises from 0 during the first epoch).
- Capped at 25 laps per driver-session: **0.899**. Every lap (after the mid-eval): **0.912**.

### M7: bidirectional LSTM and GRU (E04, after the mid-eval)
- Stride-4 conv stem (→ 256 steps of ~20 m), bidirectional LSTM/GRU with 64 units per direction, mean + max
  pooling, 64-d embedding, masked head. Gradient clipping at 1.0. lr 0.002.
- **GRU 0.940** ± 0.003 (3 seeds: 0.943, 0.938, 0.939), Q 0.868; **LSTM 0.935**; LSTM without the stem
  0.939. 59,808 (GRU) / 72,352 (LSTM) parameters. GRU: ~87 min for five folds.

### M4: pretrained CNN (E11, after the mid-eval)
- The CNN's trunk pretrained for 20 epochs to fill in masked 32-point spans (30% hidden), then a linear probe
  (frozen) or fine-tuning (lr 0.0005). **Probe 0.690, fine-tuned 0.915.**

### M5: triplet embedding (E13, after the mid-eval)
- Each fold's CNN trained 5 more epochs with a triplet loss (margin 0.2, teammate as negative 70% of the time),
  scored by cosine to driver-season prototypes. **0.947** (one seed), Q 0.887.

### M6: integrated gradients on the CNN (E20)
- Not a classifier: it explains M1's decisions. Baseline = the session mean lap; 32 steps; completeness 20/20
  within 5%.

---

## 3. The CNN with a different input (E07 and friends)

The same CNN, retrained with one thing changed about its input, to see what it relies on. These are
**variants** (the word after the model in tables):

| Variant | What changes | R single |
|---|---|---|
| `all` | the normal input (= E03) | 0.930 (seed 0) |
| `speed` | speed only | 0.709 |
| `gear` (after mid-eval) | gear only | 0.822 |
| `speed_gear` (after mid-eval) | speed + gear | 0.888 |
| `stb` | speed, throttle, brake ("pedals" / car-agnostic) | 0.851 (3 seeds: 0.844, 0.864, 0.846) |
| `gear_rpm` | gear + RPM only | 0.923 |
| `all_uncentred` | no session centring | 0.879 |
| `team_centred` (after mid-eval) | centred on the team-session's mean lap | 0.943 |
| `all_pace` (after mid-eval) | + the 3 pace features fused into the head | 0.937 |
| `all_zf` (E08, after mid-eval) | + the 10 corner features fused into the head | 0.939 |
| `all_thrclip` (after mid-eval) | throttle ≥ 95 set to 100 everywhere | 0.935 |
| `grid200` (E23) | 200 points instead of 1024 | 0.866 |

"Fused" means the extra numbers are joined to the CNN's 64-d embedding before the head (late fusion).

---

## 4. Models with a different target (the car confound)

- **E10, all-driver CNN:** the same CNN but the softmax runs over **every driver of the season** (no teammate
  mask). Top-1 **0.874**, top-3 0.984; **46.4%** of its errors name the teammate (chance 4.9%). The classical
  version (C2 without the mask): top-1 0.484, 17.2% of errors to the teammate.
- **E10b, team-ID CNN (after the mid-eval):** the same CNN asked to name the **team** among the 10 of that
  season. Top-1 **0.946** [0.928, 0.961], top-3 0.992, chance 0.100.

---

## 5. How the experiments are named

Every experiment has an **E-number** (planned in PLAN §7), and every to-do item since 9 Nov a **T-number**
(`docs/TODO.md`). The ones you need:

| E | What | Chapter |
|---|---|---|
| E01 | pace baseline C0 and per-pair C1 on T1 | 09, 12 |
| E02 | global masked LR (C2) | 12 |
| E03 | the CNN (M1), 3 seeds | 12 |
| E04 | other deep models: Transformer, Inception, LSTM, GRU | 12 |
| E05, E06 | the same models scored on clean-air laps, and on qualifying | 10 |
| E07 | channel and centring variants (section 3 above) | 10 |
| E08, E09 | corner features; eigen-zones | 10, 12 |
| E10, E10b | all-driver CNN; team-ID CNN | 09 |
| E11, E12 | pretraining; learning curves | 12 |
| E13 | triplet embedding | 12 |
| E15 | 1-NN and DTW | 12 |
| E16 | later seasons on unseen circuits (T2a) | 11 |
| E17, E18, E19 | first-time pairings; pair-classifier transfer; stayers | 11 |
| E20, E21, E22 | integrated gradients; single-corner accuracy; their agreement | 10 |
| E23 | 200 vs 1024 points | 10 |
| E24 | cost table | 12 |
| E25 | 2026 regulation reset | 11 |
| E27, E28, E29 | style drift; teammate convergence; consistency and risk | 11, 12 |
| E30, E31 | weather routing; track-temperature strata | 11 |
| E32 | seat placebo and sensor-artefact ceiling | 10 |
| E33 | laps to identify a driver | 09 |
| E34 | 2026 vs 2018–25 within each season | 11 |
| E35 | matched tyres | 10 |

---

## Check yourself

1. Write the score of every masked model as a formula. What are A and B?
2. Give three reasons for one global masked model instead of per-pair models.
3. What is identified and what isn't, and why does that matter for Q3?
4. What does "fused" mean in `all_pace`?
5. What is the difference between E10 and E10b?
6. Which classical model is best, and by how much is the CNN above it?

### Answers (try first, then look)

1. s = (W_A − W_B)·z, A the alphabetically first driver of the pair, B the second, z the lap's
   representation.
2. One model serves all pairs and pools their data; it can score pairings never seen before (Q3); the two
   branches then differ only in the representation.
3. Only differences between drivers connected in the teammate graph; adding a constant to all rows changes
   nothing. Q3 needs the two drivers linked by a chain of past teammates.
4. The pace numbers are joined to the CNN's 64-d embedding, and the head reads both.
5. E10 names the driver among all drivers of the season; E10b names the team among the 10 teams.
6. C1-LR with corner features, 0.884; the CNN (0.932) is 4.8 points above it.
