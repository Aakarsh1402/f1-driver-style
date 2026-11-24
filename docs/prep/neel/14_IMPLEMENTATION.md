# 14 · Implementation: how the code is organised and how a number reaches a slide

The evaluators want "a brief idea of the implementation". You won't be asked to read code, but you should
be able to say what the pieces are, how data flows through them, and how we made sure the numbers are right.
Open the repo in VS Code beside this chapter and click through the folders as you read.

---

## 1. The repository at a glance

```
f1-driver-style/
  f1style/      the library: 22 Python modules, ~2,400 lines (the reusable logic)
  scripts/      29 command-line scripts, ~8,200 lines (one per stage or experiment)
  tests/        5 test files (plain asserts: python tests/test_evaluate.py)
  splits/       the frozen split files (T1 folds, T2a, T2b, T3), committed once
  results/      prediction files, summary.csv, tables/, figures/   (committed)
  report/       midterm/ (the mid-eval package), slides/ (the final HTML deck + PDF)
  notebooks/    data QA, and the notebook that redraws the report figures
  docs/         PLAN.md (the contract), TODO.md (the to-do list), decisions.md (the log), these guides
  data/, runs/  raw and processed data, model checkpoints, logs   (NOT in git: too big)
```

- Python, with **numpy, pandas, scipy, scikit-learn, PyTorch, matplotlib** and **FastF1** only (a rule:
  nothing else without a written decision).
- About **194 commits** from the two of us; everything is on `main`.

## 2. The flow of data, stage by stage

```
FastF1 servers
   │  scripts/00_manifest.py  → data/manifest.csv (the 370 sessions) + splits/t1_folds.json, t2a.json
   │  scripts/01_download.py  → data/raw/  (paced ≤ 350 calls/h, resumable; ~10 h, split over 2 laptops)
   ▼
raw sessions (~2 GB: per-car samples + lap tables; later weather and race-control messages)
   │  scripts/02_build_dataset.py  (f1style/clean.py, laps.py, features.py)
   │     → laps.csv.gz (181,865 lap rows with flags, IDs, features)
   │     → X_lap.npy (181,865 × 1024 × 5 traces), session_means.npz
   │  scripts/02_build_dataset.py --zones  (f1style/zones.py) → braking zones, 1.2M windows, zone features
   │  scripts/02_lineups.py  (f1style/lineups.py) → pair-seasons, movers, first-time pairings
   │  scripts/03_make_splits.py → splits/t2b, t3 (frozen)
   │  scripts/02_weather.py  (f1style/wet.py) → lap weather, wet-clean laps (after the mid-eval)
   ▼
data/processed/  (the model-ready dataset)
   │  scripts/10_classical.py   C0, C1, C2, C3, DTW            (f1style/classical.py, dtw.py)
   │  scripts/20_supervised.py  CNN, RNNs, Transformer, ...  (f1style/data_torch.py, models.py, train.py)
   │  scripts/30_ssl.py, 31_metric.py   pretraining, triplet  (f1style/ssl.py, metric.py)
   │  scripts/40_q3.py          first-time pairings, 2026     (Q3)
   │  scripts/50_attribution.py integrated gradients, corners (f1style/attribution.py)
   │  scripts/70_questions.py, 72_wet.py, 74_seat.py, 76_season.py, 78_laps_needed.py, 81_tyres.py, ...
   ▼
results/preds/*.csv.gz   one prediction file per (experiment, model, variant, fold, seed): lap_uid → s
   │  f1style/evaluate.py   (THE evaluator: scored set, metrics, bootstrap, permutation, paired_diff)
   ▼
results/summary.csv   (~1,250 rows; every reported number)
   │  scripts/60_tables.py → results/tables/E01.md ... (one table per experiment)
   │  scripts/61_tiers.py → tiers.md;  62_compare.py → cost table, five axes, scorecard;  77_portability.py
   │  notebooks/07_final_figures.ipynb, scripts/80_visuals.py → results/figures/
   │  scripts/83_deck_data.py → report/slides/data.js
   ▼
report/slides/deck.html  (draws only what data.js contains)
```

## 3. The library, module by module (`f1style/`)

| Module | What it does |
|---|---|
| `paths.py` | where data, results and runs live |
| `ids.py` | circuit keys, lineage (team) codes, how IDs like `lap_uid` are built |
| `manifest.py` | the list of 370 sessions |
| `download.py` | the paced, resumable FastF1 downloader |
| `clean.py` | lap flags (pit, status, lap 1, …), channel cleaning, putting a lap on the 1024-point grid |
| `features.py` | the 12 lap features and the 3 pace features |
| `laps.py` | builds the lap table and the big trace array from the raw sessions |
| `zones.py` | finds braking zones, cuts the windows, computes the 10 corner features |
| `lineups.py` | members, pair-seasons, movers, the teammate graph, first-time pairings |
| `splits.py` | builds and loads the split files |
| `wet.py` | the wet-clean rule and weather per lap (after the mid-eval) |
| `classical.py` | the teammate mask, session centring, per-pair models (C0/C1), the global masked LR (C2) |
| `dtw.py` | dynamic time warping for the 1-NN probe |
| `data_torch.py` | `LapData`: builds the 10-channel model input on the fly, with normalisation from training laps only |
| `models.py` | the driver head, masked cross-entropy, CNN, RNN (LSTM/GRU), Transformer, InceptionTime, decoder |
| `train.py` | the training loop: AdamW, batches, early stopping on validation; prediction |
| `ssl.py` | masked-reconstruction pretraining |
| `metric.py` | triplet training and prototype scoring |
| `attribution.py` | integrated gradients, zone mass, the fair zone share |
| `risk.py` | consistency and the risk index (Q8) |
| `evaluate.py` | **the evaluator**: scored set, single-lap and pair accuracy, macro-F1, bootstrap, permutation, N-way and retrieval metrics, paired differences, tiers helpers; writes `summary.csv` |
| `plots.py` | one shared figure style, track maps |

## 4. The contract between models and the evaluator: prediction files

Every model, whatever it is, writes the **same** kind of file, e.g.
`results/preds/E03__M1__all__f2__s0.csv.gz` = experiment E03, model M1, variant `all`, fold 2, seed 0.
Each row: `lap_uid, s, split` (R, Q, …). That's all the evaluator needs. This is what makes 15 models
comparable: the evaluator never knows which model made the file.

Then `evaluate.summarise_exp("E03")`:
1. reads all of E03's files, joins them to the lap table (who drove, which pair-season, which circuit);
2. restricts to the scored set;
3. computes single-lap, pairs and F1 per split, the bootstrap intervals (1000 circuit draws) and the
   permutation p (1000 shuffles);
4. writes one row per number to `results/summary.csv`, stamped with the **git commit** of the code that
   produced it (and `-dirty` if the code had uncommitted changes), and records a hash of the prediction files
   in `summary_inputs.json`.

## 5. How a deep model is trained (`20_supervised.py` → `train.py`)

For each fold:
1. Pick the training laps (clean R+S at the training circuits) and validation laps (3 circuits of the next
   fold).
2. `LapData` computes the normalisation statistics from 5,000 training laps, and for each batch builds the
   10 × 1024 input (standardised half + session-centred half) and the teammate mask.
3. Train with AdamW, batches of 256, evaluate validation accuracy each epoch, stop after 2 epochs without
   improvement (max 15), restore the best weights.
4. Score every test lap: s = logit(A) − logit(B). Write the prediction file.
5. Record the cost (seconds per epoch, parameters, ms per lap) in `results/tables/E03_folds.csv`.

Options every script has: `--quick` (a tiny smoke test in under 2 minutes), `--subset pilot` (the pilot
data, checked against expected numbers), `--resume` (skip folds that already have prediction files), `--seed`.

## 6. Tests and checks

- **5 test files**, run before every push: `test_evaluate.py` (the metrics on hand-made cases: a model
  against itself gives difference 0, ties count ½, …), `test_data_torch.py` (inputs built correctly),
  `test_dtw.py` (DTW against a slow reference), `test_wet.py` (the wet rule), `test_results_files.py` (no
  duplicate rows in summary.csv, decisions.md has no merge conflicts).
- **Pilot regression test:** expected pilot numbers are written in PLAN Appendix G; a new script's pilot run
  must match within a stated tolerance.
- **Built-in gates** in some scripts, e.g. the weather script checks that recomputing the clean-lap flags
  reproduces the lap table exactly before writing anything; the rain experiment checks that its own C2
  reproduces the main C2's predictions exactly.
- **Sanity checks with known answers:** integrated gradients' completeness; a model against itself in
  `paired_diff` gives 0 [0, 0].

## 7. Compute and the two laptops

- **No GPU.** Everything ran on two laptop CPUs (machine A: Aakarsh's, machine B: yours), at most 8 threads,
  on mains power, long runs as overnight "chains" (shell scripts run with `nohup` and a sleep blocker).
- Typical times (5 folds): CNN 48 min; GRU 87 min; Transformer (every lap) 3.8 h; pretraining ~7 h;
  integrated gradients over all 126k test laps 33 min; C2 seconds.
- **Your laptop's share since the mid-eval** (the B-list): the GRU's seeds 1–2, the first-time pairings'
  seeds 1–2, the team-centred CNN on later seasons, gear-only and speed+gear CNNs, the fair zone share (a
  rerun of integrated gradients), the team-ID CNN, the throttle-clip CNN. Earlier: the CNN's main runs, the
  attribution, the triplet model.

## 8. How we worked (process)

- **`docs/PLAN.md`** is the contract: fixed decisions (§3), conventions (§4), reference code (Appendix B),
  expected pilot numbers (Appendix G). Changing a fixed decision needs a dated entry in `docs/decisions.md`.
- **`docs/TODO.md`** (from 9 Nov) is one ordered to-do list; each item has a spec, "done when" checks and a
  result line.
- **`docs/decisions.md`** is the lab notebook: every choice, bug and result, dated, with numbers.
- **Git:** every commit pushed at once, tests run before each push, main branch only.
- **AI assistance:** we used Claude Code to write and run most of the code, under written rules
  (`AGENTS.md`: port the reference code as written, pilot first, never choose with test data, report bad
  results, numbers only from the evaluator). If asked, say so plainly. These guides are how we make sure we
  understand everything ourselves.

## 9. A worked example: how "0.932" reaches slide 9

1. `01_download.py` fetched the 2018–25 sessions; `02_build_dataset.py` built the lap table and the
   181,865 × 1024 × 5 trace array.
2. `20_supervised.py --model cnn --exp E03 --seed 0` trained 5 CNNs (one per circuit fold) and wrote
   `E03__M1__all__f0__s0.csv.gz` … `f4`; then the same for seeds 1 and 2.
3. `evaluate.summarise_exp("E03")` scored all 126,343 race laps per seed and wrote the rows (0.930, 0.933,
   0.933 single-lap, with intervals) to `summary.csv`.
4. `83_deck_data.py` read those rows through `evaluate.report_row` (mean over seeds: 0.9324, interval
   [0.9235, 0.9411]) and wrote them into `data.js`.
5. `deck.html` draws the bar from `data.js`. Nobody typed 0.932.

---

## Check yourself

1. What is in `f1style/` vs `scripts/`?
2. What is a prediction file, and why does every model write the same kind?
3. What does `summarise_exp` do, step by step?
4. What do `--quick`, `--subset pilot` and `--resume` do?
5. Name three of the checks that make the numbers trustworthy.
6. What hardware did everything run on, and how long does the CNN take?

### Answers (try first, then look)

1. The library (reusable functions: cleaning, features, models, the evaluator) vs thin command-line scripts,
   one per stage or experiment.
2. One row per scored lap: lap_uid, the score s, the split. The evaluator only needs that, so any model can be
   scored identically and compared.
3. Read the experiment's files, join to the lap table, restrict to the scored set, compute metrics, intervals
   and p-values, write rows to summary.csv stamped with the git commit.
4. A tiny smoke test (< 2 min); the pilot data with expected numbers; skip folds already done.
5. Test files before every push; pilot numbers against Appendix G; gates inside scripts; completeness of
   IG; one evaluator and scored set; commit stamps.
6. Two laptop CPUs, ≤ 8 threads, no GPU. The CNN: ~10 min a fold, 48 min for five.
