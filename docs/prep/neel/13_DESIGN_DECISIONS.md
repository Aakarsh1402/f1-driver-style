# 13 · Design decisions: what we chose, what else we could have done, why

The evaluators explicitly want our design decisions. Each one below has the same shape: **the decision,
the alternative, why, and the evidence**. Learn the "why" lines; they're your viva answers. Most are in
`docs/PLAN.md` §1 (what changed from the proposal) and §3 (the fixed decisions), and `docs/decisions.md`
(dated entries).

---

## A. Framing the problem

**1. Compare teammates only, not all drivers.**
- *Alternative:* name the driver out of all ~20 (N-way).
- *Why:* N-way mostly learns the car. *Evidence:* the all-driver CNN puts 46.4% of its errors on the teammate
  (4.9% by chance); a team-ID CNN gets 94.6% (10% chance). Teammates share car, team, circuit, weather.

**2. One lap as the unit of decision.**
- *Alternative:* a whole race or stint per decision.
- *Why:* it's the hardest, cleanest test and gives ~126k test examples. *Evidence:* pooling laps is analysed
  separately (E33): 3 laps take the CNN from 0.930 to 0.946.

**3. Two branches, same inputs, same splits, same evaluator.**
- *Alternative:* compare published numbers or different setups.
- *Why:* so differences are about the method, not the data or scoring. Q5 (classical vs modern) is only
  answerable that way.

**4. Write predictions and reading rules before results.**
- *Why:* so we can't move the goalposts. The 8 Oct hypotheses have thresholds; every post-mid-eval test (T32–
  T41) had its "how to read it" written first. *Evidence:* the scorecard has 5 honest "not met".

## B. Data

**5. Races, qualifying and sprints; no practice sessions.**
- *Why:* practice fuel loads and run plans are unknown, so laps aren't comparable. Qualifying is used as a
  transfer test (models never train on it).

**6. Clean laps by fixed filters (no pit, green flag, not lap 1, not deleted, 107%/103% rule).**
- *Why:* remove laps that are slow for reasons unrelated to the driver. Training uses the looser "relaxed"
  laps (more data); testing uses only clean laps.

**7. Seasons 2018–25 for every benchmark; 2026 kept in separate files.**
- *Why:* 2026 is a test of a regulation change; keeping it apart means it can't leak into the main results.

**8. Drop the DRS channel.**
- *Alternative:* keep it (the proposal had 6 channels).
- *Why:* in races, DRS can only be opened within 1 s of the car ahead, so it encodes **traffic**, not
  driving. Keeping it would leak the race situation into the model.

**9. Wet laps: label by tyre; compare with the best lap on the same tyre class (after the mid-eval).**
- *Alternative:* the rain flag from the weather feed; or the normal 107% rule.
- *Why:* the tyre is known at test time and is what the car is actually on; the rain flag misses wet tracks
  after rain stops (only 36% of inter laps have a rain sample). The normal 107% rule throws away nearly every
  wet lap (compared with dry best laps).

## C. Representation

**10. Resample every lap on distance, not time.**
- *Why:* at the same moment, two drivers are at different places; on distance, point k is the same place on
  track for every lap, so the model compares like with like.

**11. 1024 points, not the proposal's 200.**
- *Why:* 200 points is 16–35 m apart, coarser than the raw data in slow corners. *Evidence (E23):* CNN 0.866
  at 200 points vs 0.930 at 1024; classical models lose ~2 points.

**12. Align exactly at the line crossings.**
- *Why:* the start of the lap is interpolated at the exact crossing time, so point 0 is the line for every
  lap; otherwise small offsets would smear corners.

**13. Session centring (subtract the session's mean lap / mean features).**
- *Alternative:* raw inputs.
- *Why:* removes what all drivers share that day (circuit, weather, grip, fuel phase). *Evidence:* worth 5–6
  points for both branches (CNN 0.879 → 0.932; C1-LR 0.816 → 0.872). *Not leakage:* no labels used; the same
  step works on a new circuit.

**14. Give the deep models both the standardised lap and the centred lap (10 channels).**
- *Why:* the standardised half keeps absolute levels (e.g. top speed in a gear); the centred half shows
  differences from the field. The network can use either.

**15. Circuit-agnostic hand-built features (12 lap aggregates + 10 per-zone).**
- *Why:* a feature like "share at full throttle" means the same at every circuit, so a classical model
  trained at some circuits applies to others. Per-zone features make "readable differences" possible.

**16. Braking zones from the session mean lap; windows −300 m to +195 m; apex searched within ±50 m.**
- *Why:* the mean lap is label-free and the same for both teammates, so both are measured at the same
  corners. The ±50 m apex fix came from a bug (26% of windows took the next corner's apex).

**17. No warping augmentations; DTW only as a probe.**
- *Alternative:* the proposal planned distance-warping augmentations and DTW as a strong baseline.
- *Why:* warping erases *where* things happen, which is the signal. *Evidence (E15):* 0.612 → 0.561 with
  warping.

## D. Evaluation

**18. Folds by circuit (5), with validation circuits.**
- *Alternative:* random lap split, or split by race.
- *Why:* laps of one race share conditions, so a random split leaks. Every number is on circuits never
  trained on. Split files frozen on day 1.

**19. Balanced accuracy per pair-season, macro-averaged; same-lap pair accuracy beside it; macro-F1 added.**
- *Why:* lap counts differ between teammates (balanced); each pair counts once (macro); pairs show the
  "same conditions" version. F1 was requested at the mid-eval; it only changes the lap-time baseline.

**20. Cluster bootstrap over circuits for intervals; permutation test within team-sessions.**
- *Why:* laps at one circuit are correlated; the uncertainty we care about is "other circuits". Shuffling
  within team-sessions keeps each race's lap counts.

**21. One evaluator, one scored set, numbers only from `summary.csv`.**
- *Why:* every model is compared on exactly the same laps with exactly the same code. No hand-copied numbers.

**22. Tiers by paired differences, not a ranking.**
- *Why:* third-decimal rankings are noise. Paired bootstrap + the seed noise floor decide when two models
  really differ.

**23. Seeds: main deep models at 3 seeds.**
- *Why:* to know the noise. *Evidence:* the CNN's spread is 0.003; the circuit interval is wider (0.017), so
  circuits, not seeds, are the main uncertainty.

## E. Models

**24. One global teammate-masked model (in both branches), beside per-pair classical models.**
- *Alternative:* only per-pair classifiers (the proposal).
- *Why:* pools data across pairs, makes the two branches differ only in representation, and makes Q3
  (never-seen pairings) possible through the teammate graph. *Cost:* 3.6 points for the classical version
  (C2 0.836 vs C1-LR 0.872).

**25. Q3 by predicting first-time pairings through the graph, not by reusing a pair's classifier.**
- *Alternative:* train "A vs B", apply "A vs C" (the proposal; kept as E18, the first attempt).
- *Why:* a pair classifier learns A's difference from one person; with a new teammate that breaks.
  *Evidence:* E18: same teammate 0.884, new teammate 0.605.

**26. A small CNN as the main deep model (width 32, lr 0.002).**
- *Why:* style is local (corner-sized); a CNN finds local patterns anywhere; small enough for a laptop CPU
  (~10 min a fold). Width 64 was 1.3 points better on fold-0 validation but 6× slower, inside the noise.
  *Evidence:* bigger models (Inception, Transformer) are below it.

**27. RNNs with a strided conv stem and mean + max pooling.**
- *Why:* 1024 steps is slow on a CPU and hard for gradients; 256 steps of ~20 m keeps the corner detail.
  Mean + max beat last-state pooling by 2–4 points on validation.

**28. Main RNN chosen by the 5-fold validation mean.**
- *Why:* fold-0 alone was inside noise (LSTM +0.002); five folds of validation are more evidence and still no
  test data.

**29. Weather: route by condition, compared with a pooled model; small arms get equal updates.**
- *Why:* the evaluators asked for routing; we tested it against the obvious alternative (one pooled model)
  and gave the small wet arms as many updates as a full model, so they aren't unfairly undertrained.

**30. Integrated gradients with the session-mean lap as the baseline.**
- *Alternative:* a zero baseline.
- *Why:* "zero speed, zero throttle" isn't a meaningful lap; the session mean lap is the natural "typical lap"
  to compare against. Completeness checked (20/20 within 5%).

**31. A fair null for the attribution share (T36).**
- *Why:* laps differ from the mean mostly in corners anyway, so "the zones get most of the attribution" needs
  a comparison with the input's own deviation (79.0%), not with the zones' share of the lap (64.8%).

## F. Process

**32. Everything on two laptop CPUs.**
- *Why:* measured in the feasibility checks: the CPU is enough for every core experiment (CNN ~10 min a fold;
  the slowest runs a few hours). At most 8 threads, mains power, overnight chains.

**33. Pilot subset first, with expected numbers written in the plan.**
- *Why:* catches bugs cheaply and checks that a rerun reproduces known numbers; e.g. the rain experiment
  (E30) crashed twice on the pilot and was fixed before the 3-hour full run.

**34. Cut what doesn't change the story.**
- E11's extra seeds (~14 h to confirm a negative), a second Transformer (no TA answer), the risk index's
  further development. Written down in decisions.md with reasons.

---

## The six decisions to know cold

If you only remember six, remember these, with their evidence:

| Decision | Evidence |
|---|---|
| teammates only | N-way: 46% of errors to the teammate; team-ID 94.6% |
| distance grid, 1024 points | 200 points: CNN 0.866 vs 0.930 |
| session centring, not leakage | worth 5–6 points; uses no labels |
| folds by circuit | random splits leak race conditions |
| one global masked model | needed for Q3; costs 3.6 points classically |
| tiers by paired differences | GRU vs CNN +0.008 [−0.003, +0.019]: level |

---

## Check yourself

Cover the "Why" lines and answer for: 1, 8, 10, 11, 13, 18, 24, 25, 30, 31.
