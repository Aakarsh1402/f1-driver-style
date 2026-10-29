# Viva notes

The evaluations ask about our results, our findings and the theory of every method we used, not the
code (a TA, 20 Oct). This file has three parts:
1. what to understand for the mid-eval (Mon 2 – Wed 4 Nov), with a time estimate per topic;
2. what to add for the final;
3. the likely questions with short answers.

**About the time estimates.**
- They are per person, to the level of explaining the topic on a whiteboard: what it computes, why
  we chose it, and what our result with it means.
- They assume you have the SMAI lectures behind you, so the classical methods are review. The deep
  learning topics assume less background.
- The source to read is given for each topic: PLAN sections, SMAI lectures (`Lxx`), and our results
  (`results/tables/`, `docs/decisions.md`).
- Tick a topic in the last column when you can explain it to the other person without notes.

## Part 1 · Mid-eval (finish by Sun 1 Nov)

### A. The question and the data (both)
| # | Topic: what you must be able to say | Read | Hours | A | N |
|---|---|---|---|---|---|
| 1 | **Why teammates.** The car is the confound: an N-way model would learn cars. Teammates share a car, so what separates them is closer to the driver. What it doesn't control: setups, engine modes, team orders | PLAN §1, §3 | 0.5 | | |
| 2 | **What the data are.** FastF1 lap timing plus car telemetry: speed, throttle, brake on/off, gear and RPM, every ~240 ms (~4 Hz). 370 R/Q/S sessions, 2018–25 (369 loaded), no practice sessions (fuel and run plans unknown) | PLAN §2, §3.1; `results/tables/data_qa.md` | 0.5 | | |
| 3 | **Clean laps.** The §3.3 filters: pit, track status, lap 1, inaccurate, deleted, the 107% (race) / 103% (quali) slow rule. What "relaxed" and "clean" mean, and the funnel's surprises (blank 2018 status, the Qatar 2021 outage) | PLAN §3.3; `notebooks/01_data_qa.ipynb`; decisions 20 Oct | 0.75 | | |
| 4 | **The 1024-point line-aligned grid.** Each lap is put on distance, not time, from line to line. It has 1024 points (~5 m apart) rather than 200 (16–35 m, coarser than the data in slow corners) | PLAN §3.4, B3 | 0.5 | | |
| 5 | **Session centring.** Subtract the mean over the session's clean laps. This removes the track, the weather and the fuel/tyre state shared by everyone. It uses no labels, so it isn't leakage. Measured: +5.6 points on R, +10 on Q (E07) | PLAN §3.4, B5 `centre`; `results/tables/E07.md` | 0.75 | | |
| 6 | **The 12 lap features.** What each measures (full and partial throttle, coasting, braking share, brake events per km, throttle mean and jerk, up/downshift RPM, deceleration, brake-to-throttle time, minimum gear) and why they are circuit-agnostic | Appendix C1 | 0.5 | | |
| 7 | **Braking zones.** Minima of the session's mean speed; windows from −300 to +195 m cut from the continuous telemetry; the 10 zone features. The apex bug: the first version searched the whole window, so close zones took the next corner's apex in 26% of windows; fixed 26 Oct by searching ±50 m (E08 0.879 → 0.884) | PLAN B4, B4b, C2; decisions 20 and 26 Oct | 0.75 | | |

### B. How we evaluate (both)
| # | Topic | Read | Hours | A | N |
|---|---|---|---|---|---|
| 8 | **Grouped folds by circuit (T1).** Random lap splits leak, because laps of one race look alike. We use 5 folds grouped by circuit plus validation circuits, so every number is on circuits the model never saw. Also the scored set (≥ 100 training laps per pair) | PLAN §3.6, B14; L06 | 0.75 | | |
| 9 | **The metrics.** Single-lap balanced accuracy per pair-season (the mean of the two drivers' recalls), the macro mean over pair-seasons, and same-lap pair accuracy (why it is higher: two laps' evidence in identical conditions) | PLAN §3.7, B6; L06 | 0.75 | | |
| 10 | **Uncertainty.** The 95% CI is a cluster bootstrap over circuits, since laps at one circuit are correlated. The permutation test shuffles driver labels to get the chance distribution; p ≤ 0.001 with 1000 draws | PLAN §3.7, B6 | 1 | | |

### C. Classical methods (A's half; N must explain them too)
| # | Topic | Read | Hours | A | N |
|---|---|---|---|---|---|
| 11 | **Logistic regression.** Sigmoid, log-loss as maximum likelihood, gradient descent, the L2 penalty and `C = 0.3`, standardising, the decision function as log-odds | L08–09 | 1 | | |
| 12 | **LDA.** Gaussian classes with one shared covariance, Bayes' rule, why the boundary is linear, and why it lands next to LR (0.874 vs 0.872) | L05 | 0.75 | | |
| 13 | **RBF-SVM.** Margin, hinge loss, soft margin `C`, the kernel trick, RBF `gamma`, the decision function as the score | L10–11 | 1 | | |
| 14 | **Random forest.** Trees split by impurity, bagging, feature subsampling, leaf size. Why it is a bit lower here (0.855) | L13–14 | 0.75 | | |
| 15 | **C2, the teammate-masked softmax.** One multinomial LR over all drivers, with the softmax restricted to the lap's two teammates. The score is `s = (W_A − W_B)·x`, one model is shared by all pairs, λ is picked on validation circuits (0), and L-BFGS is only the optimiser | PLAN §3.8, B5 | 1 | | |
| 16 | **PCA and the eigen-zones.** Covariance, eigenvectors, explained variance, projection, and centring per (session, zone). Our finding: PC1 "brakes later" mostly separates cars (both Ferraris score +4), while teammates differ on PC3 "brakes deeper"; alone it reaches 0.66 | the SMAI PCA lecture; `results/tables/E09.md`, `E09_pcs.md`; F-PCA | 1 | | |
| 17 | **C0, the pace-only baseline.** LR on lap time alone gives 0.52: teammates are about equally fast, so pace is not what separates them | `results/tables/E01.md` | 0.25 | | |

### D. Modern methods (N's half; A must explain them too)
| # | Topic | Read | Hours | A | N |
|---|---|---|---|---|---|
| 18 | **1D CNN (M1).** Convolution along the distance axis, input channels and filters, kernel size, pooling, receptive field, global average pooling, and the shared masked driver head. Ours: 140k parameters, 0.932 ± 0.002 over 3 seeds, the best model | PLAN B11; `results/tables/E03.md` | 1.5 | | |
| 19 | **Training.** Masked cross-entropy, mini-batches, AdamW (Adam plus decoupled weight decay), learning rate, early stopping on the validation circuits, seeds and run-to-run variance | PLAN B13 | 1 | | |
| 20 | **Patch Transformer (M2).** Patches as tokens, the patch embedding, positional encodings, self-attention `softmax(QKᵀ/√d)·V`, multiple heads. Why it doesn't beat the CNN here (0.899 with 635k parameters: ~60k training laps a fold, 25 per driver-session, and no built-in locality) | PLAN B11; `results/tables/E04.md` | 1.5 | | |
| 21 | **InceptionTime-lite (M1b).** Parallel kernels of several sizes, the 1×1 bottleneck, residual connections. Ours: 254k parameters, 0.915 | PLAN B11b; `results/tables/E04.md` | 0.5 | | |

### E. The controls and the findings (both)
| # | Topic | Read | Hours | A | N |
|---|---|---|---|---|---|
| 22 | **What each control rules out, and its number:** clean air (traffic, 0.870), race→quali (fuel, tyres and strategy, 0.787), pedals only (0.787), gears/RPM only (0.789), no centring (0.816), + pace (0.876, so pace adds little), + corner features (0.884); the all-driver model (E10: 17.2% of errors name the teammate against 4.9% by chance). The CNN's numbers (`tables.md` Table 2): clean air 0.931, quali 0.863, speed/throttle/brake 0.844, gears/RPM 0.923, no centring 0.879, 200 points 0.866; its all-driver head: top-1 0.874, 46.4% of errors to the teammate, which is about 5.8% of laps against C2's 8.9% | `report/midterm/tables.md`; `results/tables/E05–E10.md`, `E23.md`; F8 | 1.25 | | |
| 23 | **The findings in one sentence each,** and the per-pair spread: C1-LR from 0.64 (GAS/KVY 2020) to 0.99 (RIC/TSU 2023); M1 from 0.75 (GAS/KVY 2019) to 1.00 (LEC/SAI 2023, 2024) | `report/midterm/report.md` | 0.5 | | |
| 24 | **Only if the E28 backup slide is used:** the Mahalanobis distance (and why it is biased upward with few races; the bootstrap bias correction 2D − mean(D*)), an OLS slope and a sign test | L07; P11.1; `results/tables/E28.md` | 0.75 | | |

**Total: about 19 h per person** if nothing is done before Fri 30 Oct:
- A, the data: 4.25 h;
- B, the evaluation: 2.5 h;
- C, the classical half: 5.75 h;
- D, the modern half: 4.5 h;
- E, the controls and findings: 2.25 h.

Two days give about 16 h, so either start a little earlier or split the work as below.

**A split that fits Fri 30 – Sat 31.** Each person goes deep on their own half (C or D) and to
whiteboard level on the other's, which takes about 60% of its time. That is about 17 h each, or 8–9
h a day:
- **Fri 30:**
  - **Aakarsh:** A, B, then the first half of C (about 9.5 h).
  - **Neel:** D, then A (about 8.75 h).
- **Sat 31:**
  - **Aakarsh:** the rest of C, then D at whiteboard level (about 5.5 h).
  - **Neel:** B, then C at whiteboard level (about 6 h).
  - **Both, together:** E (2.25 h). Then each explains their own half to the other out loud, which
    is P6.3.
- **Sun 1 Nov:** rehearsal only.

**The minimum, if time runs short (about 10 h):** topics 1, 4, 5, 8, 9, 10, 11, 15, 18, 19, 22
and 23. Every number on the slides rests on these.

**Helps a lot: 15 minutes a day from Mon 26 Oct.** Read the headline tables as they land, and
`report/midterm/report.md` as it fills in. That turns Fri–Sat into revision.

## Part 2 · For the final (add over W4–W6; about 13 h per person)

| # | Topic | Read | Hours |
|---|---|---|---|
| 25 | **Nearest neighbour and DTW.** The dynamic-programming recursion, the warping band, and why warping hurts here (it erases *where* things happen) | L02; PLAN B8; E15 | 1.25 |
| 26 | **Masked-reconstruction pretraining.** Hide spans and reconstruct them; the linear probe against fine-tuning | PLAN B12; E11 | 1.5 |
| 27 | **Learning curves.** Data efficiency, bias against variance, where classical and deep cross | E12 | 0.75 |
| 28 | **Triplet loss.** Anchor, positive and hard negative (the teammate), the margin, prototypes, retrieval metrics | E13 | 1.5 |
| 29 | **Distribution shift.** Unseen circuit plus future season (E16); the 2026 regulation reset (E25) | PLAN §3.6; E16, E25 | 0.75 |
| 30 | **The teammate graph.** Why only `W_A − W_B` is identified; first-time pairings (E17); why pair transfer fails (E18); the stayer control (E19) | PLAN §3.5; E17–E19 | 1.5 |
| 31 | **The sign-flip test** over pairings | PLAN §3.9 | 0.5 |
| 32 | **Integrated gradients.** The path integral from a baseline (the session-mean lap) and the completeness check | PLAN B9; E20 | 1.25 |
| 33 | **Single-zone accuracy, Welch's t, Spearman.** Readable lines like "brakes 9 m later"; agreement between learned and hand-built | E21, E22 | 1 |
| 34 | **Style drift and convergence.** Profile correlation, retention over years, Mahalanobis, OLS slope, sign test | E27, E28 | 0.75 |
| 35 | **The risk index.** Percentile ranks, MAD, z-scores, commitment `C` against corrections `K`, and validation with deleted laps | P11.2; E29 | 1 |
| 36 | **Wet laps.** `wet_clean` with the 107% rule per tyre class; time gained per zone, `Δt = ∫ ds / v` | P11.4, P11.5; E30 | 0.75 |
| 37 | **The five-axis comparison:** accuracy, data efficiency, transfer, interpretability and cost (E24) | PLAN §9.2 §7 | 0.5 |

## Part 3 · Likely questions (draft answers; rewrite them in your own words)

- **Why teammates?** An N-way driver model picks up the car. Measured (E10): an all-driver logistic
  regression sends 17% of its wrong guesses to the teammate, 3.5 times chance; the CNN 46%, 9.5
  times chance. Teammates share the
  car, the circuit, the session and the weather, so a model that separates them must use how each
  one drives. Setups and engine modes still differ, which is why we run the controls.
- **Why is centring not leakage?** The session mean uses every clean lap of the session, with no
  labels. It is the same operation at test time on a new circuit. It removes what everyone shares
  that day: track, weather, rubber.
- **Why not DTW?** Warping aligns laps by stretching them, which erases *where* a driver brakes:
  exactly the signal. On the pilot, warping lowered accuracy; E15 measures it on the full data after
  the mid-eval.
- **What does ~0.95 on pairs mean?** Given one lap from each teammate on the same lap of the same
  race, we say which is which 95% of the time. It is higher than single-lap accuracy because the
  two laps share the conditions, and the model only has to rank them.
- **Why line-aligned grids?** Laps differ in length and timing. Placing every lap on 1024 points
  between the two line crossings makes point k the same place on track for every lap, so the
  models compare like with like.
- **Why does Q3 need the graph?** For a first-time pairing, no model has seen the two together.
  The global model learns each driver's weights against past teammates; only differences `W_A − W_B`
  are identified, and the teammate graph links the two through shared teammates.
- **The CNN sends 46% of its errors to the teammate, the classical model 17%: is the CNN worse?**
  No. It makes far fewer errors (top-1 0.874 against 0.484). As a share of all laps, about 5.8% go
  to the teammate for the CNN against 8.9% for C2. The CNN nearly always finds the right car (top-3
  0.984), so what it still gets wrong is the hard part: which of the car's two drivers.
- **Gears and RPM alone give the CNN 0.923: isn't that just the car?** Partly, perhaps. Gearing and
  engine maps belong to the car, but both teammates have the same car, and *when* to shift and how
  high to rev is the driver's choice. This control can't separate the two; interpretability (E20–E22,
  after the mid-eval) looks at where in the lap the signal sits.
- **Why does the small CNN beat the Transformer and InceptionTime?** About 60,000–100,000 training
  laps a fold is not much for 635k (M2) or 254k (M1b) parameters; the Transformer also trains on 25
  laps per driver-session, and convolutions build in locality that a Transformer has to learn.
  Validation choices were made on fold 0's validation circuits only.
- **How stable is 0.932?** Three seeds give 0.930, 0.933, 0.933 (sd 0.002); the circuit-bootstrap CI
  [0.924, 0.941] is wider, so circuits, not seeds, are the main source of uncertainty.
- *(Add to this list after the mid-eval, from the TAs' actual questions.)*
