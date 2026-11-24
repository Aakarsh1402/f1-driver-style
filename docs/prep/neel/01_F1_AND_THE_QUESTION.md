# 01 · F1 and the question

This chapter gives you the Formula 1 you need, the project's question, and why the whole project is built
around teammates. Nothing technical yet.

---

## 1. Formula 1 in ten facts

1. **Teams and drivers.** About 10 teams each season, each with **2 drivers**, so about 20 cars.
2. **The two drivers of a team are "teammates".** They drive **the same model of car**, built by the same
   team, at the same races. This is the single most important fact for our project.
3. **A race weekend** has practice sessions (we don't use them), **qualifying** (one fast lap at a time
   to decide the starting order), sometimes a **sprint** (a short race on Saturday), and the **race**
   (Sunday, ~50–70 laps). We code them **R** (race), **Q** (qualifying), **S** (sprint).
4. **A lap** is one trip round the circuit, from the start/finish line back to it. Its **lap time** is how
   long it took.
5. **Corners.** On the approach to a corner a driver **brakes** (the *braking point* is where braking
   starts), turns in, reaches the **apex** (the slowest point of the corner), then gets back on the
   **throttle** (the accelerator) to exit. The places where cars brake hard are **braking zones**.
6. **Gears and RPM.** An F1 car has 8 forward gears. **RPM** is how fast the engine spins (revolutions per
   minute). In a given gear, RPM goes up with speed. Drivers **upshift** on the straights and
   **downshift** while braking.
7. **Tyres.** Dry tyres are called **slicks** (soft, medium, hard: the *compound*). In the rain cars use
   **intermediates** ("inters", for a damp track) or **full wets**. Tyres wear out, so a car gets slower
   as its tyres age (**tyre age** = laps on that set). A car also gets *faster* as its **fuel** burns
   off (lighter car). So lap times drift during a race for reasons that have nothing to do with the
   driver.
8. **Traffic.** Following closely behind another car, you get **dirty air** (turbulent air that reduces
   grip). A lap with no car close ahead is a **clean-air** lap.
9. **Things that spoil a lap:** a **pit stop** (into the pit lane for tyres), a **safety car** or yellow
   flags (everyone slows down; the *track status* isn't green), **lap 1** (chaos from the start), and
   **track limits** (a lap is *deleted* if the car went off the track's edges).
10. **Rule changes.** The cars change a lot when the regulations change. **2022** brought new
    "ground-effect" cars. **2026** brought new cars again, with about half their power from the battery.
    Those cars often **clip**: near the end of a straight the battery runs out of energy to deploy, and
    the car slows even though the driver is still at full throttle.

**Team names change, so we use "lineages".** A team that changes its name is the same team: Toro Rosso
→ AlphaTauri → RB → Racing Bulls is one lineage, coded **RB2**. Force India → Racing Point → Aston
Martin is **AMR**. Renault → Alpine is **ALP**. Sauber → Alfa Romeo → Sauber is **SAU**. The others:
**MER** Mercedes, **FER** Ferrari, **RBR** Red Bull, **MCL** McLaren, **WIL** Williams, **HAA** Haas,
and from 2026 **CAD** Cadillac.

**Driver codes** are three letters: VER Verstappen, PER Pérez, HAM Hamilton, RUS Russell, LEC Leclerc,
SAI Sainz, NOR Norris, PIA Piastri, ALO Alonso, STR Stroll, GAS Gasly, OCO Ocon, TSU Tsunoda, RIC
Ricciardo, LAW Lawson, HAD Hadjar, ALB Albon, SAR Sargeant, COL Colapinto, HUL Hülkenberg, MAG
Magnussen, BOT Bottas, ZHO Zhou, KVY Kvyat, VET Vettel, RAI Räikkönen, GIO Giovinazzi, ANT Antonelli,
BEA Bearman, BOR Bortoleto, DOO Doohan, DEV de Vries, LAT Latifi, GRO Grosjean, MSC Schumacher, MAZ
Mazepin, KUB Kubica, ERI Ericsson, SIR Sirotkin, VAN Vandoorne, HAR Hartley, LIN Lindblad.

---

## 2. Telemetry: what the car tells us

Modern F1 cars carry hundreds of sensors. The public part of that data is available through **FastF1**,
a free Python library that downloads the official timing and car data for every session. For each car,
FastF1 gives us these **channels** (a channel is one measurement over time):

| Channel | What it is | Values |
|---|---|---|
| Speed | how fast the car is going | km/h, about 60–350 |
| Throttle | how far the accelerator pedal is pressed | 0–100% |
| Brake | whether the brake pedal is pressed | **on or off only** (0 or 1) in the public data |
| Gear | which gear | 1–8 (0 = neutral) |
| RPM | engine revolutions per minute | about 5,000–12,500 |
| DRS | whether the rear wing flap is open | we **don't** use it (explained in chapter 13) |

The samples arrive about **every 240 ms (~4 per second)**. At 300 km/h a car moves about 20 m between
two samples, so the data is coarse. Real teams have data hundreds of times finer; we only have the public
feed.

FastF1 also gives us, per lap: the lap time, the tyre compound and tyre age, pit-in and pit-out times,
the track status, whether the lap was deleted, and (fetched after the mid-eval) the **weather** (air and
track temperature, rain or not) and the **race-control messages** (e.g. "lap deleted for track limits").

---

## 3. The question

> **Given one lap of telemetry, can a computer tell which of two teammates drove it, on a circuit it
> has never seen?**

And then: if it can, **is that really the driver** (rather than something else that differs between
the two cars), and **does it carry over** to a new season, a new teammate, new cars?

Why is that interesting?
- Fans and commentators talk about "driving style" all the time ("he brakes late", "she is smooth on the
  throttle"). This tests whether style is real and measurable from data.
- It is a hard version of a known problem: **identifying a driver from car data** (people have done it for
  road cars from CAN-bus data). F1 makes it harder: the drivers are all elite, and teammates are in
  identical machinery.

---

## 4. Why teammates? (the most important idea in the project)

Imagine we asked the computer: "which of the 20 drivers drove this lap?" It would do very well, but for a
boring reason: **each car is different**. A Red Bull has a different top speed, gearing, braking and
engine sound (RPM pattern) from a Williams. A computer could learn to recognise the *car* and get the
driver right most of the time without learning anything about how anyone drives.

We measured this (experiment E10, before the mid-eval): a CNN asked to name the driver out of the whole
season's field gets **87.4%** right, but **46.4% of its mistakes name the driver's own teammate**. If
mistakes were spread evenly over the other drivers, only about **4.9%** would land on the teammate. So the
model finds the right *car* almost always, and its remaining confusion is between the two drivers of
that car. After the mid-eval we went further (E10b): a CNN asked to name the **team** from one lap is
right **94.6%** of the time, against 10% by chance. **The car is the loudest signal in the data.**

So we only ever ask the question that the car can't answer: **"which of these two teammates drove this
lap?"** Teammates share:
- the car (same design, same engine, same gearbox);
- the team (same engineers, same strategy philosophy);
- the circuit, the session, the weather, the track's rubber that day.

What is left to tell them apart is mostly **how each of them drives**.

**It's "mostly", not "only".** Teammates' cars are not perfectly identical: their *setups* (wing angles,
suspension) can differ, the team can run different engine modes, and team orders exist. That is why
half the project is **controls**: tests that try to explain the result away (chapter 10).

> **Say it like this:** "If you ask a model to name the driver out of the whole grid, it mostly
> recognises the car: almost half its mistakes are the teammate. So we only compare teammates. They
> share the car, the team, the track and the weather, so what separates them has to be closer to the
> driver. Then we test that with controls."

---

## 5. The nine research questions

We wrote these in the proposal (`research_questions.pdf`, 8 Oct; Q6–Q9 were added on 14 Oct). With
each question, the hypothesis we wrote then, and the answer we have now (details in chapters 09–12).

| Q | Question in plain words | Final answer |
|---|---|---|
| **Q1** | Can one lap tell two teammates apart? | **Yes.** 93–95% on unseen circuits; lap time alone 52% |
| **Q1′** | …and is that signal really the driver's style? | **Yes, as far as we can test.** It survives traffic, fuel/tyres, the tyre strategy, a pedals-only input, a seat placebo and a sensor-artefact test |
| **Q2** | Is it tied to the circuit, or does it work on unseen circuits and later seasons? | **Yes, it transfers.** Every number is on unseen circuits; trained on 2018–23 and tested on 2024–25 the CNN still gets 87% (it keeps 82% of its signal) |
| **Q3** | Does a driver's style follow them to a new team / new teammate? | **Partly.** On pairings it has never seen together the model is still above chance (75%), but far from the 96% it gets once it has seen them |
| **Q4** | Where in a lap does style live? | **In the braking zones.** They are 65% of the lap but get 94% of the model's attention, 15 points more than the input's own differences would put there |
| **Q5** | Classical or modern methods: which would we use? | **Deep models win accuracy** (every deep model beats every classical one); the plain CNN is the best value; classical models win cost and interpretability |
| **Q6** | Does a driver's style drift within a season and across years? | **Slightly.** A small, real drift within a season; a classifier keeps ~92% of its accuracy a year later |
| **Q7** | Do long-term teammates become harder to tell apart? | **No evidence.** Pairs go both ways (13 of 23, coin-flip) |
| **Q8** | Is the faster teammate also the more consistent one? How much risk per lap? | **No** for consistency; the risk index failed its own validation, so we don't claim anything |
| **Q9** | Is style more or less distinctive in the rain? | **No change** we can detect; and a separate rain classifier doesn't help |

"Q1′" (Q1 prime) is the "is it really style?" half of Q1.

---

## 6. The words "pair-season" and "team-session"

These appear everywhere, so learn them now.

- A **pair-season** is two teammates in one season, e.g. **2023 Ferrari LEC/SAI**. We write it as
  `2023_FER_LEC_SAI` (the two drivers in alphabetical order). There are **95** pair-seasons in 2018–25.
  Most results are averaged over pair-seasons, so each pair counts equally whether it has 300 laps or
  3,000.
- A **team-session** is one team in one session, e.g. Ferrari in the 2023 Canadian Grand Prix race.
  There are 3,654 of them. It's the "same car, same day" unit.

---

## 7. A mental picture to keep

Leclerc and Sainz, Ferrari, Canada 2023, lap 51. Both laps are clean, and their lap times are **3
thousandths of a second apart**. Lap time can't tell them apart. But laid on top of each other, the speed
traces differ: one brakes a few metres later into some corners, the other gets back on the throttle
earlier out of others. The model, which never trained on Montréal, gets both laps right. This is slide 2
of our deck ("the duel").

---

## Check yourself

1. Why don't we ask the model to name the driver out of all 20?
2. Name three things that teammates share, and three things that can still differ between their cars.
3. Why do lap times drift during a race, even for the same driver?
4. What are R, Q and S?
5. What is a pair-season? Give an example.
6. Say the project's question in one sentence.
7. What does "clipping" mean for a 2026 car?

### Answers (try first, then look)

1. Because it would mostly recognise the car. When a CNN names the driver from the whole field, 46% of its
   errors are the teammate (4.9% by chance), and a team-ID CNN gets 94.6%. Teammates share the car, so
   separating them has to use the driver.
2. Shared: car, team, circuit, session, weather. Can differ: setup, engine modes, team orders (and which
   seat/chassis number).
3. Fuel burns off (car gets lighter and faster), tyres wear (car gets slower), traffic comes and goes.
4. Race, Qualifying, Sprint.
5. Two teammates in one season, e.g. 2023_FER_LEC_SAI.
6. From one lap of telemetry, can we tell which of two teammates drove it, on a circuit the model has
   never seen, and is that really their driving style?
7. Near the end of a straight the battery has no energy left to deploy, so the car slows even at full
   throttle.
