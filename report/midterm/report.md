# Telling Drivers Apart from F1 Telemetry: Driving Style vs. Car Performance

**Mid-evaluation report (draft of 20 Oct, updated 29 Oct at the freeze).** Aakarsh Mishra (2024111007), Neel Rajesh (2024102007).
Mentor TA: Sai Aditya.

> **Draft status.** Full data, 2018–25. Numbers frozen on 29 Oct (`report/midterm/tables.md`): both
> halves are in (E01–E10, E23). Every number is copied from `results/tables/` or `tables.md` (the
> source is named after it). Neel to check §5.2 and §6.5 (his half).

## Abstract
Two Formula 1 teammates drive the same car, at the same circuit, in the same conditions. If a model
can still tell their laps apart, it has found something about the drivers, not the cars. We use
FastF1 telemetry from 2018–25 (speed, throttle, brake, gear and RPM at ~4 Hz) and ask who drove a
single lap, on circuits the model has never seen.

Results so far:
- A 1D-CNN on the whole lap picks the right teammate on **93.2%** of single race laps (± 0.2 over
  three seeds), and the right one of a same-lap pair **98.7%** of the time (E03).
  - Lap time alone gets **52.0%**, so the signal is not pace.
  - The best classical model, a per-pair logistic regression on 12 lap features plus per-corner
    features, gets 88.4% (E08; 87.2% without the corners, E01).
  - Larger models don't help: InceptionTime-lite 91.5%, a patch Transformer 89.9% (E04).
- The signal holds without traffic (CNN 93.1%), carries over from races to qualifying (86.3%), and
  survives with speed, throttle and brake alone (84.4%) (E05–E07).
- Asked to name the driver out of the whole grid, the CNN is right 87.4% of the time; 46% of its
  wrong guesses name the teammate, against 5% by chance (E10). The car is easy to find; telling the
  two drivers of one car apart is the hard part, which is why we compare teammates.
- Eigen-braking-zones show that the largest differences between corners are mostly the car's, not
  the driver's (E09).

## 1. Introduction
- **The question.** Can we tell two F1 teammates apart from lap telemetry alone, on circuits the
  model has never seen? And does a driver's signature follow them into a new car?
- **The trap.** A model that names the driver of a lap from the whole grid can lean on the car:
  each car has its own top speed, braking and gearing (E10 measures how much). So we only ever separate teammates, who
  share the car. What remains is closer to driving style. It is not only style: setups, engine
  modes and team orders can still differ, so we test that with controls (§6.2).
- **Questions for the mid-eval:**
  - **Q1:** same car, same session, who drove this lap?
  - **Q2:** does it work on unseen circuits? Every number below is on circuits held out of
    training.
- **After the mid-eval:**
  - Q2's unseen season;
  - Q3 (does style follow a driver to a new team, through first-time pairings);
  - where in the lap style lives;
  - classical against modern;
  - four added questions: style drift, teammate convergence, consistency and risk, and the rain.

## 2. Related work (outline)
- Driver fingerprinting from road-car CAN data.
- Time-series classification: 1D-CNNs, InceptionTime, Transformers.
- Distance-based classification: 1-NN with DTW.
- Representation learning: masked reconstruction (TS2Vec-style), triplet losses (FaceNet).
- Attribution: integrated gradients.

## 3. Data
- **Source.** FastF1: lap timing plus car telemetry (speed, throttle, brake on/off, gear, RPM),
  sampled every ~240 ms in every season.
  - 370 sessions: races, qualifying and sprints, 2018–25. 369 loaded; the 2018 Monza race failed.
  - Practice sessions are left out: their fuel loads and run plans are unknown.
- **Clean laps (PLAN §3.3).** We drop:
  - pit laps, laps not under green, and lap 1;
  - laps FastF1 marks inaccurate;
  - slow laps: more than 107% of the session's best in races and sprints, 103% in qualifying.
- **What is left:** 181,865 laps survive the first steps ("relaxed"), and 151,100 are clean
  (132,403 race, 11,563 qualifying, 7,134 sprint), over 367 sessions (`BUILD_INFO.json`).
- **The funnel (F2, `results/tables/data_qa.md`)** is within ±15% of the expected clean laps per
  session in most seasons. Each season below that has a concrete reason:
  - 2018 has many laps with a blank track status, and one race without car data;
  - 2020 had more safety cars;
  - Spa 2021 had no green-flag lap;
  - Qatar 2021 had 35 gaps of up to 6 s in the whole car-data feed.
- **One lap = 1024 points on distance.** Each lap is resampled from line to line onto 1024 points
  of relative distance (~5 m apart), so point k is the same place on track for every lap.
  - The proposal's 200 points would be 16–35 m apart, coarser than the raw data in slow corners.
- **Session centring.** Every feature has its mean over the session's clean laps subtracted. This
  removes what all drivers share that day (track, weather, rubber, fuel phase). It uses no labels,
  so it is not leakage.
- **Features:**
  - **12 lap aggregates:** full and partial throttle, coasting, braking share, brake events per km,
    throttle mean and jerk, up- and downshift RPM, deceleration, brake-to-throttle time, minimum
    gear.
  - **Braking zones:** each session's mean speed trace has 8.2 prominent minima per race on average
    (2,953 zones in all). Each clean lap gets a 500 m window around each of them, 1,218,274 windows
    in total, and 10 per-zone features: brake onset, braking time, deceleration, apex speed,
    throttle pick-up and others.

## 4. Benchmark
- **Splits (T1).** Five folds grouped by circuit, plus held-out validation circuits for every
  choice of hyperparameter. A random split by lap would put laps from the same race in training and
  test and overstate accuracy.
- **Scored laps.** Clean race and qualifying laps from the test circuits whose pair-season has ≥ 100
  training laps in that fold. That is 126,343 race laps in 86 pair-seasons, and 10,896 qualifying
  laps in 73.
- **Metrics:**
  - **Single-lap accuracy:** balanced accuracy per pair-season (the mean of the two drivers'
    recalls), then the macro mean over pair-seasons.
  - **Same-lap pair accuracy:** given both teammates' laps from the same lap of the same race (or
    the same push-lap rank in qualifying), is the assignment right?
- **Uncertainty.** A 95% CI from a bootstrap over circuits, which resamples whole circuits because
  laps at one circuit are correlated. A permutation test of the single-lap number (1000
  shuffles).
- **Controls:**
  - a pace-only baseline;
  - clean-air laps (at least 2 s to the car ahead at both line crossings);
  - race → qualifying transfer;
  - feature-family ablations;
  - an all-driver model to measure the car confound (E10).

## 5. Methods
### 5.1 Classical
- **C0:** logistic regression on lap time only, per pair-season.
- **C1:** per pair-season classifiers on the 12 standardised lap features: logistic regression
  (`C = 0.3`), LDA, RBF-SVM and a random forest (300 trees).
- **C2:** one global, teammate-masked logistic regression over all drivers. The softmax is
  restricted to the lap's two teammates, so a lap's score is `(W_A − W_B)·x`. One model serves every
  pair, and it is what makes first-time pairings (Q3) possible later. The L2 strength was picked on
  the validation circuits (λ = 0).
- **E08:** C1-LR and C2 with the 10 zone features added, averaged over the lap's zones.
- **E10, the car confound (T4):** one multinomial logistic regression (`C = 0.3`) over every driver
  of the training laps, on the same centred features, with no teammate mask. A lap's candidates are
  the drivers of its season.
- **C3, eigen-braking-zones (E09):**
  1. Take the speed, throttle and brake windows, each minus the mean window of its (session, zone),
     and standardise them.
  2. Fit PCA(8) on 50,000 training windows.
  3. Average each lap's scores over its zones, then fit a per-pair logistic regression.

### 5.2 Modern
- **Input:** the 5 × 1024 lap twice over, once standardised and once minus the session's mean lap
  (session centring), so 10 channels. Normalisation statistics come from 5,000 training laps only.
- **M1:** a 1D-CNN: five convolution blocks (kernels 9, 7, 5, 5, 3; three of them stride 2, so 1024 →
  128 points), global average pooling over distance, a 64-d embedding, then one weight row per driver
  with the same teammate-masked softmax as C2: 140,064 parameters.
- **M1b:** InceptionTime-lite: a stride-4 stem (1024 → 256 points), then three inception blocks
  (a 1×1 bottleneck and parallel kernels of 9, 19 and 39 points) with one residual connection:
  254,080 parameters.
- **M2:** a patch Transformer (patches of 16 points, 3 layers, 4 heads, d = 128): 634,624 parameters,
  trained on at most 25 laps per driver-session (~58,000 laps a fold) to keep an epoch near 2.5 min.
- **Training:** AdamW, batches of 256, early stopping on the validation circuits (patience 2).
  Learning rate (and width for M1) picked on fold 0's validation circuits only: M1 lr 2e-3, width 32;
  M1b lr 2e-3; M2 lr 2.5e-4 with a one-epoch warm-up (`docs/decisions.md`, 22 and 29 Oct).
- **Cost** on one laptop CPU (8 threads): M1 ~80 s an epoch, ~10 min a fold; M1b ~340 s an epoch;
  M2 ~157 s an epoch. Inference 0.2 ms (M1), 0.4 ms (M2) and 0.8 ms (M1b) a lap.
- **Seeds:** M1 over seeds 0–2; the rest at seed 0.

## 6. Results
### 6.1 Q1/Q2: one lap, unseen circuits

Single-lap accuracy [95% CI] and same-lap pair accuracy. Races (126,343 laps, 86 pair-seasons) and
qualifying (10,896 laps, 73 pair-seasons).

| Model | R single | R pairs | Q single | Q pairs | Source |
|---|---|---|---|---|---|
| C0 lap time only | 0.520 [0.517, 0.525] | 0.589 | 0.544 | 0.611 | E01 |
| C1-LR | 0.872 [0.862, 0.880] | 0.944 | 0.787 | 0.888 | E01 |
| C1-LDA | 0.874 [0.865, 0.882] | 0.945 | 0.789 | 0.885 | E01 |
| C1-SVM (RBF) | 0.862 [0.853, 0.870] | 0.934 | 0.780 | 0.872 | E01 |
| C1-RF | 0.855 [0.845, 0.863] | 0.930 | 0.769 | 0.872 | E01 |
| C2 global masked LR | 0.836 [0.827, 0.843] | 0.922 | 0.775 | 0.869 | E02 |
| C1-LR + zone features | 0.884 [0.875, 0.893] | 0.958 | 0.803 | 0.907 | E08 |
| C2 + zone features | 0.854 [0.845, 0.864] | 0.939 | 0.791 | 0.883 | E08 |
| C3 eigen-zones | 0.663 [0.654, 0.673] | 0.739 | 0.618 | 0.678 | E09 |
| M1 CNN (3 seeds) | **0.932** [0.924, 0.941] ± 0.002 | **0.987** | **0.863** | **0.960** | E03 |
| M1b InceptionTime-lite | 0.915 [0.903, 0.926] | 0.985 | 0.848 | 0.959 | E04 |
| M2 patch Transformer | 0.899 [0.889, 0.908] | 0.968 | 0.829 | 0.933 | E04 |

Every row has permutation p ≤ 0.001 (`results/tables/E01.md`–`E04.md`, `E08.md`, `E09.md`). The
"± 0.002" is the sd over seeds 0–2; the CI is the seeds' circuit-bootstrap CIs averaged.

- **Lap time alone is near chance (0.52).** Teammates are about equally fast, so whatever separates
  them is not pace.
- **The four per-pair classifiers agree within 2 points (0.855–0.874).** The boundary is close to
  linear: LDA and LR are the best, and the RBF kernel and the forest add nothing.
- **Same-lap pairs are easier (0.944).** Two laps in identical conditions only have to be ranked
  against each other.
- **One global model costs 3.6 points (0.836 against 0.872).** It shares one weight vector per
  driver across all of their pairs and seasons, which we need for Q3.

### 6.2 Is it really style?
| Condition | C1-LR R single | C2 R single | M1 R single | What it rules out | Source |
|---|---|---|---|---|---|
| Reference (12 features; M1: the whole lap) | 0.872 | 0.836 | 0.932 ± 0.002 | — | E01–E03 |
| Clean-air laps only | 0.870 | 0.836 | 0.931 ± 0.003 | traffic and dirty air | E05 |
| Train on races, test on qualifying | 0.787 | 0.775 | 0.863 ± 0.005 | fuel load, tyre wear, race strategy | E06 |
| Pedals only (M1: speed, throttle, brake traces) | 0.787 | 0.768 | 0.844 | gear and RPM, which can be engine maps | E07 |
| Gear and RPM only | 0.789 | 0.716 | 0.923 | — (what the car-side channels carry) | E07 |
| No session centring | 0.816 | 0.784 | 0.879 | — (what centring is worth) | E07 |
| + pace (lap time, speeds) | 0.876 | 0.843 | — | — (pace adds little) | E07 |
| 200 points instead of 1024 | — | — | 0.866 | — (what the finer grid is worth) | E23 |
| All-driver model (N-way), top-1 | — | 0.484 | 0.874 | — (measures how much the car shows) | E10 |
| … its errors that name the teammate (chance 4.9%) | — | 17.2% | 46.4% | | E10 |

- **Traffic doesn't explain it.** Clean air changes nothing (0.870).
- **It carries over from races to qualifying,** although qualifying laps are different: low fuel,
  new tyres, maximum attack (0.787). Centring matters most there: without it, qualifying drops to
  0.687.
- **Driver inputs alone are distinctive.** Pedals only reach 0.787 (C1-LR), and the CNN on the speed,
  throttle and brake traces 0.844. Speed alone gives the CNN 0.709.
- **Gear and RPM carry almost everything for the CNN (0.923 against 0.932 with all five).** For C1-LR
  they reach about the same as the pedals (0.789). Gear and RPM can be the car's engine maps and
  gearing, but they also record when the driver shifts; this result can't tell the two apart.
- **Centring is worth 5 points for both branches** (C1-LR 0.872 → 0.816, CNN 0.932 → 0.879), and the
  fine grid 6 points for the CNN (200 points: 0.866).
- **The car shows through when nothing controls for it (E10).** One logistic regression over every
  driver of the season names the right driver of a race lap 48.4% of the time [47.0, 49.6], out of
  about 21, and has them in its top three 77.6% of the time.
  - Of its wrong guesses, 17.2% [15.9, 18.4] name the teammate, against 4.9% if the errors were
    spread evenly over the season's other drivers: 3.5 times chance.
  - So the same car makes two drivers look alike, which is why every other number here separates
    teammates only. But most of the confusions are with drivers in other cars, so on these centred
    features the car is not the whole story either.
  - **The CNN's all-driver head (E10, F8)** names the right driver 87.4% [85.7, 89.0] of the time and
    has them in its top three 98.4% of the time. Of its wrong guesses, 46.4% [41.1, 52.2] name the
    teammate: about 9.5 times chance.
  - The share is higher than C2's because the CNN makes far fewer errors, and the ones it still makes
    are mostly between the two drivers of one car. As a share of all laps, about 5.8% go to the
    teammate for the CNN and 8.9% for C2 (top-1 error × teammate share). The car is easy to find
    from the telemetry; telling its two drivers apart is the hard part, and that is the task we
    score.
- **Adding pace changes almost nothing** (+0.4 points). The signal isn't speed.

### 6.3 Which teammates are hard to tell apart
Per pair-season single-lap accuracy (C1-LR, E01; `evaluate.pair_table`) ranges widely:
- **The hardest:** 0.64 for GAS/KVY (Toro Rosso 2020); 0.68 and 0.70 for HUL/MAG (Haas 2023,
  2024); 0.71 for ALO/STR (Aston Martin 2023).
- **The easiest:** 0.98–0.99 for RIC/TSU (2023), GAS/OCO (Alpine 2023) and LEC/SAI (Ferrari 2023).
- So how different two teammates are matters more than the choice of classifier.
- **The CNN narrows the spread but keeps the order roughly** (`tables.md`, M1 column): from 0.749
  (GAS/KVY, Toro Rosso 2019) to 1.000 (LEC/SAI, Ferrari 2023 and 2024). Its five hardest pairs are all
  Toro Rosso/AlphaTauri or Racing Point. It is below C1-LR on 15 of the 86 pair-seasons.
- **Do long-term teammates converge? Not clearly (Q7, E28 first look; `results/tables/E28.md`,
  F15).**
  - **What we tested:** the 23 pairs that share ≥ 2 seasons (two pairings of substitutes drop out).
    - Accuracy uses a fixed budget of 250 training laps per driver, so a longer season isn't
      easier just from more data.
    - It falls with seasons together for 13 of the 23 pairs: mean slope −0.022 per season
      [−0.045, +0.001], sign test p = 0.68.
    - The Mahalanobis distance between the teammates' mean profiles falls for 15 of 23 (p = 0.21).
  - **Individual pairs go both ways.** PER/VER, BOT/ZHO and HAM/RUS grow harder to separate;
    LEC/SAI and ALO/STR grow easier.
  - **Years together also bring car changes and experience,** so one pair proves nothing. Only the
    test over pairs counts.

### 6.4 Corners
- **Per-corner features help a little:** C1-LR goes from 0.872 to 0.884, and C2 from 0.836 to 0.854
  (E08).
  - **A bug we found and fixed.** The first version took a zone's apex as the slowest point of the
    whole 500 m window. When two zones are less than ~200 m apart, that is the next, slower corner:
    at Monaco, Mirabeau, the hairpin and Portier all read the hairpin's 44 km/h. It happened in 26%
    of windows. Searching only within ±50 m of the zone fixed it, and E08 rose from 0.879 to 0.884
    (`docs/decisions.md`, 26 Oct).
- **Eigen-braking-zones alone are weak (0.663, E09).** The figure F-PCA shows why:
  - **PC1 (15% of the variance) is "brakes later".** Both Ferrari drivers of 2024 score +3.9 to +4.0
    on it, and both Mercedes drivers +1.5 to +1.7 (`results/tables/E09_pcs.md`). It separates cars,
    not teammates.
  - **Teammates differ more on smaller components:** PC3 is "brakes deeper into the corner", where
    HAM is +0.5 and RUS −1.1.
  - **How much is the car (V5):** over the ten full-time 2024 pairings, 92% of the PC1 spread is
    between teams and 65% of the PC3 spread. Teammates are about as far apart on PC1 as on PC3;
    PC1 just spreads the teams much further apart.

### 6.5 Modern models
- **The small CNN is the best model we have (0.932 ± 0.002, E03),** 4.8 points above the best
  classical model (0.884, with corner features) and 6 points above C1-LR on the 12 lap features
  (0.872). Its three seeds give 0.930, 0.933 and 0.933.
- **Bigger models don't help.** InceptionTime-lite (1.8× the parameters) gets 0.915, the patch
  Transformer (4.5×) 0.899 (E04). With 60,000–100,000 training laps per fold, the extra capacity
  doesn't pay; the Transformer also sees fewer laps (25 per driver-session).
- **Same-lap pairs are nearly solved** for M1 and M1b (0.987, 0.985).
- **Qualifying stays harder** for every model (M1 0.863): the model is trained on race laps, and
  qualifying laps are a different kind of lap.
- **Caveat:** training on this CPU is repeatable within one boot but not exactly across reboots; the
  seed spread (± 0.002) is the noise that matters (`docs/decisions.md`, 28 Oct).

## 7. What changed from the proposal
- **1024 line-aligned points instead of 200,** plus braking-zone windows. 200 points was coarser
  than the data.
- **No DRS channel:** it depends on the gap to the car ahead, which leaks traffic.
- **One global teammate-masked model in both branches,** next to the per-pair models. It pools data
  and makes Q3 possible.
- **DTW is a probe, not the main baseline:** warping lowered accuracy on the pilot.

## 8. Limitations so far
- **Centring is transductive.** It uses the test session's own mean, though without labels.
- **Same car is not identical car:** setups, engine modes and team orders differ. E10 and the
  ablations bound this.
- **Telemetry is ~4 Hz, and the brake is on/off only.**
- **The ±50 m apex search** misses the true speed minimum in about 0.5% of zone windows, where it lies
  just beyond 50 m (§6.4).
- **2018 data quality:** blank track status and one race without car data.

## 9. Plan to the final (PLAN §5)
- **W4:**
  - DTW probe (E15), the risk index (E29), self-supervised pretraining (E11), wet laps (E30).
- **W5:**
  - unseen circuit plus future season (E16);
  - Q3 first-time pairings through the teammate graph (E17–E19);
  - learning curves (E12) and the style embedding (E13);
  - style drift (E27).
- **W6:**
  - the 2026 regulation reset (E25);
  - integrated-gradients track maps and single-corner accuracy (E20–E22);
  - the best wet drives (P11.5).
- **Gate 4,** experiments frozen: Wed 18 Nov. Report draft: Sun 22 Nov. Final: first week of
  December.
