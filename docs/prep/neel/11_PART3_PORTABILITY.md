# 11 · Part 3: how portable is it? (slides 15–19, you present)

Part 2 said the signal is the driver. Part 3 asks: **does it travel?** To a new season, a new teammate, new
cars, the rain. Almost all of this is new since the mid-eval. The one-line answer: **partly**. Most of the
fingerprint survives a new season; less of it survives a new teammate or the 2026 cars; rain changes nothing.

---

## 1. One scale for every kind of change: "share kept" (slide 15)

Different experiments use different models and pairs, so raw accuracies aren't comparable. We put them on one
scale:

  **share kept = (transfer score − 0.5) / (bound − 0.5)**

- **Transfer score:** accuracy when the model is asked for something it wasn't trained on (a later season,
  a new pairing, the 2026 cars).
- **Bound:** what the normal T1 model (seen season, seen pairing, unseen circuit) gets **on the same pairs**.
- Subtracting 0.5 (chance) from both means we measure the share of the **above-chance signal** that
  survives. 100% = nothing lost; 0% = back to a coin flip.
- Example: later seasons, CNN: (0.871 − 0.5) / (0.953 − 0.5) = 0.371 / 0.453 = **82%**.

**The ladder** (`results/tables/portability.md`, F26):

| Rung | Experiment | Model | Pairs | Score | Bound | **Share kept** [95% CI over pairs] |
|---|---|---|---|---|---|---|
| Next season, same pair | E19 | C1-LR | 36 | 0.806 | 0.854 | **87%** [82%, 90%] |
| Later seasons (2024–25 from 2018–23), unseen circuits | E16 | CNN | 15 | 0.871 | 0.953 | **82%** [74%, 90%] |
| First-time pairing | E17 | CNN | 10 | 0.784 | 0.957 | **62%** [40%, 82%] |
| New regulations (2026 from 2018–25) | E25 | CNN | 8 | 0.776 | 0.974 | **58%** [39%, 78%] |

Same rungs with other inputs: later seasons team-centred 83%, GRU 79%, C2 77%; first-time pairing
team-centred **70%**, speed/throttle/brake only 35% (42% over 3 seeds); 2026 speed/throttle/brake 41%.

**How to read it honestly:**
- The first two rungs keep most of the signal (82–87%). The last two lose a lot (58–62%).
- **The intervals of the last two overlap each other, and are wide** (only 8–10 pairs each). We don't claim
  that a new teammate hurts more or less than new cars.
- Each rung is a separate experiment on different pairs, so the differences between rungs are not paired
  tests.

> **Say it like this:** "We put every kind of change on one scale: the share of the above-chance signal
> that survives. A season later on unseen circuits, the CNN keeps 82%. A pairing it has never seen together,
> 62%. The 2026 cars, 58%. The last two have wide intervals; few pairs."

---

## 2. Rung 1: the same pair, next season (E19, the stayers)

- For 36 pairs who stayed together: train C1-LR on season y, test on y + 1.
- Accuracy **0.806** [0.771, 0.839] against **0.854** for a T1 model that saw season y + 1 (unseen
  circuits). A drop of only **0.048**: the style of a stable pair is stable.

## 3. Rung 2: later seasons at unseen circuits (E16, task T2a)

- Train only on **2018–23** laps at T1's training circuits; test on **2024–25** laps at T1's test circuits.
  Two things unseen at once: the circuit and the seasons.
- 15 pair-seasons, 28,682 race laps (pairs that existed in 2024–25 with enough history).

| Model | Later seasons (T2a) | Same laps, normal T1 | Kept |
|---|---|---|---|
| CNN | **0.871** [0.856, 0.886] | 0.953 | 82% |
| CNN, team-centred | 0.874 | 0.957 | 82–83% |
| GRU | 0.861 | 0.957 | 79% |
| C2 | 0.751 | 0.826 | 77% |

The plan's target for this test was ≥ 0.70: met by every model. Q2 = yes.

## 4. Rung 3: teammates the model has never seen together (E17, task T3) (slides 15, 17)

**The question (Q3):** does a driver's style follow him into a new pairing? E.g. Hamilton joined Ferrari in
2025; the model has never seen HAM and LEC as teammates.

**How it's possible:** the teammate-masked head (chapter 07). Each driver has one weight row learned against
all his *past* teammates. For HAM and LEC, s = (W_HAM − W_LEC)·z, and the teammate graph links them through a
chain of earlier teammates (graph distance 6).

**Setup:**
- For each season s with first-time pairings, train on **every clean race and sprint lap of all earlier
  seasons**; test the new pairings of season s.
- No validation circuits here (they'd be from season s), so the CNN trains for a **fixed 4 epochs** (the
  median best epoch of the main CNN runs).
- **Predictable pairings** only: both drivers have ≥ 200 earlier clean laps and are linked in the graph.
  **11 pairings**: 2021 NOR/RIC, PER/VER; 2022 ALB/LAT; 2023 ALO/STR, GAS/OCO, RIC/TSU; 2025 ALB/SAI,
  COL/GAS, HAM/LEC, LAW/VER, TSU/VER.
- Two inputs (written in the plan): **full** (all 5 channels) and **car-agnostic** (speed, throttle, brake),
  plus team-centred (added for the ladder).
- **The claim rule, fixed on 8 Oct:** we may say "style follows the driver" only if the **sign-flip test**
  over pairings gives p < 0.05 **with the car-agnostic input** (so that gear and RPM, the most car-like
  channels, can't carry it).

**Results (R single, 11 pairings, seed 0):**

| Model / input | Accuracy | Sign-flip p |
|---|---|---|
| CNN, full | **0.750** [0.628, 0.858] | 0.005 |
| CNN, car-agnostic | **0.658** [0.586, 0.738] | **0.001** |
| CNN, team-centred | 0.779 [0.673, 0.882] | 0.003 |
| C2, full | 0.694 | 0.004 |
| C2, car-agnostic | 0.664 | 0.011 |
| for comparison: the same pairs once seen (T1) | **0.957** | |

- **The claim rule is met** (car-agnostic p = 0.001): style does follow the driver into a new pairing, well
  above chance. But **far from intact**: 0.75 against 0.957 once the pairing is seen.
- The ladder's 62% uses 10 pairings: LAW/VER 2025 has no bound (Lawson drove only 2 races for Red Bull, too
  few laps for a T1 number), so it's left out there (0.784 on the other 10).
- **Seeds:** we ran seeds 1 and 2 too. Full: 0.750 / 0.763 / 0.750; car-agnostic 0.658 / 0.715 / 0.694. The
  full input is steadier; the car-agnostic gap was largest at seed 0.

**Per pairing (CNN, full), slide 17's left panel:**

| Pairing | Accuracy | Once seen (T1) |
|---|---|---|
| GAS/OCO 2023 (Alpine) | 0.955 | 0.994 |
| ALB/SAI 2025 (Williams) | 0.954 | 0.985 |
| HAM/LEC 2025 (Ferrari) | 0.945 | 0.975 |
| COL/GAS 2025 (Alpine) | 0.944 | 0.992 |
| PER/VER 2021 | 0.798 | 0.969 |
| TSU/VER 2025 | 0.792 | 0.893 |
| NOR/RIC 2021 | 0.748 | 0.952 |
| ALO/STR 2023 | 0.669 | 0.920 |
| RIC/TSU 2023 | 0.536 | 0.976 |
| ALB/LAT 2022 | 0.503 | 0.918 |
| LAW/VER 2025 | 0.406 | (none: too few laps) |

Some pairings carry over almost perfectly, others not at all. Eleven pairings is a small sample.

## 5. Why a new teammate hurts more than a new team (E18, slide 16)

**E18 was Q3's "first attempt"**, kept on purpose. For each driver d with a teammate in season s−1 and in s:
train a classifier "d vs his teammate" on s−1, then apply it in season s against whoever his teammate is
then. Three groups:

| Group | Drivers | Accuracy |
|---|---|---|
| same teammate (control) | 66 | **0.884** |
| **moved team** (new car *and* new teammate) | 25 | **0.739** |
| **new teammate, same team** (same car) | 31 | **0.605** |

**The surprise:** if the signal were the car, moving team should hurt most. It doesn't: a new **person** in
the other seat hurts most. Moved − new teammate = **+0.134** [+0.002, +0.276]; the lower end touches zero, so
"only just".

**Why:** a pair classifier learns what separates d from *one particular person*. With a new teammate, that
contrast changes. The fingerprint is **a difference between two people**, not a property of the car. That's
why we say "partly portable" and never "car-bound".

**Its weakness:** it's confounded by who the new teammate is (one new teammate may happen to be similar to
d). That's exactly why the main Q3 test (E17) predicts through the teammate graph instead.

## 6. Rung 4: the 2026 cars (E25, slides 17 right panel, 15)

- Train on all of 2018–25 (same recipe as E17: 4 epochs). Test on the 2026 laps so far (46 sessions), with
  2026's own session means.
- **Continuing pairs** (same two drivers in 2025 and 2026), 9 pairs: CNN full **0.746** [0.645, 0.840]
  (p = 0.004), car-agnostic **0.683** (p = 0.004); C2 0.667 / 0.621. The same pairs in 2025: **0.974**.
- Claim rule (car-agnostic sign-flip p < 0.05): **met for continuing pairs**.
- **First-time pairs** in 2026: only 2 testable (BOT/PER at the new Cadillac team, HAD/VER at Red Bull). Too
  few for a test; we don't conclude anything.
- Per pair (slide 17 right panel, 2025 T1 → 2026): BEA/OCO 0.971 → 0.952; HAM/LEC 0.975 → 0.921; COL/GAS
  0.992 → 0.859; ALO/STR 0.951 → 0.852; BOR/HUL 0.984 → 0.727; NOR/PIA 0.959 → 0.690; ANT/RUS 0.979 → 0.625;
  ALB/SAI 0.985 → 0.583.
- **Caveat:** the 2026 rung mixes two changes, new cars **and** a new season. There is no "T1 model on 2026"
  to compare with on the same laps.

## 7. Are 2026 teammates harder to tell apart? (E34, slide 19)

A different question: not "does an old model work on 2026?" but "**within** 2026, how separable are
teammates, compared with every earlier season?"

- **The same protocol for all nine seasons:** within one season, rounds 1–20 only and at most 609 laps per
  driver (2026's median, so no season wins by having more data), leave one circuit out.
- **C1-LR:** 2026 **0.765** is the lowest, but the lowest earlier season is 2020 at **0.825**: the gap is
  only **1.1 standard errors**. The rule written before the run said "two standard errors or no claim": **no
  clear change yet**.
- **The CNN on every season** (3 seeds for 2025 and 2026): 2018 0.957, 2019 0.899, **2020 0.873**, 2021 0.923,
  2022 0.942, 2023 0.938, 2024 0.932, **2025 0.974**, **2026 0.886**. 2026 is *above* 2020: no clear change for
  the CNN either. 2025 is the easy season.
- The CNN beats C1-LR in every season, by the most in 2026 (+0.127): the hand-built features suffer more from
  the new cars.
- **Clipping (chapter 01, fact 10):** the 2026 cars clip far more: share of full-throttle distance
  clipped, races 0.87% → 4.46% (5.1×), qualifying 1.02% → 9.74% (9.5×). (How it's measured: a point counts
  as clipped if the speed is falling while the throttle is ≥ 98% and the brake is off, well inside a
  full-throttle stretch, faster than 99% of such points in 2025 races.) But **as a teammate feature,
  clipping alone is at chance (0.502 ± 0.013)**, and adding it to the 12 features changes nothing (0.767).
  **The car clips, not the driver.**
- **2022 vs 2026 measure different things.** E27 asks whether a classifier trained before the 2021→22 rule
  change still works after it: yes, it kept 92.4% (6 pairs). E34 asks how separable teammates are within a
  season. Both can be true.

> **Say it like this:** "Within each season, on a matched budget, 2026 teammates are not clearly harder to
> separate: the CNN puts 2026 above 2020. The 2026 cars clip five to ten times more, but clipping alone
> can't tell teammates apart: it's the car, not the driver."

## 8. Does a driver's style drift? (E27, Q6; on the questions slide)

- **(a) Within a season:** train on the first half and test on the second (and the reverse), against
  training on odd races and testing on even ones (same amount of data, no time gap). The gap is the drift:
  **+0.026** [+0.017, +0.035]; positive in **63 of 81** pair-seasons (p < 0.001). So a real but small drift:
  style changes a little over a season (car upgrades, learning, confidence).
- **(b) Across years:** a pair's classifier keeps **92.5%** of its accuracy one year later (35 pairs); across
  the 2021→22 rule change 92.4% (6 pairs).
- **(c) Same driver or same car?** A driver's average style profile correlates more with his own other
  seasons than with his teammate's: **+0.117**, but only 20 of 29 drivers (p = 0.061): **not significant**.

## 9. Rain (E30, E31, slide 18)

**The mid-eval feedback:** "train classifiers per condition; the condition is known at test time, so route a
rain lap to the rain classifier."

**Setup (T08, T09):**
- **Condition = the tyre:** inters or wets = wet, slicks = dry. Known while the lap is driven; says nothing
  about the driver.
- **Wet-clean laps:** the 107% rule compares a wet lap with the best lap on the same kind of tyre (otherwise
  almost every wet lap would be thrown out). 5,737 wet laps; 59 pair-seasons with ≥ 10 wet laps per driver.
- **Arms (each a separate model):**
  - **pooled:** trained on all laps, dry and wet;
  - **dry:** trained on dry laps only;
  - **wet:** trained on wet laps only (from scratch);
  - **wet_ft:** the dry model, then fine-tuned on wet laps;
  - **routed:** each test lap goes to the dry model if dry, to the wet arm (chosen on validation: wet_ft) if
    wet. This is exactly the evaluators' suggestion.
- Small arms get the same number of updates as a full one ("equal updates"), so they aren't starved.
- Centring per (session, condition): a wet lap is compared with the session's mean *wet* lap.

**Results (race laps; CNN arms at 3 seeds):**

| Model | Dry laps | Wet laps |
|---|---|---|
| CNN trained on dry laps | 0.930 | 0.897 |
| CNN on all laps (pooled) | 0.930 | 0.908 |
| CNN, dry then fine-tuned on wet | — | **0.915** |
| CNN on wet laps only | — | 0.787 |
| C1-LR (dry model) | 0.871 | 0.838 |

**Three findings:**
1. **Routing adds nothing:** routed − pooled = **+0.005** [−0.004, +0.013] (CNN), +0.000 for C2. One pooled
   model already handles rain.
2. **Rain doesn't make teammates easier or harder to separate.** The dots on slide 18 compare all dry races
   with all wet races, but those are *different pairs*. Like for like, on the same 58 pair-seasons: wet −
   dry = **−1.0 points** [−3.3, +0.9]. Q9: no detectable change.
3. **Wet laps alone are too few to train on:** 0.787 from scratch. Fine-tuning a dry model works best (0.915,
   very stable over seeds: sd 0.002). With three seeds the fine-tuned arm is level with or ahead of the dry
   arm on wet laps; seed 0 alone had flattered the dry arm.

**Track temperature (E31, below the line, ran anyway):** split dry laps into cool/mid/hot sessions (tertile
edges 30.5 and 38.5 °C) and fine-tune a specialist per stratum. Temperature-routed **0.952** = its fair
control (the same extra fine-tuning on all dry laps) **0.952**: **+0.000** [−0.002, +0.002]. Temperature adds
nothing; the apparent +0.015 over the plain dry model is just the extra training.

**The wet case study (one race, picked by a rule: the most wet laps for one pair):** 2021 Turkish GP,
PER/VER, the whole race on intermediates. VER was 0.19 s a lap faster, all of it in the braking zones (+0.23
s there). The dry-trained CNN still separates them (0.950), the pooled one 0.970; the wet-only model fails
(0.459). One race: an example, not a result.

---

## 10. The whole of Part 3 in four sentences

1. A season later, on unseen circuits, the fingerprint is mostly intact (82–87% kept).
2. With a teammate it has never seen alongside, the model is still above chance (0.75), but keeps only about
   60% of the signal; and a new *teammate* hurts more than a new *team*, so the fingerprint is relative to
   the other person.
3. The 2026 cars keep about 58% and are not clearly harder to separate within the season; clipping is the
   car's, not the driver's.
4. Rain changes nothing, and a separate rain classifier doesn't help.

---

## Check yourself

1. Define "share kept" and compute it for E16's CNN.
2. What makes first-time pairings possible to score at all?
3. What was the claim rule for Q3, and was it met?
4. Explain E18's three groups and why the result is surprising.
5. Why can't we conclude anything about first-time pairs in 2026?
6. What's the difference between E27's 2021→22 test and E34's 2026 test?
7. What is "routing", and what did it buy?
8. Why are slide 18's dots not the headline?
9. Why does temperature routing look like +0.015 against the dry model, and why is that not real?

### Answers (try first, then look)

1. (score − 0.5) / (bound − 0.5): (0.871 − 0.5) / (0.953 − 0.5) ≈ 82%.
2. The masked head: each driver has one weight row learned against past teammates, and the teammate graph
   links the two drivers, so W_A − W_B is defined.
3. Sign-flip p < 0.05 over pairings with the car-agnostic input. Met: 0.658, p = 0.001 (but far from intact).
4. Same teammate 0.884, moved team 0.739, new teammate in the same team 0.605. If it were the car, moving team
   should hurt most; a new person hurts most. The fingerprint is a difference between two people.
5. Only two predictable first-time pairs (BOT/PER, HAD/VER): no test possible.
6. E27: does an old classifier still work after the rule change (yes, 92%)? E34: how separable are teammates
   within a season (2026 not clearly lower)?
7. Sending each lap to a dry or wet model by its tyres. +0.005 [−0.004, +0.013]: nothing.
8. They compare different pair-seasons (whoever raced in the wet). Like for like the gap is −1.0 [−3.3, +0.9].
9. The specialists got extra fine-tuning. The fair control (the same fine-tuning on all dry laps) gets the
   same 0.952: the gain is training, not temperature.
