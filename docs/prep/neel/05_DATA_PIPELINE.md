# 05 · The data pipeline: from FastF1 to a lap the model can read

This chapter follows the data from the internet to the model's input. Most design decisions live here, so
read the "why" of each step carefully (chapter 13 repeats them as viva answers).

---

## 1. Which sessions

- **Seasons 2018–2025** for every main result. **2026** is kept in separate files and used only for the
  2026 questions (E25, E34), so nothing from 2026 can leak into the main benchmark.
- **Sessions:** races (R), qualifying (Q) and sprints (S). **Not practice:** in practice we don't know each
  car's fuel load or what the team is testing, so laps aren't comparable.
- **370 sessions** in 2018–25 (2018: 42, 2019: 42, 2020: 34, 2021: 47, 2022: 47, 2023: 50, 2024: 54, 2025: 54).
  369 downloaded (FastF1 can't load the 2018 Italian GP race). After cleaning, **367** sessions have usable
  laps.
- **32 circuits.** Some circuits have several names in FastF1 (Yas Marina = Yas Island, Marina Bay =
  Singapore, …); we map them to one key. The 2020 "Sakhir Grand Prix" used Bahrain's outer loop, so it's
  its own circuit, "Sakhir Outer", but it is grouped with Sakhir for splitting (**31 fold groups**).

## 2. Downloading

- FastF1 limits how often you can ask its servers, so our downloader is **paced** (at most 350 calls per
  hour) and **resumable** (it records which sessions are done and continues after a crash). The full
  download took about 10 hours, split over the two laptops by season.
- We keep a **compact store** (~2 GB): for each session, every car's samples
  `[time, speed, rpm, gear, throttle, brake, drs]` and its position, plus the lap table. Raw data is never
  put in git.
- **After the mid-eval** (T01) we also fetched each session's **weather** (air and track temperature,
  humidity, rain on/off, every minute) and **race-control messages** (e.g. "car 16 lap 23 deleted, track
  limits"), and then the 46 sessions of **2026** run so far.

## 3. Which laps we keep ("clean laps")

Each lap goes through these checks, in this order (`f1style/clean.py`, PLAN §3.3):

| Check | A lap fails if… | Why |
|---|---|---|
| pit | it starts or ends in the pit lane | pit laps are slow for a non-driving reason |
| status | the track status wasn't green the whole lap | safety car / yellow flags: everyone slows |
| first | it is lap 1 (or has no lap time) | the start is chaos |
| telemetry | fewer than 50 car samples inside the lap, or a gap of more than 2 s between samples | we can't build a trace from it |
| length | its length is more than 3% off the session's median lap | a wrong line crossing or a short-cut |
| inaccurate | FastF1 marks its timing as inaccurate | |
| deleted | it was deleted for track limits | |
| slow | slower than 107% of the session's best (103% in qualifying) | cool-down laps, problems, being blocked |

- Laps that pass the first five checks are **relaxed** laps: **181,865**. They are used for training and
  for the session means.
- Laps that pass all of them are **clean**: **151,100** (132,403 race, 11,563 qualifying, 7,134 sprint).
  Only clean laps are **tested**.

**Small data-quality facts** (asked at mid-eval prep): 2018 has many laps with a blank track status; 2020 had
more safety cars; Spa 2021 had no green-flag lap; Qatar 2021 had a 6-second gap problem in the car feed.

## 4. Cleaning the channels

- Throttle values above 100 (a known "104" error code) → treated as missing, filled by interpolation.
- Gears outside 0–8 → missing, filled from the neighbouring samples.
- Brake stays 0/1 (it's all the public feed has).
- **DRS is dropped** (see chapter 13: it depends on the car ahead, so it leaks traffic information).

## 5. The 1024-point lap (the key representation)

**Problem:** the raw samples are irregular in time (~4 per second), and two laps have different numbers of
samples and different speeds. To compare "the same place on track" for two laps we need a common ruler.

**Solution: put every lap on distance, not time.**
1. Integrate speed over time to get **distance travelled** within the lap (from the start/finish line,
   interpolated at the exact moment of crossing, to the next crossing).
2. Divide by the lap's length → **relative distance** from 0 to 1.
3. Interpolate each channel at **1024 evenly spaced points** (point i at (i + 0.5)/1024).

Now **point k is the same place on track for every lap at that circuit**: point 300 is, say, the braking
zone for turn 6 on every lap of every driver. At a ~5 km circuit the points are ~5 m apart.

**Why 1024 and not 200** (the proposal said 200): 200 points means one point every 16–35 m, which is
*coarser than the raw data* in slow corners, where cars go slowly and samples are close together. We
measured it (E23): the CNN on 200 points gets **0.866**, on 1024 points **0.930–0.933**. The classical
features lose about 2 points at 200.

**Why distance and not time:** at the same instant, two drivers are at different places on track. A
comparison by time would compare one driver's braking with the other's corner exit.

The result is stored as one big array: **181,865 laps × 1024 points × 5 channels** (float16, ~1.9 GB),
`data/processed/X_lap.npy`.

## 6. Session centring (the other key idea)

For each session we compute the **session mean lap**: the average 1024-point trace over all clean laps of all
drivers in that session. Then:
- the **deep models** get each lap twice: standardised, and **minus the session mean lap** (10 channels in
  total, chapter 03);
- the **classical features** have their session mean subtracted.

**What it removes:** everything that every driver shares that day: the circuit's shape, the weather, the
grip, the fuel and tyre phase of the field. What's left is how this lap differs from everyone's typical lap.

**Is it cheating (leakage)?** No. The mean uses the session's laps but **never their labels** (it doesn't
know who drove which lap), and exactly the same thing can be computed on a brand-new circuit at test time.
The plan's word for this is **transductive**: it uses the test session's (unlabelled) laps. We say so in the
report.

**What it's worth (E07):** without centring, C1-LR drops from 0.872 to 0.816 and the CNN from 0.932 to 0.879:
about **5–6 points** for both. In qualifying it matters even more.

**Team centring (after the mid-eval, T33):** a variant that subtracts the **team-session's** mean lap
instead (the average of the two teammates' laps that day). That removes even more of what the car shares.
The CNN with team-centred input gets **0.943** (one seed), a little above normal centring (+0.011).

## 7. The hand-built features (classical branch)

### The 12 lap features ("STYLE")
Computed on the lap's real samples, each weighted by distance. In plain words:

| Feature | Plain meaning |
|---|---|
| `full_thr` | share of the lap at full throttle (≥ 98%) |
| `partial_thr` | share at part throttle (10–98%) |
| `coast` | share with neither pedal (throttle ≤ 10%, brake off) |
| `brake_frac` | share with the brake on |
| `brake_events_km` | how many separate times the brake goes on, per km |
| `thr_mean` | average throttle |
| `thr_jerk` | how jumpy the throttle is (mean change between samples) |
| `brake_to_thr_s` | time from releasing the brake to 50% throttle (typical) |
| `decel_mean` | average deceleration while braking |
| `upshift_rpm` | average RPM when changing up a gear |
| `downshift_rpm` | average RPM when changing down |
| `min_gear_mean` | the lowest gear used in each corner, averaged |

The first nine are the **PEDAL** family, the last three the **GEAR_RPM** family. They are
**circuit-agnostic**: they mean the same thing at Monaco and at Monza, so a model trained on some circuits
can be applied to others. **Pace features** (lap time, top speed, mean speed) are kept separate and used
only in the pace baseline and the "+ pace" control.

### Braking zones and the 10 corner features
1. For each session, find the **braking zones**: the local minima (slowest points) of the **session mean
   lap's** speed trace, keeping only real ones (at least 15 km/h dip, at least 15 points apart). On average
   **8.2 zones per race**, 2,953 in total.
2. For every clean lap, cut a **window** around each zone: from **300 m before to 195 m after** the zone's
   position, 100 points 5 m apart, taken from the driver's continuous telemetry (so zones near the line
   work). **1,218,274 windows**.
3. In each window, compute **10 corner features**: where braking starts relative to the apex
   (`brake_onset_m`; smaller = brakes later), how long the brake is on, mean and peak deceleration, **apex
   speed**, distance after the apex to 20% and to 95% throttle, coasting distance before the apex, RPM at
   the downshifts, the lowest gear.
4. For the lap-level models, average each feature over the lap's zones (10 more numbers per lap). Per-zone
   values are used for the single-corner analysis (E21).

**The apex bug (found and fixed before the mid-eval):** the first version took the apex as the slowest
point of the whole 500 m window. Where two corners are close (Monaco: Mirabeau, the hairpin, Portier), it
found the *next* corner's apex. 26% of windows were affected. The fix: search for the apex only within ±50 m
of the zone. E08 went from 0.879 to 0.884.

## 8. Lineups: who is whose teammate

- **Lineage** (team, chapter 01) and **team-session** (one team in one session).
- A driver is a **member** of a team in a year if he drove at least 3 sessions for it.
- A team-session is **scorable** if it has exactly two drivers and both are members. Its laps get a
  **pair-season** label, e.g. `2023_FER_LEC_SAI`. **95 pair-seasons** in 2018–25. Laps of substitutes and
  one-off drivers are still used for **training** but never scored.
- **The teammate graph:** drivers are dots; draw a line between two drivers for each season they were
  teammates. It's what lets us predict pairings that never happened before (chapter 11).
- Every lap has an ID, `lap_uid`, e.g. `2023_08_R_LEC_051` (season, round, session, driver, lap number).
  That's the key that joins every file.

## 9. Weather and wet laps (after the mid-eval)

The evaluators asked us to handle weather properly. Three steps (T08):
1. **The wet label.** A lap is **wet** if the car is on intermediate or wet tyres, **dry** if on slicks. It's
   known while the lap is driven (from the timing data), so it's fair to use at test time, and it says
   nothing about who the driver is. (The weather station's rain flag is a weak proxy: inters often run on a
   wet track after the rain has stopped; only 36% of inter laps have a rain sample.)
2. **Wet-clean laps.** The "slow" rule (107% of the best lap) throws away almost every wet lap, because the
   session's best lap is on slicks once the track dries. So for wet laps we compare with the best lap **on
   the same kind of tyre**. That keeps **5,737** wet laps (against 2,593 under the normal rule).
3. **Temperature strata** (for E31): each session's median track temperature, split into cool (< 30.5 °C),
   mid and hot (> 38.5 °C).

## 10. The 2026 data (after the mid-eval)

46 sessions of 2026 so far, built into a separate lap table (`data/processed/2026/`) with exactly the same
steps. It's used only to ask "does style survive the 2026 rule change?" (E25) and "are 2026 teammates harder
to tell apart?" (E34).

## 11. The "pilot subset"

77 sessions that we downloaded first (in the feasibility checks before the project started) form a
small **pilot** dataset (35 pair-seasons, ~45,000 scored laps). Every new script runs on it first and its numbers are
compared with expected values written in the plan (Appendix G). It's a regression test: if a pilot number
moves unexpectedly, there is a bug to find before the full run.

---

## Check yourself

1. Why don't we use practice sessions?
2. What is the difference between a relaxed and a clean lap, and what is each used for?
3. Why do we put laps on distance rather than time, and why 1024 points?
4. What does session centring remove? Why is it not leakage?
5. Name five of the 12 lap features in plain words.
6. How are braking zones found, and what is a zone window?
7. What was the apex bug?
8. How do we decide a lap is wet, and why is that fair at test time?
9. What is the teammate graph for?

### Answers (try first, then look)

1. Fuel loads and test programmes are unknown, so practice laps aren't comparable.
2. Relaxed: passes pit, status, lap-1, telemetry and length checks (181,865; used for training and the
   session means). Clean: also not inaccurate, deleted or slow (151,100; the only laps we test).
3. So the same index is the same place on track for every lap; at the same time, two cars are at different
   places. 200 points (16–35 m) is coarser than the data in slow corners; the CNN loses 6 points at 200.
4. What everyone shares that day: circuit, weather, grip, fuel/tyre phase. It uses no labels and can be
   computed the same way on a new circuit at test time.
5. E.g. share at full throttle, share braking, brake events per km, RPM at upshifts, lowest gear per corner,
   time from brake release to throttle.
6. Local minima of the session mean lap's speed (≥ 15 km/h dip, ≥ 15 points apart). A window is 300 m before
   to 195 m after the zone, 100 points at 5 m, from each lap's continuous telemetry.
7. The apex was taken as the slowest point of the whole window, so close corners picked the next corner's
   apex (26% of windows). Fixed by searching ±50 m of the zone.
8. By the tyre: inters/wets = wet. It's in the timing data while the lap is driven and doesn't depend on
   the driver.
9. To predict pairings never seen before: a driver's model weights are learned against all his past
   teammates, and the graph links two drivers who never raced together.
