# 05 · Neel's part in one page

Neel presents slides 11–23 and takes questions on models, controls, portability, design and code. You don't
need these in depth, but you need to **follow** them, **not contradict** them, and **hand over** cleanly.
One paragraph per slide, then the handover phrases.

---

## Part 2: is it really the driver?

- **Slide 11, controls.** Each row removes one thing the model could use. Clean-air laps (no traffic): CNN
  93.1%. Trained on races, tested on qualifying (different fuel, tyres, strategy): 86.3%. Laps where both
  drivers were on the same tyres (new): 93.3%. Pedals only (no gear, no RPM): 85.1%. Adding pace doesn't help.
  Nothing explains it away.
- **Slide 12, gear and the car.** Teammates share the gear ratios, so differences in gear and RPM are how they
  shift. Gear alone 82% beats speed alone 71%. Features that only capture a car's sensor quirks (like full
  throttle reading 99 instead of 100) get 60%. Clipping the throttle at 100 changes nothing (93.5%).
- **Slide 13, the seat placebo.** When a driver was replaced mid-season (e.g. Gasly → Albon at Red Bull 2019),
  the old and new driver in the same seat separate at 83%; the teammate who stayed, split at the same date,
  only 59% (that's what the calendar and car upgrades alone give). Positive in all 6 team-years. The signal
  follows the driver, not the seat.
- **Slide 14, where it looks.** Integrated gradients show the CNN's attention. The braking zones are 65% of
  the lap; the lap's own differences from the session average put 79% there; the CNN puts 94% there: 15 points
  more. Example: "Leclerc brakes 15 m later than Sainz into turn 10 at Montréal".

## Part 3: how portable is it?

- **Slide 15, the ladder.** "Share kept" = how much of the above-chance signal survives a change. Next season,
  same pair: 87%. Later seasons (trained 2018–23, tested 2024–25) at unseen circuits: 82%. A pairing never seen
  together: 62%. The 2026 cars: 58%. The last two have wide intervals (8–10 pairs).
- **Slide 16, new teammate vs new team.** Reusing a driver's classifier a year later: moved team 74%, new
  teammate in the same team 61%. A new person hurts more than a new car: the fingerprint is a difference between
  two people. So "partly portable", not "car-bound".
- **Slide 17, never-seen pairings.** Each driver has one weight vector learned against all past teammates, so
  the model can score e.g. Hamilton–Leclerc 2025 without having seen them together (95% for that pair). Over
  11 pairings: 75%, against 96% once seen. 2026 continuing pairs: ~97% in 2025 → 75% in the new cars.
- **Slide 18, rain.** Wet = on inters or wets (known from the tyres). Routing wet laps to a wet model adds
  nothing (+0.5 points, inside noise). Wet vs dry on the same pairs: −1 point, inside noise. A model trained
  only on wet laps fails (too few laps).
- **Slide 19, 2026 within the season.** A CNN trained and tested inside each season: 2026 89%, inside the
  2018–25 range (2020 87%). No clear change. 2026 cars clip far more, but clipping alone can't tell teammates
  apart (50%): the car clips, not the driver.

## Part 4: which approach?

- **Slide 20, cost.** CNN 48 minutes for five folds, 93%; the GRU and LSTM about a point higher (statistically
  level) at 2–6× the time; Transformer and Inception slower and worse; logistic regression in seconds, 84%.
  The CNN is the best value.
- **Slide 21, learning curves.** We expected hand-built features to win with little data. They never do: with 10
  laps per driver-season the CNN gets 84%, the classical model 78%. Self-supervised pretraining stays below
  training from scratch at every size.
- **Slide 22, the questions.** Yes: Q1 (one lap), Q1′ (it's style), Q2 (unseen circuits/seasons), Q4 (braking
  zones). Partly: Q3 (new pairings), Q6 (small drift). No: Q7 (teammates converge), Q8 (consistency/risk), Q9
  (rain). Q5: deep, the plain CNN.
- **Slide 23, close.** One lap tells you who's driving; it's the driver; it travels, partly.

## Handover phrases

- "That's Part 2 — Neel."
- "Neel ran those experiments; Neel, do you want to take that?"
- "Short answer: [one line from above]. Neel has the details."

## Things never to say (they contradict our results)

- "The GRU is better than the CNN." (They're level.)
- "It's car-bound" or "it's all the car." (E18 and the seat placebo say otherwise.)
- "Rain makes drivers easier/harder to tell apart." (No detectable change.)
- "64.8% of the lap gets 95.3% of the attention." (Old, corrected: 64.8% of the lap, 79.0% expected, 94.4%
  attention.)
- "Pretraining helped." (It didn't.)
