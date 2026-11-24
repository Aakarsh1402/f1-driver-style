# 01 · The project in simple words

Everything you need to present the opening and Part 1, and to follow the rest of the talk. No step is
skipped. If a word is new, it is explained right where it appears.

---

## 1. The F1 you need

- **Teams and teammates.** About 10 teams, 2 drivers each. **Teammates drive the same model of car**, built
  by the same team, at the same races. This is the key fact of the whole project.
- **Sessions.** We use **qualifying (Q)** (one fast lap at a time, decides the grid), **sprints (S)** (short
  Saturday races) and **races (R)**. Not practice: in practice nobody knows each car's fuel load or test
  programme.
- **A lap** goes from the start/finish line back to it. Its **lap time** is how long it took.
- **Corners:** the driver **brakes** (the *braking point* is where braking starts), reaches the **apex** (the
  slowest point), then gets back on the **throttle** (accelerator). The hard-braking stretches are **braking
  zones**.
- **Gears and RPM:** 8 gears; RPM = how fast the engine spins. Drivers shift up on straights, down while braking.
- **Why lap times drift in a race:** the car gets lighter as **fuel** burns (faster), **tyres** wear
  (slower), and **traffic** (following another car's turbulent "dirty air") comes and goes. None of that is
  the driver.
- **Tyres:** slicks (soft/medium/hard) for dry; **intermediates** and **wets** for rain.
- **Things that spoil a lap:** pit stops, safety car / yellow flags, lap 1, track limits (the lap is deleted).
- **Team codes ("lineages"):** a team keeps one code through name changes: MER, FER, RBR, MCL, AMR (Force
  India → Racing Point → Aston Martin), ALP (Renault → Alpine), RB2 (Toro Rosso → AlphaTauri → RB), SAU
  (Sauber/Alfa Romeo), WIL, HAA, and CAD (Cadillac, 2026).
- **Driver codes:** VER Verstappen, PER Pérez, HAM Hamilton, RUS Russell, LEC Leclerc, SAI Sainz, NOR Norris,
  PIA Piastri, TSU Tsunoda, HAD Hadjar, GAS Gasly, OCO Ocon, ALB Albon, KVY Kvyat, …

## 2. The data

- **FastF1** is a free Python library that downloads the official timing and car data. For every car it gives
  **5 channels** (a channel = one measurement over time): **speed**, **throttle** (0–100%), **brake** (only
  on/off in public data), **gear**, **RPM**. About **4 samples per second**.
- **Seasons 2018–2025:** 370 sessions (369 downloadable). 2026 is kept separately and used only for the
  "new cars" questions.
- **Clean laps:** we drop pit laps, non-green laps, lap 1, deleted laps, laps with broken data and laps slower
  than 107% of the session's best (103% in qualifying). **151,100 clean laps** remain.
- **Pair-season** = two teammates in one season, written like `2023_FER_LEC_SAI`. There are **95**. Results
  are averaged over pair-seasons so each pair counts once.

## 3. The question, and why teammates

> **From one lap of telemetry, can a computer say which of two teammates drove it, on a circuit it has never
> seen? And is that really the driver?**

**Why only teammates?** If you ask a model "which of the 20 drivers drove this lap?", it mostly learns the
**car**: each car has its own top speed, gearing and engine pattern. We measured it:
- a CNN choosing among all drivers of a season is right **87.4%** of the time, but **46.4% of its mistakes
  are the driver's own teammate**, against **4.9%** if mistakes were spread evenly;
- (new since the mid-eval) a CNN asked to name the **team** from one lap gets **94.6%**, against 10% by chance.

So the car is the loudest signal. Teammates share the car, the team, the track, the weather; what's left to
separate them is mostly **how each one drives**. "Mostly": their setups and engine modes can differ, which is
why half the talk is controls (Neel's Part 2).

> **Say it like this:** "Ask a model to name the driver out of the whole grid and it mostly names the car:
> almost half its mistakes are the teammate. So we only ever compare teammates."

## 4. How a lap becomes something a model can read

**The 1024-point lap.** Raw samples are irregular in time, and at the same instant two drivers are at
different places on track. So we put every lap on **distance**: we measure how far the car has gone along the
lap, and read the 5 channels at **1024 evenly spaced points** from the line back to the line (~5 m apart).
Now **point k is the same place on track for every lap** (point 300 is, say, the braking zone of turn 6).
- The proposal said 200 points; that's one every 16–35 m, coarser than the data in slow corners. On 200 points
  the CNN drops from 93% to 87%.

**Session centring.** For each session we compute the **average lap of all drivers** (the "session mean lap").
Then we look at how each lap **differs** from it. That removes everything all drivers shared that day: the
circuit, the weather, the grip. It uses no driver names, so it isn't cheating ("leakage"): the same step works
on any new session. It's worth about 5–6 points of accuracy.

**Two ways to feed a lap to a model:**
- **12 numbers per lap** (the classical way), e.g. share of the lap at full throttle, share braking, brake
  events per km, how jumpy the throttle is, RPM at upshifts, lowest gear in corners. These are
  "hand-built features".
- **The whole traces**, 5 channels × 1024 points (the deep-learning way). The network learns its own patterns.

## 5. The models, at the level you need

**Classification** = putting an example into one of a few classes; here, "driver A" or "driver B". A model
**learns** from laps where we know the driver (**training**), and we report how often it's right on laps it
never saw (**testing**).

Every model gives each lap one number, **s**: positive = "driver A", negative = "driver B", where A is the
alphabetically first driver (for LEC/SAI, A = LEC).

- **Logistic regression (LR):** a weighted sum of the 12 numbers, turned into a probability. Simple, fast,
  readable. Our main classical model: **87.2%**.
- **Lap time only (C0):** logistic regression on just the lap time. **52.0%**: barely better than a coin.
- **1D CNN** (convolutional neural network): small learned windows slide along the lap and fire when they see
  a pattern (like "hard braking, then early throttle"), wherever it is. Our main deep model: **93.2%**.
- **GRU / LSTM** (recurrent networks, added after the mid-eval because you were asked for them): read the lap
  step by step with a memory. GRU **94.0%**: level with the CNN.
- **Transformer:** splits the lap into patches and lets every patch look at every other. **91.2%**: below the
  CNN (too many parameters for this much data).
- **Triplet embedding:** the CNN trained further so laps of one driver sit close together and the teammate's
  far away. **94.7%**: the highest number (one training run).

One shared trick: every model has one set of weights per driver and only ever compares the **two teammates**
of a lap. That lets one model cover every pair, and even predict pairs that never raced together (Neel's
Part 3).

## 6. How we score (this is your Part 1; know it well)

**Folds by circuit.** We split the 31 circuits into **5 groups (folds)**. Each fold takes a turn as the test
set while the others train (3 circuits of the next fold are kept for **validation**, i.e. for choosing
settings and deciding when to stop training). **Every lap is tested once, by a model that never saw its
circuit.**
- Why not a random split of laps? Laps of the same race look alike (same weather, grip, traffic). With a
  random split, lap 30 trains and lap 31 tests, and the model can "recognise the race". By circuit, that can't
  happen.

**Single-lap accuracy (the headline).** For one pair-season: the share of A's laps called A, and the share of
B's laps called B; average those two (**balanced accuracy**, so a driver with more laps doesn't count more).
Then average over all pair-seasons. Race laps at unseen circuits: **126,343 laps in 86 pair-seasons**. 0.5 =
coin flip.

**Same-lap pair accuracy.** Take LEC's lap 51 and SAI's lap 51 of the same race. The pair is right if
s(LEC's lap) > s(SAI's lap). Same lap, same fuel, same tyre phase, same track: a two-way choice under identical
conditions, so it's higher (CNN **98.7%** against 93.2% single-lap). In qualifying, "the same lap" means each
driver's k-th clean lap.

**How sure are we?**
- **95% interval:** we redo the calculation 1000 times on random re-draws of the **circuits** (a
  "bootstrap"), and keep the middle 95%. By circuits because laps at one circuit are linked. E.g. CNN 0.932
  [0.924, 0.941].
- **p-value (permutation test):** shuffle the driver names 1000 times and see how often a shuffled version
  scores as well as the real one. Every model: p ≤ 0.001 (the smallest possible with 1000 shuffles).
- **Seeds:** a neural network's result moves slightly with its random start. The CNN at three seeds: 0.930,
  0.933, 0.933.

**Comparing two models.** If two models' intervals overlap, compare them **paired**: the same circuit re-draws
for both, and look at the difference. If its interval includes 0, they are **level** (the same "tier").
GRU − CNN = +0.008 [−0.003, +0.019]: level.

## 7. The four parts of the talk

| Part | The finding | Slides | Who |
|---|---|---|---|
| Opening | the question; the trap (the car); the data | 1–5 | you |
| 1. Can you tell teammates apart? | Lap time is a coin flip (52%); one lap of telemetry gives 93–95% at circuits never seen; it isn't pace | 6–10 | you |
| 2. Is it really the driver? | Not the car, the seat, the sensors, the tyres or the traffic; it lives in the braking zones | 11–14 | Neel |
| 3. How portable is it? | Most survives a season; less a new teammate or the 2026 cars; rain changes nothing | 15–19 | Neel |
| 4. Which approach? | Deep beats classical everywhere; the CNN is the best value; some ideas failed | 20–22 | Neel |

---

## Check yourself

1. Why do we only compare teammates? Give the two numbers.
2. Why do we put laps on distance, not time?
3. What does session centring remove, and why isn't it cheating?
4. Why are folds whole circuits?
5. What is balanced accuracy, and why "balanced"?
6. What is a same-lap pair, and why is it easier?
7. What does "GRU − CNN = +0.008 [−0.003, +0.019]" mean?

### Answers (try first, then look)

1. Because a model asked for any driver mostly recognises the car: 46.4% of its mistakes are the teammate (4.9%
   by chance), and a team-ID model gets 94.6%. Teammates share the car.
2. At the same moment two drivers are at different places on track; on distance, point k is the same place
   for every lap.
3. What every driver shares that day (circuit, weather, grip). It uses no driver names and works the same on
   any new session.
4. So laps of the same race (same conditions) are never in both training and test; every lap is tested by a
   model that never saw that circuit.
5. The average of the two drivers' hit rates; "balanced" so a driver with more laps doesn't dominate, and
   guessing gives 0.5.
6. Both teammates' lap n of the same race: right if the model scores A's lap higher. Same conditions, so it's a
   ranking: easier.
7. The GRU is 0.8 points above the CNN, but the 95% interval of the difference includes 0, so we can't say it's
   better: they're level.
