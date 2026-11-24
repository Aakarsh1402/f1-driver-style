# 08 · What we did since the mid-eval

The evaluators will ask "what have you done since we last saw you?". This chapter is the answer: the
timeline, their feedback and what we did about each point, the design review that reshaped the talk, and
every item, with its result and whose part it is.

---

## 1. Timeline

| Date | What happened |
|---|---|
| 8 Oct | Proposal and `research_questions.pdf` (Q1–Q5); Q6–Q9 added 14 Oct |
| 29 Oct | Mid-eval numbers frozen: classical models, CNN (3 seeds), Transformer, Inception, controls, E10 |
| **Wed 4 Nov** | **Mid-evaluation** with Prof. Sai Kiran Bulusu and our TA Sai Aditya |
| 9 Nov | Feedback written down; the plan becomes one ordered to-do list (`docs/TODO.md`) |
| 9–13 Nov | RNNs, F1 score, pace baseline, weather data, Q2/Q3 transfer, pretraining, DTW, attribution, drift, risk |
| 15 Nov | A **design review** of the whole project against the final evaluation; seven new items added (T32–T38) |
| 16–17 Nov | Rain routing, 2026, seat placebo, sensor artefacts, portability ladder, laps-to-identify, the extra seeds, tyres |
| 18 Nov | Every seed in; results tagged `v1.0-results`; report figures redrawn; first full HTML deck |
| 21 Nov | Deck bug pass; comparison tables rerun after the last results |
| Tue 1 Dec | Final evaluation |

---

## 2. The mid-eval feedback, and what we did about each point

| # | They said | What we did | Result |
|---|---|---|---|
| 1 | **Try an RNN**, a model that suits sequential data | Bidirectional LSTM and GRU over the lap (with a strided conv stem), tuned on validation, 5 folds; the GRU at 3 seeds | GRU **0.940** (3 seeds), LSTM 0.935–0.939: level with the CNN (0.932), not better |
| 2 | **The 52% lap-time baseline doesn't make sense as shown.** Use an F1 score, and show the pairs where lap time does work (a Verstappen–Hadjar type pair) | (a) Macro-F1 next to balanced accuracy for every model. (b) Explained why lap time fails: within one race a driver's lap times vary by 0.89 s (fuel, tyres, traffic) while teammates differ by only 0.06–0.28 s. (c) Two stronger pace baselines. (d) The pairs where it works, incl. VER–HAD 2026 | F1: lap time 0.501, telemetry models unchanged. Pace corrected for fuel and tyres 0.538. Lap time works only for big gaps: TSU–VER 2025 (1.0 s gap) 0.660 single, 0.915 pairs. VER–HAD 2026 (0.83 s gap): 0.653 |
| 3 | **Weather, done properly:** classifiers per condition (rain etc.); the condition is known at test time, so a rain lap goes to the rain classifier | Downloaded the weather; labelled laps wet by tyre; kept wet laps fairly ("wet-clean"); trained dry, wet, dry-fine-tuned-on-wet and pooled models; routed each lap by its condition; also split dry laps by track temperature | Routing **adds nothing** (+0.005 [−0.004, +0.013]). Rain doesn't make teammates easier or harder to separate (−1.0 points, [−3.3, +0.9]). A model trained on wet laps alone is worse (0.787): too few wet laps |
| 3b | **Make sure you use the right type of Transformer** | Reran ours without the 25-laps cap; asked the TA which type was meant (no answer yet; no second Transformer built without one) | Uncapped **0.912** (was 0.899), still below the CNN |
| ours | The deck needed a whiteboard | The final deck explains itself: a slide each for the same-lap pair, the folds, the metrics, the CNN's window | slides 6, 7, 25, 27 |
| ours | The braking-zone features weren't on the slides | Corner features, single-corner accuracy, a readable sentence ("LEC brakes 15 m later than SAI into T10") on the attention slide | slide 14 |
| ours | We couldn't define a same-lap pair on the spot | Slide 6 | |

> **Say it like this:** "You gave us three points. We added an LSTM and a GRU: the GRU is level with the
> CNN. We added macro-F1 and explained the lap-time baseline: lap time only works when one driver is a
> second faster, like Tsunoda and Verstappen. And we did weather properly: a lap's condition comes from its
> tyres, we routed wet laps to a wet model, and routing turned out to add nothing; the dry model already
> handles rain."

---

## 3. The research questions we hadn't answered at the mid-eval

At the mid-eval we had Q1 (one lap), Q2 (unseen circuits) and part of Q1′ (controls) and Q4 (corners). Since
then:

| Q | What we ran | Answer |
|---|---|---|
| Q2 (future season) | E16: train 2018–23, test 2024–25 at unseen circuits | 0.871 for the CNN (its same-laps T1 score: 0.953): keeps 82% |
| Q3 (new teammate / team) | E17 first-time pairings via the teammate graph; E18 pair-classifier transfer; E19 stayers; E25 the 2026 cars | partly portable: 0.75 on never-seen pairings, 0.75 on 2026 cars |
| Q4 (where) | E20 integrated gradients, E21 single-corner accuracy, E22 their agreement, T36 fair zone share | the braking zones (94% of attention vs 79% expected) |
| Q5 (classical vs modern) | RNNs, uncapped Transformer, pretraining E11, learning curves E12, triplet E13, DTW E15, tiers, cost E24, five axes | deep wins accuracy at every data size; CNN best value |
| Q6 (drift) | E27 | small drift within a season (+0.026); ~92% kept a year later |
| Q7 (convergence) | E28 with the CNN as a third measure | no evidence |
| Q8 (consistency, risk) | E29 | no; risk index failed validation |
| Q9 (rain) | E30, E31, wet case study | no change; routing adds nothing |

---

## 4. The design review of 15 Nov, and the four-part story

On 15 Nov we reviewed the whole project against what the final evaluation wants ("what we did, why, what we
found, and why it's surprising"). The verdict:
- **The design holds:** teammates only, one evaluator, circuit folds, the pace baseline, the controls.
- **The weak point was the story.** "A CNN gets 93%" is our *least* surprising number, because every deep
  model lands between 0.90 and 0.95. The interesting findings were spread over nine questions.

So the talk was rebuilt around **four parts**, which is the order of the deck:

| Part | The sentence | Slides |
|---|---|---|
| 1. Can you tell teammates apart? | Lap time is a coin flip (0.52). One lap of telemetry gives 0.93–0.95 at a circuit the model never saw. And it isn't pace. | 6–10 |
| 2. Is it really the driver? | Not the car, the seat, the sensors, the tyres or the traffic. And it lives in the braking zones. | 11–14 |
| 3. How portable is it? | Partly: most of it survives a new season, less of it a new teammate or the 2026 cars; rain changes nothing. | 15–19 |
| 4. Which approach? | Tiers, not a ladder; what each costs; the honest negatives. | 20–22 |

**Rules that came with it:**
- **Tiers, not a ladder:** don't rank models by the third decimal; group them where their paired intervals
  include 0.
- **Don't say "car-bound".** E18 shows a classifier survives a move to a new *team* (0.739) better than a new
  *teammate* in the same team (0.605): the fingerprint is a difference between two people. Say "partly
  portable".
- **Backup, not main line:** Q7 (convergence: a null), Q8 (the risk index failed its validation), E09
  (eigen-zones), the DTW sweep.
- **One honest line each for the negatives:** pretraining doesn't help, DTW is weak, the Transformer is below
  the CNN.

**Seven new items** came out of the review (T32–T38), each answering a question we expected at the viva:
seat placebo and sensor artefacts (T32), the portability ladder (T33), laps-to-identify (T34), gear-only
CNNs (T35), a fair zone share (T36), 2026 vs earlier seasons (T37), a throttle-clip control (T38). One more
was added on 17 Nov: matched tyres (T41).

---

## 5. Every item since the mid-eval

**Owner** = who must understand it deeply for the viva: **A** = Aakarsh (his 20%, the opening and Part 1),
**N** = you. You still need to *recognise* A's items; chapter 09 gives you what you need.

| Item | What | Result in one line | Owner | Chapter |
|---|---|---|---|---|
| T02 | Macro-F1 next to balanced accuracy | only the lap-time baseline moves (0.520 → 0.501) | A | 09 |
| T03 | Pace baseline explained; pace3 and pace_adj | lap time works only for big gaps; corrected 0.538 | A | 09 |
| T03b | Filled the blank cells of the controls table | grid and lap-time controls; CNN + pace 0.937, + corners 0.939 | N | 10 |
| T03c | Q7 with the CNN as a third measure | no convergence (10 of 23, p = 0.68) | N | 12 |
| T04–T06 | LSTM and GRU; tuning; 5 folds; uncapped Transformer | GRU 0.943 (seed 0), LSTM 0.935; M2 0.912 | N | 12 |
| T07 | "The right type of Transformer" | waits for the TA; nothing new built | N | 12 |
| T08 | Weather table, wet label, wet-clean laps | 5,737 wet-clean laps | N | 11 |
| T09 | E30: per-condition classifiers, routed | routing adds nothing; rain changes nothing | N | 11 |
| T10 | E31: track-temperature strata | adds nothing (+0.000) | N | 11 |
| T11 | E16: later seasons at unseen circuits | CNN 0.871 vs 0.953 (82% kept) | N | 11 |
| T12 | E17–E19: first-time pairings, pair transfer, stayers | 0.750 on never-seen pairings; new teammate hurts more than new team | N | 11 |
| T13 | 2026 lap table; E25 the 2026 reset | 0.746 on 2026 cars vs 0.974 in 2025 | N | 11 |
| T14 | E11: masked-reconstruction pretraining | fine-tuned 0.915 < 0.932 from scratch | N | 12 |
| T15 | E12: learning curves | CNN above classical at every data size; no crossing | N | 12 |
| T16 | E20: integrated gradients | completeness 20/20; track maps | N | 10 |
| T17 | E21, E22: single-corner accuracy, readable differences, agreement | median corner 0.716; ρ +0.184 | N | 10 |
| T18 | E29: consistency and risk | no; risk index fails validation | N | 12 |
| T19 | E27: style drift | small drift; 92% kept a year later | N | 11 |
| T20 | E15: 1-NN and DTW | 0.612 → 0.561 with warping | N | 12 |
| T21 | Tiers, cost table, five axes, hypothesis scorecard | modern wins accuracy, classical cost and interpretability; 14 met, 5 not | N | 12 |
| T22 | E13: triplet embedding | 0.947, best single number | N | 12 |
| T23 | Wet-race case study (Turkey 2021, PER/VER) | one example for the rain slide | N | 11 |
| T24 | E10b: team-ID CNN | 0.946 vs 0.100 chance: the car is loud | A | 09 |
| T25 | Extra seeds (GRU, E17, E30, E07 stb) and the results tag | GRU 0.940 ± 0.003 | N | 12 |
| T32 | E32: seat placebo; sensor-artefact ceiling | real 0.825 vs placebo 0.585; artefacts alone 0.601 | N | 10 |
| T33 | Portability ladder (+ team-centred inputs) | 87% → 82% → 62% → 58% kept | N | 11 |
| T34 | E33: laps to identify; what makes a pair hard | 3 laps: CNN 0.946, GRU 0.961; difficulty isn't pace | A | 09 |
| T35 | Gear-only and speed+gear CNNs | gear 0.822 > speed 0.709; speed+gear 0.888 < gear+RPM 0.923 | N | 10 |
| T36 | Fair zone share with the input-deviation null | 64.8% of lap, 79.0% of input deviation, 94.4% of attention | N | 10 |
| T37 | E34: 2026 vs 2018–25 within each season; clipping | 2026 not clearly harder; clipping is the car's | N | 11 |
| T38 | Throttle clipped at 100 | 0.935: no drop | N | 10 |
| T41 | E35: matched tyres | 0.933 vs 0.930: tyres aren't the shortcut | N | 10 |
| T26, T28 | Report figures; the HTML deck | 27 slides, numbers generated from the results | A (deck) | — |

What's **not done**: T07 (a second Transformer type, waiting on the TA), the written final report (T27), the
TA's review of the drafts (T29), repo cleanup (T31). Two ideas were deliberately left for after 1 Dec
(T39 "which habits pay", T40 "unseen-driver enrolment").

**Cut on purpose:** seeds 1–2 of the pretraining experiment (E11; ~14 h of compute to confirm a negative
result that E12 already confirms at six data sizes), so E11 is one seed.

---

## Check yourself

1. List the evaluators' three feedback points and our answer to each in one sentence.
2. What was the design review's verdict, and what did it change?
3. Name the four parts of the talk and the one-sentence finding of each.
4. Why don't we say "car-bound"?
5. Which items are Aakarsh's?

### Answers (try first, then look)

1. RNN → LSTM and GRU, level with the CNN (0.940 vs 0.932). Lap-time baseline → macro-F1 added (0.501) and
   explained: works only with a big pace gap (TSU–VER 0.660). Weather → condition from tyres, routed to wet
   models: adds nothing; rain changes nothing.
2. The design holds; the story was weak (93% is unsurprising). It reorganised the talk into four parts and
   added seven tests (T32–T38).
3. Can you tell them apart (yes, 93–95%, not pace); is it the driver (survives every control, lives in braking
   zones); how portable (most survives a season, less a new teammate or 2026); which approach (deep wins
   accuracy, CNN best value, negatives).
4. Because a classifier survives a move to a new team better than a new teammate in the same team (0.739 vs
   0.605): the fingerprint is relative to the teammate, not tied to the car.
5. T02 (F1), T03 (pace baseline), T24 (team-ID CNN), T34 (laps to identify), plus the deck.
