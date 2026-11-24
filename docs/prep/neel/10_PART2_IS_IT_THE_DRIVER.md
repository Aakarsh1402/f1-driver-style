# 10 · Part 2: is it really the driver? (slides 11–14, you present)

Part 1 showed that one lap separates teammates. Part 2 is the skeptic's half: **what else could the model
be using?** Each test removes or changes one thing the model could be leaning on. If accuracy survives,
that thing isn't the explanation. This is the part the professor will push hardest on.

The logic to keep in mind: **we can never prove it's "style"; we can only rule out the alternatives one by
one.** Say it that way.

---

## 1. The controls (slide 11)

Two models in every row: **C1-LR** on the 12 lap features (blue on the slide) and the **CNN** on the traces
(green). R single-lap accuracy on unseen circuits.

| Group | Row | C1-LR | CNN | What it rules out |
|---|---|---|---|---|
| Reference | All lap information | 0.872 | 0.932 | — |
| Take information away | Pedals only (speed, throttle, brake for the CNN; the 9 pedal features for LR) | 0.787 | 0.851 | that it's all gear and RPM (the car's engine and gearbox) |
| | Gears and RPM only | 0.789 | 0.923 | — (shows how much these channels carry) |
| | No session centring | 0.816 | 0.879 | — (shows centring is worth 5–6 points) |
| Change the test | Clean-air laps only | 0.870 | 0.931 | **traffic and dirty air** |
| | Same tyres as the teammate (new, E35) | 0.871 | 0.933 | **tyre strategy** |
| | Trained on races, tested on qualifying | 0.787 | 0.863 | **fuel load, tyre wear, race strategy** |
| Add information | + pace (lap time, top and mean speed) | 0.876 | 0.937 | that it's pace (adding pace barely helps) |
| Baseline | Lap time corrected for fuel and tyres | 0.538 | — | |

How to read each:

- **Clean air (E05).** A lap where the car was ≥ 2 s behind the car ahead at both line crossings. If the
  model were using "who was stuck in traffic", accuracy would drop on clean-air laps. It doesn't (0.931 vs
  0.932). *Before the mid-eval.*
- **Qualifying (E06).** The models never trained on a qualifying lap. Qualifying laps are different in every
  way that isn't the driver: almost no fuel, new tyres, maximum attack, no traffic strategy. Still 0.863 for
  the CNN. So it isn't fuel, tyre wear or race strategy. *Before the mid-eval.*
- **Pedals only (E07 `stb`).** Remove gear and RPM, the channels most tied to the car's engine and gearbox.
  Still 0.851 (3 seeds: 0.844, 0.864, 0.846; it's seed-sensitive, a 2-point spread).
- **Gears and RPM only.** 0.923 for the CNN, almost everything. That looks alarming ("isn't that the car?").
  Section 2 takes it apart.
- **No centring.** Removing session centring costs 5–6 points for both branches: what everyone shares that
  day is noise, and centring removes it.
- **Matched tyres (E35, new, 17 Nov).** Teammates often run different strategies: on a given lap one may be on
  20-lap-old hards and the other on 5-lap-old mediums. Could the model be recognising tyre state? Keep only
  laps where, in the same race, the teammate drove a lap on the **same compound within ±3 laps of tyre age**
  (82% of laps). CNN **0.933** against 0.930 on all laps (seed 0; difference +0.003 [+0.001, +0.004]).
  Inside the interval: tyres aren't the shortcut. The rule ("inside the interval = ruled out") was written
  before the run.
- **+ pace.** Adding lap time and speeds to the CNN: 0.937 against 0.932, inside the noise (+0.004
  [−0.004, +0.012]). The model already has what pace would tell it, and pace isn't what separates teammates.

> **Say it like this:** "Each row removes one thing the model could use. Traffic, fuel, tyres, the tyre
> strategy, pace: none of them moves the number much. Removing gear and RPM costs a few points, but the
> pedals alone still give 85%."

---

## 2. Gear and RPM: is that the car? (slide 12, new since the mid-eval: T35, T38, E32b)

**The worry.** The CNN on gear and RPM alone gets 0.923. Gearing (the gear ratios) and the engine belong to
the car. So is the model recognising the car's setup rather than the driver?

**First answer:** teammates share the car *and its gear ratios* (in F1, gear ratios are nominated per season
for the car). So a difference *between teammates* in gear and RPM can't be the gear ratios themselves; it's
how each driver *uses* the gears: when they shift up, how far they rev, which gear they choose for each
corner.

**Second answer, measured (T35, 17 Nov).** We wrote a hypothesis before running anything: "in a known gear,
RPM is just speed (RPM ∝ speed × gear ratio), so gear + RPM is really the speed trace plus the driver's gear
choice". Two new CNNs:

| CNN input | R single |
|---|---|
| speed only | 0.709 |
| **gear only** | **0.822** |
| speed + gear | 0.888 |
| speed, throttle, brake | 0.851 |
| gear + RPM | 0.923 |
| everything | 0.930 (seed 0) |

The readings, fixed before the run:
- **"Gear alone well above speed alone → the shift pattern carries identity on its own."** It **held**: 0.822
  against 0.709 (+11 points, intervals far apart). *When and into which gear* a driver shifts is a big part
  of the fingerprint.
- **"Speed + gear within the seed spread of gear + RPM → RPM adds nothing beyond speed and gear."** It **did
  not hold**: speed + gear is 0.888, 3.5 points below gear + RPM (0.923), far outside the CNN's seed spread
  (0.003), intervals not overlapping. So RPM carries something that the speed trace plus the gear don't. We
  didn't test what (candidates: the exact RPM at each shift, wheelspin on exit). Say "we don't know".

**Note for the deck:** slide 12's speaker note says "in a known gear RPM is just speed". That was the
hypothesis; our result says RPM adds something beyond it. Say it the right way (Aakarsh is fixing the note).

**Third answer: the sensor quirks alone (E32b, 16 Nov).** Some car-specific quirks exist in the data: on
some cars full throttle reads 99, not 100; RPM per km/h in 8th gear differs by car; and so on. How far does a
classifier get on such quirks alone, with no driving in it? Five "sensor artefact" features per lap:

| Feature | Follows the team? (stayers' ρ year to year) | Follows the driver? (movers' ρ) |
|---|---|---|
| share of full throttle that reads exactly 100 | +0.90 | −0.18 |
| mean of the full-throttle plateau | +0.90 | −0.18 |
| RPM per km/h in 8th gear | +0.54 | +0.03 |
| lap length against the session's | +0.70 | −0.04 |
| shift against the session-mean speed trace | +0.81 | +0.35 |
| (share of low throttle reading exactly 0) | +0.85 | **+0.79** |

How to read this table: take each driver's season value and correlate it with his value next season.
For drivers who **stayed** in the same team, a car quirk stays the same (high ρ). For drivers who **moved**
team, a car quirk should vanish (ρ ≈ 0), because they're in a different car. The first five behave like car
quirks. The last one ("zero-throttle share") follows the driver even when he moves, so it's a driving habit,
not an artefact, and it was left out of the artefact set.

- **C1-LR on the five artefacts alone: 0.601** [0.592, 0.611]. Lap time is 0.520, the 12 style features
  0.872, the CNN 0.932. So artefacts carry a little, nowhere near the real models.
- With the zero-throttle share added: 0.691 (that's a driving habit, so the extra 9 points are style).
- Does the CNN's accuracy per pair track how different the two cars' throttle artefact is? **ρ = −0.014**
  (p = 0.90): no.

**Fourth answer: clip the artefact away (T38, 17 Nov).** Retrain the CNN with every throttle reading ≥ 95
set to 100 (before the session means, so the mean lap is clipped too). Rule written before: "inside the
CNN's three-seed range 0.930–0.933 = the CNN doesn't lean on the artefact; a clear drop = part of the 0.93
was calibration". Result **0.935**: no drop (0.002 above the range, inside seed noise; one seed).

> **Say it like this:** "Teammates share the gear ratios, so the gear and RPM differences between them are
> choices: when to shift, how far to rev. Gear alone gets 82%, more than speed alone. The car's sensor quirks
> alone only reach 60%, and clipping the full-throttle quirk away changes nothing for the CNN."

---

## 3. The seat placebo (slide 13, new: E32a, 16 Nov)

**The worry.** "Teammates share the car" isn't exactly true: each driver has his own chassis, his own
engineers, his own seat. Maybe the model learns "car 1 vs car 2 of Ferrari", not "LEC vs SAI".

**The test needs a natural experiment:** a **seat pair** = two drivers who drove **the same seat** of one
team in one season, one after the other (a mid-season replacement). Example: 2019 Red Bull: Gasly drove the
first 12 races, then Albon replaced him. Same seat, same engineers, same chassis line.
- **Real test:** can a classifier tell GAS's laps from ALB's laps in that seat?
- **Problem:** the two periods also differ in other ways: different circuits, car upgrades, weather. A
  classifier could separate "first half of the season" from "second half", not the drivers.
- **The placebo:** take the teammate who **stayed** the whole season (Verstappen) and ask a classifier to
  separate **his** first-period laps from **his** second-period laps. Same driver, so anything it finds is the
  period effect (car development, calendar).
- **The real minus the placebo** is what the change of driver adds beyond the change of period.

Method: C1-LR on the 12 centred style features, clean race laps, leave one circuit out. (This is not T1's
protocol, so these numbers don't compare with 0.872.)

**Results:**

| Year | Team | Seat pair | Real | Placebo | Real − placebo |
|---|---|---|---|---|---|
| 2019 | Toro Rosso | ALB → GAS | 0.995 | 0.619 | +0.377 |
| 2019 | Red Bull | GAS → ALB | 0.936 | 0.485 | +0.451 |
| 2023 | AlphaTauri | DEV / LAW | 0.764 | 0.669 | +0.095 |
| 2023 | AlphaTauri | DEV / RIC | 0.768 | 0.596 | +0.172 |
| 2023 | AlphaTauri | LAW / RIC | 0.655 | 0.596 | +0.059 |
| 2024 | RB | LAW / RIC | 0.732 | 0.581 | +0.151 |
| 2024 | Williams | SAR → COL | 0.984 | 0.632 | +0.351 |
| 2025 | Alpine | DOO → COL | 0.766 | 0.505 | +0.261 |

- **8 seat pairs in 6 team-years.** Mean real **0.825**, placebo **0.585**.
- Real − placebo, averaged per team-year: **+0.283** [+0.186, +0.378]; **positive in 6 of 6** team-years
  (sign test p = 0.031, the smallest possible with 6).
- The weakest: 2023 AlphaTauri (LAW/RIC +0.06): three drivers rotated through one seat in one season, with
  few laps each.

> **Say it like this:** "When a driver is replaced mid-season, a classifier separates the old and new driver
> in the same seat at 83%. The placebo, the teammate who stayed, split at the same point, gets 59%: that's how
> much the calendar and car development alone give. The difference is positive in all six team-years. So the
> signal changes with the driver, not the seat."

---

## 4. Where in the lap does style live? (slide 14: E20, E21, E22, T36)

### Integrated gradients (E20)
For every scored race lap, integrated gradients on the CNN (chapter 03) give one attribution number per grid
point. **Completeness** passed on 20 of 20 laps (median error 1.9%, largest 2.4%). The track maps (F11) colour
each point of the circuit by the mean attribution for a pair: the bright spots sit at the corners.

### The fair zone share (T36, 17 Nov). This is the Q4 headline.
The braking-zone windows (300 m before to 195 m after each corner's apex) cover part of the lap. The question:
does the model's attention sit there *more than you'd expect*?

- **Old version (before 17 Nov):** "the windows cover 64.8% of the lap and get 95.3% of the attribution". Two
  problems, which we found and fixed:
  1. **Different counting rules.** The 95.3% added up each window separately, so a point inside two
     overlapping windows (close corners) was counted twice. The 64.8% counted each point once.
  2. **No null.** Even with no model, a lap differs from its session's mean lap *mostly in the corners*
     (that's where drivers do different things). So the windows would get more than 64.8% of *anything*
     that measures "how this lap differs".
- **Fixed version, every point counted once, three maps:**

| Map | Share inside the braking-zone windows |
|---|---|
| a uniform map (= the windows' share of the lap) | **64.8%** |
| the input deviation \|lap − session mean lap\| (no model involved) | **79.0%** |
| the CNN's \|integrated gradients\| | **94.4%** |

- **The finding:** the CNN's attention is in the braking zones **15.4 points more** than the lap's own
  differences already are. That holds on **99.9% of laps** and at **all 32 circuits** (from +4.8 points at
  Monaco, where the windows already cover 87.5% of the lap, to +25 at Las Vegas and Monza, long straights).
- The old 95.3% reproduces exactly under its old rule, and nothing else moved (the per-zone numbers were
  right; only the lap share was double-counted).

> **Say it like this:** "The braking zones are 65% of the lap. The lap's own differences from the session
> mean already put 79% there, so that's the fair baseline. The CNN puts 94% there: 15 points more, on almost
> every lap and at every circuit. So the model looks at the braking zones more than the data alone would
> explain."

### Single-corner accuracy and readable differences (E21)
- **One corner alone:** a C1-LR on the 10 corner features of **one braking zone** (one sample per lap per
  zone). Median single-zone accuracy **0.716** over 11,518 (pair-season, circuit, zone) cells; 54% of zones
  reach 0.70. One corner already separates teammates most of the time.
- **Readable differences:** for each pair, race and corner, the difference in mean braking point, apex
  speed and throttle pick-up, with Welch's t. 30,944 cells; **27% have |t| > 3** (a clear difference).
  - On slide 14: **"LEC starts braking 15.2 ± 4.3 m later than SAI"** into turn 10 at Montréal 2023 (t = −3.5).
  - The biggest in the table: ERI braked 145 m earlier than LEC into Baku T6 (2018).
  - This is where the classical branch wins: its features read as sentences.

### Agreement between the two views (E22)
Does the CNN attend to the corners where the single-corner classifier works best? Per (pair-season,
circuit) with ≥ 5 zones: Spearman ρ between the CNN's attention per zone and the single-zone accuracy.
- **Median ρ = +0.184** (IQR −0.143 to +0.478); positive in **900 of 1,396** cells (64%), sign test p = 2.6e-29.
- **Positive but weak.** With ~8 zones per cell each ρ is noisy. A possible confound we didn't remove: heavy
  braking zones may be both easier to read and bigger in attribution.

> **If asked "why is Q4 a yes if the agreement is weak?":** the location claim (attention in the braking
> zones beyond the null) is strong. The corner-by-corner agreement is positive but weak, and we say so.

---

## 5. What Part 2 does NOT rule out (say this before they do)

- **Setup differences within a team** (wing angle, suspension) that a driver chooses. Those are arguably
  part of a driver's style, but they're the car's too. No public data on setups.
- **Engine modes and team orders** in specific races.
- **Gear choice vs team instruction:** we say gear choice is the driver's, but a team could instruct it.
- **One seed** on several controls (E35 tyres, T38 clip, T35 gear-only, the seat placebo is classical).
- **The seat placebo has only 6 team-years**, and the 2023 AlphaTauri seat is weak.

> **Say it like this:** "We can't prove it's style. We ruled out traffic, fuel, tyres, the tyre strategy,
> pace, the seat, the car's sensor quirks and the throttle calibration. What's left that we can't test
> with public data is setup choices and engine modes inside a team."

---

## Check yourself

1. Name five controls, the thing each rules out, and the CNN's number.
2. Why isn't "gear + RPM = 0.923" proof that it's the car?
3. What did T35 find, and which of its two hypotheses failed?
4. What are the sensor artefacts, how did we tell them apart from habits, and how far do they get?
5. Explain the seat placebo with the 2019 Red Bull example.
6. What was wrong with "64.8% of the lap gets 95.3% of the attribution", and what is the fixed statement?
7. What does E22 measure, and what did it find?
8. What can't Part 2 rule out?

### Answers (try first, then look)

1. Clean air → traffic (0.931); qualifying → fuel, tyres, strategy (0.863); matched tyres → tyre strategy
   (0.933); pedals only → gear/RPM being the car (0.851); + pace → pace (0.937, no gain).
2. Teammates share the gear ratios, so differences between them are how they use the gears. And gear alone
   (0.822) beats speed alone (0.709); artefacts alone reach only 0.601.
3. Gear alone 0.822 > speed alone 0.709: shift pattern carries identity (held). Speed + gear 0.888 is below
   gear + RPM 0.923: RPM is not "just speed" (failed).
4. Car-specific sensor quirks like full throttle reading 99. A car quirk persists for drivers who stay and
   vanishes for drivers who move; a habit follows the driver. Five artefacts alone: 0.601.
5. GAS then ALB in the same Red Bull seat: real classifier GAS vs ALB 0.936. Placebo: VER's laps in GAS's
   races vs VER's laps in ALB's races: 0.485. The period alone gives nothing here; the driver change gives
   the rest.
6. Overlapping windows were counted twice in the 95.3%, and there was no null. Fixed: windows 64.8% of the
   lap, 79.0% of the input deviation, 94.4% of the attribution: +15.4 points above the null, on 99.9% of laps.
7. Spearman ρ, per pair-season and circuit, between attribution per zone and single-zone accuracy. Median
   +0.184, positive in 64% of cells: positive but weak.
8. Setup choices and engine modes within a team, team orders; and several controls are one seed.
