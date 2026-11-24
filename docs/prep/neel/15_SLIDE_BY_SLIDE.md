# 15 · Slide by slide

Open `report/slides/deck.html` in Chrome and press **N** to see the speaker notes. For each slide: what it
shows, what to say (for your slides, a full script of 40–70 seconds), and the questions it invites. Practise
the scripts out loud until you can say them *without reading*; then put them in your own words.

**Slide numbers** are as the deck stood on 24 Nov. Aakarsh is adding a "what you asked for at the mid-eval"
slide after slide 3 and some backups (his chapter 04), so from 28 Nov your slides 11–23 become 12–24. The
titles don't change; go by the titles.

**Timing:** 23 main slides. If the slot is ~15 minutes, that's under 40 seconds a slide on average, so the
opening and Part 1 must be quick and your slides tight. Aakarsh's guide lists which slides move to backup if
the slot is short.

---

## The opening and Part 1 (Aakarsh presents; know what's on them)

| # | Title | What's on it | If a question comes to you |
|---|---|---|---|
| 1 | Who's driving? | F1 start lights, then the title | — |
| 2 | Same car, same lap, apart | LEC and SAI, Montréal 2023, lap 51, 3 ms apart; both laps replay; the CNN gets both right | "Cherry-picked?" Picked for the 3 ms, not its score; the numbers that matter are averages over 126k laps |
| 3 | From one lap … names the right teammate 94.7% | three bars: lap time 52.0%, LR on 12 numbers 87.2%, best model 94.7% | 94.7% is the triplet model (1 seed); the plain CNN is 93.2% |
| 4 | Ask a model to name the driver, and it mostly names the car | 2024 confusion matrix of the all-driver CNN; errors sit inside team blocks | Over all seasons 87.4% top-1, 46.4% of errors to the teammate vs 4.9%; team-ID CNN 94.6% |
| 5 | Every lap becomes the same shape | the funnel (367 sessions → 151,100 clean laps → 95 pair-seasons), 5 traces × 1024, or 12 numbers | why distance (same index = same place) |
| 6 | Two ways to score | the score s; single lap = its sign; same-lap pair = s(LEC lap) > s(SAI lap) | pairs higher because same conditions (0.987 vs 0.932) |
| 7 | Every number is on circuits never seen | 5 circuit folds, animated | random lap splits leak race conditions |
| 8 | Lap time alone gets 52% | dots per pair: lap-time accuracy vs pace gap, and the CNN | works only with big gaps (TSU–VER 1.0 s); corrected for fuel/tyres 0.538 |
| 9 | Every deep model beats every classical one | the "timing tower" of all models, with tiers | tiers: GRU/LSTM/CNN level; triplet clearly above (chapter 12) |
| 10 | Pool three laps … | laps-in-a-row curves for GRU, CNN, LR | errors cluster in particular races; shuffled would be 0.996 at 10 laps |

**Your handover line** (Aakarsh ends slide 10, you start 11): *"So one lap is enough, and it isn't pace.
Neel will now try to explain it away."*

---

## Slide 11 · "Take away pace, traffic, tyres, gears or the race itself: teammates stay far above chance"

**Shows:** a dot chart, one row per control, blue (logistic regression on 12 numbers) and green (CNN) dots
with intervals. Groups: take information away / change the test / add information / baseline.

**Script:**
> "Part 2 asks the skeptic's question: is it really the driver? Each row removes or changes one thing the
> model could be using. Clean-air laps remove traffic: no change. Testing on qualifying, after training only
> on races, removes fuel, tyre wear and strategy: the CNN still gets 86%. New since the mid-eval: laps where
> both drivers were on the same compound and tyre age: no change, so it isn't the tyre strategy. Taking away
> gear and RPM, the pedals alone still give 85%. And adding lap time and speeds doesn't help: pace isn't what
> it uses. Lap time corrected for fuel and tyres stays at 54%."

**Questions:**
- *"Gear and RPM alone give 92%: isn't that the car?"* → next slide. "Teammates share the gear ratios; and gear
  alone gets 82%: it's when and how they shift."
- *"Why does no centring cost 5 points?"* Centring removes what all drivers share that day; without it the
  model has to cope with that variation itself.
- *"Is the tyre control one seed?"* Yes, seed 0, read from the prediction files: 0.933 vs 0.930, difference
  +0.003 [+0.001, +0.004].

## Slide 12 · "Gear choice carries much of it; the car's sensor quirks alone get only 60%"

**Shows:** bars for the CNN on different inputs (speed only 70.9, gear only 82.2, speed + gear 88.8, speed
throttle brake 85.1, gear + RPM 92.3, everything 93.0, everything with throttle clipped 93.5) and a grey bar
for the sensor-quirks-only classifier (60.1).

**Script:**
> "The obvious objection is that gear and RPM belong to the car. But teammates share the car and its gear
> ratios, so what differs between them is how they use the gears. Speed alone gets 71%; gear alone gets 82%,
> so when and into which gear a driver shifts carries identity by itself. Speed plus gear is 89%, still
> below gear plus RPM at 92%, so RPM adds something beyond speed and gear that we haven't pinned down. And the
> grey bar: five features that only describe how a car's sensors read, like full throttle logged as 99
> instead of 100, get 60%. Clipping throttle at 100 changes nothing for the CNN."

**Correct the speaker note in your head:** the note says "in a known gear RPM is just speed". That was our
hypothesis; the result (88.8 vs 92.3) says RPM is *not* just speed. Don't say the note's version.

**Questions:**
- *"What does RPM add?"* We don't know; we didn't test it. Candidates: the exact revs at each shift, wheelspin
  on exits.
- *"How did you know those five features are car quirks?"* For drivers who stayed in a team they're stable
  year to year (ρ 0.54–0.90); for drivers who moved team they vanish (ρ ≈ 0). A habit would follow the driver.
- *"Isn't gear choice the team's instruction?"* Possibly in places; the data can't separate an instruction
  from a choice. Both teammates get the same car, though.

## Slide 13 · "A new driver in the same seat is spotted; the same driver across the two periods mostly isn't"

**Shows:** per seat pair, the real classifier (driver 1 vs driver 2 in the same seat) against the placebo
(the teammate who stayed, before vs after).

**Script:**
> "Teammates don't share a chassis or engineers: each has his own seat. So maybe the model learns the seat.
> We used mid-season replacements: Gasly replaced by Albon at Red Bull in 2019, Sargeant by Colapinto at
> Williams in 2024, and so on. Eight seat pairs in six team-years. A classifier separates the old and the new
> driver in the same seat at 83% on average. But the two halves of the season also differ in circuits and car
> upgrades, so the placebo asks the same thing of the teammate who stayed: Verstappen before against
> Verstappen after. That gets 59%. Real minus placebo is positive in all six team-years. The signal changes
> with the driver, not the seat."

**Questions:**
- *"p = 0.031 seems weak."* It's the smallest p possible with six team-years (all six in one direction). The
  interval of the gap is +0.19 to +0.38.
- *"Why is 2023 AlphaTauri weak?"* Three drivers rotated through one seat (de Vries, Ricciardo, Lawson), few
  laps each; still positive.
- *"Why don't these numbers compare with 87%?"* Different protocol (leave one circuit out, and each circuit
  has only one class); it's real vs placebo that matters.

## Slide 14 · "The CNN looks where the drivers brake"

**Shows:** the Montréal track map coloured by the CNN's attention for LEC vs SAI, circles at the six braking
zones with their share, and a sentence: "LEC starts braking 15.2 ± 4.3 m later than SAI" into turn 10.

**Script:**
> "Where in the lap does it look? Integrated gradients assign the CNN's decision to points of the lap. Here,
> Leclerc against Sainz at Montréal: the bright spots are the braking zones. Across every lap, counting each
> point once, the braking-zone windows are 65% of the lap. But a lap differs from the session's average lap
> mostly in the corners anyway: they hold 79% of that difference before any model looks. The CNN puts 94%
> of its attention there: 15 points more than that baseline, on 99.9% of laps and at every circuit. And the
> classical side turns it into a sentence: at turn 10, Leclerc brakes 15 metres later than Sainz."

**Questions:**
- *"What is integrated gradients?"* Walk from a baseline (the session's mean lap) to the real lap in 32
  steps, average the gradients, multiply by the difference; the attributions add up to the change in score
  (we checked: 20 of 20 laps within 5%).
- *"Didn't you say 95% before?"* Yes, and we corrected it: the old figure counted overlapping windows twice and
  had no null. The fair version is 94.4% against a 79.0% baseline.
- *"Is the sentence significant?"* |t| = 3.5 over that race's laps; across all pairs, 27% of corner-feature
  cells pass |t| > 3.
- *"Do the CNN and the single-corner classifier agree on which corners matter?"* Positively but weakly: median
  Spearman 0.18, positive in 64% of cells.

## Slide 15 · "Most of the fingerprint survives a new season; about 62% survives a new teammate"

**Shows:** the portability ladder: share kept for next season (87%), later seasons (82%), first-time pairing
(62%), 2026 cars (58%), with intervals; hollow dots for the team-centred input.

**Script:**
> "Part 3: how far does it carry? To compare different experiments we use one scale: the share of the
> above-chance signal that survives, against what the normal model gets on the same pairs. The same pair a
> season later keeps 87%. Trained on 2018 to 2023 and tested on 2024–25 at unseen circuits, the CNN keeps 82%.
> A pairing the model has never seen together, predicted through the drivers' past teammates, keeps 62%. And
> the 2026 cars, 58%. The last two have wide intervals: only 8 to 10 pairs each."

**Questions:**
- *"Is the order established?"* The first two keep most; the last two lose a lot; the last two overlap, so we
  don't rank them.
- *"What's the hollow dot?"* The team-centred input (each lap minus the team's mean lap): 83% and 70%.
- *"What's the bound?"* The T1 accuracy of the same pairs (seen season and pairing, unseen circuit), on the
  same laps where possible.

## Slide 16 · "A new teammate hurts more than a new team: the fingerprint is a difference between two people"

**Shows:** three groups of drivers: same teammate (0.884), moved team (0.739), new teammate in the same team
(0.605).

**Script:**
> "Our first attempt at the transfer question: train a classifier for a driver against his teammate, and
> reuse it the next season. If the signal were the car, moving team should hurt most. It doesn't. Drivers who
> moved team keep 74%; drivers who stayed but got a new teammate drop to 61%. A new person in the other seat
> hurts more than a new car. So what the model learns is a difference between two people, which is why we say
> 'partly portable', not 'car-bound'."

**Questions:**
- *"Is the difference significant?"* Only just: +0.134 [+0.002, +0.276].
- *"Isn't it confounded?"* Yes, by who the new teammate is; that's why the main test (next slide) predicts
  through the teammate graph instead.

## Slide 17 · "On teammates it has never seen together, the model is still mostly right"

**Shows:** left, each first-time pairing (ordered by graph distance) with its accuracy and a white tick for
what a model trained on that pair gets; right, the continuing 2026 pairs from their 2025 accuracy to the 2026
accuracy.

**Script:**
> "How can a model score a pair it has never seen together, like Hamilton and Leclerc in 2025? Each driver
> has one weight vector learned against all his past teammates, so we can compare any two drivers linked by
> past teammates. Over eleven first-time pairings the CNN gets 75%, against 96% once it has seen the pair. Some
> carry over almost perfectly: Hamilton–Leclerc 95%, Gasly–Ocon 95%. Others are at chance. The rule we wrote
> in October was: claim it only if it holds with speed, throttle and brake alone; it does, 66%, p = 0.001.
> On the right, the 2026 cars: pairs that continued from 2025 drop from about 97% to 75% on average."

**Questions:**
- *"Why does the graph matter?"* Only differences between connected drivers are defined; the graph connects
  them.
- *"Why are some pairings at chance?"* Few laps per pairing, different cars, and some pairs (RIC/TSU 2023,
  ALB/LAT 2022) may differ in ways the past teammates didn't show. Eleven is a small sample.
- *"What about first-time pairs in 2026?"* Only two testable (BOT/PER, HAD/VER): no conclusion.

## Slide 18 · "Rain doesn't make teammates easier or harder to tell apart: −1.0 points on the same pairs"

**Shows:** per model, accuracy on dry races (hollow) and wet races (filled); the headline is the
like-for-like number.

**Script:**
> "You asked us to handle weather properly. A lap's condition is known from its tyres: inters or wets mean
> wet. We trained dry, wet, pooled and dry-then-fine-tuned-on-wet models, and routed each lap to the right
> one. Routing adds nothing: plus half a point, inside the noise. Training on wet laps alone fails: there are
> too few. And on the same pair-seasons, wet against dry laps, the difference is minus one point, inside the
> interval. The dots look like a bigger gap, but they compare different pairs: whoever happened to race in the
> rain."

**Questions:**
- *"Why not always use the pooled model?"* It's close: with three seeds the fine-tuned wet arm is level with
  or ahead of the dry arm on wet laps, and the pooled model is in between.
- *"How do you know the condition at test time?"* The tyre compound is in the timing data while the lap is
  driven; it doesn't reveal the driver.
- *"Track temperature?"* Also nothing: temperature-routed 0.952 equals its fair control 0.952.

## Slide 19 · "The new 2026 cars haven't made teammates harder to tell apart, yet"

**Shows:** for each season 2018–2026, a CNN (and LR) trained and tested within that season on unseen circuits,
with intervals; a clipping panel.

**Script:**
> "Are the 2026 cars making teammates harder to separate? Within each season, with the same budget, the CNN
> gets 89% in 2026, inside the 2018–25 range, which goes down to 87% in 2020. By the rule we fixed before
> looking, two standard errors, there's no clear change yet. The 2026 cars do clip far more, five times more in
> races and nine times in qualifying, but clipping alone separates teammates at 50%: the car clips, not the
> driver."

**Questions:**
- *"How does this fit with slide 15's 58%?"* Different questions: slide 15 asks whether a model trained on old
  cars works on new ones (partly); this asks how separable teammates are within 2026 (as separable as before).
- *"Only 20 races of 2026?"* Yes; we matched every season to the first 20 rounds and 609 laps per driver.
- *"What about 2022?"* A classifier trained before the 2022 change kept 92% of its accuracy afterwards (6
  pairs).

## Slide 20 · "The CNN is the best value: the models above it buy about a point for the training time"

**Shows:** accuracy against training time (log scale) for every model; the CNN highlighted.

**Script:**
> "Part 4: which approach would we use? Training time for five folds on our laptop: the CNN takes 48
> minutes and gets 93%. The GRU and the no-stem LSTM are about a point higher, statistically level, at two
> to six times the time. The Transformer and InceptionTime are slower and worse. One global logistic
> regression trains in seconds and still gets 84%. Every model infers in under a millisecond per lap."

**Questions:**
- *"Why not use the GRU then?"* It's level with the CNN statistically and twice as slow; the CNN is the best
  value. If we had a GPU, the difference wouldn't matter.
- *"Why is the pretrained CNN so slow?"* Its time includes the pretraining (20 epochs of reconstruction).

## Slide 21 · "The CNN wins at every training size, even with 10 laps per driver; pretraining didn't help"

**Shows:** learning curves: accuracy against laps per driver-season (10 to all) for C2, C2 + corners, the
CNN, the pretrained CNN fine-tuned and its frozen probe.

**Script:**
> "We expected hand-built features to win when data is scarce: that was our hypothesis H5. They never do. With
> only 10 laps per driver-season the CNN gets 84% and the classical model 78%, and the curves never cross.
> Self-supervised pretraining, filling in masked parts of laps, was supposed to help most here; it's below
> training from scratch at every size, and the frozen pretrained features alone only reach 69%."

**Questions:**
- *"Why doesn't pretraining help?"* Every lap already has a label, and reconstructing traces teaches what laps
  look like (circuit, physics), which both teammates share; it doesn't teach what separates them.
- *"Were the small runs under-trained?"* No: they got as many updates as a full run, decided on the pilot.
- *"One seed?"* Yes, for pretraining; six data sizes agree.

## Slide 22 · The questions slide (clickable)

"Style is real, lives in the braking zones and mostly travels; the extra questions came back no."

**Script (short; then click one if time allows):**
> "Here are the nine questions from our proposal. Yes for one lap, for 'is it style', for unseen circuits and
> seasons, and for where it lives. Partly for following a driver to a new pairing, and for drift within a
> season. No for convergence of long-term teammates, for consistency and risk, and for rain. And for classical
> versus modern: deep models, with the plain CNN as the best value."

Press **↑ ↓** to open a question; each answer has its threshold from October and a link to its evidence slide.

## Slide 23 · Close

> "One lap tells you who's driving: about 93–95% of single laps on unseen circuits, against 52% from lap time.
> It's the driver: it survives every control and a seat placebo, and it looks at the braking zones. And it
> travels, partly: most of it a season later, about 60% with a new teammate or in the 2026 cars. Thank you;
> questions?"

---

## Backup slides (show only if asked)

| # | Title | Use it when asked about |
|---|---|---|
| 24 | What we predicted on 8 October, and what we found | hypotheses, "did you pre-register?" (14 met, 5 not) |
| 25 | Balanced accuracy and macro-F1 agree everywhere except where a model is guessing | metrics, F1 |
| 26 | What didn't work, or didn't show | negatives: convergence, risk index, eigen-zones, pretraining, DTW, capped Transformer |
| 27 | What the CNN sees: a window of the lap, slid along it | the CNN, receptive field (~300–350 m) |

Slide 27's note says "four convolution blocks with pooling"; the real CNN has **five** convolution blocks and
uses **stride** (not pooling) to shorten the lap, then global average pooling at the end. Say it correctly
(Aakarsh is fixing the note).
