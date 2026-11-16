# Visualisation plan

Written 20 Oct. **Built so far (23 Oct):** the §0 colours and styles (`f1style/plots.py`), and the
whole mid-eval set V1–V6 (`scripts/80_visuals.py`, slide and report sizes; GIFs for V1 and V5). Their checks pass. Differences from the plan
are noted under each one. The rest is still a plan. Each visual says what it shows,
where its data come from, how to compute it, how to draw it and how to check it, so building it is
a matter of following the steps. Owners and weeks follow `docs/PLAN.md` §5. The final figure
numbers F1–F21 are in PLAN §9.2. Each visual here (V1–V14) either upgrades one of them or is new.

**16 Nov: the final set follows `docs/TODO.md` §3.2,** the four-part story from the 15 Nov review (can
you tell teammates apart; is it really the driver; how portable is it; which approach). §2 below still
says how each visual is built, with these changes:
- V11 (drift and convergence) and V12 (risk) are backup slides only. V13 (the rain) is one race, not
  several.
- V14 uses E12's finished curves (F7): they don't cross.
- V8 doesn't quote "65% of the lap gets 95% of the attribution" until T36 has redone that comparison.
- New figures, each drawn by its own item's script and sized like the others (§0.2): F25 the seat
  placebo (T32), F26 the portability ladder (T33, with V10), F27 laps-to-identify and F28 pair difficulty
  against the pace gap (T34), F29 teammate separability by season (T37).
- The model comparison (V6's successor) shows tiers with paired intervals (T21), not a ranking.

**What the evals ask for.** The mid-eval and the final are about our results and findings, not
our code. So every visual answers one question from §1, in one sentence: the figure's title. The
title is the finding, not a description ("Teammates stay far above chance with pace, traffic and
gears removed", not "Control experiments").

## 0. Shared groundwork (do this once, before any V)

### 0.1 Where the code goes
- **`f1style/plots.py`:** the style, the colours and these helpers:
  - `use_style(target)`, where `target` is `"slide"` or `"report"`;
  - `save(fig, name)`;
  - `track_xy(sid, lap_row)`;
  - `time_on_grid(x_row, length_m)`;
  - `bar_with_ci` and `dot_ci(ax, y, value, lo, hi, color)`.
- **`scripts/80_visuals.py --fig V1 V2 … [--target slide|report] [--anim] [--quick]`:** one function
  per visual, named `v1_duel`, `v2_fingerprints`, and so on.
- **Inputs:** `results/` (accuracy numbers), `data/processed/` (laps, arrays, zones) and
  `data/raw/` (X/Y positions only).
- **Accuracy numbers** come from `results/summary.csv` or from `evaluate` functions run on the
  prediction files (`pair_table`, `nway_metrics`), never from ad hoc code (AGENTS.md rule 11).
- **Outputs:**
  - `results/figures/V<k>_<slug>.png` at 200 dpi, plus a `.pdf` for LaTeX;
  - animations as `results/figures/anim/V<k>_<slug>.gif`, at most 4 MB each (larger ones go to
    Drive, linked from the README).
- **`--quick`** draws every figure at 72 dpi with no animation, in under 2 minutes (rule 8).

### 0.2 Sizes and type
- **`slide`:** 13.33 × 7.5 in (16:9). Title 20 pt, axis labels 14 pt, ticks 12 pt, annotations
  12 pt.
- **`report`:** 6.5 in wide (full text width), height as needed. Title none (the LaTeX caption
  carries it), labels 9 pt, ticks 8 pt.
- **Font:** matplotlib's default sans (DejaVu Sans) everywhere, with no serif or display faces.
  Numbers in tables and axis ticks only use tabular figures.

### 0.3 Colour roles (fixed for the whole project)
Colour follows a *role*, never a rank, and never changes between figures.

| Role | Hex | Used for |
|---|---|---|
| Driver A of a pair | `#2a78d6` (blue) | A = the first driver in the `pair_season` name (alphabetical) |
| Driver B of a pair | `#eb6834` (orange) | B = the second |
| Classical models | `#2a78d6` (blue) | model ladders (no drivers on those figures) |
| Modern models | `#1baf7a` (aqua) | model ladders |
| Baselines, the field, "other" | `#c3c2b7` (grey) | pace-only row, chance, every non-highlighted mark |
| Primary ink | `#0b0b0b` | titles, values, highlighted lines |
| Secondary ink | `#52514e` | labels, annotations |
| Muted ink | `#898781` | axis ticks |
| Gridlines | `#e1e0d9`, 0.6 pt, solid | never dashed |
| Axis line | `#c3c2b7`, 0.8 pt | left and bottom spines only |

- **Checked:** `node scripts/validate_palette.js "#2a78d6,#eb6834" --mode light` (the dataviz
  skill's validator) passes every check: CVD ΔE 24.7, normal-vision ΔE 33.6, contrast ≥ 3:1. Blue,
  orange and aqua are the reference palette's first three slots, which pass all-pairs together.
- **"Who gains" (diverging):** `delta_cmap` = blue `#2a78d6` → grey `#f0efec` → orange `#eb6834`.
  Blue means driver A gains, orange means driver B gains, and grey is the even midpoint. The arms
  are the drivers' own colours, so this map reads without a legend once the pair is named.
- **"Above or below the field" (diverging, no driver meaning):** `dev_cmap` = violet `#6250d6` →
  grey `#f0efec` → amber `#c98500`. It is used only where no driver colours appear (V2).
- **Magnitude (sequential):** `seq_cmap` = the blue ramp `#cde2fb` → `#0d366b`, light = small.
- **Never:** rainbow maps (jet, viridis is fine only for continuous fields without meaning, and we
  have none), dual y-axes, more than 3 highlighted hues in one plot, or a number on every point.

### 0.4 Mark rules
- **Lines:** 1.5 pt for traces, 2.5 pt for highlighted ones, 4 pt for track maps.
- **Markers:** ≥ 6 pt, with a white 1 pt edge where they overlap.
- **CIs:** a 1.5 pt whisker, or a band at 20% alpha.
- **Spines and grid:** no top or right spines; light horizontal grid only where values are read
  off.
- **Labels:**
  - With ≥ 2 series there is always a legend. With ≤ 4 series, also label them directly at line
    ends.
  - Values are printed only where the slide says them out loud (the hero number, the extremes).

### 0.5 Two helpers every track visual needs
- **`track_xy(sid, lap_row) -> (x, y)` (1024, each):**
  1. Load `data/raw/<sid>.npz`, `car_<num>` and `pos_<num>`. Run `clean_car` on the car data.
  2. `cum = zones.session_distance(car)`; `d0 = interp(t_start, car_t, cum)`.
  3. Keep the position rows inside `[t_start, t_end]`. Their distance fraction is
     `(interp(pos_t, car_t, cum) - d0) / length_m`.
  4. Interpolate X and Y onto `clean.GRID`.
  - The same code is already in `zone_map` (`scripts/02_build_dataset.py`); move it here.
- **`time_on_grid(x_row, length_m) -> t` (1024):**
  `dt = (length_m / 1024) / (v / 3.6)` with `v = x_row[:, 0]`, then `t = cumsum(dt)`.
  - **Check:** `|t[-1] - lap_time_s| / lap_time_s < 1%` on 100 random clean laps. Print the worst
    case.

---

## 1. Mid-eval set (build in W3, before the freeze; owner A unless noted)

The mid-eval story runs: **hook** (V1) → **what the model sees** (V2) → **how well** (V6) → **who is
easy and who is hard** (V3) → **is it really style** (V4) → **what corners look like** (V5).

### V1 · "Same car, same lap, two drivers" (new; the hook)
- **Finding:** two teammates can post the same lap time while driving the lap differently.
- **Default example:** 2023 Canadian GP (`2023_08_R`), lap 51. LEC 76.191 s and SAI 76.188 s,
  0.003 s apart, both in clean air.
- **How the default was chosen:** among the clean, clean-air same-lap pairs of
  `2023_FER_LEC_SAI` in that race, it has the smallest |Δ lap time|.
  - `--session` and `--lap` override the choice. Print the choice.
  - *Checked 23 Oct: over the whole season two laps are closer still (0.001 s: Austria lap 42 and
    Mexico lap 57). Montréal stays the default: six well-spread zones make a clearer map.*
- **Data:**
  - `laps.csv.gz`: the two rows;
  - `X_lap.npy`: speed, throttle and brake on the 1024 grid;
  - `track_xy` for LEC's lap;
  - `zones.csv`: zone positions and corner numbers.
- **Compute:**
  1. Get `t_A` and `t_B` from `time_on_grid`. Then `Δt(s) = t_A(s) − t_B(s)`; positive means A
     is behind at that point.
  2. Cut the lap into 64 segments of 16 grid points. For segment k,
     `gain_k = Δt(end) − Δt(start)`; positive means B gained there.
     - **Check:** `Σ gain_k = Δt(1024) − Δt(1)` to 1e-9.
- **Static figure (slide):**
  - **Left (55%): the track map.** Each segment is drawn 4 pt wide, coloured by `gain_k` with
    `delta_cmap` and symmetric limits at max |gain|. Zones get small white circles with the corner
    number. There is a colour bar: "LEC gains ← → SAI gains (ms per segment)".
  - **Right: three stacked axes against distance (km):** speed, throttle and brake. LEC is blue
    and SAI orange, 1.5 pt each, with the driver names direct-labelled once.
  - **Bottom strip:** `Δt(s)` in primary ink, with a hairline at 0 and the end value labelled
    ("+0.003 s").
  - **Title:** "Same car, same lap, 0.003 s apart: two different ways to drive Montréal".
- **Animation (`--anim`):**
  - 240 frames at 30 fps (8 s). A common clock τ runs from 0 to max(lap times).
  - Each driver's position index is `searchsorted(t, τ)`. The two dots (blue, orange, 10 pt)
    move on a grey track.
  - Cursor lines move on the three trace panels.
  - A live readout shows "LEC ahead by 0.04 s" (whoever is ahead, to 0.01 s).
  - Save with `PillowWriter` (no ffmpeg on this laptop) at 100 dpi. If the file is over 4 MB,
    use 160 frames.
- **Checks:**
  - Δt closure: the dots finish within 0.05 s of the real gap.
  - The static map's colours add up to the final gap (as above).
  - Eyeball: braking segments on the map line up with the brake panel.
- **Effort:** static about 1.5 h, animation about 1.5 h. **Needs:** nothing new.
- *Built 23 Oct (`V1_duel.png`, `anim/V1_duel.gif`, 240 frames, 3.7 MB). Differences from the plan:*
  - *The first attempt used `time_on_grid` as is. It passes its check (worst of 100 laps 0.10%), but on
    this lap it adds ~0.03 s to each driver and the end gap came out −0.002 s instead of +0.003 s:
    the sign flips. Each driver's times are now scaled so they end at the timed lap. The closure
    check is run before scaling (−0.006 s, inside 0.05 s).*
  - *In the animation the cars are metres apart, so A is a ring around B's dot, with a key.*
  - *`--drivers A B` picks the pair when `--session` is another race.*
  - *What it shows: LEC is 0.258 s up at 1.93 km and SAI takes it back under braking for T8, the
    hairpin (T10) and the last chicane (T14).*

### V2 · "Fingerprints" (upgrades F3)
- **Finding:** an easy pair differs at the same places on every lap; a hard pair doesn't.
- **Default:** the same race, `2023_08_R`.
  - **Easy pair:** LEC/SAI. C1-LR single-lap accuracy over the season is 0.984.
  - **Hard pair:** HUL/MAG, 0.681.
  - Each of the four drivers has ≥ 52 clean laps there.
- **Data:** the clean R laps of the 4 drivers in `X_lap`; `session_means.npz`; `zones.csv`; the
  E01 C1-LR predictions (for the two accuracies, via `evaluate.join_laps` and
  `evaluate.pair_table`).
- **Compute:**
  - Per lap, `D = X[row, :, 1] − m_s[:, 1]` (throttle minus the session mean, in % points).
  - Per pair, the mean of A's rows minus the mean of B's rows, per grid point, with a 95% band
    from 1000 bootstrap resamples of laps within each driver (seed 0).
  - **Repeat:** mark the points where the band excludes 0.
- **Figure (slide), two columns (LEC/SAI | HUL/MAG) with three rows each:**
  1. **A thin strip:** the session mean speed against distance, with zone ticks and corner
     numbers. It tells the reader where on the lap they are.
  2. **The barcode:** `imshow` of `D`, one row per lap. A's laps sit on top in lap order, then a
     3-row white gap, then B's. `dev_cmap` is clipped at ±30 % points.
     - Print the share of clipped cells; it must be < 5%.
     - Driver names go at the left edge, in ink.
  3. **The difference:** mean(A) − mean(B) with its band. Points where the band excludes 0 get a
     light grey wash behind them.
  - **Column titles:** "LEC vs SAI · single-lap accuracy 0.98" and "HUL vs MAG · 0.68".
  - **Title:** "Easy pairs differ at the same corners every lap; hard pairs don't".
- **Report variant:** one column per pair, throttle and brake barcodes stacked (brake clipped at
  ±0.5).
- **Checks:**
  - The barcode row counts equal the clean-lap counts.
  - The easy pair's difference panel has more marked points than the hard pair's. If not, the
    visual doesn't support its title: pick the brake channel, or say so.
- **Effort:** about 2 h. **Needs:** nothing new.
- *Built 23 Oct (`V2_fingerprints.png`). Differences from the plan:*
  - *"The band excludes 0" alone marked 839 (LEC/SAI) and 608 (HUL/MAG) of 1024 points, mostly on
    the straights: both drivers sit at ~100% throttle and a sub-point gap repeats on every lap
    (pedal calibration, not driving). A point now also needs a mean gap of at least 5 % points:
    112 against 73 (at 10 points, 60 against 20). The check passes, but the hard pair still differs
    in places, so the title says "hard pairs differ less", not "don't".*
  - *What it shows: LEC stays on the throttle longer than SAI into all six braking zones (+21 to
    +33 points in the 300 m before each). HUL − MAG is smaller and mostly the other way (−11 to −15
    at four zones, −34 into T6, +14 into T14).*
  - *Clipped cells: throttle 3.8% and 3.1%, brake 1.6%.*

### V3 · "Who is easy to tell apart?" (replaces the F5 heatmap)
- **Finding:** how different two teammates are matters more than which model we use. Per-pair
  accuracy runs from 0.64 (GAS/KVY 2020) to 0.99 (RIC/TSU 2023).
- **Data:** the E01 C1-LR predictions, all folds → `evaluate.join_laps` → `pair_table` on R.
  Use eligible rows only; the 2025 RBR LAW/VER row (2–3 laps) drops out. `laps.csv.gz` gives each
  pair-season's lineage.
- **Figure (slide): a strip plot with connecting lines.**
  - x = season (2018–2025), y = single-lap accuracy (0.5–1.0, grid at every 0.1).
  - One dot per pair-season (7 pt, grey).
  - The same two drivers in the same team in consecutive seasons are joined by a grey 1 pt line.
  - **Three highlighted pairings** (primary ink, 2.5 pt, direct labels at the right end): LEC/SAI
    (Ferrari 2021–24), HAM/RUS (Mercedes 2022–24) and HUL/MAG (Haas 2023–24). They cover the easy
    end, the middle and the hard end.
  - Name the 2 highest and 2 lowest pair-seasons in secondary ink, next to the dot.
  - A hairline at the macro mean (0.872), labelled "all pairs (E01 C1-LR)".
  - **Title:** "From 0.64 to 0.99: the pair matters more than the model".
- **Report variant:** the same, plus Q accuracy as hollow dots, offset 0.15 to the right.
  - *Built 21 Oct without the Q dots (not needed for the mid-eval); add them with P10.2.*
- **Mid-eval talking point (Q7 teaser):** do the highlighted lines slope down? Say what we see,
  and that E28 tests it properly.
- **Checks:** the macro mean of the plotted dots equals summary.csv's E01 C1-LR R single (to 1e-9).
- **Effort:** about 1.5 h.

### V4 · "Is it really style?" (replaces F6)
- **Finding:** take away pace, traffic, gears or the race itself, and teammates are still told
  apart far above chance.
- **Data: `summary.csv` only** (metric `single`; split `R` unless stated). Each row and its
  source:

  | Group | Row label | Source |
  |---|---|---|
  | Reference | All 12 lap features | E01 C1-LR style |
  | Take information away | Pedals only | E07 C1-LR pedal |
  | | Gears and RPM only | E07 C1-LR gear_rpm |
  | | No session centring | E07 C1-LR style_uncentred |
  | Change the test | Clean-air laps only | E05 C1-LR style, split R_clean_air |
  | | Trained on races, tested on qualifying | E06 C1-LR style, split Q |
  | Add information | + pace (lap time, speeds) | E07 C1-LR style_pace |
  | | + corner features | E08 C1-LR style_zf |
  | Baseline | Lap time only | E01 C0 style |

- **When Neel's rows exist,** each row also gets an M1 dot from the matching experiment: E03, E05,
  E06, E07's `stb` and `no_gear` variants, and E23's grid ablation as its own row. They are looked
  up by (exp, model, variant), and missing rows are simply skipped.
- **Figure (slide):**
  - A horizontal dot-and-whisker plot (95% CI). Rows are grouped, with group names in secondary
    ink at the left.
  - x runs from 0.45 to 1.0.
  - A hairline at 0.5 labelled "chance", and a primary-ink hairline at the reference value.
  - Classical dots are blue and modern dots aqua (legend top right). Each classical value is
    printed in a right-hand column (tabular figures).
  - **Title:** "Take away pace, traffic, gears or the race: teammates stay far above chance".
- **Checks:** every plotted number matches `summary.csv` exactly; the script asserts this row by
  row.
  - *Built 21 Oct. The value column is C1-LR; an M1 column appears when Neel's rows exist.*
- **Effort:** about 1.5 h.

### V5 · "Eigen-corners: car or driver?" (upgrades F-PCA for the slides)
- **Finding:** the biggest way corners differ, "brakes later" (PC1), mostly separates cars. Teams
  spread along PC1, while teammates split along smaller components like PC3, "brakes deeper into
  the corner".
  - Today's evidence: LEC +4.0 and SAI +4.0 on PC1, but HAM +0.5 against RUS −1.0 on PC3.
- **One small code change first:** in `scripts/10_classical.py` E09, for fold 0 only, save:
  - the per-lap scores to `data/processed/e09_lap_pcs_f0.csv.gz` (lap_uid, pc1..pc8);
  - `components_`, `explained_variance_`, `mean_`, `sd` and `base` to
    `results/tables/E09_pca_f0.npz` (≈ 10 kB).
- **Panel A, the morph (`--anim`):**
  - Three stacked channel axes (speed, throttle, brake) against −300…195 m.
  - The typical zone is drawn in grey.
  - A moving trace `base + sd·(m + α·2√λ_k·v_k)` uses `α = sin(phase)` and 60 frames per
    component: PC1, then PC3.
  - A caption in the top-left changes with it: "PC1 · brakes later" and "PC3 · brakes deeper into
    the corner". The trace colour is ink, since this is not a driver.
  - The static fallback is the existing F-PCA.
- **Panel B, the "car or driver" plane:**
  - Each 2024 driver is one dot: the mean PC1 (x) and mean PC3 (y) over their clean R laps, with
    95% race-bootstrap CI crosses.
  - Teammates are joined by a 1.5 pt ink segment, and each dot carries a 3-letter label.
  - All marks are grey except the Ferrari and Mercedes pairs, in primary ink. Ten teams would
    need more than 8 hues, so there are no team colours.
- **The number for the subtitle, per PC:**
  - `between = var(team means)`;
  - `within = mean over pairs of ((A − B)/2)²`;
  - report `between / (between + within)` for PC1 and PC3, e.g. "PC1: 85% of the spread is between
    teams; PC3: 40%".
  - This is a descriptive number, so it is computed in the visual's function and printed with
    the figure.
- **Title:** "The biggest corner difference is the car; teammates differ in the smaller ones".
- **Checks:**
  - Panel B's means equal `results/tables/E09_pcs.md` for the three pairs listed there.
  - The morph at α = ±1 equals F-PCA's ±2 sd traces.
- **Effort:** about 3 h, including the code change.
- *Built 23 Oct (`V5_eigen.png`, `anim/V5_morph.gif`, 120 frames at 20 fps, 2.9 MB). Differences from the
  plan:*
  - *The code change is in: E09 was rerun for fold 0 only (`--folds 0`). Its predictions,
    `E09_pcs.md`, F-PCA and every value in `summary.csv` came out identical.*
  - *Panel B keeps the 2024 pair-seasons where both drivers did at least 8 races: one full-time
    pairing per team (10 pairs). BEA/HUL (2 races), LAW/TSU (5) and ALB/COL (6) drop out. A driver
    is one dot per pair-season, which is also how `E09_pcs.md` counts them.*
  - *Measured: 92% of the PC1 spread is between teams and 68% of PC3's, not the guessed 85% and 40%.
    Over all eight PCs the share runs from 64% (PC8) to 97% (PC2), and the typical gap between
    teammates is about as big on PC1 (rms 0.59) as on PC3 (0.50): PC1 just spreads the teams much
    further apart. So the title says what was measured: "Braking later is mostly the car (92%
    between teams); braking deeper less so (68%)". "Teammates differ in the smaller ones" was
    stronger than the numbers.*
  - *Panel A is static as two columns (PC1, PC3) showing the typical corner and the +2 sd trace,
    because a positive score is what panel B plots. The morph shows both signs.*
  - *Seven labels in the crowded middle are placed by hand (`V5_LABELS`); the rest go on the side
    away from the teammate.*
  - *Redrawn 26 Oct after the zone rebuild (`docs/decisions.md`, 26 Oct). The 20 Oct windows had one
    corrupted window (a brake value of 10,720 at Qatar 2023), which had skewed E09's standardisation in
    the folds that train on Qatar. Now: PC1 92% between teams, PC3 65% (was 68%); over all eight PCs
    59% (PC6) to 97% (PC2); rms teammate half-gap 0.59 on PC1 and 0.53 on PC3. The title follows.*

### V6 · "The answer so far" (upgrades F4; slide 1 and slide 5)
- **Finding:** from a single lap, on circuits never seen in training, the right teammate is picked
  87.9% of the time (95.2% when both teammates' same lap is compared).
- **Data:** `summary.csv` R rows:
  - E01: C0, C1-LR, C1-LDA, C1-SVM, C1-RF;
  - E02: C2;
  - E08: C1-LR and C2 with the zone features;
  - E09: C3;
  - Neel's E03 M1 and E04 M2 / M1b, when they exist.
- **Figure (slide):**
  - **Left third: a hero number.** "0.879" at 72 pt in primary ink. Under it, in 14 pt: "of
    single race laps go to the right teammate, on circuits the model never saw". A smaller line:
    "0.952 for same-lap pairs".
    - The hero number is the best row in the figure, whichever that is when it is drawn. The
      caption names the model.
  - **Right two-thirds: the model ladder.** Dot + CI per model, sorted by single-lap accuracy.
    - Classical dots are blue, modern aqua, and C0 grey.
    - A hollow marker on the same row shows the pairs accuracy.
    - x runs from 0.5 to 1.0, with a "chance" hairline.
  - **Title:** "One lap is enough to tell teammates apart on an unseen circuit".
- **Checks:** the hero number is read from `summary.csv`, never typed in.
  - *Built 21 Oct. The hero shows "87.9%" rather than "0.879": a percentage reads faster on a slide.
    The caption's lap and pair counts are read from `summary.csv` too.*
  - *Redrawn 26 Oct after the apex fix: the hero is now 88.4% (95.8% for same-lap pairs).*
- **Effort:** about 1 h.

**Mid-eval total:** about 11 h of agent time, plus about 1 h of looking at the figures and
fixing labels.

**Where they go in the deck (§9.1):**
- slide 1: V6 hero;
- slide 3: V1 (and F2);
- slide 5: V6 ladder, V3, V5;
- slide 6: V6's modern rows;
- slide 7: V4;
- backup: V2 (or slide 3, if time allows).

---

## 2. Final set (build in W6 with P10.2; owner = the owner of the experiment)

The same groundwork, colours and checks apply. Each visual needs its experiment to exist first.

### V7 · "The trap: a model that names the driver is recognising the car" (upgrades F8; N)
- **Needs:** E10 (N-way, T4) predictions with their `logit_<DRV>` columns; `evaluate.nway_metrics`.
- **Figure:**
  - The row-normalised confusion matrix of one season (2024: the 23 drivers with ≥ 100 clean
    laps), drawn with `seq_cmap`.
    Rows and columns are ordered by team, so teammates sit in 2×2 blocks on the diagonal, and each
    team block gets a hairline ink outline.
  - **The hero number beside it:** "x% of the mistakes go to the teammate". Compare it with the
    1/(n − 1) expected by chance (4.5% for 23 drivers).
  - **Title:** "When the model is wrong, it picks the teammate: the car is the confound".
- **Effort:** 2 h.

### V8 · "Where style lives" (upgrades F11; N with A)
- **Needs:** E20 (integrated gradients, `attribution.zone_mass`) and E21 (single-zone accuracy,
  A).
- **Figure:** 3 pairs × 2 circuits of track maps.
  - The line width (1–6 pt) and `seq_cmap` colour both show the attribution mass per 16-point
    segment, normalised per map.
  - Zones are circles sized by their E21 single-zone accuracy, with the top zone labelled by name
    ("T1: LEC brakes 9 m later", from E22's Welch t).
  - **Title:** "The model looks where the drivers brake".
- **Check:** IG completeness within 1% (G4) is printed.
- **Effort:** 3 h.

### V9 · "The style galaxy" (upgrades F9; N)
- **Needs:** E13 (triplet embedding) prototypes per driver-season.
- **Figure:**
  - The 2-D PCA of the prototypes, one dot per driver-season with a label.
  - Teammates are joined by grey hairlines.
  - Each mover gets an ink arrow from the last season in the old team to the first in the new
    one (2025: HAM, SAI, OCO, HUL, COL, TSU; earlier moves too).
  - **Per mover:** is the new prototype closer to the old self or to the new teammate? Print the
    count, "k of n movers stay nearer their old self", with the sign test p (§3.9).
  - **Title:** "Style moves with the driver, not the car", or the opposite if the data say so.
- **Effort:** 2.5 h.

### V10 · "Does style follow the driver?" (upgrades F10 and F14; A)
- **Needs:** E17–E19 (Q3) and E25 (2026).
- **Panel A:**
  - One row per first-time pairing (n ≈ 16): accuracy predicted through the teammate graph, dot +
    CI, against a chance line.
  - Rows are ordered by `graph_distance` from `q3_pairings.csv`, which is also printed in the
    left label ("HAM–LEC · distance k").
  - The pair-transfer "first attempt" (E18) goes in grey on the same rows.
- **Panel B:** a slopegraph per pair, from within-2025 accuracy to 2025-trained-on-2026 accuracy.
- **Title:** follows the result.
- **Effort:** 2 h.

### V11 · "Drift and convergence" (upgrades F15, F18 and F19; A)
- **Needs:** E27 and E28.
- **Panel A, small multiples:** VER, LEC, HAM, NOR, ALO and RUS.
  - Each is a season × season self-similarity heatmap with `seq_cmap` and the diagonal masked.
  - Team changes are marked with ink ticks on both axes.
- **Panel B, a slopegraph:** years together (x) against the Mahalanobis distance between the
  teammates' mean profiles (y), for the 9 pairs with ≥ 3 shared seasons.
  - The pooled OLS slope and the sign-test result go in the subtitle.
- **Title:** follows the result.
- **Effort:** 3 h.

### V12 · "Committed or careful?" (upgrades F16 and F17; A)
- **Needs:** E29.
- **Panel A, a quadrant scatter:** one dot per driver-season, 2022–25.
  - x = commitment `C` (z), y = corrections `K` (z).
  - Median hairlines make the cross, with quadrant names in muted ink: "committed and clean",
    "on the edge", "careful", "fighting the car".
  - 6 names are highlighted. The rest are grey.
- **Panel B, the validation:** the deleted-lap rate in each risk-index decile, as a bar chart with
  one hue.
- **Effort:** 2.5 h.

### V13 · "The rain" (upgrades F21; N)
- **Needs:** E30 and P11.5.
- **Panel A:** a dry → wet slopegraph of single-lap accuracy per pair, for the pairs with ≥ 40
  wet laps each.
- **Panel B, VER at São Paulo 2024:** a time-gain track map against the field median on the same
  wet laps.
  - `delta_cmap`, with blue meaning VER gains.
  - The 5 zones with the biggest gains are labelled in ms.
  - A bar inset shows the gains per zone.
- **Effort:** 3 h.

### V14 · "How many laps does it take?" (upgrades F7; N)
- **Needs:** E12.
- **Figure:** training laps per pair on x (log₂: 25 … all) against single-lap accuracy, with CI
  bands.
  - Lines: C2 (blue), M1 from scratch (orange), M4 probe (aqua) and M4 fine-tuned (yellow
    `#eda100`).
  - Every line is labelled directly at its end. Yellow is below 3:1 contrast, so its label is
    required.
  - Annotate the crossing point: "below N laps the classical model wins".
- **Effort:** 1.5 h.

**Final set total:** about 20 h, split by owner. The final deck (§9.3) uses:
- slide 2: V7;
- slide 5: V6;
- slide 6: V4;
- slide 7: V8;
- slide 9: V14;
- slide 10: V9;
- slide 11: V10;
- slide 12: V11, V12;
- slide 13: V13.

---

## 3. Order of work and what to cut
1. **The groundwork (§0):** 1 h.
2. **The mid-eval set (W3):** V6, V4, V3 (needed), then V1, V5, V2 (the memorable ones).
   - If time runs short, drop V1's animation and V5's morph first. The static versions still
     carry the finding.
3. **The final set (W6):** in deck order.
   - If time runs short, V12 panel B and V13 panel A fall back to tables.
4. **Each visual is done when:**
   - its checks pass;
   - its title states the finding as measured;
   - someone who hasn't seen it can say the finding after looking for 10 seconds (try it on each
     other).
