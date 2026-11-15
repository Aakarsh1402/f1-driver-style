# End-eval to-do list

Written Mon 9 Nov 2026, after the mid-eval on Wed 4 Nov (Prof. Sai Kiran Bulusu and our mentor TA, Sai
Aditya). **From today this file is the plan.** It is one ordered list. Whichever of us is at a laptop
tells Claude "do the next item in docs/TODO.md", and Claude implements it, runs it, commits and pushes.

- It replaces the calendar (PLAN §5), the A/N ownership of cards and `docs/STATUS.md` for everything
  still open. STATUS.md is frozen as of 9 Nov.
- PLAN.md is still the contract (§3), the conventions (§4) and the reference code (Appendix B). Where an
  item says "spec: PLAN Px.y", that card's steps hold, with the changes written in the item. Where this
  file and a card disagree, this file wins.
- The mid-eval feedback, and the item that handles each point, is in §3.

**Targets:** experiments frozen by Sun 22 Nov; report and deck drafts to the TA by Wed 25 Nov;
rehearsals Sat 28 – Mon 30 Nov; final evaluation on Tue 1 Dec (date confirmed 15 Nov).

---

## 0. How to work through the list

1. `git pull --rebase origin main`, then `python tests/test_evaluate.py && python tests/test_data_torch.py`.
2. Take the **first** row of §1 whose status is `todo` and whose Needs are all `done`.
   - **Kinds:**
     - `light`: coding, plus runs under ~30 min;
     - `chain`: a long CPU run (§0.2);
     - `fetch`: a downloader in the background (network-bound, light on CPU);
     - `human`: needs one of us. Claude can draft, but can't do it.
   - **While a chain runs on this laptop,** you may take the next `light` item instead, provided it doesn't
     edit a file the chain imports: `f1style/data_torch.py`, `models.py`, `train.py`, `evaluate.py`,
     `laps.py`, `paths.py` and `scripts/20_supervised.py`. A new file, docs, the report or the deck are
     always fine.
   - **Items that edit one of those files,** so they wait until no chain is running: T02 (`evaluate.py`),
     T03b steps 2–3 (`data_torch.py`, `models.py`, `20_supervised.py`), T07 if M2b is built (`models.py`),
     T09 (`data_torch.py`) and T11 (`20_supervised.py`). Everything else may be coded during a chain.
   - At most one chain and one downloader per laptop at a time (AGENTS rule 13). A downloader and a chain
     may run together.
   - **Only if both laptops are working at once:** set the row to `doing (A)` or `doing (B)`, then commit
     and push *before* starting, so the other laptop skips it.
3. Order of runs for anything new: `--quick`, then `--subset pilot` (if it touches data or models), then the
   full data (AGENTS rules 4 and 8).
4. Commit and push after every unit listed under the item (§0.1). Don't save them up for the end of an item.
5. When the "Done when" checks pass, set the row to `done` with the headline numbers in its Note, then
   commit and push.
6. Write anything surprising in `docs/decisions.md`, with the numbers. Don't keep tuning until a number
   looks right (AGENTS rule 14). If the TA's answer changes an item, edit the item here first, commit and
   push, then implement it.

### 0.1 Git from 9 Nov
- Commits come from whichever laptop did the work, under that laptop's git identity (repo config). Every
  AGENTS rule 5 restriction still holds: no AI trailers, no `--author`, no `--no-verify`.
- **There's no limit on commits.** Any number a day, and all of them may come from one laptop. The TA and
  the professor confirmed at the mid-eval that the commit history doesn't count for the project.
- **Every commit is pushed straight away,** in this order:
  ```
  git pull --rebase origin main
  python tests/test_evaluate.py && python tests/test_data_torch.py
  git push origin main
  ```
  If the push fails, fix that before doing anything else.
- **`main` only.** No branches, no pull requests.
- **Before starting a chain:** everything committed and pushed, and `git status` clean under `f1style/` and
  `scripts/`. Summary rows record the commit, and they're stamped `-dirty` otherwise.
- **When a chain finishes,** commit its results as soon as they land, one commit per experiment.
- Commit messages as before: imperative subject ≤ 70 chars naming the item, body wrapped at 80 columns
  saying why.

### 0.2 Long runs
- `nohup`, mains power, `powerprofilesctl set performance`, at most 8 threads, `--resume`, logs in
  `runs/<exp>/log.txt`.
- Queue a chain's runs in one shell script, `runs/<chain>.sh`, and start it under
  `systemd-inhibit --what=sleep:idle:handle-lid-switch --mode=block --why="F1 runs" bash runs/<chain>.sh`,
  so the laptop doesn't sleep, even with the lid closed.
- Time one epoch before trusting the hour estimates here. They come from E03/E04 and today's benchmark.
- The E03/E04 checkpoints (`runs/E03/*.pt`, `runs/E04/*.pt`) exist only on machine B (Neel's laptop),
  if they were kept. Items that need them say so.

### 0.3 Asking the TA
Sai Aditya offered to advise us. Ask him when the choice is really his and the professor's call (what
they meant, what they want to see), not for things we can measure. Until he answers, every item goes
ahead on the default written in it. The open questions are in §2, and his answers go in
`docs/decisions.md`, dated.

---

## 1. The list

| # | Item | Kind | Needs | Est. | Status | Note |
|---|---|---|---|---|---|---|
| T00 | Send the TA the questions in §2 | human | — | 10 min | todo | |
| T01 | Fetch weather and race-control messages (2018–25), then the 2026 sessions | fetch | — | ~7 h in background | done | 12 Nov: all 369 sessions' weather, messages and results (2,400 calls, 100% with weather); 2026: 46 sessions, telemetry and extras all `ok` (one retry) (decisions 12 Nov) |
| T02 | Macro-F1 in the evaluator, for every summary row | light | — | 1–2 h | done | C0 0.501, C1-LR 0.872, M1 0.930; single and pairs unchanged (11 Nov) |
| T03 | The pace baseline explained: per-pair table, pace gap, two stronger pace baselines | light | T02 | 2 h | done | 11 Nov: `E01_pace.md`, F22; R single C0 pace3 0.540, pace_adj 0.538 (lap time 0.520); the facts reproduce, the gap IQR is 0.06–0.28 s (decisions 11 Nov) |
| T03b | Fill the blank cells of the controls figure and table (V4, tables.md Table 2): code, quick, pilot | light | T03 | 2–3 h | done | 11 Nov: grid1024 / grid200 C1-LR 0.872 / 0.854, C2 0.839 / 0.820; C2 lap time 0.527; CNN + pace 0.937, + corner features 0.939; V4 and Table 2 rebuilt, every cell a number or n/a |
| T03c | Q7: E28's measure 3 (M1), now that E03 exists | light | — | 15 min | done | M1 agrees: no clear convergence (slope −0.001, 10 of 23 < 0, p = 0.68) |
| T04 | RNN encoders, bidirectional LSTM and GRU (M7): code, quick, pilot | light | — | 2 h | done | pilot R single: LSTM 0.928, GRU 0.941 (CNN 0.924) |
| T05 | RNN tuning on fold 0 | chain | T04 | ~5 h | done | lr 2e-3, h 64 for both; `last` −3 pts; 12 Nov: the GRU is the main RNN (5-fold validation mean); the no-stem LSTM's 5 folds give R single 0.939 (stem-4 0.935, GRU 0.943), validation 0.943 against 0.942, at 3.8× the time (decisions 12 Nov) |
| T06 | LSTM and GRU on unseen circuits; the Transformer without its 25-lap cap; T03b's two CNN runs | chain | T05, T03b | ~11 h | done | R single GRU 0.943, LSTM 0.935 (CNN 0.932, 3 seeds); uncapped M2 0.912 (capped 0.899); CNN + pace 0.937, + corner features 0.939; E05/E06 and Table 1 list every E04 row (11 Nov) |
| T07 | The "right type of Transformer" | light (chain if built) | T00 answer, T06 | 1 h (+ ~5 h) | todo | |
| T08 | Lap weather table, wet-clean laps, the condition label | light | T01 | 2–3 h | done | 12 Nov: 5,737 wet-clean wet laps (2,593 clean); 2019 GER, CAN 2024, GBR 2025 R go from 0 to 258 / 355 / 250; condition = compound; tertile edges 30.5 / 38.5 °C (decisions 12 Nov) |
| T09 | Weather-stratified classifiers, routed by the known condition (E30) | light + chain | T08 | ~4 h | todo | |
| T10 | Track-temperature strata for dry laps (E31) | chain | T09 | ~2 h | todo | feedback 3 said "rain etc."; dropped only if the TA says rain alone was meant |
| T11 | Q2: unseen circuit and future season (E16) | light + chain | — | ~1.5 h | done | 11–12 Nov: R single M1 0.871 on T2a against 0.953 for T1 on the same laps, C2 0.751 against 0.826 (15 pair-seasons); GRU 0.861 against 0.957 (12 Nov) |
| T12 | Q3: first-time pairings, pair transfer, stayers (E17–E19) | light + chain | — | ~1 h | done | full run 11 Nov (M1 31 min); E17 R single M1 0.750 full / 0.658 car-agnostic, C2 0.694 / 0.664 (T1 bound 0.908); E18 RUS–ANT 0.191; E19 stayers 0.806 vs 0.854; macro-F1 added by `--rescore` (decisions 11 Nov) |
| T13 | The 2026 lap table, the 2026 reset (E25), and VER–HAD | light + chain | T01, T12 | ~2.5 h | doing (A) | 12 Nov: 2026 lap table built (`data/processed/2026/`, 46 sessions, R01 778 clean laps); 2026 pace block in E01_pace.md and F22 (HAD–VER: gap +0.83 s, C0 0.653, C1-LR 0.762); E25 code ready, runs after E12 (decisions 12 Nov) |
| T14 | Q5: masked-reconstruction pretraining (E11) | chain | — | ~5 h | done | 12 Nov: loss falls in every fold (0.44 → 0.34); R single M4 fine-tuned 0.915, probe 0.690 (CNN from scratch 0.932); pretraining doesn't help at full data |
| T15 | Q5: learning curves (E12) | chain | T14 | ~7 h | doing (A) | code on main 12 Nov (2632244); 12 Nov: first pilot done; the rule fixed beforehand says switch to equal updates (M1 stops after 24–130 steps at k ≤ 50, M4-ft capped while improving at k ≤ 25); pilot again with equal updates done (M1 0.843 at k = 10, flat from k ≈ 100); full run started 17:21, ~9 h (decisions 12 Nov) |
| T16 | Q4: integrated gradients and track maps (E20) | chain | — | ~2–3 h | doing (B) | spec: PLAN P9.1; on Neel's laptop, which has E03's checkpoints (`docs/NEEL_TASKS.md`, 12 Nov) |
| T17 | Q4: single-zone accuracy, readable differences, agreement (E21, E22, F3); the zone-feature figure | light | T16 | 3–4 h | doing (A, B) | E21 done 12 Nov (median single-zone accuracy 0.716; readable differences table); F24 drawn; E22, F3 go to Neel's laptop after T16 (`docs/NEEL_TASKS.md`) |
| T18 | Q8: consistency and the per-lap risk index (E29) | light | T01 | 4 h | done | 12 Nov: faster teammate not steadier (sd_lap 45 of 81 pair-seasons, p 0.37); higher C and risk (82 and 75 of ~90); track-limit validation fails (AUC 0.31: deleted laps are abandoned; at pace 0.50); line margin dropped; §3.3's deleted flag rarely fired (decisions 12 Nov) |
| T19 | Q6: style drift (E27) | light | T12 | 3 h | done | 12 Nov: within a season drift +0.026 [+0.017, +0.035] (63 of 81, p < 0.001); across years retention 0.93 / 0.91 / 0.93 for k = 1–3; self − teammate profile correlation +0.12 (20 of 29, p = 0.061); (c)'s M5 view waits for T22 |
| T20 | Q5: DTW nearest-neighbour probe (E15) | light | — | ~2 h | done | 12 Nov: speed 1-NN 0.611 at w = 0 falling to 0.562 at ±256 m (403 T2b rows); speed + throttle + brake 0.672 → 0.649; pilot 0.617 → 0.571 against v1's 0.572 → 0.549 (decisions) |
| T21 | Q5: the five-axis comparison (E24 cost table + summary) | light | T06, T15, T16 | 2 h | todo | |
| — | **Cut line.** T22–T24 only if T00–T21 are done by Thu 19 Nov. (E14 and E26, the PLAN's optional extras, were dropped on 20 Oct: decisions.md.) | | | | | |
| T22 | Triplet style embedding (E13) | chain | — | ~3 h | doing (B) | spec: PLAN P7.3; taken early on Neel's laptop because it starts from E03's checkpoints (`docs/NEEL_TASKS.md`) |
| T23 | Wet-race case studies | light | T09, T16, T18 | 4 h | todo | spec: PLAN P11.5 |
| T24 | Team-ID CNN (E10 step 2) | chain | — | ~1.5 h | todo | spec: PLAN P5.5 step 2 |
| — | **The final package** | | | | | |
| T25 | Final seeds and the results tag | chain | T21 | ~15 h | doing (B) | spec: PLAN P10.1; E07 `stb` seeds 1–2 done 11 Nov (R single 0.844 / 0.864 / 0.846 for seeds 0–2); E03 has 3 seeds; 15 Nov: seeds 1–2 of E11, the GRU and E17 go to Neel's laptop on 15–16 Nov nights (`docs/NEEL_TASKS.md`), started before T21 because their code and settings are fixed; E30's seeds and the tag stay on machine A. Estimate raised from ~8 h: E11 took ~7 h a seed |
| T26 | Final tables and figures | light | T25 | 4 h | todo | spec: PLAN P10.2 |
| T27 | Final report | light | T26 | 2–3 days | todo | spec: PLAN P10.3 |
| T28 | The final deck, built to explain itself | light | T26 | 2 days | todo | spec: PLAN P10.4 |
| T29 | TA review of both drafts | human | T27, T28 | — | todo | by Wed 25 Nov |
| T30 | Rehearsals and viva notes | human | T29 | 2–3 sessions | todo | |
| T31 | Repo cleanup and the chat history | light | T30 | 2 h | todo | spec: PLAN P10.5 |

---

## 2. Questions for the TA (T00)

Send these together, in one message. Defaults until he answers are in brackets.

1. **RNN.** Which recurrent network did you and the professor mean: LSTM, GRU, or both? Is a
   bidirectional one fine? And should it read the 1024 points of one lap (our plan, with a small strided
   convolution first, so it steps every ~20 m), or a sequence of consecutive laps?
   *[Both, bidirectional, over one lap.]*
2. **Transformer.** What did "the right type of Transformer" mean? Ours is encoder-only: patch tokens of
   16 points × 10 channels, learned position embeddings, 3 layers, 4 heads, attention over the whole lap,
   mean pooling. Did you mean a different design, for example channel-independent patches (PatchTST) or a
   convolutional front end? *[Ours stays; we rerun it without the 25-lap training cap.]*
3. **F1.** Is a macro-F1 per teammate pair, averaged over pairs the same way we average balanced accuracy,
   what you wanted? Next to balanced accuracy, or instead of it? *[Next to it.]*
4. **Weather.** Is it fine to label a lap wet when it's run on intermediates or wets (known at test time
   from the timing data), and to send each lap to a dry or a wet classifier? Wet laps are few (about 9,700
   in 35 sessions), so is a dry model fine-tuned on wet laps an acceptable "wet classifier", next to one
   trained only on wet laps? Should dry laps also be split by track temperature?
   *[Tyre-based label; both wet models; dry laps also split by track temperature (T10).]*
5. **Final evaluation.** Date, slot, length of the talk, whether a written report is expected (page
   limit?), and whether a video is expected, as for the proposal. *[15–16 slides, ~14 min plus
   questions; an 8–10 page report; no video unless asked.]*

---

## 3. The mid-eval feedback, and where each point is handled

| # | Feedback (4 Nov) | Items |
|---|---|---|
| 1 | Try an RNN, a modern model that suits this kind of data (one or two specific types, to be confirmed with the TA) | T04, T05, T06, T25 (seeds) |
| 2 | The 52% lap-time baseline doesn't make sense as shown. Use an F1 score, and show the pairs where the lap-time classifier does work (e.g. a Verstappen–Hadjar type pair) | T02, T03, T13 (VER–HAD 2026), T28 |
| 3 | Think through weather properly. Train classifiers separately per condition (rain etc.). The condition is known at test time, so a rain lap goes to the rain classifier | T01, T08, T09, T10 |
| 3b | Make sure we use the right type of Transformer | T06 (uncapped rerun), T07 |
| — | (ours) The controls figure (V4) and table had blank cells: experiments that were never run | T03b, T06 |
| — | (ours) The braking-zone features should have been on the slides | T17 (zone-feature figure F24), T28 |
| — | (ours) We needed a whiteboard to explain things: the deck should explain itself | T28, T30 |
| — | (ours) We couldn't define a same-lap pair on the spot | T28 (slide), T30 |
| — | (ours) The mid-eval backup slide said E28's M1 measure "waits on E03" | T03c |

### 3.1 The research questions, and where each is answered
Q1–Q5 are from `research_questions.pdf` (8 Oct); Q6–Q9 were added on 14 Oct (PLAN P11). Each
hypothesis's threshold, as written then, is scored in T21's scorecard.

| Q | Question | Done before 9 Nov | Still to do |
|---|---|---|---|
| Q1 | Can a single lap tell two teammates apart? | E01–E03 (C0, C1 ×4, C2, M1 at 3 seeds), permutation tests | T02 (F1), T03 (the pace baseline), T04–T06 (RNN rows) |
| Q1′ | … and is that signal really style? | E05, E06, E07, E10 (C2, M1), E23 (M1) | T03b (the blank control cells), T24 (team-ID CNN, below the cut), T25 (E07 `stb` seeds) |
| Q2 | Tied to a circuit, or does it transfer? | T1 circuit folds for every model | T11 (E16: unseen circuit and future season) |
| Q3 | Does style follow a driver into a new car? | `splits/t3.json`, the teammate graph | T12 (E17–E19), T13 (E25, the 2026 reset) |
| Q4 | Where in a lap does style live? | E08 (zone features), E09 (eigen-zones, F-PCA) | T16 (E20), T17 (E21, E22, F3, F24), T20 (E15 DTW) |
| Q5 | Classical or modern: which would we use? | E04 (M2 capped, M1b) | T05–T07 (RNNs, uncapped M2, Transformer type), T14 (E11), T15 (E12), T22 (E13, below the cut), T21 (E24, five axes, scorecard) |
| Q6 | Does a driver's style drift? | — | T19 (E27) |
| Q7 | Do long-term teammates converge? | E28 measures 1–2, F15 | — (T03c added measure 3, M1, on 11 Nov) |
| Q8 | Is the faster teammate the more consistent one; how much risk per lap? | — | T18 (E29, validated with T01's race-control messages) |
| Q9 | Is style more or less distinctive in the rain? | — | T01, T08, T09 (E30), T10 (E31), T23 (wet case studies, below the cut) |

---

## 4. The items

### T00. Send the TA the questions (human)
- One of us sends §2. Claude can draft the message if asked.
- When he answers: copy the answers into `docs/decisions.md`, dated. Then edit T04–T10 and T28 here if
  they change, then commit and push.
- Nothing waits for him. Every item has a default.

### T01. Fetch weather and race-control messages, then the 2026 sessions (fetch, ~7 h in background)
**Why.** Feedback point 3 needs per-lap weather that's known at test time: rainfall, track and air
temperature. P1.2 loaded sessions with `weather=False, messages=False`, so we have none. The race-control
messages are what P11.2 needs to validate the risk index (laps deleted for track limits), so both come in
one pass. The 2026 sessions (P1.5) feed E25 and give the professor's example pair, VER–HAD.

**Blocked on 11 Nov.** F1's data API now answers 401 without an F1TV Access sign-in (decisions 11 Nov).
FastF1 is upgraded to 3.9.2, which can sign in. Steps 1–2 are written. Once a sign-in is possible:
`python -m fastf1 auth f1tv --authenticate` (the account holder types the password; the token lasts
~4 days), check it with `python -m fastf1 auth f1tv --status`, then go on from step 3.

**Steps.**
1. `f1style/download.py`: add `fetch_extra(year, rnd, ses, raw_dir)`.
   - Same pattern as `fetch_one` (B1): a fresh temp cache, the call counter, IPv4 only, one JSON line
     printed at the end.
   - Load with `s.load(laps=False, telemetry=False, weather=True, messages=True)` and save
     `data/raw/{stem}_wx.pkl` = `dict(weather=s.weather_data, messages=s.race_control_messages)`.
   - CLI: `python -m f1style.download extra Y R S`.
2. `scripts/01_download.py --what extra`.
   - It walks the manifest rows with status `ok` and skips stems that already have a `_wx.pkl`.
   - It uses the same ledger and `wait_for_budget(350)` as the main download.
   - It records each stem in `data/wx_manifest.csv` (stem, status, calls, n_weather, n_messages). It
     doesn't touch `data/manifest.csv` (D1 is part of the contract).
3. **Measure first:** `--what extra --quick` on 2018_01_R, one 2021 sprint and one 2025 Q. Record the calls
   per session, and check that `weather` has `Rainfall` and `TrackTemp`.
   - The expectation is 4–6 calls a session, so ~370 × 5 ≈ 1,850 calls, ~5.3 h at 350/h.
   - If it's above 8 calls a session, write that in decisions.md. It's still fine, just slower.
   - **Commit + push:** `Add a weather and race-control fetch for every session`.
4. Queue both fetches in `runs/fetch_chain.sh`. It's one downloader at a time, so they go one after the
   other:
   1. `--what extra` for all 369 `ok` sessions;
   2. P1.5 steps 1–2: `00_manifest.py --season 2026` (sessions held before today), then
      `01_download.py --manifest data/manifest_2026.csv`. Add both options if they don't exist yet.
   - Start it under `systemd-inhibit` and carry on with T02 while it runs.
   - **Commit + push** the `--season` / `--manifest` code once it works on `--quick`:
     `Add 1.5 2026 manifest and fetch options`.
5. The P1.5 build (step 3) is in T13.

**Done when.**
- Every `ok` session has a `_wx.pkl` or a failure reason in `wx_manifest.csv`, and ≥ 95% have non-empty
  weather.
- Every 2026 manifest row is `ok` or has a reason.
- Raw files are not committed (AGENTS rule 6). Put the call counts and the failure list in decisions.md.

### T02. Macro-F1 in the evaluator, for every summary row (light)
**Why.** Feedback point 2. Balanced accuracy is ½(recall A + recall B). F1 also counts precision, so a
model that sends most laps to one driver scores low on the other driver's F1.

Measured today from the prediction files (scratch script, R laps, 86 pair-seasons). It changes the story
only for the lap-time baseline, which is exactly the number the professor queried:

| model | balanced accuracy | macro-F1 | plain accuracy |
|---|---|---|---|
| C0 lap time | 0.520 | 0.501 | 0.527 |
| C1-LR | 0.872 | 0.872 | 0.872 |
| M1 CNN (seed 0) | 0.930 | 0.930 | 0.931 |

PLAN §0.3 row 15 dropped two-class F1 as redundant. The feedback brings it back, as a column *next to*
balanced accuracy (TA question 3).

**Definition.** Per pair-season, with A as the positive class, then the macro mean over eligible
pair-seasons (the same pooling as balanced accuracy). nA, cA, nB, cB are the laps and hits that
`evaluate._counts` already returns, with a tie counting ½ as everywhere else.
```
F1_A     = 2·cA / (2·cA + (nA − cA) + (nB − cB))
F1_B     = 2·cB / (2·cB + (nB − cB) + (nA − cA))
macro-F1 = ½ (F1_A + F1_B)
```

**Steps.**
1. `evaluate.py`:
   - `_macro` also returns macro-F1;
   - `summarise` returns `f1`, `f1_lo`, `f1_hi` (same circuit bootstrap) and its permutation p;
   - `summarise_exp` writes metric `f1` rows next to `single` and `pairs`;
   - `pair_table` gets an `f1` column.
2. `tests/test_evaluate.py` gets these cases:
   - perfect scores → 1;
   - every lap sent to A → F1_A = 2nA/(2nA + nB), F1_B = 0;
   - one hand-computed 2×2 case;
   - ties.
3. Re-summarise every experiment so every `single` row gets its `f1` row. The hash check skips unchanged
   prediction files, so add `--force` to `60_tables.py` (or `force=True` to `summarise_exp`). Diff
   `summary.csv` before and after: every `single` and `pairs` value must be unchanged (to 1e-12).
4. `60_tables.py`: add an F1 column to Table 1 and to the per-pair table data.

**Done when.**
- The tests pass, and every `single` row has an `f1` row.
- E01 C0 0.501, C1-LR 0.872 and E03 M1 seed 0 0.930, each within ±0.003 of the scratch numbers above.
- `single` and `pairs` are unchanged.

**Commit + push:** `Add macro-F1 to the evaluator and every summary row`.

**Explain:** precision, recall, F1 as their harmonic mean; why balanced accuracy and F1 agree when a model's
predictions are balanced, and differ when it sends most laps one way.

### T03. The pace baseline explained (light)
**Why.** Feedback point 2: "52% doesn't make sense; show the pairs where the lap-time classifier works."

Measured today (scratch script on the E01/E03 prediction files, R laps, 86 eligible pair-seasons):
- **Why lap time is weak.** Within one race, one driver's clean lap times have a median SD of **0.89 s**
  (fuel burn, tyre wear, traffic). Most teammate gaps are 0.1–0.4 s. So a single lap's time rarely says
  who drove it.
- **C0 follows the pace gap.** The Spearman correlation between C0's accuracy and the pair's |median pace
  gap| is **0.71**.
- **Where the gap is big, lap time works, mostly on same-lap pairs:**

  | pair-season | gap (s/lap) | C0 single | C0 pairs | C1-LR | M1 |
  |---|---|---|---|---|---|
  | VER–TSU 2025 | 1.01 (VER faster in every team-session) | 0.660 | 0.915 | 0.921 | 0.893 |
  | VER–GAS 2019 | 0.88 | 0.635 | 0.819 | 0.778 | 0.924 |
  | VER–ALB 2020 | 0.44 | 0.597 | 0.838 | 0.783 | 0.952 |
  | VER–PER 2024 | 0.61 | 0.592 | 0.776 | 0.770 | 0.940 |

- **Elsewhere it's chance.** Only 3 of 86 pair-seasons reach 0.60 single-lap, and 24 are below 0.5.
- **So C0 isn't broken; one lap's time is a noisy measure of pace.** On a single lap, C0 also needs one
  threshold for a whole race whose lap times drift by seconds. A same-lap pair removes that drift. That's
  why VER–TSU goes from 0.66 to 0.92.

**Steps.**
1. Add two stronger pace baselines to `scripts/10_classical.py --exp E01`. Both use the same per-pair LR
   and the same scored laps:
   - model `C0`, variant `pace3`: the three pace features (`lap_time_s`, `v_max`, `v_mean`), centred like
     every other feature;
   - model `C0`, variant `pace_adj`: lap time corrected for fuel and tyres.
     - Per session, fit an OLS of `lap_time_s` on [`t_end`, `tyre_life`, compound dummies] over **all
       drivers'** clean laps. That uses no labels, so it's transductive like `m_s`. `t_end` stands in for
       fuel burn in R/S and track evolution in Q.
     - The residual is the feature.
   - The existing C0 files keep their variant name `style`. Don't rename files.
2. `results/tables/E01_pace.md`, built from `evaluate.pair_table` and `summary.csv`:
   - one row per pair-season: median pace gap (A − B, s, over team-sessions, clean R laps), the share of
     team-sessions in which A was faster, single / pairs / F1 for C0 (all three variants), C1-LR and M1;
   - sorted by |gap|;
   - top lines: the facts above, **recomputed by the script**, not copied from here.
3. Figure F22 (`80_visuals.py --fig F22`):
   - x = |pace gap| (s/lap), y = single-lap accuracy;
   - one dot per pair-season: C0 in grey, M1 in colour, C0's same-lap pairs as hollow grey;
   - label VER–TSU 2025, VER–GAS 2019, VER–PER 2024, LEC–SAI 2023, NOR–PIA 2024 and HAM–LEC 2025;
   - a one-sentence caption.
4. VER–HAD 2026 is added in T13, once the 2026 data exists.

**Done when.** The table and F22 exist; C0 `style` is still 0.520; the script reproduces the facts above
(±0.005), or decisions.md explains the differences.

**Commit + push:** `Add the pace-baseline breakdown: per-pair table, pace gap, two pace baselines`.

**Explain:** why lap time is weak on one lap and strong on same-lap pairs for big-gap pairs. What the OLS
correction removes, and why it uses no labels.

### T03b. Fill the blank cells of the controls figure and table (light; two CNN runs in T06's chain)
**Why.** The mid-eval controls figure (V4, `results/figures/V4_controls.png`) and Table 2 in
`report/midterm/tables.md` have empty cells. They were experiments nobody ran, not results.

| row | C1-LR | C2 | M1 (CNN) | what fills it |
|---|---|---|---|---|
| 200 points instead of 1024 | blank | blank | 0.866 | step 1 |
| + pace (lap time, speeds) | 0.876 | 0.843 | blank | step 2 |
| + corner features | 0.884 | 0.854 | blank | step 3 |
| Lap time only | 0.520 (C0) | blank | blank | step 4 |

**Steps.**
1. **Classical models at 200 and 1024 points** (E23; models C1-LR and C2; variants `grid1024` and
   `grid200`).
   - Why this was blank: the 12 lap features (Appendix C1) are computed on the raw ~4 Hz samples, not on
     a grid, so "200 points" never applied to the classical models. Make it apply.
   - Build a pseudo sample array from each lap's 1024-point grid, and from its 200-point resample (the
     `np.interp` at bin centres that `LapData` already uses):
     - position s_i = (i + 0.5)/N × `length_m`;
     - time from dt_i = Δs / v_i, cumulated;
     - channels in `lap_features`' order, with DRS as zeros.
   - Call the unchanged `features.lap_features` on it. Centre and standardise as in E01, then fit C1-LR
     (per pair) and C2 (global, λ as E02).
   - V4 shows `grid200`. `grid1024` goes in the note, so "grid against raw samples" and "200 against 1024"
     can be told apart. Both rows go in Table 2.
2. **CNN + pace** (E07, model M1, variant `all_pace`).
   - Late fusion: the CNN's 64-d embedding is concatenated with the three centred, standardised pace
     features (`lap_time_s`, `v_max`, `v_mean`) before the driver head, so the head has 67 inputs.
   - Implementation:
     - `LapData(..., extra=[cols])` appends each extra feature as one constant channel, standardised with
       training-fold statistics (assert they come from `train_idx` only). That keeps `batch()`'s return
       signature.
     - A `models.Fused(base, n_extra)` wrapper splits those channels off, takes their mean over the
       length, runs `base.embed` on the rest, concatenates, then applies the head.
   - Same recipe as E03 (lr 2e-3, width 32, seed 0).
   - The CNN already sees speed over the whole lap, so lap time is mostly implicit. The run shows whether
     stating it adds anything; "no gain" is a fine answer.
3. **CNN + corner features** (E08, model M1, variant `all_zf`).
   - The same fusion, with the 10 lap-mean zone features (`zf_` columns, F-zone-agg).
   - A NaN `zf_` value (e.g. `brake_onset_m` at lift-only corners) becomes 0 after standardising, i.e. the
     training mean. Say how many laps that affects.
4. **Lap time only:**
   - C2: the global masked LR on centred `lap_time_s` alone (E01, model C2, variant `lap_time`). Each
     driver gets one pace weight, and s = (w_A − w_B)·x.
   - M1: not applicable. A model given one number can only put a threshold on it, which is what C0
     already does for both branches. Print "n/a (shared baseline)" in that cell instead of leaving it
     blank.
   - Also add T03's C0 `pace3` and `pace_adj` rows to the Baseline group.
5. Make `80_visuals.py` V4 and `60_tables.py` Table 2 tell the two kinds of empty apart: "n/a" for
   by-design cells, and a hard error when a cell is empty because its run is missing.
6. `--quick` and `--subset pilot` for steps 1–4 (there's no Appendix G reference; record the pilot
   numbers). Steps 1 and 4 run on the full data here (minutes). Steps 2 and 3 (~1 h each, like E03) are
   added to T06's chain.

**Done when.** After T06: every cell of V4 and Table 2 holds a number or an explicit "n/a"; the figure and
table are rebuilt from `summary.csv`; M1's `--quick` is unchanged by the fusion code (`extra=None`).

**Commits + push:**
- `Add the grid-feature and lap-time controls for C1-LR and C2 (E23, E01)`;
- `Add pace and corner-feature fusion options for the CNN (code, pilot)`;
- after T06: `Add the CNN pace and corner-feature controls (E07, E08)`, with V4 and Table 2 rebuilt.

### T03c. Q7: E28's measure 3, now that E03 exists (light, ~15 min)
**Why.** P11.1 measures convergence three ways. Measure 3 (M1's single-lap accuracy per pair-season, read
from E03's predictions with no retraining) was "pending E03" when E28 ran on 21 Oct, and the mid-eval
backup slide said so. E03 has existed since 22 Oct.
- `scripts/70_questions.py` already has the code (`m1` reads `E03__M1__*__s0`). Rerun
  `python scripts/70_questions.py --exp E28` on the full data. It edits no chain-imported file, so it can
  run during a chain (a few minutes of CPU).
- Check: measures 1, 2 and 2b are unchanged to the printed digits; measure 3 has a slope for each of the
  23 pairs that have measure 1, with its mean slope, CI and sign-test p; F15 is unchanged.
- Note the result in decisions.md: does M1 agree with C1-LR that there is no clear convergence?

**Commit + push:** `Add 11.1 the M1 measure to the teammate-convergence test`.

### T04. RNN encoders: bidirectional LSTM and GRU (M7) (light)
**Why.** Feedback point 1. A lap is a sequence along the track. A recurrent network reads it in order and
carries a state, so it can link one corner to another far down the lap.
- Our CNN sees ~69 points (~350 m) before global pooling, so it can't do that.
- The Transformer can, but it scored lowest (0.899), and it was trained on capped data.
- So the RNN asks a real question: **does long-range context within a lap help?**

**Default until the TA answers:** both gated RNNs, LSTM and GRU, bidirectional, after a short strided
convolution. Measured today on machine A (8 threads; forward + backward + step on a batch of 256 × 10 ×
1024; Chrome was open, so treat these as ±30%):

| model | params | s per batch | ~min per 100k-lap epoch |
|---|---|---|---|
| CNN (M1) | 140,512 | 0.19 | 1.3 |
| BiLSTM, conv stem stride 4, h = 64 | 72,800 | 0.23 | 1.6 |
| BiGRU, conv stem stride 4, h = 64 | 60,256 | 0.37 | 2.5 |
| BiGRU, no stem (1024 steps), h = 64 | 48,832 | 1.21 | 8.0 |

- A plain RNN over all 1024 steps is about 6× slower, and its gradients have to travel 1024 steps.
- The stem still sees all 1024 points, through a learned kernel. That's unlike the 200-point grid, which
  averaged points away and cost the CNN 7 points (E23).

**Architecture** (`models.RNN`):
```
x (B, 10, 1024)
→ Conv1d(10, 32, k=9, stride=4, pad=4) + BatchNorm + ReLU      (B, 32, 256): one step ≈ 20 m
→ bidirectional LSTM or GRU, h units per direction, 1 layer    (B, 256, 2h)
→ concat(mean over steps, max over steps)                     (B, 4h)
→ Linear(4h, 64)                                              the 64-d embedding, as in every model
→ DriverHead                                                  masked softmax over the lap's teammates
```
- Options:
  - `cell ∈ {lstm, gru}`;
  - `hidden` (default 64);
  - `stem` (default 4; 1 = no stem);
  - `pool ∈ {meanmax, last}`. `last` concatenates the forward state at the end and the backward state at
    the start: the textbook RNN classifier, kept as the first attempt.
- Training: the B13 recipe unchanged, plus gradient-norm clipping at 1.0 for the RNN only. Add
  `train_supervised(..., clip=None)` with clipping off by default, so M1, M2 and M1b stay exactly as they
  are.
- Names: models `M7-LSTM` and `M7-GRU`; `--model lstm|gru` in `20_supervised.py`; experiment E04 (other
  architectures, the same T1 scored laps); variant `all`.

**Steps.**
1. Add the class, `--model lstm|gru`, and `--hidden --stem --pool`.
2. `--quick` for both, checking the shapes with stem 1 and stem 4.
3. `--subset pilot` for both at seed 0. Appendix G has no reference, so record the numbers. Expect them
   within a few points of the CNN's pilot 0.924.
4. Cost row (params, s/epoch, ms/lap) as for M2/M1b.

**Done when.** Quick and pilot run for both; the test files pass; M1's `--quick` gives the same validation
accuracy as before the edit.

**Commit + push:** `Add 5.7 bidirectional LSTM and GRU encoders (M7)`.

**Explain:**
- the recurrence h_t = tanh(W x_t + U h_{t−1} + b), and backpropagation through time;
- vanishing and exploding gradients, and why clipping helps;
- LSTM: the input, forget and output gates, and the cell state;
- GRU: the update and reset gates, one state, fewer parameters;
- bidirectional reading;
- what the stem does.

### T05. RNN tuning on fold 0 (chain, ~3 h)
- Use fold 0's validation circuits only (AGENTS rule 9).
- Grid, for each cell: lr ∈ {1e-3, 2e-3} × hidden ∈ {64, 128}. That's 8 runs.
- Then two single checks at each cell's best setting:
  - `--pool last` (the first attempt);
  - `--stem 1`, for the better cell only (about 1 h).
- **Rule:** the best fold-0 validation accuracy wins. Within 0.005 (the validation noise), the cheaper
  setting wins. The better of LSTM and GRU on fold-0 validation becomes the "main RNN", which gets seeds
  1 and 2 in T25.
- Record the table (cell, lr, hidden, pool, stem, best val acc, best epoch, s/epoch, params) in decisions.md.

**Commit + push:** `Add 5.7 fold-0 tuning for the LSTM and GRU`.

### T06. LSTM and GRU on unseen circuits; the Transformer without its cap; T03b's CNN runs (chain, ~11 h)
**Why.** The RNN rows for feedback point 1. Also the fair version of M2:
- the mid-eval M2 trained on at most 25 laps per driver-session (59k laps in fold 0, against 97k for the
  CNN), to fit the compute;
- this run tells us whether the cap, rather than the architecture, cost it its 3 points.

**Chain** (each line `--folds 0-4 --seed 0 --resume`):
1. E04 `M7-LSTM` at its T05 settings;
2. E04 `M7-GRU` at its T05 settings;
3. E04 `M2`, variant `all_uncapped` (no `cap_laps`, lr 2.5e-4 as tuned on 29 Oct). Time one epoch first;
   ~260 s is expected.
4. E07 M1 `all_pace` and E08 M1 `all_zf` (T03b steps 2–3, E03's recipe).
5. Then `copy_split` E05 (`R_clean_air`) and E06 (`Q`) for **every** E04 row: M1b and the capped M2 as
   well as the three new ones. Today E05.md and E06.md show only E03's M1, because `20_supervised.py`
   copies from E03 alone; E04's own summary rows already carry the `R_clean_air` and `Q` splits.
- Steps 1–3 run in `runs/chain_t05_t06.sh` (started 9 Nov night). Step 4 needs T03b's code, which edits
  chain-imported files, so it goes in the next chain, together with step 5's code change.

**Commits, one per experiment, pushing after each:**
- `Add 5.7 LSTM and GRU on unseen circuits (E04 M7)`;
- `Rerun 5.4 the patch Transformer without the 25-lap cap`;
- T03b's last commit, with V4 and Table 2 rebuilt.

**Done when.**
- All three have 5 folds in `summary.csv`, with E05/E06 rows and cost rows.
- Table 1 shows them (`60_tables.py`).
- decisions.md has the numbers and one line on what they say.

### T07. The "right type of Transformer" (light; a chain only if a new model is built)
**Why.** Feedback 3b.
- **What M2 is:** an encoder-only Transformer (BERT/ViT style). The lap becomes 64 patch tokens of 16
  points × 10 channels with a linear patch embedding. It has learned position embeddings, 3 pre-norm
  layers, 4 heads, full (unmasked) self-attention over the lap, and mean pooling.
- **Why we think it's the right family for classifying a whole lap:** a decoder exists to generate
  outputs, and a causal mask exists to stop a model seeing the future. We generate nothing, and the whole
  lap is known.

**Steps.**
1. Write the slide-ready explanation above, with a diagram of patches → tokens → attention → pooling. It
   goes into T28.
2. **If the TA names another type:**
   - implement it as `M2b` (`--model <name>`) with the same head and recipe;
   - tune lr ∈ {2.5e-4, 5e-4} on fold-0 validation;
   - run 5 folds at seed 0, uncapped if an epoch takes ≤ 6 min, otherwise capped, and say so.
3. **If he says ours is fine,** write that in decisions.md and mark the item done.
4. **If there's no answer by the time T21 is done,** don't build anything speculative. The likeliest
   alternative, PatchTST's channel-independent patches, runs each of the 10 channels through the encoder
   separately: ~10× M2's cost, ~8–10 h for 5 folds. Present the explanation slide instead.

**Commit + push** (only if M2b is built): `Add 5.8 <type> Transformer (M2b) on unseen circuits`.

### T08. Lap weather table, wet-clean laps, the condition label (light)
**Why.** Feedback point 3 needs a condition label for every lap that's known at test time. The tyre
compound is in the timing data, and the weather comes from the weather feed. Both are available while the
lap is driven, and neither uses the driver label.

**Steps** (`f1style/wet.py`; no change to `laps.csv.gz` or §3.3):
1. `lap_weather(laps)`, using `_wx.pkl`. Weather comes about once a minute, so if no sample falls inside
   the lap, use the nearest earlier one. Per lap:
   - `rain`: any `Rainfall` sample in [t_start, t_end];
   - `track_temp`, `air_temp`, `humidity`, `wind`: the means over the same window;
   - a session with no weather gets NaN.
2. `wet_flags` and `wet_clean`, as PLAN P11.4: the §3.3 filters re-derived from the raw pkl laps, with
   `best` taken per tyre class within the session (slicks; inters and wets). Also `push_k_wet`, the
   chronological rank of a lap among the driver's wet-clean laps in the session (the same-lap key for wet
   Q laps).
3. `condition(laps)`: `wet` if the compound is INTERMEDIATE or WET, else `dry`. A slick-tyre lap with
   rainfall stays `dry` for routing, because the car is on dry tyres. Count those laps and report them.
   Record the rule in decisions.md (TA question 4).
4. Temperature strata, for T10: each session's median track temperature, and tertile edges over all
   2018–25 sessions (label-free). Write the edges in decisions.md.
5. Write `data/processed/lap_weather.csv.gz` and `data/processed/wet_laps.csv.gz` (`lap_uid, wet_clean,
   condition, tyre_class, push_k_wet`).
6. Zone windows and the 10 zone features (B4b) for the wet-clean laps that aren't clean (P11.4). Today
   `zone_features.csv.gz` covers the 151,100 clean laps only, while `X_lap.npy` and the lap features
   already cover every relaxed lap. Use each session's existing zone set, and write
   `data/processed/zone_features_wet.csv.gz`. T23's style part needs them (HUL at Silverstone 2025 has no
   clean wet lap at all).

**Checks** (in the commit body and decisions.md):
- wet relaxed laps = 9,705 (measured today: R 6,709, Q 2,418, S 578);
- wet-clean laps fall between 2,593 (today's clean wet laps) and 9,705;
- 2019 German GP R, Canada 2024 R and Silverstone 2025 R each go from 0 clean wet laps to > 100;
- the share of inter/wet laps with `rain` = True, and of slick laps with `rain` = True;
- the number of sessions with no weather.

**Commit + push:** `Add 11.4 lap weather, wet-clean laps and the condition label`.

**Explain:** why the 107% rule against a slick best lap throws away the rain; why the label is known at test
time and isn't leakage.

### T09. Weather-stratified classifiers, routed by the known condition (E30) (light + chain, ~4 h)
**Why.** Feedback point 3: train classifiers separately per condition, and at test time send each lap to
the classifier of its condition, which is known. This also answers Q9 (is style more or less distinctive
in the rain?). It replaces the analysis part of PLAN P11.4.

**How much wet data there is** (measured today on relaxed wet laps; wet-clean will be a little fewer):
9,705 laps in 35 sessions. Per T1 fold, there are:
- 3.7k–6.8k wet R+S training laps (13–20 sessions);
- 167–1,103 validation laps (1–4 sessions);
- 8–46 test pair-seasons with ≥ 10 wet laps per driver.

That's enough for a model fine-tuned from the dry one, but thin for one trained from scratch, so both are
run.

**Setup.** Everything else is as in T1: the same folds, the same masked head, the same evaluator.
- **Training pools** per fold, at the train groups only:
  - `dry` = clean laps with condition dry;
  - `wet` = wet-clean laps with condition wet.
- **Centring** is per (session, condition): the mean trace and the feature means over that condition's
  clean or wet-clean laps. It uses no labels, and a fully dry session is centred exactly as before. Add
  `centring="condition"` to `LapData`, using `group_means` on a session + condition key. Edit
  `data_torch.py` only when no chain is running.
- **Scored laps:** the T1 scored set, split by condition:
  - `R_dry` and `Q_dry`: clean dry laps;
  - `R_wet` and `Q_wet`: wet-clean wet laps at the test groups whose pair-season is scorable.
  - Eligibility: ≥ 20 laps per driver for dry, ≥ 10 for wet (P11.4). Wet Q pairs use `push_k_wet`.
  - Check how `summarise_exp` groups by `split` (`R_clean_air` already works that way), and pass the E30
    lap view through a small wrapper. Don't change `join_laps` for the other experiments.
- **Arms** (model × variant):

  | variant | trained on | scored on | C2 | M1 |
  |---|---|---|---|---|
  | `pooled` | dry and wet together | every lap | yes | yes |
  | `dry` | dry only | dry and wet laps (on wet laps this is the original E30 question) | yes | yes |
  | `wet` | wet only, from scratch | wet laps | yes | yes |
  | `wet_ft` | the `dry` model, then fine-tuned on wet laps | wet laps | W starts from the dry W, with penalty λ‖W − W_dry‖² | lr 5e-4, ≤ 10 epochs, early stopping on the fold's wet validation laps |
  | `dry_small` | dry, subsampled to the wet pool's size per fold (seed 0) | dry laps | yes | yes |
  | `routed` | `dry` on dry laps, the chosen wet arm on wet laps | every lap | combines the two files | combines the two files |

  - `routed` uses whichever of `wet` / `wet_ft` is better on **fold-0 wet validation** laps, never on test.
  - C2's λ, and wet_ft's λ ∈ {1e-4, 1e-3, 1e-2, 1e-1}, are chosen on fold-0 validation (§3.8).
  - Score C1-LR `dry` on wet laps too. There's no wet C1, since no pair has 100 wet training laps.
- **Report** (`results/tables/E30.md`), in this order:
  1. On wet laps: does a wet classifier (`wet` or `wet_ft`) beat `pooled`? Give the paired difference with
     a circuit bootstrap CI.
  2. On dry laps: does `dry` beat `pooled`?
  3. Over all laps: `routed` against `pooled`. This is the professor's design against "ignore the
     weather".
  4. Q9: wet laps scored by the wet specialist, against dry laps scored by `dry_small` (the same training
     size), per pair-season and in the mean. Add the per-session table for the 35 wet sessions, and
     E28's distance (measure 2), wet against dry, as in P11.4.
  - Metrics: balanced accuracy, macro-F1, same-lap pairs, circuit bootstrap CIs. Also coverage: how many
    test drivers have no wet training laps. Their C2-`wet` scores are ties, which is why fine-tuning
    exists.

**Steps.**
1. Code in `scripts/72_wet.py --exp E30` with `--quick` and `--subset pilot`. The pilot has few wet
   sessions, so only check that it runs and that the counts are right.
   **Commit + push:** `Add 11.4 weather-stratified classifiers (code and pilot)`.
2. Chain (`runs/chain_t09.sh`): M1 `pooled` and `dry` (~1 h each, like E03); `wet`, `wet_ft` and
   `dry_small` (minutes each); C2 (minutes).
3. **Commit + push:** `Add 11.4 weather-stratified classifiers routed by condition (E30)`.
4. Figure F23: a dot plot by condition (dry / wet) and arm. The routing *diagram* (lap → condition known
   from tyres and weather → dry or wet classifier) is drawn for the deck in T28.

**Done when.**
- Every arm has 5 folds in `summary.csv` for C2 and M1.
- E30.md answers questions 1–4 with CIs.
- decisions.md has the chosen λ values and the chosen wet arm.

**Explain:** what stratifying (one model per condition) buys and costs: data per model against fit to the
condition. Fine-tuning as a prior towards the dry model. Why routing on a known covariate is legitimate.

### T10. Track-temperature strata for dry laps (E31) (chain, ~2 h)
- Feedback point 3 said "per condition (rain etc.)". Rain is T09; track temperature is the other
  condition that changes how a car behaves and is known at test time. Drop T10 only if the TA says rain
  alone was meant.
- Dry laps only. The strata are the session-median track-temperature tertiles from T08.
- Arms:
  - `dry` (from E30);
  - `temp_routed`: three M1 specialists, each fine-tuned from `dry` on its stratum (lr 5e-4, early
    stopping on that stratum's validation laps);
  - C2 the same way.
- Report on dry test laps, per stratum and overall.

**Commit + push:** `Add 11.6 track-temperature strata for dry laps (E31)`.

### T11. Q2: unseen circuit and future season (E16) (light + chain, ~1.5 h)
- Spec: PLAN P8.1, unchanged: C2 and M1, train 2018–23, test 2024–25 at the T1 test groups.
- Add macro-F1 (automatic after T02).
- Optionally add the main RNN (chosen on fold-0 validation in T05) if the laptop is idle.

**Commit + push:** `Add 8.1 unseen-circuit plus future-season evaluation`.

### T12. Q3: first-time pairings (E17), pair transfer (E18), stayers (E19) (light + chain, ~6 h)
- Spec: PLAN P8.2, unchanged. E17's M1 trains on seasons < s for every season in `splits/t3.json`, in
  both input variants, for E epochs (the median best epoch of E03's folds at seed 0).
- Add macro-F1 per pairing (`pair_table`, after T02).
- Code first (`scripts/40_q3.py`, `--quick`, pilot), then commit + push, then the M1 chain.

**Commits + push:** `Add 8.2 Q3 code (first-time pairings, pair transfer, stayers)`, then `Add 8.2 Q3
first-time pairing test, pair-transfer baseline and stayer control`.

### T13. The 2026 lap table, the 2026 reset (E25), and VER–HAD (light + chain, ~2.5 h)
1. **P1.5 step 3:** `02_build_dataset.py --season 2026` writes `laps_2026.csv.gz`, `X_lap_2026.npy` and
   `session_means_2026.npz`, never mixed with the 2018–25 files.
   - Checks: ≈ 780 clean laps per race; every 2026 team maps in `LINEAGE`.
   - **Commit + push:** `Add 1.5 2026 season lap table`.
2. **E25:** spec PLAN P8.3, unchanged.
   - **Commit + push:** `Add 8.3 regulation-reset test on the 2026 season`.
3. **VER–HAD and the other 2026 pairs, for T03:**
   - C0 (all three pace variants) and C1-LR **within 2026**, leave-one-circuit-out over the 2026
     circuits, for pairs with ≥ 100 training laps. That gives the professor's example pair a lap-time
     number.
   - Add a "2026, within-season" block to `E01_pace.md` and the pair to F22. Say clearly that this split
     differs from T1's.
   - **Commit + push:** `Add the 2026 pairs to the pace-baseline breakdown`.

### T14. Q5: masked-reconstruction pretraining (E11) (chain, ~5 h)
- Spec: PLAN P7.1, unchanged.
- Run fold 0 first, check the reconstruction loss falls, then folds 1–4.

**Commit + push:** `Add 7.1 masked-reconstruction pretraining, probe and fine-tuning`.

### T15. Q5: learning curves (E12) (chain, ~7 h)
- Spec: PLAN P7.2, unchanged: k ∈ {10, 25, 50, 100, 200, all} laps per driver-season, for C2, C2 + zones,
  M1, the M4 probe and M4 fine-tuned.
- The main RNN is an optional extra curve, only if the laptop would otherwise be idle.
- Write the crossing point, or its absence, in the E12 notes.

**Commit + push:** `Add 7.2 learning curves for both branches with and without pretraining`.

### T16. Q4: integrated gradients and track maps (E20) (chain, ~2–3 h)
- Spec: PLAN P9.1, unchanged.
- It needs each fold's E03 seed-0 checkpoint (`runs/E03/model_cnn_all_f{k}_s0.pt`). Those are on machine
  B, if they were kept. Either run T16 there, or copy the 5 files here.
- If they're gone: retrain E03 at seed 0 with checkpoints (~1 h), check that each fold's validation
  accuracy is within 0.005 of E03's, and note in decisions.md that IG uses a retrained model. Runs aren't
  bit-identical across reboots.

**Commit + push:** `Add 9.1 integrated gradients and zone-level attribution maps`.

### T17. Q4: single-zone accuracy, readable differences, agreement; the zone-feature figure (light)
1. E21, E22 and F3: spec PLAN P9.2 and P9.3, unchanged.
2. **F24, the zone-feature figure** (the braking-zone features missing from the mid-eval slides):
   - one real braking window (speed, throttle, brake, −300 m to +195 m around the apex);
   - each of the 10 Appendix C2 features drawn where it's measured (`brake_onset_m`, `brake_len_s`,
     `decel_mean`, `decel_peak`, `v_apex`, `thr_on_m`, `thr_full_m`, `coast_m`, `downshift_rpm`,
     `gear_min`);
   - one readable E21 difference underneath (e.g. "LEC starts braking 16.8 ± 2.4 m later than SAI into
     T1").

**Commits + push:** `Add 9.2 single-corner accuracy and readable per-pair differences`, then `Add 9.3
agreement between learned and hand-built corner importance`.

### T18. Q8: consistency and the per-lap risk index (E29) (light)
- Spec: PLAN P11.2.
- One change: the track-limit validation uses T01's race-control messages for **every** session, not a new
  fetch of the 2022–25 Q sessions.

**Commit + push:** `Add 11.2 consistency, pace and a per-lap risk index`.

### T19. Q6: style drift (E27) (light)
- Spec: PLAN P11.3, unchanged. Part (c)'s M5 view only if T22 runs.

**Commit + push:** `Add 11.3 style drift within seasons and across years`.

### T20. Q5: DTW nearest-neighbour probe (E15) (light, ~2 h of CPU)
- Spec: PLAN P4.5, unchanged. Pilot reference: 0.572, falling to 0.549.

**Commit + push:** `Add 4.5 Euclidean and DTW nearest-neighbour baselines with window sweep`.

### T21. Q5: the five-axis comparison (light)
1. **E24 cost table:** params, s/epoch, total training time and ms/lap for every model, the RNNs and the
   uncapped M2 included.
2. **One summary table, "classical or modern?":**
   - accuracy (T1, with F1);
   - data efficiency (E12's crossing point);
   - interpretability (E20–E22);
   - transfer (E16, E17, E25);
   - weather robustness (E30);
   - cost (E24).
   - One line per axis says which branch wins, and by how much.
3. **The hypothesis scorecard,** `results/tables/hypotheses.md`: one row for each hypothesis in
   `research_questions.pdf` (H1, H1′, H2, H3, H3′, H4, H5) and each PLAN §3.9 target, with the threshold
   as written on 8 Oct, the measured number with its CI, the verdict (met, partly, not met, not run) and
   the source row. Q6–Q9 rows give the sign-test p that §3.9 asks for. A cut experiment gets "not run",
   never a blank. It feeds the report's results section and a deck slide.
4. Every number comes from `summary.csv` or a results table (AGENTS rule 11).

**Commit + push:** `Add 5.9 the five-axis comparison of the two branches`.

### Cut line
T22–T24 are done only if T00–T21 are done by Thu 19 Nov. Otherwise they're cut in this order: T24, T22,
T23. The mid-eval deck promised to cut the triplet embedding first, then the wet case studies. Every cut
goes in decisions.md, and in the report's limitations.

### T22. Triplet style embedding (E13) (chain, ~3 h)
- Spec: PLAN P7.3, unchanged.

**Commit + push:** `Add 7.3 triplet style embedding with teammate hard negatives`.

### T23. Wet-race case studies (light)
- Spec: PLAN P11.5, now built on T08's wet-clean laps, E30's models, E29's risk parts and E20's track maps.

**Commit + push:** `Add 11.5 wet-race case studies`.

### T24. Team-ID CNN (E10 step 2) (chain, ~1.5 h)
- Spec: PLAN P5.5 step 2. Write its files under their own experiment ID (E10b), so `summarise_nway` keeps
  reading E10 as driver heads only (decisions 28 Oct).

**Commit + push:** `Add 5.5 team-ID CNN for the car-confound test`.

### T25. Final seeds and the results tag (chain, ~8 h)
- Spec: PLAN P10.1, with this list of seeds {1, 2}:
  - the main RNN (E04, from T05);
  - E07 `stb` (E07 `all` is E03, which already has 3 seeds). Already queued in `runs/chain_t05_t06.sh`;
    check its rows are there before rerunning;
  - E11 probe and fine-tune;
  - E17 M1, both variants;
  - E30 M1 `pooled`, `dry` and the chosen wet arm, if time allows.
- From a clean, pushed tree. Then tag and push the tag: `git tag v1.0-results && git push origin v1.0-results`.

**Commit + push:** `Run 10.1 final seeds for the never-cut deep experiments`.

### T26. Final tables and figures (light)
- Spec: PLAN P10.2. Every figure F1–F24 and every table is rebuilt from `results/` only, including the new
  F22 (pace), F23 (weather) and F24 (zone features).
- The slide versions too, from `docs/VISUALS.md` §2: V7 (the trap), V8 (track maps), V9 (only if T22
  ran), V10 (Q3 and 2026), V11 (drift and convergence), V12 (risk), V13 (the rain, only if T23 ran), V14
  (learning curves). Rebuild the mid-eval V3, V4 and V6 with the new rows: the RNNs, the uncapped M2,
  the F1 column and T03b's filled cells.

**Commit + push:** `Add 10.2 final tables and figures`.

### T27. Final report (light, 2–3 days of writing)
- Spec: PLAN P10.3 and §9.2. Start from `report/midterm/report.md`, which was written in the final
  report's section order for this purpose. Add:
  - the hypothesis scorecard (T21) in the results section;
  - the RNN;
  - balanced accuracy and F1 side by side;
  - the pace-baseline breakdown (why 52%, and where lap time works);
  - the weather-stratified design.
- Every number has its source table in a `.tex` comment.
- Short, concrete justifications (the SMAI working agreement). Keep the first attempts that didn't work:
  the 200-point grid, pair-classifier transfer, the RNN's `last` pooling, the capped Transformer.
- Build the PDF, then open it (`xdg-open <abs path>.pdf`).

**Commit + push:** `Add 10.3 final report`.

### T28. The final deck, built to explain itself (light, 2 days)
**Why.** At the mid-eval we needed a whiteboard. This deck carries its own explanations. The professor
and the TA both follow F1, so F1 examples (VER–TSU, LEC–SAI at Montréal) can do the explaining.

**Rules for every slide:**
- The title is the finding, as a sentence.
- One figure or diagram, and at most three short lines of text.
- Speaker notes carry the script and the likely questions with short answers.
- Every number comes from `summary.csv` / `tables.md`.

**Slides that have to exist, each with its own diagram:**
1. **What a same-lap pair is.** LEC's lap 51 and SAI's lap 51 at Montréal 2023 go into the model. It
   gives s(LEC lap) and s(SAI lap), and the pair is right if s(LEC lap) > s(SAI lap). In qualifying the
   key is the k-th clean lap (`push_k`). It's a two-way forced choice under the same conditions, which is
   why it scores higher than a single lap.
2. **Balanced accuracy and F1.** A 2×2 table for one pair with both formulas, and the C0 example (0.520
   against 0.501).
3. **Why lap time alone gets 52%, and where it works.** F22; one race's lap times drifting with fuel and
   tyres, against the 0.1–0.4 s teammate gap; VER–TSU 2025 (and VER–HAD 2026 from T13).
4. **Session centring,** before and after (`midterm_deck/figs/centring_slide.png`).
5. **The braking-zone features:** F24 plus one readable difference from E21.
6. **The models, one diagram each:**
   - the CNN's receptive field (~350 m);
   - the LSTM/GRU unrolled along the lap, with its gates;
   - the Transformer's patches → attention → pooling, with "encoder-only, and why" (T07);
   - the shared masked head.
7. **Weather routing:** lap → condition known from tyres and weather → dry or wet classifier, then
   E30's result.
8. **Folds by circuit** (the mid-eval diagram, reused).
9. **Results:** T1 table with F1; controls; RNN against CNN against Transformer; Q2, Q3, Q4 (track maps),
   Q5 (the five axes), Q6–Q9. The figures are T26's V-versions, on the slides `docs/VISUALS.md` §2 assigns.
10. **What we predicted on 8 Oct, and what we found:** T21's hypothesis scorecard, one line per
    hypothesis.

**Backup slides:**
- one per method's theory (LR, LDA, SVM, RF, PCA, CNN, LSTM, GRU, attention, IG, the bootstrap, the
  permutation test);
- one per likely question from the mid-eval.

**Build.**
- Use the mid-eval tooling (`../midterm_deck/deck.js`, pptxgenjs), copied to `../final_deck/`.
- Render every slide to an image and check it: overflow, overlaps, legibility at projector size.
- Export the PDF and open it.
- Length as the TA says (question 5; default 15–16 slides, ~14 min).
- A video only if the TA asks for one (question 5): 6–8 min narrated over this deck, linked from the README
  (PLAN §9.4).

**The no-whiteboard test** (part of T30): each of us presents the other's half once using only the slides.
Every moment where one of us reached for a pen becomes a slide or a backup.

**Commit + push** (the PDF in `report/slides/`): `Add 10.4 final slides`.

### T29. TA review of both drafts (human, by Wed 25 Nov)
- Send the report and deck drafts to Sai Aditya, with any open questions.
- Write his feedback in decisions.md, then fix the drafts (commit + push after each fix).

### T30. Rehearsals and viva notes (human, 2–3 sessions)
- `docs/viva_notes.md` parts 2 and 3, extended with the new methods: LSTM/GRU equations, F1, the
  pace-baseline argument, weather routing and fine-tuning, the Transformer type.
- Both of us must be able to explain every slide. Ownership is gone, so there are no halves any more.
- At least two full timed run-throughs, plus the no-whiteboard test (T28).

### T31. Repo cleanup and the chat history (light)
- Spec: PLAN P10.5:
  - README with the results summary, the reproduction steps and the AI-usage paragraph;
  - `claude_code_chat_history.md` exported the A1 way;
  - delete `docs/NEEL_SETUP.md`;
  - a fresh clone plus `--quick` for every script, on the laptop that didn't run the chains;
  - the `git log` trailer check returns nothing.

**Commit + push:** `Finalise README, reproduction steps and AI usage record`.

---

## 5. Compute

About **60 h of CPU** in all.

| item | what runs | estimate |
|---|---|---|
| T05 | 8–10 RNN runs on fold 0 | ~5 h (measured: LSTM h 64 13 min, h 128 ~35 min) |
| T06 | LSTM, GRU and uncapped M2, 5 folds each; CNN + pace and CNN + zones | ~11 h |
| T07 | M2b, only if built | ~5 h |
| T09 | M1 pooled and dry, plus the small arms | ~3–4 h |
| T10 | 3 temperature specialists | ~2 h |
| T11 | E16 M1 | ~1 h |
| T12 | E17 M1, 4 T3 seasons × 2 variants, 4 epochs each | ~1 h (re-estimated 11 Nov: 2.4 full-data passes per epoch) |
| T13 | E25 M1 × 2 variants | ~2 h |
| T14 | E11 pretraining, probe and fine-tuning | ~5 h |
| T15 | E12 curves | ~7 h |
| T16 | IG over ~126k laps (+1 h if E03 is retrained) | ~2–3 h |
| T25 | final seeds | ~8 h |

- On one laptop, that means it runs something almost every night and most days. Start the next chain the
  moment one ends, and write the next item's code while a chain runs (§0, step 2).
- Any laptop can run any chain. If Neel's laptop is free, give it whole chains, e.g. T14 + T15 or T12,
  and push the results from there.
