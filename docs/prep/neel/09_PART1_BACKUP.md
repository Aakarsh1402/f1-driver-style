# 09 · Part 1: can you tell teammates apart? (Aakarsh presents; you back him up)

Aakarsh presents slides 1–10. You need to know this part well enough to answer a follow-up if a question
lands on you, and to take over if he blanks. You already know most of it from chapters 04–07; this chapter
collects the facts and adds his four post-mid-eval items.

---

## 1. The opening (slides 1–5)

- **Slide 2, the duel:** LEC and SAI, Ferrari, Canada 2023, lap 51. Lap times 3 ms apart. The CNN, which
  never trained on Montréal (a fold-1 test circuit), gets both laps right. The yellow band marks where their
  speeds differ most. *It's an example picked because the times are 3 ms apart, not for its score.*
- **Slide 3, the headline:** three bars: lap time only (**52.0%**), logistic regression on 12 numbers per lap
  (**87.2%**), and the best model on the full traces (the triplet embedding, **94.7%**). Single race laps,
  unseen circuits.
  - The plain CNN is 93.2% (3 seeds). If anyone asks "which model is 94.7%?": the triplet-trained CNN, one
    seed. The talk's line is "93–95% depending on the model".
- **Slide 4, the trap:** the CNN choosing among *all* 22 drivers of 2024: about **87%** correct, but about
  **48%** of its mistakes are the teammate, against about **4%** by chance (read the exact figures off the
  slide). Over all seasons: 87.4%, 46.4% against 4.9%. New
  since the mid-eval (E10b): a CNN asked for the **team** gets **94.6%** (chance 10%).
- **Slide 5, the pipeline:** 367 sessions 2018–25 → 181,865 laps with telemetry → 151,100 clean laps → 95
  pair-seasons. Every lap becomes 5 traces × 1024 points along the distance, or 12 numbers.

## 2. Part 1 (slides 6–10)

- **Slide 6, two ways to score:** single lap (the sign of s) and same-lap pair (s(LEC's lap 51) > s(SAI's lap
  51)). Pair accuracy is higher (CNN 0.987 vs 0.932) because it is a two-way choice under identical
  conditions.
- **Slide 7, folds:** 5 folds of whole circuits; each circuit tested once; 3 circuits of another fold
  validate.
- **Slide 8, lap time:** one dot per pair-season: lap-time accuracy against the pair's pace gap, and the CNN
  on the same pairs. Lap time only works when one teammate is much faster; the CNN doesn't need a gap.
- **Slide 9, the model ladder ("timing tower"):** every model on the same scored laps. Every deep model is
  above every classical one; the top tier (triplet 94.7% and GRU 94.0%) can't be separated from each other.
  The jump is from 12 numbers (~87%) to the full traces (~93–94%).
- **Slide 10, laps to identify:** pooling consecutive laps of one race.

## 3. Aakarsh's post-mid-eval items (know these)

### T02: macro-F1
- Requested at the mid-eval. Per pair-season F1 for each driver, averaged; then macro mean over pairs.
- **Only the lap-time model changes:** 0.520 → **0.501**. Every telemetry model has F1 = balanced accuracy to
  three decimals (CNN 0.932/0.932). Lap time leans towards one driver, which F1 punishes.

### T03: why lap time fails, and where it works
- Within one race, a driver's clean lap times have a **median spread (SD) of 0.89 s** (fuel burn, tyre wear,
  traffic). Half of all teammate gaps are between **0.06 and 0.28 s** a lap. The gap drowns in the noise.
- Lap-time accuracy follows the pace gap (**Spearman ρ = 0.71**). Only **3 of 86** pair-seasons reach 0.60;
  **24 are below 0.5**.
- **Where it works:** big gaps, mostly on same-lap pairs (which remove the race's drift):
  - **TSU–VER 2025**, gap 1.01 s/lap: **0.660** single, **0.915** pairs;
  - GAS–VER 2019 (0.88 s): 0.635 / 0.819; PER–VER 2024 (0.61 s): 0.592 / 0.776;
  - **VER–HAD 2026** (the evaluators' example, 0.83 s): 0.653 single (C1-LR on the 12 features: 0.762).
- **Stronger pace baselines barely help:** + top speed and mean speed (`pace3`) **0.540**; lap time corrected
  for fuel, tyre age and compound with a per-session fit (`pace_adj`) **0.538**. For TSU–VER, the
  correction helps a lot (0.660 → 0.830) because the gap is big.
- **The telemetry doesn't need a gap:** the CNN's accuracy against the pace gap: ρ = **−0.21**; its error rate
  is flat across lap-time deciles. Pairs with identical pace are told apart almost as well as pairs a second
  apart.

### T24 (E10b): the team-ID CNN
- The CNN asked "which team?" among the 10 of the season: **0.946** [0.928, 0.961], top-3 0.992, chance 0.100.
  On circuits it never trained on. The car is very visible in the data, which is why every other result
  compares teammates.
- Not on any slide yet; it belongs in the trap slide's notes (Aakarsh's deck list has it).

### T34 (E33): how many laps to identify a driver?
- Pool **n consecutive laps** of one driver in one race: average their scores, decide once.
- CNN (seed 0): 1 lap **0.930** → 3 laps **0.946** → 10 laps **0.954** → 20 laps 0.961.
- GRU (seed 0): 0.943 → 3 laps **0.961** → 10 laps 0.970.
- C1-LR: 0.872 → 0.901 (3) → 0.921 (10). **Lap time stays at ~0.52 however many laps you pool**: the
  information isn't there.
- **Why it saturates.** If laps were independent votes each right 93% of the time, a majority of 10 would be
  right **99.98%** of the time. Ten *consecutive* laps give only 0.954. If you **shuffle** a driver's laps
  within the season before pooling (so a block mixes races), ten laps give **0.996**. So the errors aren't
  random: they cluster in **particular races** (a race where that pair just looks different). Consecutive
  laps share fuel, tyres and traffic, so they're correlated.
- Why the slide quotes consecutive laps, not shuffled ones: shuffled would look better but isn't what you'd
  have in practice.

## 4. The numbers in Part 1 (memorise)

| | |
|---|---|
| lap time only | 0.520 (F1 0.501); pace-corrected 0.538 |
| C1-LR (12 lap features) | 0.872, pairs 0.944 |
| best classical (C1-LR + corners) | 0.884 |
| CNN | 0.932 ± 0.002 (3 seeds), pairs 0.987, Q 0.863 |
| GRU | 0.940 (3 seeds) |
| triplet | 0.947 (1 seed) |
| all-driver CNN | 0.874 top-1; 46.4% of errors to teammate vs 4.9% |
| team-ID CNN | 0.946 vs 0.100 |
| 3 laps pooled | CNN 0.946, GRU 0.961 |
| scored set | 126,343 race laps, 86 pair-seasons |

## 5. Questions that may come to you during Part 1

- **"Why isn't pair accuracy 100% if it's so easy?"** Some pairs are genuinely close (GAS/KVY 2019–20, the
  hardest, ~0.75 for the CNN), and some races make a pair look different from its usual self (E33's
  clustering of errors).
- **"Is the ladder's order meaningful?"** Only between tiers. Within a tier the paired intervals include 0;
  the GRU, LSTMs and CNN are level; only the triplet embedding is clearly above the CNN (chapter 12).
- **"Why does the triplet number count if it's one seed?"** It's +0.015 [+0.006, +0.023] above the CNN, bigger
  than the seed noise floor (0.005), but we flag it as one seed.
- **"Did you correct lap time for fuel and tyres?"** Yes: 0.538. Still near chance.

---

## Check yourself

1. Why does lap time fail, in numbers?
2. Where does lap time work, and why mostly on same-lap pairs?
3. What did macro-F1 change?
4. Why does pooling consecutive laps saturate, and what does the shuffled version show?
5. What does the team-ID CNN show?

### Answers (try first, then look)

1. Lap times vary by ~0.89 s within a race (fuel, tyres, traffic), but teammates differ by only 0.06–0.28 s
   (half of pairs). The signal is buried.
2. Where one driver is ~0.6–1 s faster (TSU–VER 2025: 0.660 single, 0.915 pairs). Same-lap pairs remove the
   race's drift (same fuel and tyre phase), so only the gap is left.
3. Only lap time: 0.520 → 0.501. Telemetry models' F1 equals their balanced accuracy.
4. Consecutive laps are correlated and errors cluster in particular races, so more laps from the same race
   add little: 10 laps give 0.954, not 0.9998. Shuffled across races, 10 laps give 0.996.
5. The car is extremely visible (94.6% vs 10% chance), which is why we only compare teammates.
