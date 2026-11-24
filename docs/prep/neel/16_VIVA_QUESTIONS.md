# 16 · Viva questions (with short answers)

Practise these out loud on Fri 27. Cover the answer, say yours, then compare. On the morning of 1 Dec, ask
Aakarsh ten of his (his chapter 06) and let him ask you ten of these. Answers are deliberately short: say this
much, then stop and let them ask more.

---

## A. The question and the framing

1. **What is your project in one sentence?** From one lap of F1 telemetry we tell which of two teammates drove
   it, on circuits the model never saw (93–95%, lap time alone 52%), test that it's really the driver, and
   measure how far it carries.
2. **Why teammates and not all drivers?** Naming the driver from the whole grid mostly recognises the car:
   46% of the all-driver CNN's errors are the teammate (4.9% by chance), and a team-ID CNN gets 94.6%.
   Teammates share the car, so separating them has to use the driver.
3. **So is it driving style?** As far as we can test. It survives traffic, fuel and tyres, the tyre strategy,
   pace, pedals-only input, a seat placebo, sensor artefacts and throttle clipping. We can't test setup choices
   or engine modes with public data.
4. **Do teammates really have identical cars?** No: setups, engine modes and chassis differ, and team orders
   exist. That's why we ran controls, including the seat placebo.
5. **Why is this interesting?** Style is talked about constantly but rarely measured; and it's a hard
   driver-identification problem: elite drivers, identical machinery, coarse public data.
6. **What's the most surprising result?** Probably that the CNN beats hand-built features even with 10 laps per
   driver, and that a new teammate hurts transfer more than a new team.
7. **What would you do with more time?** Unseen-driver enrolment (identify a driver from a few laps without
   retraining; needs a GPU); which habits actually gain lap time; a proper test of what RPM adds.

## B. Data

8. **Where does the data come from?** FastF1: official F1 timing plus car telemetry (speed, throttle, brake
   on/off, gear, RPM) at ~4 Hz, 2018–25: 370 R/Q/S sessions, 369 loaded.
9. **Why not practice sessions?** Fuel loads and test programmes are unknown, so laps aren't comparable.
10. **What's a clean lap?** Not a pit lap, green flag all lap, not lap 1, enough samples, normal length, not
    inaccurate, not deleted, within 107% of the session best (103% in qualifying). 151,100 clean laps.
11. **Why put laps on distance instead of time?** At the same instant two drivers are at different places; on
    distance, point k is the same place on track for every lap.
12. **Why 1024 points?** ~5 m spacing; 200 points (the proposal) is 16–35 m, coarser than the raw data in slow
    corners. Measured: the CNN drops from 0.930 to 0.866 at 200 points.
13. **The data is only 4 Hz. Is that enough?** It's coarse (~20 m between samples at 300 km/h), but enough
    for 93%. Brake is on/off only. Teams have far finer data.
14. **What is session centring?** Subtracting the session's mean lap (over all drivers' clean laps) from each
    lap, so the input is how this lap differs from the field that day.
15. **Isn't centring leakage? It uses test laps.** It uses the test session's laps but never their labels, and
    the same step works on any new session. It's transductive, and we say so.
16. **How much does centring help?** About 5–6 points for both branches (CNN 0.879 → 0.932, LR 0.816 → 0.872).
17. **Why drop DRS?** In races it can only open within 1 s of the car ahead, so it encodes traffic.
18. **How are braking zones defined?** Local minima of the session mean lap's speed (≥ 15 km/h dip), a window
    from 300 m before to 195 m after each, ~8 per race.
19. **What was the apex bug?** The apex was searched over the whole window, so close corners took the next
    corner's apex (26% of windows); fixed by searching ±50 m. E08 0.879 → 0.884.
20. **How do you define a wet lap?** By its tyres: inters or wets. Known while driving, independent of the
    driver.

## C. Evaluation and statistics

21. **Why folds by circuit?** Laps of one race share conditions; a random split would put lap 30 in training and
    lap 31 in test. Every number is on circuits the model never saw.
22. **What's single-lap accuracy exactly?** Balanced accuracy (mean of the two drivers' recalls) per
    pair-season, averaged over pair-seasons.
23. **Why balanced?** Teammates have different lap counts; always guessing the one with more laps would look
    good otherwise.
24. **What's a same-lap pair?** Both teammates' lap n of the same race; right if s(A's lap) > s(B's lap).
    Qualifying: each driver's k-th clean lap.
25. **Why is pair accuracy higher?** Same conditions for both laps: a two-way forced choice, a ranking.
26. **What does the 95% interval mean, and how is it computed?** A range that would contain the true value 95%
    of the time; 1000 bootstrap resamples of whole circuits, because laps at one circuit are correlated.
27. **What's the permutation test?** Shuffle drivers within each team-session 1000 times; p = how often
    shuffled accuracy reaches the real one. Every model has p ≤ 0.001.
28. **Lap time's 0.520 is also p ≤ 0.001. So it works?** It's above chance, barely: real but tiny, only from
    the few pairs with a big pace gap.
29. **Why add F1?** You asked at the mid-eval. It changes only the lap-time baseline (0.520 → 0.501), which
    leans towards one driver; telemetry models have F1 = balanced accuracy.
30. **How do you compare two models?** A paired bootstrap of the difference: the same circuit draws for both.
    If the interval includes 0, they're level.
31. **What's the seed noise floor?** The largest difference between two seeds of one model: 0.005. A gap smaller
    than that isn't a model difference.
32. **Why tiers instead of a ranking?** Third-decimal differences are noise; tiers group models whose paired
    differences include 0.
33. **How many seeds?** CNN and GRU: 3 (and several controls). Everything else: one, flagged.
34. **Did you look at the test set to choose anything?** No. Every choice used validation circuits; the main
    RNN was chosen by the 5-fold validation mean.
35. **What is the scored set?** Test laps of pair-seasons with ≥ 100 training laps in the fold: 126,343 race
    laps, 86 pair-seasons. Every model scores exactly these.

## D. Classical models

36. **Explain logistic regression.** A weighted sum of features squashed by a sigmoid into a probability;
    trained by maximum likelihood with an L2 penalty (C = 0.3). The boundary is linear.
37. **Why do LR and LDA agree?** Both linear; with enough data they find nearly the same boundary. It tells us
    the boundary between teammates is close to linear.
38. **Why is the random forest worst?** Trees cut the space into boxes; a slanted linear boundary is
    approximated less well.
39. **What is C2?** One logistic regression for all drivers with the softmax restricted to the lap's two
    teammates: s = (W_A − W_B)·x. One model for every pair; makes Q3 possible; costs 3.6 points.
40. **What are the 12 features?** Pedal use (full/part throttle, coasting, braking share, brake events per
    km, mean throttle, throttle jerk, brake-to-throttle time, deceleration) and gear/RPM (up/downshift RPM,
    minimum gear).
41. **What did eigen-braking-zones show?** PCA on braking windows: PC1 "brakes later" mostly separates cars
    (both Ferraris score the same); alone 0.663.
42. **Why does DTW hurt?** It lets braking points shift, erasing where they are, which is the signal. 0.612 →
    0.561.

## E. Deep models

43. **Describe your CNN.** Five 1D convolution blocks (kernels 9, 7, 5, 5, 3; three with stride 2; 32 → 128
    channels), global average pooling, a 64-number embedding, one weight row per driver, softmax over the two
    teammates. 140k parameters.
44. **Why a 1D CNN?** Style is local (how you brake into and exit a corner); a filter finds a pattern anywhere
    on the lap; the receptive field (~300–350 m) is about one corner.
45. **What does global average pooling do here?** Averages each filter's response over the lap: how much of each
    pattern the lap contains, regardless of exact position.
46. **What input does the CNN see?** 10 channels × 1024: the five channels standardised, and the five minus the
    session mean lap.
47. **Explain an LSTM / a GRU.** RNNs with gates that control what to keep, write and output (LSTM: forget,
    input, output gates and a cell state; GRU: update and reset gates). They fix vanishing gradients.
48. **Why a conv stem before the RNN?** 1024 steps is ~6× slower on a CPU and hard for gradients; a stride-4
    conv gives 256 steps of ~20 m.
49. **Why mean + max pooling instead of the last state?** Validation: the last state lost 2–4 points; a
    whole-lap summary is better than the final state.
50. **GRU or LSTM?** GRU chosen as main by the 5-fold validation mean (0.948 vs 0.942); on test the GRU is
    0.940 (3 seeds), the LSTMs 0.935–0.939; all level with the CNN.
51. **Does the RNN beat the CNN?** No, level: +0.008 [−0.003, +0.019], at twice the training time.
52. **Explain self-attention.** Each token makes a query, key and value; weights = softmax(QKᵀ/√d); new token =
    weighted sum of values. Every token can use every other.
53. **What kind of Transformer is yours?** Encoder-only patch Transformer: 64 patches of 16 points, 3 layers,
    4 heads, learned positions, mean pooling. Encoder-only because we classify, not generate.
54. **Why is the Transformer worse?** 635k parameters for ~100k laps per fold, and no built-in locality. Not
    just the cap: uncapped it's 0.912, still below 0.932.
55. **What is InceptionTime?** Parallel convolutions of several widths (9/19/39) with a bottleneck and a
    residual connection. Ours 0.915.
56. **How do you train?** AdamW, lr 0.002, batches of 256, up to 15 epochs, early stopping on validation
    accuracy (patience 2).
57. **What's the masked head's loss?** Cross-entropy with every driver outside the lap's team-session masked
    out: effectively a two-way choice.
58. **What is the triplet model?** The CNN trained further so laps of the same driver are close and the
    teammate is far (margin 0.2), scored by cosine to driver prototypes. 0.947, clearly above the CNN.
59. **Is the triplet gain just extra training?** Partly; on validation, the triplet loss itself added 1–2.4
    points with the scoring fixed. One seed.
60. **What did pretraining do?** Masked reconstruction, then fine-tune: 0.915 vs 0.932 from scratch; below at
    every data size. Didn't help.
61. **Why might pretraining not help?** Every lap is labelled; reconstruction learns what laps look like
    (circuit, physics), shared by both teammates.

## F. Is it the driver?

62. **What does clean air rule out?** Traffic: 0.931 vs 0.932.
63. **What does qualifying rule out?** Fuel, tyre wear and race strategy: the race-trained CNN gets 0.863 on
    qualifying laps.
64. **What does matched tyres rule out?** The tyre strategy: 0.933 on laps where the teammate ran the same
    compound and age (±3 laps).
65. **Gear and RPM alone get 0.923: isn't it the car?** Teammates share the gear ratios; differences are how
    they use them. Gear alone 0.822 > speed alone 0.709. Car-only sensor quirks reach 0.601.
66. **What does speed + gear (0.888) tell you?** RPM adds something beyond speed and gear (0.923); we haven't
    identified what.
67. **What are sensor artefacts?** Car-specific readings like full throttle logged as 99. They stay fixed for
    drivers who stay in a team and vanish for drivers who move.
68. **Did clipping throttle change anything?** No: 0.935, inside/above the CNN's seed range.
69. **Explain the seat placebo.** Mid-season replacements: old vs new driver in the same seat 0.825; the stayer
    teammate before vs after 0.585 (the calendar and car development); the gap is positive in 6 of 6
    team-years.
70. **Where does style live?** Braking zones: 64.8% of the lap, 79.0% of the input deviation, 94.4% of the CNN's
    attribution (+15.4 points, 99.9% of laps, every circuit).
71. **Why compare with the input deviation?** A lap differs from the mean mostly in corners anyway; that's the
    fair baseline for "the model looks at corners".
72. **What was wrong with the old 95.3%?** Overlapping windows were counted twice, and there was no null.
73. **What is integrated gradients' baseline, and why?** The session's mean lap: the natural "typical lap";
    zero inputs aren't a meaningful lap.
74. **How do you know IG is computed correctly?** Completeness: attributions sum to the score change; 20/20 laps
    within 5%.
75. **Do the CNN and the single-corner classifier agree?** Positively but weakly: median ρ 0.18, positive in 64%
    of 1,396 cells.
76. **Give a readable difference.** LEC brakes 15.2 ± 4.3 m later than SAI into turn 10, Montréal 2023.
77. **How good is one corner alone?** Median single-zone accuracy 0.716.

## G. Portability

78. **What is "share kept"?** (score − 0.5)/(bound − 0.5): the share of above-chance signal that survives a
    change; bound = the normal model on the same pairs.
79. **Next season?** Same pair a year later, 87% kept (0.806 vs 0.854).
80. **Later seasons at unseen circuits?** Trained 2018–23, tested 2024–25: CNN 0.871 vs 0.953, 82% kept.
81. **How can you score a pairing never seen together?** One weight vector per driver learned against past
    teammates; the teammate graph links the two; s = (W_A − W_B)·z.
82. **Result?** 11 pairings: CNN 0.750 (seen: 0.957); car-agnostic 0.658, p = 0.001: the claim rule is met.
83. **Why the car-agnostic rule?** So gear and RPM, the most car-like channels, can't carry the result.
84. **Why does a new teammate hurt more than a new team?** A pair classifier learns a driver's difference from
    one person; change the person and it breaks. Moved team 0.739 vs new teammate 0.605.
85. **The 2026 cars?** Continuing pairs: 0.746 vs 0.974 in 2025 (58% kept); car-agnostic 0.683, p = 0.004.
86. **Are 2026 teammates harder to separate?** Not clearly: within-season CNN 0.886 vs 0.873 in 2020; LR 1.1 SE
    below 2020, under our 2-SE rule.
87. **What is clipping, and does it identify drivers?** The car slowing at full throttle when the battery runs
    out; 5–10× more in 2026, but at chance as a teammate feature (0.502).
88. **Does style drift?** Slightly within a season (+0.026, 63 of 81); 92% kept a year later.
89. **Do teammates converge?** No evidence (13/23, 15/23, 10/23; p ≥ 0.21).

## H. Rain

90. **How did you handle weather?** Wet label from tyres; wet-clean laps (107% rule per tyre class); dry, wet,
    pooled and fine-tuned models; each lap routed by its condition.
91. **Did routing help?** No: +0.005 [−0.004, +0.013] over one pooled model.
92. **Is style different in the rain?** No detectable change: −1.0 points like for like on the same 58
    pair-seasons.
93. **Why does the wet-only model fail?** Too few wet laps (~5,700); 0.787. Fine-tuning a dry model is best
    (0.915).
94. **Track temperature?** Adds nothing: 0.952 vs its control 0.952.

## I. Classical vs modern

95. **Which would you use?** The CNN for accuracy and value; a classical model to explain a result in words.
96. **Five axes?** Modern wins accuracy, data efficiency, transfer, weather; classical wins interpretability and
    cost.
97. **Do hand-built features win with little data?** No: the CNN is above at every k, even 10 laps (0.844 vs
    0.781).
98. **What does the CNN cost?** 48 min for five folds on a laptop CPU, 140k parameters, 0.19 ms a lap. C2: ~15 s.
99. **Best model?** Triplet 0.947 (one seed); GRU 0.940 and CNN 0.932 level; we recommend the CNN as the best
    value.

## J. Limitations, honesty, process

100. **Biggest limitation?** We can't separate driving from setup choices and engine modes within a team; public
     data is 4 Hz with on/off brake.
101. **Which results are weakest?** First-time pairings and 2026 (8–11 pairs, wide intervals); one-seed models;
     the 6-team-year seat placebo; the risk index (failed, not claimed).
102. **What failed?** Pretraining, DTW, the risk index, eigen-zones, convergence (no evidence), rain routing.
103. **Did you set hypotheses before?** Yes, 8 Oct with thresholds; post-mid-eval tests had reading rules written
     before running. Scorecard: 14 met, 5 not met.
104. **How do you know there are no bugs?** One evaluator with tests; pilot numbers checked against expected
     values; built-in gates; completeness checks; reruns reproduce numbers exactly.
105. **What hardware?** Two laptop CPUs, ≤ 8 threads; the longest single runs a few hours.
106. **Did you use AI tools?** Yes, Claude Code wrote much of the code under written rules; we directed it,
     checked results against fixed rules, and can explain every choice.
107. **What's T07, still open?** Building another Transformer type if the TA names one; not built without an
     answer.
108. **Is 2025 really easier (0.974)?** Within-season, yes for the CNN; it's the easiest season on a matched
     budget; we haven't explained why.

## K. Tricky ones

109. **"Your CNN on gears/RPM gets 92%. Admit it's the car."** "Teammates share the gearbox and ratios, so the
     difference is shifting behaviour; gear alone beats speed alone; car-only quirks reach 60%; clipping the
     throttle quirk changes nothing. What we can't exclude is a team instruction about gear use."
110. **"Isn't 93% just memorising the drivers' cars?"** "The test is teammates in the same car, on circuits never
     seen; and the seat placebo shows the signal changes with the driver in the same seat."
111. **"Why should I believe 0.947 is better than 0.932?"** "The paired interval is +0.006 to +0.023 and above the
     seed noise; but it's one seed and the CNN trained longer; we report the CNN as the main model."
112. **"First-time pairings at 0.75: isn't that weak?"** "Yes, far from intact; but above chance with p = 0.001
     even without gear and RPM, so part of the style follows the driver."
113. **"Same-lap pairs at 99%: is that cheating?"** "It never sees a label; it compares two laps under identical
     conditions, as an engineer would."
114. **"Why does lap time fail if drivers have different pace?"** "Within a race lap times vary 0.9 s from fuel,
     tyres and traffic; teammates differ by 0.06–0.28 s."
115. **"Why not train on qualifying too?"** "To keep qualifying as a test of transfer to a different kind of lap."
116. **"Could the model just know which race it is?"** "Test circuits are never in training, and centring removes
     what the session shares."
117. **"Why not a GPU / bigger models?"** "The CPU was enough; bigger models (Transformer, Inception) were worse
     here, not better."
118. **"How would this be useful?"** "Coaching (which corners differ from a teammate, in metres), driver
     scouting (style from few laps), and a benchmark for driver identification."
119. **"What's the role of the teammate graph exactly?"** "Only differences between connected drivers are
     defined; the graph decides which first-time pairings we can predict."
120. **"What changed most since the mid-eval?"** "We stopped selling the 93% and tested it: controls, a seat
     placebo, artefacts, portability, a fair attribution null, RNNs and weather as you asked."
