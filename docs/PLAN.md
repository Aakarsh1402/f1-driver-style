# Implementation plan: "Telling Drivers Apart from F1 Telemetry"

Aakarsh Mishra (2024111007) · Neel Rajesh (2024102007) · SMAI Monsoon 2026

**Version 2, Wed 7 Oct 2026; dates and scope updated Thu 8 Oct after the TA email; four added questions (Q6–Q9, phase P11) on Wed 14 Oct; calendar moved to the 2–4 Nov mid-eval on Tue 20 Oct.** Version 1 (25 Sep) is kept next to this file as
`IMPLEMENTATION_PLAN_v1_2026-09-25.md`. For v2, every step up to and including the first models was
re-run end to end on real data, following this document literally (§2.2). The Appendix B code was
then executed exactly as printed here (Appendix G). The fixes those runs produced are listed in §0.3.

> **From Mon 9 Nov 2026 (after the mid-eval): the remaining work is the ordered list in
> `docs/TODO.md`.** It replaces the calendar (§5), the A/N ownership of cards (§4.3, §6) and the commit
> pacing (§4.1 item 4). §3, §4 and the appendices still hold, and the §6 cards remain the spec that
> TODO items point to. The mid-eval feedback is in `docs/decisions.md` (entry of 9 Nov).

This plan builds on `smai_project_proposal.pdf` and `feasibility_research.md`. Every number marked
**(measured)** was run on Aakarsh's laptop (Intel Core Ultra 9 185H, 22 threads, 30 GB RAM, no
NVIDIA GPU). The scripts are in `~/ff1_pilot_research/feasibility_2026-09-25/` (v1) and
`~/ff1_pilot_research/verify_2026-10-07/` (v2).

---

## 0. How to use this document

### 0.1 Humans
Read §1–§3 once. Then work week by week from the calendar (§5). Each week lists its to-dos (the
task cards in §6, per person) and an **Understand** list: the theory and the code behind that week's
cards. Before the mid-eval and before the final, each of you must be able to explain the other's
half (§9.5). Working through the weekly lists is how you get there.

The code is written by coding agents (Claude Code) working from the task cards (§0.2). Each of you
owns your cards: you start the agent, read its diff, run the "Done when" checks, and the commit goes
out under **your** name from **your** laptop, never the agent's (§4.5).

### 0.2 Coding agents
1. Before touching code, read these:
   - §3, the fixed decisions (the contract);
   - §4, the repository and its conventions;
   - Appendix A, the agent rules (`AGENTS.md`, loaded through the committed `CLAUDE.md`);
   - Appendix B, the reference code.
2. Do **one task card at a time** (§6), in calendar order (§5). Every card has the same fields:
   - **Owner** and **Needs** (the cards that must be done first);
   - **Out** (files and functions it creates);
   - **Steps**;
   - **Done when** (acceptance checks; all of them must pass);
   - **Commit** (the commit subject).
3. **Port Appendix B, don't redesign it.** Every block there was executed exactly as printed
   (Appendix G). If a block is wrong, one person may fix it alone, but only once the fix is fully
   verified: show what the old code got wrong, rerun the pilot (Appendix G) and every full-data
   result the block feeds, and record the change, the checks and the numbers that moved in
   `docs/decisions.md`. If you can't verify it fully, write it up there for both of us to decide.
4. **Pilot subset first.** Every data or model script accepts `--subset pilot` (the 77 sessions
   already downloaded). Run it there before anything else, and match the numbers in **Appendix G**
   within the stated tolerance. A mismatch is a bug until proven otherwise. v1's checks found one
   that way: per-pair scores overwrote each other.
5. If the plan is ambiguous, don't guess. Pick the reading that changes the fewest decisions in §3,
   write it in `docs/decisions.md`, and say so in the commit body.

### 0.3 What changed from v1, and why
| # | v1 | v2 | Evidence |
|---|---|---|---|
| 1 | Calendar started 25 Sep | **Re-anchored to Wed 7 Oct**. Nothing had started yet: no repo, no new data. (The two mid-eval tracks first planned are replaced by the TA's dates, row 16) | §5 |
| 2 | Distance integrated from the first sample *inside* the lap | Channels **interpolated at the exact line crossings**, then trapezoid integration (B3) | Within-session lap-length spread 0.31% → 0.17%; apex position scatter **11.4 m → 7.6 m** (§2.2) |
| 3 | "About 31 circuits"; Sakhir Outer is its own circuit | **32 circuit keys, 31 fold groups**: Sakhir Outer is folded together with Sakhir | Most of the outer loop is Sakhir's track. A separate fold would leak "unseen" track into training |
| 4 | Validation = the 3 median-size training circuits | Validation for fold k = 3 circuits from fold k+1 (B14) | v1's rule made Melbourne, Singapore and Imola validation in 4 of 5 folds, so they never trained anything |
| 5 | Folds built from downloaded data | **Folds built from the manifest alone**, on day 1, and frozen (B14) | The same folds serve the pilot-subset mid-eval run and the final run |
| 6 | Lineage map partial; IDs undefined | Complete lineage map with short codes, and exact ID formats (§3.5) | Raw team names with spaces ("Haas F1 Team") leaked into the IDs |
| 7 | Metrics per fold; B6/B7 as pandas loops | Metrics **pooled over the 5 test folds**; vectorised evaluator; ties count ½; pair-seasons need ≥ 20 laps per driver; **every model is scored on the same lap set** | The evaluator matches the reference exactly on 5 synthetic cases and takes 10 s per summary. Per-pair models cover fewer laps than global ones |
| 8 | C2 L2 grid {1e-4, 1e-3, 1e-2} | {0, 1e-5, 1e-4, 1e-3} | The best value sat at the edge of the v1 grid |
| 9 | Zone windows cut per lap; the brake-onset rule was undefined | Windows cut from the driver's **continuous** telemetry; brake onset = the start of the last braking run before the apex (B4b) | 4.9% of windows cross the start/finish line. The obvious rule ("the braking run containing the apex") returns nothing, because drivers are off the brake at the apex |
| 10 | Q3 inputs unspecified for the CNN | Two input variants for both branches: full, and car-agnostic (speed/throttle/brake); fixed epoch count (§3.8) | Gear and RPM depend on the car, which is exactly what changes in Q3 |
| 11 | T2b used every consecutive season | T2b skips season pairs whose lap length changed by > 1% (layout change) | Barcelona 2023, Yas Marina 2021 and others |
| 12 | M1b InceptionTime, M3 zone-attention and the E14 augmentation study in scope | Briefly optional; see row 17 for what came back | 12 days were lost before the start |
| 13 | Expected 95 clean laps per Q session, ~250k relaxed laps, `X_lap` ≈ 2.5 GB | 73 per Q session, ~195k relaxed laps, `X_lap` ≈ 2.0 GB | Measured funnel |
| 14 | `pytest` | Plain assert scripts (`python tests/test_x.py`) | pytest isn't installed, and no extra dependency is needed |
| 15 | Two-class macro-F1 alongside balanced accuracy | Dropped | It's redundant with balanced accuracy per pair-season |
| 16 | Mid-eval 10 or 17 Oct; final assumed 14 Nov | **Mid-eval at the end of October, final in the first week of December** (TA email, 7 Oct). Calendar rebuilt (§5) | TA email |
| 17 | 2026 out of scope; M1b, M3 and E14 optional | With ~3 more weeks: **E25, the 2026 regulation reset**, added; M1b back in E04 (B11b); M3 (E26) and E14 optional (dropped by default since 20 Oct, row 19) | 2026 sessions load unchanged (§2.2 row 13); InceptionTime-lite costs ~83 s per 30k-lap epoch (row 14) |
| 18 | `research_questions.pdf` listed four questions "we could still add" | **Added as phase P11 (E27–E30):** style drift, teammate convergence, consistency and pace with a per-lap risk index, and wet weather with race case studies. E28 comes before the mid-eval, the rest after it | 25 pairs share ≥ 2 seasons (9 share ≥ 3); 35 sessions have ≥ 40 wet laps, but §3.3 keeps only 2,593 of the 9,705 wet relaxed laps (P11.4) |
| 19 | Mid-eval "end of October", numbers frozen Mon 26 Oct | **Mid-eval Mon 2 – Wed 4 Nov.** Freeze Thu 29 Oct; Fri 30 – Sat 31 for understanding; rehearsal Sun 1 Nov. The later weeks move one week; Gate 4 moves to Wed 18 Nov; the draft stays on Sun 22 Nov. A mid-eval report (P6.2) and figures (P6.4, `docs/VISUALS.md`) are added | Dates announced 20 Oct. A TA: the evals ask for results, findings and the theory of the methods, not code |

---

## 1. The project in one page

**Question.** Can we tell two F1 teammates apart from lap telemetry alone, on circuits the model has
never seen? And does a driver's signature follow them into a new car?

| | Question | How we test it |
|---|---|---|
| **Q1** | Same car, same session: who drove this lap? | Classify each lap as teammate A or B. Required controls: pace-only baseline, clean-air laps, race→quali transfer, no-gear/RPM ablation, car confound (N-way) |
| **Q2** | Does it work on unseen circuits, and on unseen seasons? | 5-fold split grouped by circuit; then unseen circuit **and** future season |
| **Q3** | Does style follow a driver to a new team? | Predict **first-time pairings** (e.g. HAM–LEC 2025) with a model trained only on earlier seasons, through the driver–teammate graph |

**Added on 14 Oct (phase P11).** These are numbered after Q4 ("where style lives") and Q5
("classical or modern") in `research_questions.pdf`.
- **Q6:** does a driver's style drift, within a season and across years?
- **Q7:** do long-term teammates become harder to tell apart?
- **Q8:** is the faster teammate also the more consistent one, and how much risk does each lap
  take?
- **Q9:** is style more or less distinctive in the rain, and what set the best wet drives apart?

**Two branches, same inputs, same splits, same evaluation code.**
- **Classical (30%).**
  - Hand-built lap and braking-zone features, with per-pair LR, LDA, RBF-SVM and RF, and one global
    teammate-masked logistic regression.
  - PCA "eigen-braking-zones".
  - 1-NN with Euclidean distance and with DTW.
- **Modern (70%).**
  - 1D-CNN and patch Transformer.
  - Self-supervised pretraining (masked reconstruction) with learning curves.
  - Triplet metric learning.
  - Integrated-gradients attribution.

**Deliverables** (TA email of 7 Oct; slots to be announced):
- The repo: code, results tables and figures.
- Mid-evaluation: **Mon 2 – Wed 4 Nov** (our slot TBA).
- Final report and presentation: **first week of December**, after the end-semester exams.
- Accepted projects skip the SMAI end-sem exam. Mentor TA: **Sai Aditya**.

### What changed from the proposal, and why
| Proposal | This plan | Why |
|---|---|---|
| 200-point grid per lap | **1024-point** grid on relative distance, aligned at the exact line crossings, plus **braking-zone windows** (100 points at 5 m) | 200 points means 16–35 m spacing, coarser than the raw data in slow corners |
| 6 channels including DRS | 5 channels: speed, throttle, brake, gear, RPM | DRS depends on the gap to the car ahead, which leaks traffic information |
| "Same car ⇒ whatever is learned is style" | "Car-controlled", with 5 mandatory controls | Setups, engine maps and team orders differ between teammates |
| SSL motivated by "unlabelled laps" | SSL motivated by sharing across circuits and by **data efficiency**, measured with learning curves | Every lap already has a driver label |
| Augmentations: distance warping, sector crops | No warping augmentations; DTW warping is studied as a probe | Warping erases *where* things happen, which is the signal (§2.1 row 11) |
| DTW+1-NN, "hard to beat" | Kept as a classical baseline, plus a warping-window sweep | Measured: warping *lowers* accuracy |
| Per-pair models | **One global model** with a softmax restricted to the lap's teammates, in **both** branches. Per-pair classical models stay as the classical accuracy reference | Pools data across pairs and makes Q3 possible through the teammate graph |
| Q3 by transferring pair classifiers | Q3 by predicting first-time pairings. Pair transfer is kept as the "first attempt" | Pair transfer is confounded by who the new teammate is (pilot: RUS 0.10) |
| "One-time 15–20 GB download" | ~2 GB compact store; 293 sessions left, about 10 h of paced fetching | Measured |
| 5 sessions per event | Race + Qualifying + Sprint (370 sessions) | Free-practice fuel loads and run plans are unknown |
| Colab T4 needed | **The CPU is enough** for every core experiment | Measured timings |
| Success = "clearly above chance" | Raised targets (§3.9) | The logistic-regression pilot already clears the old bar |

---

## 2. Feasibility evidence

### 2.1 Checks of 25 Sep (v1)
| # | Check | Result (measured) | Consequence |
|---|---|---|---|
| 1 | Older seasons load with telemetry | 2019 Q, 2020 Sakhir R, 2021 Sprint, 2022 R and 2025 Q all load. Car data every 240 ms (median), position every 220–300 ms, 11–13 API calls per session (22 when FastF1 falls back to its mirror) | Scope 2018–25 is fine |
| 2 | Known bad sessions | 2018 Australia R: car data, **no position data**. 2018 Monza R: **the load fails** (archive gap). 2020 Sakhir: **no corner metadata** | The downloader records a status per session. Braking zones come from the speed trace |
| 3 | Download size | 370 sessions; **77 already in the pilot**; **293 remain**: ≈3.5k calls, **~10 h at 350 calls/h** on one laptop | Split by season across both laptops |
| 4 | Circuits | 35 location strings, about 31 circuits after aliases | Superseded by §2.2 row 1: 32 circuit keys, 31 fold groups |
| 5 | Classical pilot (9 pairs, leave-one-circuit-out, per-pair LR, 12 lap aggregates) | Single lap **0.82**, same-lap pairs **0.90**. Lap time alone 0.53 / 0.61 | |
| 6 | Global masked LR vs per-pair LR (2023–24, folds 0–1, identical laps) | 0.83 / 0.92 and 0.81 / 0.91, against per-pair **0.85 / 0.93** | Report both: C1 is the classical accuracy reference; C2 is the like-for-like partner of the deep models and is needed for Q3 |
| 7 | CNN (139k params, masked softmax, 8 epochs, untuned) | Fold 0 **0.94 / 0.99**, fold 1 **0.92 / 0.99**; repeat runs 0.920–0.938 | Modern branch: +7–9 points over the best classical model. Deep results need 3 seeds |
| 8 | Is the CNN's edge style? (fold 0) | Clean air **0.94 / 0.99**. Speed+throttle+brake only: 0.79 / 0.92. Teammate-centred: 0.91 / 0.97. **Race-trained, scored on 2023 quali laps: 0.84** | It isn't traffic, and it survives in qualifying. Gear/RPM carry much of the signal, so the ablation is mandatory |
| 9 | CPU cost (8 threads, mains power) | CNN **18 s** per 30k-lap epoch; patch Transformer **62–68 s**; masked reconstruction **26 s**; integrated gradients **49 ms per lap** | Everything runs overnight on the CPU |
| 10 | Transformer (fold 0, untuned) | **0.89 / 0.96** | "CNN vs Transformer" is a real comparison |
| 11 | DTW probe: 1-NN on speed, same circuit 2023→2024, 157 pair-circuits | Euclidean **0.572**; ±25 m 0.567; ±50 m 0.563; ±125 m 0.548; ±250 m 0.549 | Warping hurts: the signal is *where* things happen |
| 12 | Braking zones from minima of the session-mean speed | **6–12 per circuit (mean 8)** on the 22 circuits of 2023 | Braking zones are the corner unit |
| 13 | Q3 sample size (2018–25 lineups) | 26 genuine moves. 66 first-time pairings 2019–25, **16 predictable** (linked in the earlier teammate graph), **12 involve a mover** | n ≈ 16: report per pairing, use a sign-flip test |
| 14 | Disk | 22 GB free; the project needs ~5 GB | |

### 2.2 Checks of 7 Oct (v2): the plan followed literally
| # | Check | Result (measured) | Consequence (see §0.3) |
|---|---|---|---|
| 1 | P1.1 on the real schedules (8 calls) | **370 sessions**: 2018 42, 2019 42, 2020 34, 2021 47, 2022 47, 2023 50, 2024 54, 2025 54. FastF1 3.8.3 names the 2021 sprints "Sprint", like 2022–25. 35 location strings | The session-name rule holds for all years. 32 circuit keys, 31 fold groups |
| 2 | B1 run unchanged on the two awkward cases | 2018 R01: `ok`, car-only (`has_pos=False`, `has_corners=False`), 14 calls, 15 s. 2021 Sprint (Silverstone): `ok`, 12 calls, 149 s | B1 stands. The archive is still reachable |
| 3 | P2.1 on the 77 pilot sessions | 1.7 s per race on battery; 30 s for all 77 sessions on mains. **Race funnel:** raw 60,020 → pit 55,908 → status 51,601 → lap 1/no time 51,054 → inaccurate 51,019 → deleted 51,019 → slow 45,708 → samples/length 45,547 (**843 clean per race**). **Quali:** 7,686 → 1,683 (**73 per session**). Relaxed: 941 per race, 141 per Q. No NaN | Expected counts updated. Full build ≈ 3–5 min |
| 4 | Lap alignment | Within-session lap-length CV: 0.31% (v1 B3) vs **0.17%** (line-crossing interpolation). Apex position scatter: **11.4 m vs 7.6 m** (median over zones, 54 races) | B3 replaced |
| 5 | T1 folds from the manifest (B14) | Race-type laps per fold within **±1.6%**; each fold group is validation exactly once. v1 rule: Sakhir Outer and Sakhir in different folds; Melbourne, Singapore and Imola validation in 4 of 5 folds | B14 replaces v1's split rule |
| 6 | Lineups on the pilot subset (B10) | 768 team-sessions, 35 pair-seasons. Substitutes (BEA 2024, DOO 2024) are correctly not scored. Raw team names with spaces were leaking into IDs | Complete lineage map, exact IDs |
| 7 | Evaluator (B6) | Vectorised = reference on perfect, flipped, random, weak and tied scores. **10 s** per full summary (1000 bootstrap + 1000 permutations, 45k laps) | B6/B7 replaced |
| 8 | E01/E02 on the pilot subset, manifest folds, all 5 folds pooled | Single lap / same-lap pairs: **C1-LR 0.851 / 0.926**, LDA 0.857 / 0.932, SVM 0.838 / 0.913, RF 0.836 / 0.910, **C2 0.834 / 0.923**, **C0 0.530 / 0.592**. Clean air: −1 point. Quali: C1-LR 0.770 / 0.848, C2 0.764 / 0.818. Every model scores the same 44,967 laps. Runtime 61 s | Reproduces v1. Appendix G holds the final expected numbers |
| 9 | C2 penalty on fold-0 validation | v1 grid: 1e-4 0.815, 1e-3 0.804, 1e-2 0.790, so the best value sat at the edge. v2 grid: 0 0.822, **1e-5 0.822**, 1e-4 0.815, 1e-3 0.804 | Grid extended downward |
| 10 | E03 CNN with early stopping on validation circuits (pilot subset, B13 as printed, 5 folds) | **0.924 / 0.990** (Q 0.841 / 0.909; clean air 0.918 / 0.990), same 44,967 laps as the classical models. Best epoch 1–5; ~22 s per epoch for ~30k laps on mains. On **battery** (power-saver profile, CPU ~1.5 GHz) an epoch took ~42 s for 25k laps, ~3× slower than v1's mains-power timing. Building a batch of 256 from the float16 array takes 30 ms whether it's memory-mapped or in RAM | Reproduces v1 (0.92–0.94 / 0.99). Run long jobs on mains power with the performance profile (§3.10) |
| 11 | Zone windows (B4b) on 5 races | 31,162 windows; **4.9% cross the line**; braking starts 130–185 m before the apex. Within-driver scatter of brake onset: **median 15.5 m** (IQR 10.7–27.3) | v1's "8–14 m" check corrected |
| 12 | State on 7 Oct | No repo, no new data. The 77 pilot sessions are intact (619 MB). 22 GB free | Start from P0 today |
| 13 | The 2026 season (for E25), checked 7 Oct | Schedule: 23 events, 52 R/Q/S sessions; 37 done by 7 Oct, ~46 by 15 Nov. 2026 R01 and the first sprint fetched with B1 unchanged (13 and 12 calls). Same channels, 0.24 s median interval. `build_session` gives 778 clean laps for the race, with no NaN. New team names: Audi, Cadillac; new locations: Madrid, Kuala Lumpur | E25 is feasible. `LINEAGE` extended (Audi → SAU, Cadillac → CAD) |
| 14 | InceptionTime-lite (B11b) | 254,528 parameters with 50 driver rows. 705 ms per batch of 256, against the CNN's 171 ms: ~83 s vs ~20 s per 30k-lap epoch on mains | M1b back in E04, about 4 h for 5 folds |

### 2.3 Verdict
- **Everything in this plan runs on laptop CPUs** in the time left, if the download starts this week, so
  that Gate 1 (Sun 11 Oct) holds.
- The main risk is still "**is it really style?**". That's why the controls are first-class
  experiments.
- On accuracy the modern branch wins clearly (+7–9 points), so the other axes carry the
  comparison: data efficiency, interpretability, cost and transfer.
- **Lessons from v1 and v2:**
  - per-pair scores can overwrite each other;
  - alignment errors can hide in "reasonable" code;
  - plausible-looking definitions can return nothing (the brake onset).

  So every model is scored by one evaluator, on one common lap set, and checked against Appendix G.

---

## 3. Fixed decisions (the contract)

Change these only through `docs/decisions.md`: date, what, why, who agreed.

### 3.1 Data scope and circuit keys
- **Seasons** 2018–2025 for every benchmark (T1–T4). **2026** is used only by E25 and by the
  descriptive case studies of P11.5, in separate files (P1.5), so nothing from 2026 can enter T1–T4.
- **Sessions** are the FastF1 sessions named `Race`, `Qualifying` and `Sprint`, coded **R**, **Q**
  and **S**.
- Out of scope:
  - free practice;
  - the sprint shootout (`Sprint Shootout` 2023, `Sprint Qualifying` 2024–26).
- **Manifest:** 370 rows. 2018 42 | 2019 42 | 2020 34 | 2021 47 | 2022 47 | 2023 50 | 2024 54 | 2025 54.
- **Circuit key** = FastF1 `Location` after these aliases:

  | `Location` | key |
  |---|---|
  | `Miami Gardens` | `Miami` |
  | `Yas Marina` | `Yas Island` |
  | `Marina Bay` | `Singapore` |
  | `Monte Carlo` | `Monaco` |

  - The 2020 event with `EventName == "Sakhir Grand Prix"` gets the key `Sakhir Outer`.
  - Result: **32 circuit keys**.
- **Fold group** = the circuit key, except that `Sakhir Outer` → `Sakhir`. That gives **31 fold groups**.
  Fold groups are used only for splitting and for the bootstrap. Everything else uses the circuit
  key.
- Layout revisions (Melbourne 2022, Barcelona 2023, Singapore 2023, Yas Marina 2021) keep one key,
  so every version of a circuit lands in the same fold.

### 3.2 Raw storage
Same format as the pilot, so the 77 pilot sessions are reused as they are.
- `data/raw/{year}_{rnd:02d}_{ses}.npz`:
  - `car_{num}`: float32 `(n, 7)` = `[t_s, speed_kmh, rpm, gear, throttle, brake, drs]`, sorted by `t_s`
    (session time in seconds);
  - `pos_{num}`: float32 `(n, 4)` = `[t_s, x, y, z]`. It may be absent.

  The pilot files hold only drivers that had both car and position data. New downloads also keep
  car-only drivers.
- `data/raw/{year}_{rnd:02d}_{ses}.pkl`: `dict(laps=DataFrame, corners=DataFrame|None, event, year, round, session)`.
  The `laps` columns are `LAPCOLS` in B1.
- `data/manifest.csv`: schema in Appendix D1.
- Raw data is never committed. It is shared between the laptops as one tarball per season (Google Drive).

### 3.3 The lap table: filters, in this order, per session
1. **Lap-level columns** (B2):
   - `t_start` = `LapStartTime`, `t_end` = `Time`, `lap_time_s` = `LapTime`, all in seconds;
   - `gap_end` = seconds since the previous car of *any* driver crossed the line, computed over
     all laps of the session before filtering;
   - `gap_start` = the same driver's previous lap's `gap_end`.
2. **Flags** (True = fails that check):
   - `pit`: `PitInTime` or `PitOutTime` present;
   - `status`: `TrackStatus` (as a string) ≠ `"1"`, i.e. anything but green for the whole lap;
   - `first`: `LapNumber ≤ 1` or no `LapTime`;
   - `inaccurate`: `IsAccurate` is not True;
   - `deleted`: `Deleted` is True (the column is absent in some old sessions; treat it as False);
   - `slow`: not `lap_time_s < k × best`, with k = 1.07 for R and S and k = 1.03 for Q. Here `best` is
     the fastest lap among laps with none of the five flags above.
3. **Relaxed candidates:** not `pit`, not `status`, not `first`.
4. **Telemetry checks** (B3), using the driver's car samples:
   - a sample must exist before `t_start` and after `t_end`;
   - at least 50 samples must lie strictly inside the lap;
   - no gap between consecutive samples may exceed 2 s (edge samples included).
5. **Length check:** compute the median of `length_m` over candidates that also have no
   `inaccurate`, `deleted` or `slow` flag. Drop every candidate with |length / median − 1| > 0.03.
6. The survivors are the **relaxed laps**. **`clean`** = relaxed and none of `inaccurate`, `deleted`,
   `slow`.

Expected:
- R: ~941 relaxed / **~843 clean** per race;
- Q: ~141 relaxed / **~73 clean** per session;
- full 2018–25: ~195k relaxed, ~165k clean.

Exact pilot-subset counts are in Appendix G.

**Per-lap columns** (Appendix D2):
- `gap_start`, `gap_end`;
- `clean_air` = `gap_start ≥ 2 and gap_end ≥ 2` (NaN → False);
- `compound`, `tyre_life`, `length_m`;
- `push_k` = chronological rank (1, 2, …) of a clean lap among the driver's clean laps in the session,
  by `t_end`. It is NaN for non-clean laps.

**Channel cleaning** (`clean_car`, B3; applied once to each driver's whole car array):
- throttle > 100 (the 104 error code) → NaN → linear interpolation;
- gear outside 0..8 → NaN → forward-fill then back-fill;
- brake stays 0/1;
- DRS is dropped.

**Wet laps (E30 only).** P11.4 adds `wet_clean`: the same filters, but with `best` taken per tyre
class. A drying race's best lap is on slicks, so the 107% rule otherwise drops nearly every wet lap. Nothing
else uses `wet_clean`.

### 3.4 Representations
- **R-lap.** 1024 points, evenly spaced on relative distance, with bin centres `(i + 0.5)/1024`.
  - Distance is integrated with the trapezoid rule from the speed interpolated at exactly `t_start`
    and `t_end` (B3).
  - Channels `[speed, throttle, brake, gear, rpm]`.
  - Stored as float16 `(n, 1024, 5)`, one row per relaxed lap, in the lap-table row order.
- **Session mean trace `m_s`.** The float32 mean R-lap over all **clean** laps of all drivers in session `s`.
  - It is label-free. It is transductive: it uses the test session's laps, never their labels. The
    report says so.
- **Model input.** `concat[(x − μ)/σ, (x − m_s)/σ_r]` → `(10, 1024)`.
  - μ, σ and σ_r are per channel. They are computed for each fold from 5,000 training laps drawn with
    `default_rng(0)`.
  - A channel subset (ablations) keeps the same channels in both halves, e.g. S/T/B → 6 input
    channels.
- **Braking zones.** Per session: local minima of the speed channel of `m_s`, with prominence ≥ 15
  km/h and separation ≥ 15 grid points. The lap is treated as periodic (B4).
  - `zone_rel = (idx + 0.5)/1024`.
- **R-zone windows.** 100 points at 5 m, from −300 m to +195 m around `zone_rel × length_m` of each
  clean lap.
  - The windows are interpolated from the driver's **continuous** session telemetry (B4b), so zones
    near the line work.
  - float16 `(n_windows, 100, 5)`.
- **F-agg.** 12 circuit-agnostic lap aggregates (Appendix C1), computed on the lap's native samples
  strictly inside `(t_start, t_end)`.
  - Plus 3 pace features (`lap_time_s`, `v_max`, `v_mean`), used only in C0 and the "+pace" rows.
- **F-zone.** 10 features per zone window (Appendix C2), relative to the lap's own apex.
  - **F-zone-agg** = the mean over a lap's zones. It is circuit-agnostic and feeds the cross-circuit
    models.
  - **Per-zone values** feed E21 and E22.
- **Centring.** Every classical feature is centred by its mean over the session's clean laps, the same
  way the traces are centred by `m_s`.
  - Per-zone features are centred by their (session, zone) mean.

### 3.5 Identifiers, lineups and pairs (B10)
- `session_id = f"{year}_{rnd:02d}_{ses}"`, e.g. `2023_06_R`.
- `driver` = the FastF1 `Driver` abbreviation (3 letters).
- `lap_uid = f"{session_id}_{driver}_{lap:03d}"`. This is the join key everywhere.
- `lineage` = `LINEAGE[team]` (B10). These are short codes without underscores (`MER`, `FER`,
  `RBR`, `MCL`, `WIL`, `HAA`, `AMR`, `SAU`, `RB2`, `ALP`, and `CAD` from 2026). An unmapped team name **raises**: extend the map.
- `team_session = f"{session_id}_{lineage}"`.
- **Member.** Driver d is a member of `(year, lineage)` if d has relaxed laps in ≥ 3 team-sessions of
  that lineage in that year (R, Q and S all count).
- **Scorable team-session.** Exactly 2 drivers with relaxed laps, both members.
  - Its `pair_season = f"{year}_{lineage}_{A}_{B}"`, with A < B alphabetically. Otherwise NaN.
  - Laps of non-scorable team-sessions (substitutes, single-car sessions) are still used for
    training, with the softmax mask covering the drivers present.
- **Primary lineage** of (driver, year): the lineage with the most team-sessions. On a tie, the one
  whose last session is later.
- **Mover in year y:** primary lineage in y ≠ primary lineage in the driver's latest earlier season in
  the data.
- **Teammate edge** (A, B, y): A and B share at least one scorable team-session in year y.
- **First-time pairing in season s:** an edge (A, B, s) with no edge (A, B, y) for any y < s.
- **Linked:** A and B are connected in the graph of edges from seasons < s.
- **Predictable first-time pairing** (the Q3 test unit):
  - a first-time pairing whose drivers are linked;
  - and each driver has ≥ 200 clean laps in seasons < s.
- The score for a pair is always **s = score(A) − score(B)**, with A the alphabetically first driver.

### 3.6 Tasks and splits
Split files live in `splits/` and are committed. They are **never regenerated** after their commit.
- T1 and T2a are written on day 1 from the manifest (P1.1).
- T2b and T3 are written after the full dataset build (P2.5).
- T5 needs no file: it is fully defined by P1.5's 2026 table.

| ID | Name | Train | Validation | Test | Used for |
|---|---|---|---|---|---|
| **T1** | Unseen circuit (main benchmark) | Clean R+S laps at the fold's train groups | Clean R+S laps at the fold's 3 validation groups | Clean **R** laps at the fold's test groups. Secondary: clean **Q** laps there. Subset: R clean-air laps | Q1, Q2 |
| **T2a** | Unseen circuit **and** future season | T1 train groups, seasons 2018–23 | T1 validation groups, 2018–23 | T1 test groups, seasons 2024–25 | Q2 (hard); global models only |
| **T2b** | Same circuit, next season | Pair (lineage, A, B) at circuit c, season y; up to 60 clean R laps per driver | none | Same pair, same circuit, season y+1 | C4 (1-NN, DTW) |
| **T3** | First-time pairing | All clean R+S laps of seasons < s | none (fixed epochs, §3.8) | Clean R and Q laps of each predictable first-time pairing in s | Q3 |
| **T4** | Car confound | As T1, all drivers | As T1 | As T1 (R) | N-way driver ID, team ID |
| **T5** | 2026 regulation reset | All clean R+S laps of 2018–25 | none (fixed epochs, §3.8) | Clean R and Q laps of 2026 pairs whose drivers each have ≥ 200 earlier clean laps and are linked in the 2018–25 graph | Q3 (E25) |

Details:
- **T1 folds (B14).**
  - Expected race-type laps per fold group = 850 × (number of R sessions) + 300 × (number of S
    sessions), from the manifest.
  - Groups are sorted by that count (descending; ties by name) and assigned greedily to the fold with
    the fewest laps.
  - **Validation for fold k** = the 3 groups of fold (k+1) mod 5 whose counts are closest to that
    fold's median (ties by name).
  - **Train** = all other groups.
  - The resulting folds are listed in P1.1's "Done when".
- **T2b.** Only pairs present in both seasons at c, and only if the circuit's median clean-lap length
  differs by ≤ 1% between y and y+1. The 2020 `Sakhir Outer` race is excluded.
- **Scored lap set (T1, T2a, T4).** A test lap is scored if:
  - its `pair_season` is not NaN;
  - and its pair-season has **≥ 100 clean training laps** in that fold (so the per-pair C1 exists).

  `evaluate.scored_laps()` computes this set. **Every model is evaluated on exactly that set.**

### 3.7 Metrics (`f1style/evaluate.py`, B6; implemented once, used for every model)
- **Input:** prediction files (Appendix D3) with one row per scored lap: `lap_uid, s, model, variant,
  fold, seed, split`.
- **Pooling:** metrics are computed over the union of the 5 test folds. Each lap is tested exactly
  once. Per-fold numbers appear only in logs.
- **A lap is correct** if it is A's lap and s > 0, or B's lap and s < 0. A tie (s = 0) counts ½.
- **Pair-season eligibility:** ≥ 20 scored laps for each driver.
- **Single-lap accuracy** = the macro mean over eligible pair-seasons of balanced accuracy, i.e.
  ½(correct-A rate + correct-B rate).
- **Same-lap pair accuracy.**
  - Within each `team_session`, A's lap and B's lap with the same key form a pair. The key is `lap`
    for R and S, and `push_k` for Q.
  - A pair is correct if s(A's lap) > s(B's lap); a tie counts ½.
  - Macro mean over eligible pair-seasons that have ≥ 1 pair.
- **95% CI:** cluster bootstrap over fold groups (circuits), 1000 resamples, 2.5/97.5 percentiles.
- **Permutation test:** shuffle the driver labels within each test team-session, 1000×.
  - p = (1 + #(null ≥ observed)) / 1001. The smallest possible p is 1/1001 ≈ 0.001; report it as
    "p ≤ 0.001".
- **N-way (T4):**
  - top-1 and top-3 among the season's drivers;
  - the confusion matrix;
  - the share of errors that go to the teammate, against the chance share 1/(n_drivers − 1).
- **Embeddings (M5):**
  - 10-NN accuracy: cosine distance; gallery = training laps; label = driver;
  - retrieval mAP: 5,000 test queries (seed 0); gallery = test laps from other sessions; positives =
    the same driver.
- **Cost:** parameter count, training seconds per epoch and in total, and inference ms per lap (batch
  256, CPU, 8 threads).

### 3.8 Models and training recipes
Every supervised model = **encoder → 64-d embedding → driver weight matrix `W` (one row per driver,
no bias)**. It is trained with cross-entropy over **only the drivers of the lap's team-session**
(B5). The score is `s = logit_A − logit_B = (W_A − W_B)·z`. The same head on hand-made features is the
classical model C2, so the two branches differ only in the representation.

| ID | Branch | Model | Exact settings |
|---|---|---|---|
| C0 | classical | Pace-only baseline. **A mandatory row in every results table** | Per pair-season `LogisticRegression()` on centred `lap_time_s` |
| C1 | classical | Per pair-season models on centred F-agg, standardised on the training part | `LogisticRegression(C=0.3, max_iter=2000)`; `LinearDiscriminantAnalysis()`; `SVC(C=1, gamma="scale")` (score = `decision_function`); `RandomForestClassifier(300, min_samples_leaf=5, random_state=seed, n_jobs=8)` (score = `predict_proba[:,1] − 0.5`). Trained on the pair-season's clean training laps (≥ 100), applied **only** to that pair-season's test laps |
| C2 | classical | Global teammate-masked LR | `W` (12 × n_drivers), standardised centred F-agg, masked CE + λ‖W‖², `torch.optim.LBFGS(max_iter=200, line_search_fn="strong_wolfe")`. λ ∈ {0, 1e-5, 1e-4, 1e-3}, chosen on fold 0's validation masked accuracy, then fixed |
| C3 | classical | PCA "eigen-braking-zones" + per-pair LR | E09 |
| C4 | classical | 1-NN, Euclidean and DTW (window sweep) | E15, T2b only |
| M1 | modern | 1D-CNN (B11), ~140k params, width 32 | Recipe below |
| M2 | modern | Patch Transformer (B11), 16-point patches, d = 128, 3 layers, ~635k params | Recipe below, lr 5e-4, linear warm-up over epoch 1 |
| M1b | modern | InceptionTime-lite (B11b): stride-4 stem, 3 inception blocks (kernels 9/19/39), one residual, ~255k params | Recipe below, lr ∈ {1e-3, 2e-3} |
| M3 | modern (optional) | Zone-set attention model | E26 |
| M4 | modern | Masked-span reconstruction pretraining of the M1 trunk (B12), then a linear probe (C2 on the frozen 128-d pooled trunk features) and fine-tuning | E11 |
| M5 | modern | Triplet metric learning on M1's 64-d embedding | E13 |
| M6 | modern | Integrated gradients on M1 | E20 |

**Supervised deep recipe (B13):**
- AdamW (lr 2e-3 for M1, 5e-4 for M2; weight decay 1e-2), batch 256.
- Shuffle each epoch with `default_rng(seed)`; at most 15 epochs.
- **Early stopping** on validation masked accuracy (argmax over the lap's team-session drivers),
  patience 2; restore the best epoch.
- Inputs as in §3.4.
- **Tuning** (fold 0 validation only, once, before E03's full run):
  - M1: lr ∈ {1e-3, 2e-3} × width ∈ {32, 64};
  - M2: lr ∈ {2.5e-4, 5e-4};
  - then frozen for every experiment and recorded in `docs/decisions.md`.

**Q3 recipe (E17):**
- No validation circuits. Train for **E** epochs, where E = the median best epoch of E03's 5 folds
  (seed 0).
- Two input variants for both branches:
  - **full**: all 5 channels, or all 12 F-agg;
  - **car-agnostic**: speed, throttle, brake, or the 9 `PEDAL` features (Appendix C1).

### 3.9 Success targets
- **T1:** single-lap ≥ 0.80 for **both** branches; pace-only ≤ 0.60; permutation p ≤ 0.001.
- **Controls:**
  - clean-air within 3 points of all laps;
  - race-trained model on Q laps ≥ 0.75;
  - S/T/B-only CNN ≥ 0.75.
- **T2a:** ≥ 0.70.
- **Data efficiency:** the laps per driver-season at which the modern branch overtakes the classical one,
  or a demonstration that it never does.
- **Q3:**
  - per-pairing accuracies are reported whatever they show;
  - "style follows the driver" is claimed only if the sign-flip test over pairings gives p < 0.05
    with the **car-agnostic** variant.
- **2026 reset (E25):** reported whatever it shows. A claim needs the sign-flip test p < 0.05 on the
  car-agnostic variant, as for Q3.
- **Interpretability:** Spearman between integrated-gradients zone mass and single-zone classical
  accuracy, per (pair-season, circuit), reported as a distribution.
- **Added questions (Q6–Q9, P11):** reported whatever they show. A claim needs its sign test at
  p < 0.05:
  - over pair-seasons for E27 (a) and E29;
  - over pairs for E27 (b) and E28;
  - over drivers for E27 (c).

  E30 and the case studies are descriptive.

### 3.10 Seeds, threads, power
- **Seeds.** Seed 0 during development. Final deep-model numbers are mean ± sd over seeds {0, 1, 2}.
  Classical models are deterministic, except RF (`random_state=seed`).
- **Threads.** `torch.set_num_threads(8)` and `n_jobs ≤ 8`, leaving the laptop usable.
- **Device.** Chosen automatically: CUDA, then MPS, then CPU.
- **Power.** Run long jobs on mains power with the performance profile (`powerprofilesctl set
  performance`). On battery with power-saver the CPU sits near 1.5 GHz and training is ~3× slower
  (§2.2 row 10).
- **Data access.** Memory-mapping `X_lap.npy` (`np.load(..., mmap_mode="r")`) is fine: a batch of 256
  takes 30 ms, the same as from RAM.

---

## 4. Repository, environment and conventions

### 4.1 Creating the repo (Aakarsh, day 1)
1. If the TAs issue a **GitHub Classroom** project repo (org `iiith-smai-monsoon2026`), accept it as a
   group with Neel and clone it. Otherwise:
   - create a **private** repo `Aakarsh1402/f1-driver-style` and add Neel;
   - when the Classroom repo appears, run
     `git remote set-url origin <classroom-url> && git push -u origin main` (history is kept).
2. Location: `~/Desktop/coursework/3-1/smai/project/f1-driver-style/`.
3. Check the identity: `git config user.name` → `Aakarsh Mishra`, `git config user.email` → the
   GitHub address. Neel does the same with his own identity.
4. Course commit policy:
   - at least 2 meaningful commits on different days;
   - more than 80% of commits in the last 24 h costs a **10% penalty**;
   - "update", "final" and empty commits don't count;
   - breaking the policy costs **25%**.

   So: **one commit per task card, pushed the same day**, by both authors.

   **Retired on 9 Nov:** the TA and the professor confirmed at the mid-eval that the commit history
   doesn't count for the project. There is no pacing and no per-day limit, and all commits may come
   from one laptop. Every commit is pushed straight away to `main`, with no branches or pull requests
   (`docs/TODO.md` §0.1).
5. **No AI trailers in commits:** no `Co-Authored-By`, no `Claude-Session`, no "Generated with" (§4.5).
   AI use is disclosed the A1 way: a committed `claude_code_chat_history.md` plus a README paragraph.
6. **TA mapping:** Sai Aditya. The TAs' list misspells the title ("Telling *Errors* Apart …") and
   Aakarsh's name ("Aakash"). Ask Sai Aditya to correct both, so the evaluation sheet matches the
   proposal ("Telling Drivers Apart from F1 Telemetry: Driving Style vs. Car Performance").

### 4.2 Environment
- Aakarsh: the existing miniconda `base` (Python 3.10.16) already has exactly these versions
  (checked 7 Oct).
- Neel:
  1. `conda create -n f1style python=3.10`
  2. `pip install -r requirements.txt`
  3. On a CPU-only machine: `pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu`

`requirements.txt`:
```
fastf1==3.8.3
numpy==2.2.3
pandas==2.2.3
scipy==1.15.3
scikit-learn==1.7.2
matplotlib==3.10.1
torch==2.8.0
tqdm
jupyter
```
No other libraries: no aeon, sktime, tslearn, captum or pytest. DTW and integrated gradients are
written by hand (B8, B9), which also keeps the code explainable at the viva.

### 4.3 Layout and module interfaces
```
f1-driver-style/
  README.md  AGENTS.md  CLAUDE.md  requirements.txt  .gitignore  claude_code_chat_history.md
  docs/        PLAN.md (this file)  STATUS.md  decisions.md  viva_notes.md  NEEL_SETUP.md (temporary)
  f1style/     the library (owner in brackets)
  scripts/     thin CLIs, run in the order of Appendix E
  tests/       plain assert scripts: python tests/test_evaluate.py
  notebooks/   figures and exploration; never the only place a reported number lives
  splits/      committed JSON split files
  results/     preds/ (committed, gzipped CSV), summary.csv, tables/, figures/
  report/      midterm/, final/ (LaTeX), slides/
  data/  runs/ gitignored
```
`.gitignore`: `data/ runs/ *.npz *.npy *.pt __pycache__/ .ipynb_checkpoints/ ff1_cache*/`

| Module | Owner | Public functions (signatures are part of the contract) |
|---|---|---|
| `paths.py` | A | `ROOT` (the repo), `DATA = Path(os.environ.get("F1STYLE_DATA", ROOT / "data"))`, `RAW = DATA/"raw"`, `PROC = DATA/"processed"`, `RUNS`, `RESULTS`, `SPLITS`, `PILOT` (the 77 pilot sessions; `$F1STYLE_PILOT`) |
| `ids.py` | A | `ALIAS`, `FOLD_GROUP`, `LINEAGE` (B10), `circuit_key(location, event_name)`, `session_id(year, rnd, ses)`, `lap_uid(session_id, driver, lap)` |
| `manifest.py` | A | `build_manifest(years=range(2018, 2026)) -> DataFrame` (D1), `load_manifest()`, `save_manifest(df)` |
| `download.py` | A | `fetch_one(year, rnd, ses, raw_dir) -> None` (prints one JSON line), `wait_for_budget(ledger, budget=350, worst_case=22)`, `run(machine, budget, quick)` (B1). Also `python -m f1style.download one Y R S` |
| `clean.py` | A | `gap_to_car_ahead(laps)`, `lap_flags(laps, ses) -> (L, flags)` (B2), `clean_car(car) -> car`, `lap_channels(car, t0, t1) -> (grid, length_m, inner) or None` (B3) |
| `features.py` | A | `STYLE` (12 names), `PACE` (3), `PEDAL` (9), `GEAR_RPM` (3), `lap_features(inner) -> dict` (C1) |
| `laps.py` | A | `build_session(stem) -> (rows: DataFrame, X: (n,1024,5) float16)` (B3b), `build_all(sessions, suffix="") -> None` (writes D2, `X_lap{suffix}.npy`, `session_means{suffix}.npz`, `BUILD_INFO{suffix}.json`; suffix `_2026` for P1.5), `load_laps()`, `load_X()`, `load_session_means()` |
| `zones.py` | A | `braking_zones(mean_speed)` (B4), `session_distance(car)`, `zone_windows(car, cum, t_start, length_m, zone_rel)`, `zone_features(window) -> dict` (B4b, C2), `build_zones()` |
| `lineups.py` | A | `add_lineups(laps) -> laps`, `season_tables(laps) -> (primary, edges, moves)`, `graph_distance(edges, a, b)`, `q3_pairings(laps) -> DataFrame` (B10) |
| `splits.py` | A | `t1_folds(manifest) -> dict` (B14), `t2a(t1) -> dict`, `t2b_pairs(laps) -> DataFrame`, `t3_seasons(pairings) -> dict`, `load_split(name)` |
| `evaluate.py` | A+N | `scored_laps(laps, folds) -> DataFrame[lap_uid, fold, split]`, `pair_metrics` (reference), `summarise(pred, n_boot=1000, n_perm=1000, seed=0, min_laps=20) -> dict` (B6), `pair_table(pred) -> DataFrame`, `nway_metrics(...)`, `retrieval_metrics(...)`, `write_preds(df, exp_id, model, variant, fold, seed)`, `summarise_exp(exp_id)` (appends to `results/summary.csv`) |
| `classical.py` | A | `teammate_mask(laps, drivers)`, `centre(laps, cols)`, `fit_pair_models(train, test, feats, seed) -> preds`, `fit_c2(X, y, mask, lam) -> W`, `c2_scores(X, W, a, b) -> s` (B5) |
| `dtw.py` | A | `dtw_all(A, B, w)` (B8) |
| `data_torch.py` | N | `group_means(laps, X, key)`, `class LapData` with `__init__(laps, X, train_idx, drivers, channels=(0,1,2,3,4), centring="session", seed=0)` and `batch(idx) -> (x float32 (B,C,T), y long, mask bool (B,n_drivers), sorted idx)` (B13) |
| `models.py` | N | `DriverHead`, `masked_ce` (B5), `CNN`, `PatchTransformer` (B11), `Inception`, `InceptionLite` (B11b), `Decoder` (B12) |
| `train.py` | N | `predict`, `masked_acc`, `train_supervised(model, data, tr_idx, va_idx, lr, seed=0, max_epochs=15, patience=2, fixed_epochs=None, warmup=False) -> (model, history)`, `pair_scores(model, data, idx, laps, drivers) -> DataFrame` (B13) |
| `ssl.py` | N | `masked_recon_loss(trunk, decoder, x, frac=0.3, span=32)` (B12), `pretrain(...)` |
| `metric.py` | N | `triplet_batch(...)`, `train_triplet(...)`, `prototype_scores(...)` |
| `attribution.py` | N | `integrated_gradients(model, x, base, a, b, steps=32)` (B9), `zone_mass(ig, zone_rel, length_m)` |
| `plots.py` | A+N | `track_map(...)`, `bar_with_ci(...)`, `learning_curve(...)`. One shared style (§9.3) |
| `risk.py` | A | `stints(laps)`, `lap_consistency(laps)`, `corner_consistency(zf)`, `commitment(zf)`, `corrections(laps, X)`, `risk_index(...) -> DataFrame[lap_uid, C, K, risk]`, `q_segments(laps)` (P11.2) |
| `wet.py` | N | `wet_flags(laps)`, `wet_clean(laps) -> bool Series` (§3.3 flags re-derived from the raw sessions, `best` per tyre class; P11.4) |

### 4.4 Conventions
- **IDs** exactly as in §3.5. Build ID strings only in `ids.py` and `lineups.py`.
- **CLI flags** (every script, argparse):
  - `--quick`: 3 sessions, fold 0 only, 1 epoch, 50 bootstrap/permutation draws; under 2 min. Run
    it before every full run;
  - `--subset pilot`: only manifest rows with `in_pilot == True`;
  - `--seed N` (default 0);
  - `--folds 0-4`.
- **Experiments** write per-lap predictions first:
  `results/preds/{exp}__{model}__{variant}__f{fold}__s{seed}.csv.gz` (D3). Then
  `scripts/60_tables.py` calls `evaluate.summarise_exp()` to append rows to `results/summary.csv`
  (D4). Tables and figures come only from those files.
- **Long runs** go to `runs/{exp_id}/`: `log.txt`, `config.json`, checkpoints (gitignored).
  - They run in the background with `nohup`, on mains power.
  - The log prints one line per epoch: epoch, train loss, validation accuracy, seconds.
- **Code style** (the SMAI working agreement):
  - the smallest correct construction; short functions; comments say *why*;
  - numpy, pandas, matplotlib, scikit-learn and torch only;
  - it's fine, even good, to keep a first attempt that didn't work next to the fix (the 200-point
    grid in E23, pair-classifier transfer in E18).

### 4.5 Commit authorship: the agents write, the commits are ours
Coding agents (Claude Code) write the code, but every commit is authored by the person who owns the
card and whose laptop the agent runs on. On GitHub each commit shows **one** author, `Aakarsh1402
authored` or `neel-r-3 authored`, never "… and claude authored". Set this up once per laptop, as
part of P0.2 (Neel: `docs/NEEL_SETUP.md` walks through it):

1. **Git identity** in the clone. The commit picks it up; nobody passes `--author`.

   | | `user.name` | `user.email` |
   |---|---|---|
   | Aakarsh | `Aakarsh Mishra` | `aakarsh.mishra@research.iiit.ac.in` (already set) |
   | Neel | `Neel Rajesh` | `224919053+neel-r-3@users.noreply.github.com`, his GitHub no-reply address; it links to `neel-r-3` without verifying another email. A verified address on his account also works |

2. **Turn off Claude Code's attribution** in `~/.claude/settings.json` (user-level, so it covers
   every repo on that laptop):
   ```json
   "includeCoAuthoredBy": false,
   "attribution": {"commit": "", "pr": ""}
   ```
3. **A local `commit-msg` hook as a safety net.** It lives in `.git/hooks/` and is not committed.
   It rejects AI trailer lines, and any author other than the two of us:
   ```bash
   cat > .git/hooks/commit-msg <<'EOF'
   #!/bin/bash
   # Reject AI trailer lines and commits under any identity but ours (PLAN §4.5).
   if grep -qiE '^(co-authored-by|claude-session):|generated with \[?claude|🤖' "$1"; then
       echo "commit-msg: AI trailer line in the message; remove it" >&2; exit 1
   fi
   case "$(git var GIT_AUTHOR_IDENT)" in
       "Aakarsh Mishra <aakarsh.mishra@research.iiit.ac.in>"*|"Neel Rajesh <224919053+neel-r-3@users.noreply.github.com>"*) ;;
       *) echo "commit-msg: unexpected author: $(git var GIT_AUTHOR_IDENT)" >&2; exit 1 ;;
   esac
   EOF
   chmod +x .git/hooks/commit-msg
   ```
   If Neel uses a different email, change his line on both laptops.
4. **Agent rules** (Appendix A, rule 5). Claude Code reads the committed `CLAUDE.md`, which imports
   `AGENTS.md`, so every session on either laptop starts with the rules loaded.
   - An agent commits only under the identity of the laptop it runs on. (Until 9 Nov it also committed
     only that owner's cards; from 9 Nov either of us may do any item, `docs/TODO.md`.)
   - It never passes `--no-verify`.
   - There are no pull requests (from 9 Nov, everything goes straight to `main`).
5. **Before every push**, read the diff; you must be able to explain it in the viva (§9.5). After
   the push, this prints nothing:
   ```bash
   git log origin/main --format='%an <%ae>%n%b' | grep -iE 'co-authored|claude|anthropic'
   ```
6. **Disclosure stays as in §4.1 item 5.**

---
## 5. Calendar (TA email of 7 Oct; mid-eval dates announced 20 Oct)

> **Superseded on 9 Nov by `docs/TODO.md`** (one ordered list, no owners, no weekly schedule). This
> section is kept as the record of how the work up to the mid-eval was planned.

**Known.**
- The project is approved; the mentor TA is **Sai Aditya**.
- The **mid-evaluation** runs **Mon 2 – Wed 4 Nov**; our slot within it is TBA.
- At both evaluations we explain our results and findings. A TA told us (20 Oct) that we won't be
  asked about the code, but we must know the theory of every method we used.
- The **final evaluation** is in the **first week of December**, after the end-semester exams; the
  slot is TBA.
- Accepted projects skip the SMAI end-sem exam.

**Assumed until announced (re-anchor this section then).**
- Our mid-eval slot may be as early as Mon 2 Nov, so everything for it is ready on Sun 1 Nov.
- The final is no earlier than Tue 1 Dec.
- Other courses' end-sem exams take roughly the week of 23–30 Nov, so that week is kept light.

Owners: **A** = Aakarsh (data + classical), **N** = Neel (modern). Gates are numbered Gate 1–4;
"G0–G4" always means a section of Appendix G. If a gate fails, fix it before moving on. Every week
has new cards, so each person commits at least twice a week (the course's commit-timeline rule;
retired on 9 Nov, see §4.1 item 4).

| Week | Dates | Focus | Gate / milestone |
|---|---|---|---|
| **W0** | Wed 7 – Sun 11 Oct | The question, the data and the splits | **Gate 1** Sun 11 Oct |
| **W1** | 12 – 18 Oct | Clean laps, features and the first models | **Gate 2** Sun 18 Oct |
| **W2** | 19 – 25 Oct | Corners, other architectures, catching up | **Gate 3** Sun 25 Oct |
| **W3** | 26 Oct – 1 Nov | The mid-eval package: freeze Thu 29, understand Fri 30 – Sat 31, rehearse Sun 1 | Mid-eval ready Sun 1 Nov |
| **W4** | 2 – 8 Nov | **Mid-evaluation** (Mon 2 – Wed 4); then DTW, risk, wet laps, SSL | **Mid-evaluation** |
| **W5** | 9 – 15 Nov | Transfer, learning curves, embeddings, drift | The Q3 table exists |
| **W6** | 16 – 22 Nov | Interpretability, the 2026 reset, the wet drives; then the report draft | **Gate 4** Wed 18 Nov: experiments frozen; full draft Sun 22 Nov |
| **W7** | 23 – 30 Nov | Light (other end-sems) | — |
| **W8** | Tue 1 Dec → final | Polish and rehearse | **Final evaluation** (slot TBA) |

**What moved on 20 Oct, when the mid-eval was set for 2–4 Nov.**
- **The freeze** moved from Mon 26 to Thu 29 Oct. That gives the modern half (E03, E04, E10, E23)
  three more days.
- **Everything after the mid-eval** moved one week later. Old W3's second half became W4, old W4
  became W5, and old W5 became W6.
- **Gate 4** moved from Sun 15 to Wed 18 Nov. The full report draft stays on Sun 22 Nov: the
  mid-eval report (P6.2) already holds §1–4 and the Q1/Q2 results, so the draft extends it.
- **The optional extras** (E14, E26) needed Gate 3 met on time. They are now dropped by default.
- **The share done before the mid-eval** stays about the same: 28 of the 50 cards (56%), fewer by
  effort.

**How a week works.**
- The agents write the code from the week's cards (§0.2).
- You start them, read the diffs and run the "Done when" checks.
- Each week also has an **Understand** list: the theory behind that week's cards, citing the SMAI
  lecture where there is one, the functions to read, and a few questions to answer out loud to each
  other.
- The week is done when both of you can answer them, for **both** halves. Tick it in
  `docs/STATUS.md` (Understood).
- Plan about 2 hours a week for this. It is the viva preparation (§9.5), spread out instead of
  crammed. Whatever of W0–W2 is still open on Fri 30 Oct is caught up then, from the list with
  time estimates in `docs/viva_notes.md` (part 1).

#### W0 · Wed 7 – Sun 11 Oct · the question, the data and the splits
**To do**
- **A:**
  - P0.1–P0.3 setup;
  - P1.1 manifest and frozen T1/T2a splits;
  - P1.2 downloader, then **start download A (2022–25) at once**;
  - then, on `--subset pilot`: P2.1, P2.2, P2.4, P3.1, P4.1, P4.2.
- **N:**
  - P0.2 environment;
  - **start download B (2018–21)**;
  - P5.1 and P5.2 on the pilot subset.
- **Gate 1** (Sun 11 Oct): both downloads finished; Appendix G reproduced for E01–E03.

**Understand**
- **Theory:**
  - **Why teammates.** The car is the confound, and comparing teammates holds it fixed (§1).
  - **Leakage and grouped splits.** Why the folds are grouped by circuit, and what "unseen circuit"
    buys us (§3.6, B14).
  - **What the data are.** Car samples at ~4 Hz, position data and lap timing. Why each lap is put on
    1024 points along its distance instead of in time (§3.4).
- **Code:** `ids.circuit_key`, `splits.t1_folds` (the greedy fold assignment),
  `manifest.build_manifest`; skim `download.run` (only the pacing).
- **Explain to each other:**
  - Why would a random lap-level split overstate accuracy?
  - Why is Sakhir Outer folded into Sakhir?

#### W1 · 12 – 18 Oct · clean laps, features and the first models
**To do**
- **A:**
  - P1.3 merge;
  - P1.4 data QA;
  - P2.1–P2.5 on the full data, with P2.3 braking zones last;
  - full E01 and E02;
  - P4.3 (E05–E07).
- **N:**
  - P0.2, P5.1 and P5.2, carried over from W0;
  - full E03 (seed 0);
  - P5.3 (M1's E05–E07 and E23);
  - P5.5 E10.
- **Gate 2** (Sun 18 Oct): E01–E07, E10 and E23 on the full data.

**Understand**
- **Theory, A's half** (SMAI lectures 05, 06 and 08–14):
  - **logistic regression:** sigmoid, cross-entropy, the L2 penalty, and what `C = 0.3` means
    (lectures 08–09);
  - **LDA:** the Gaussian Bayes classifier with one shared covariance, which makes the boundary linear
    (lecture 05);
  - **RBF-SVM:** margin, kernel, and `decision_function` as the score (lectures 10–11);
  - **random forest:** bagging plus feature subsampling (lectures 13–14);
  - **the metrics:** balanced accuracy, the macro mean over pair-seasons, the circuit (cluster)
    bootstrap and the permutation test (lecture 06, §3.7);
  - **the teammate-masked softmax:** one weight row per driver and a softmax over the two teammates
    only, so `s = (W_A − W_B)·x` (§3.8, B5);
  - **session centring:** subtracting the session mean removes the track and the weather, and uses
    no labels (§3.4).
- **Theory, N's half:**
  - 1D convolution, receptive field, global average pooling;
  - AdamW and weight decay;
  - early stopping on validation (B11, B13).
- **Code:**
  - **A:** `clean.lap_flags`; `clean.lap_channels` (line-crossing interpolation, trapezoid
    distance); `features.lap_features`; `classical.centre`, `fit_pair_models`, `fit_c2`;
    `evaluate.summarise`;
  - **N:** `data_torch.LapData`, `models.CNN`, `models.masked_ce`, `train.train_supervised`.
- **Explain to each other:**
  - Why does lap time alone get only 0.52?
  - Why is centring worth about 5 points on R and 10 on Q (E07)?
  - Why is same-lap pair accuracy (0.94) higher than single-lap accuracy (0.87)?

#### W2 · 19 – 25 Oct · corners, other architectures, catching up
**To do**
- **A:**
  - P1.4 and P2.3, carried over from W1;
  - P4.4 E08 and E09;
  - P11.1 E28 (first look);
  - P6.1 mid-eval tables.
- **N:**
  - the W1 cards, carried over: P0.2, P1.3, P5.1, P5.2 (full E03), P5.3, P5.5 E10;
  - then P5.4 E04 (Transformer and InceptionTime-lite).
- **Gate 3** (Sun 25 Oct):
  - E08, E09 and the E28 table (A);
  - E03 on the full data (N).
  - E04, E10 and E23 may run on into W3, up to the freeze.

**Understand**
- **Theory:**
  - **Braking zones:** prominent minima of the session's mean speed trace, and why the windows are
    cut from continuous telemetry (B4, B4b).
  - **PCA:** covariance, eigenvectors, explained variance. "Eigen-braking-zones" are eigenfaces for
    corners (E09).
  - **E28's statistics:** the Mahalanobis distance, an OLS slope (lecture 07) and a sign test.
  - **N's architectures:** self-attention, patch embeddings and positional encodings; InceptionTime's
    multi-scale kernels and residual connection (B11, B11b).
- **Code:**
  - **A:** `zones.braking_zones`, `zones.zone_windows`, `zones.zone_features`; the E09 block in
    `scripts/10_classical.py`; `scripts/70_questions.py` (E28);
  - **N:** `models.PatchTransformer`, `models.InceptionLite`.
- **Explain to each other:**
  - What does PC1 of the braking windows look like, and why do both Ferrari drivers score +4 on it?
  - Does the Transformer beat the small CNN here? Why or why not?

#### W3 · 26 Oct – 1 Nov · the mid-eval package
> **28 Oct: superseded for coding by `docs/MIDEVAL_SPRINT.md`.** Our slot is requested for Wed 4 Nov.
> N's P5.3, P5.5 and P5.4 run until Sat 31 Oct (hard stop Sun 1 Nov, 12:00); the freeze moves there
> from Thu 29; report, slides and rehearsal are Sun 1 – Tue 3 Nov. Commit limits are waived until 31 Oct.

**To do**
- **A:**
  - Mon 26 – Wed 28: P6.4, the mid-eval visuals (V1–V6 in `docs/VISUALS.md`), then P6.2, the
    report and slides.
  - The drafts in `report/midterm/` are kept current from 20 Oct on, as results land.
  - **Thu 29 Oct: freeze.** The mid-eval numbers are whatever `summary.csv` holds that evening.
    Regenerate `tables.md` and the visuals from it.
- **N:** finish P5.3, P5.5 and P5.4 by Wed 28; Thu 29 N's slides (6 and 7) and report sections.
- **Both:**
  - Fri 30 – Sat 31: the **Understand** list below;
  - Sun 1 Nov: P6.3 rehearsal; the slides are final.
- **Milestone:** everything for the mid-eval is ready on Sun 1 Nov.

**Understand** (Fri 30 – Sat 31; the full list with time estimates is `docs/viva_notes.md`, part 1)
- The W0–W2 lists for **both** halves.
- Every method behind a number on the slides, at the level of explaining it on a whiteboard: what
  it computes, why we chose it, and what its result means.
- The §9.5 questions.
- Each person explains the other's half out loud (P6.3).

#### W4 · 2 – 8 Nov · mid-evaluation; then DTW, risk, wet laps, SSL
**To do**
- **Mid-evaluation** (Mon 2 – Wed 4 Nov; our slot TBA). Write the TAs' feedback into
  `docs/decisions.md` the same day.
- **After our slot:**
  - **A:** P4.5 E15; P11.2 E29.
  - **N:** P7.1 E11 SSL (overnight); P11.4 E30 wet laps.

**Understand**
- **Theory:**
  - **Nearest neighbour and DTW:** the dynamic-programming recursion and the band (lecture 02, B8),
    and why warping hurts here.
  - **The risk index:** a robust spread (MAD), percentile ranks and z-scores, how they combine, and
    why `C` is partly pace (P11.2).
  - **Masked-reconstruction pretraining:** why hiding spans of the lap forces the trunk to learn its
    structure (B12).
- **Code:** `dtw.dtw_all`; `risk.py`; `wet.py`; `ssl.masked_recon_loss`.
- **Explain to each other:**
  - What can the risk index not see?
  - Why do wet laps need their own 107% rule?

#### W5 · 9 – 15 Nov · transfer, learning curves, embeddings, drift
**To do**
- **A:** Mon 9 P1.5 (fetch the 2026 sessions held by Sun 8 Nov); P8.1 E16 (C2); P8.2's classical
  half (E17 C2, E18, E19); P11.3 E27.
- **N:** P7.2 E12; P8.1 E16 (M1); P7.3 E13; P8.2 E17 (M1).
- **Milestone:** the Q3 table exists.

**Understand**
- **Theory:**
  - **Distribution shift:** unseen circuit plus future season (E16), and early against late races
    (E27).
  - **The teammate graph:** why two drivers who never shared a car can be compared through their
    past teammates, and why only `W_A − W_B` is identified (§3.5, E17).
  - **The sign-flip test** over pairings (§3.9).
  - **Learning curves:** reading data efficiency as bias against variance (E12).
  - **Triplet loss:** anchor, positive, hard negatives (the teammate) and the margin (E13).
- **Code:**
  - **A:** `lineups.season_tables`, `lineups.graph_distance`, `lineups.q3_pairings`;
    `scripts/40_q3.py`; E27 in `scripts/70_questions.py`;
  - **N:** `metric.train_triplet`, `metric.prototype_scores`.
- **Explain to each other:**
  - Why does pair-classifier transfer (E18) fail? (RUS vs ANT: 0.10.)
  - What does "same driver or same car?" compare?

#### W6 · 16 – 22 Nov · interpretability, the 2026 reset, the wet drives; the report draft
**To do**
- **Mon 16 – Wed 18:**
  - **A:** P8.3 E25 (C2); P9.2 E21; P9.3 E22.
  - **N:** P8.3 E25 (M1); P9.1 E20; P11.5 wet-race case studies; P10.1 seeds, overnight.
- **Gate 4** (Wed 18 Nov): experiments frozen. Each person reviews the other's code.
- **Thu 19 – Sun 22:**
  - **A:** P10.2 tables and figures (the final visuals V7–V14 in `docs/VISUALS.md`, each built by
    its experiment's owner); P10.3 report, **full draft Sun 22 Nov**, extending the mid-eval report.
  - **N:** E24 cost table; report §5 and §6.3–6.6; P10.4 slide outline.

**Understand**
- **Theory:**
  - **Integrated gradients:** the path integral from a baseline, the completeness check, and why the
    baseline is the session-mean lap (B9).
  - **Spearman** rank correlation, and **Welch's t-test** for lines like "brakes 16.8 ± 2.4 m later"
    (E21, E22).
  - **Time gained per zone** from speed on distance: `Δt = ∫ ds / v` (P11.5).
- **Code:** `attribution.integrated_gradients`, `attribution.zone_mass`; E21 and E22 in
  `scripts/50_attribution.py`; `scripts/72_wet.py --cases`.
- **Gate 4's code review is this week's "understand" step for the whole project:** each person
  reads the other's modules.
- Write part 3 of `docs/viva_notes.md`: the likely questions with short answers (§9.5).

#### W7 · 23 – 30 Nov · light (other end-sems)
**To do**
- **A:** proofreading, figure fixes.
- **N:** slide draft.

**Understand:** go through `docs/viva_notes.md` part 2 (the final's study list) and part 3.

#### W8 · Tue 1 Dec → final
**To do**
- **A:** P10.5 repo cleanup; rehearsal; final report.
- **N:** P10.4 slides and video; fresh-clone check.
- **Final evaluation** (slot TBA).

**Understand:** rehearse Q&A on each other's halves.

**If the dates move.**
- **If our mid-eval slot is Mon 2 Nov:** nothing changes; the package is ready on Sun 1 Nov.
- **If the final comes before 1 Dec:** keep Gate 4 on Wed 18 Nov and compress W7–W8.
- **If W4–W6 slip:** cut in the §8 order. Gate 4 may move to Sun 22 Nov at the latest, and the
  draft then moves to Wed 25 Nov. Never move Gate 4 past Sun 22 Nov.

---

## 6. Task cards

Owners: A = Aakarsh, N = Neel. Every card ends with "update `docs/STATUS.md`" and one commit.

> **From 9 Nov:** the open cards are items in `docs/TODO.md`, in its order, and the owners no longer
> apply. A card's steps and "Done when" still hold unless the TODO item changes them. Status is
> tracked in `docs/TODO.md`, and `docs/STATUS.md` is frozen as of 9 Nov.
Commit subjects follow `^(Add|Fix|Run) \d+\.\d+ ` where possible: imperative, ≤ 70 characters,
naming the card.

### Phase P0: setup (Wed 7 Oct)

**P0.1 Create the repo and skeleton.** Owner A. Needs: nothing.
- Steps:
  1. Create the repo (§4.1).
  2. Create the layout in §4.3. Each module gets a docstring saying what it will contain, and its
     listed public functions as stubs that raise `NotImplementedError`.
  3. Copy this plan to `docs/PLAN.md`.
  4. Write a README stub: title, question, team, "how to reproduce: Appendix E of docs/PLAN.md".
  5. Add `.gitignore` (§4.3).
- Done when: `python -c "import f1style.evaluate"` works; pushed; Neel can clone.
- Out: the repository with the §4.3 tree.
- Commit: `Set up project skeleton, plan and conventions`

**P0.2 Environment.** Owners A and N. Needs: P0.1.
- Steps:
  1. Add `requirements.txt` (§4.2).
  2. On both machines: `python -c "import fastf1, torch, sklearn, scipy; print(torch.__version__)"`.
  3. Record each machine's CPU, threads, RAM, GPU and power profile in `docs/decisions.md`.
  4. Set up commit authorship on both laptops (§4.5: identity, Claude Code setting, hook).
- Out: `requirements.txt`; a `docs/decisions.md` entry per machine.
- Done when: both machines print the torch version without errors, and the specs are recorded.
  Neel's spec entry is his first commit, and GitHub shows it as `neel-r-3 authored` alone.
- Commit: `Add pinned requirements and record both machines' specs`

**P0.3 Agent rules and tracking files.** Owner A. Needs: P0.1.
- Steps:
  1. Create `AGENTS.md` (Appendix A, verbatim) and `CLAUDE.md` (one line: `@AGENTS.md`).
  2. Create `docs/STATUS.md`: a header, then one line per card, `P2.1 | todo | | `.
  3. Create `docs/decisions.md`. Its first entry: "Plan v2 adopted (7 Oct); see PLAN.md §0.3".
- Out: `AGENTS.md`, `CLAUDE.md`, `docs/STATUS.md`, `docs/decisions.md`.
- Done when: all three are committed, and `STATUS.md` lists every card in §6.
- Commit: `Add agent rules, status tracker and decision log`

### Phase P1: data acquisition (the critical path)

**P1.1 Session manifest and frozen T1/T2a splits.** Owner A. Needs: P0.2.
- Out:
  - `f1style/ids.py`, `f1style/manifest.py`, `f1style/splits.py` (`t1_folds`, `t2a`);
  - `scripts/00_manifest.py`;
  - `data/manifest.csv`, `splits/t1_folds.json`, `splits/t2a.json`.
- Steps:
  1. For each year 2018–2025, call `fastf1.get_event_schedule(y, include_testing=False)` (8 calls)
     with a cache in `data/ff1_cache_schedule/`.
  2. For each event and k = 1..5: if `Session{k}` is in `{"Race": "R", "Qualifying": "Q",
     "Sprint": "S"}`, emit a row with these columns:
     - `year`, `rnd`, `event` (`EventName`), `location`;
     - `circuit = ids.circuit_key(location, event)` and `fold_group`;
     - `ses`.
  3. Copy the pilot files from `~/ff1_pilot_research/pilot/*.npz|*.pkl` into `data/raw/`. Then:
     - `in_pilot` = the npz exists;
     - `status` = `ok` if `in_pilot`, else `todo`;
     - `machine` = `A` if year ≥ 2022, else `B`;
     - the other D1 columns stay empty.
  4. Write `splits/t1_folds.json` with `splits.t1_folds(manifest)` (B14).
  5. Write `splits/t2a.json` = `{"train_seasons": [2018..2023], "test_seasons": [2024, 2025],
     "folds": "t1_folds.json"}`.
- Done when:
  - per-year counts match §3.1;
  - 32 circuits and 31 fold groups;
  - 77 `in_pilot` rows, per Appendix G0;
  - 128 `todo` rows for A and 165 for B;
  - `t1_folds.json` equals Appendix G0 **exactly**.
- Commit: `Add 1.1 session manifest and frozen circuit folds for 2018-25`

**P1.2 Paced, resumable downloader.** Owner A. Needs: P1.1.
- Out: `f1style/download.py`, `scripts/01_download.py --machine A|B [--budget 350] [--quick]`.
- Design (B1):
  - **Child process per session**, `python -m f1style.download one YEAR RND SES`.
    - It uses a **fresh temporary FastF1 cache**, deleted afterwards, and counts its own HTTP calls.
    - It writes the npz/pkl **atomically** (tmp file, then `os.replace`).
    - It prints one JSON line: `status`, `laps`, `drivers`, `has_pos`, `has_corners`, `calls`.
  - **Parent.**
    - It loops over this machine's rows whose status is `todo` or `failed:*` with `attempts < 3`,
      ordered by year descending.
    - Each child runs in `subprocess.run(timeout=900)`. On timeout: `status="failed:timeout"`, 22
      calls.
    - It appends `(time, calls)` to `data/ledger.csv`. It **waits while the calls in the last hour
      + 22 > budget**.
    - It updates the row (`status`, `attempts`, `laps`, `drivers`, `has_pos`, `has_corners`,
      `calls`, `fetched_at`) and saves the manifest after every session.
    - Never raise the budget above 350.
  - **Failures.** If `.laps` raises or comes back empty (2018 Monza R): `failed:<ExceptionName>`. A
    car-only session is `ok` with `has_pos=False`.
- Done when:
  - `--quick` fetches 2 `todo` sessions, and a re-run skips them;
  - killing the parent mid-session leaves no `.npz`/`.pkl` without its partner;
  - the manifest rows are updated.
- Then start it with `nohup python scripts/01_download.py --machine A > runs/download_A.log 2>&1 &`,
  and the same with `--machine B` on Neel's laptop.
  - Expected: **~4.5 h for A** (128 sessions) and **~5.7 h for B** (165).
  - If B must run on Aakarsh's laptop, start it after A ends (~10 h total).
- Commit: `Add 1.2 paced resumable downloader with per-session status`

**P1.3 Merge the two halves.** Owners A and N. Needs: P1.2 finished on both machines.
- Steps:
  1. Each person tars `data/raw/{their seasons}_*` → Google Drive; the other downloads and extracts.
  2. Merge the manifests: a row's status comes from the machine that fetched it.
  3. Add the `sha1` of each npz.
- Done when: both laptops have identical `data/manifest.csv` (same sha1 column), and
  `ls data/raw/*.npz | wc -l` = the number of `ok` rows.
- Out: the merged `data/manifest.csv`, with `sha1`, on both laptops.
- Commit: `Add 1.3 merged manifest with checksums from both machines`

**P1.4 Data QA notebook.** Owner A. Needs: P1.3 and P2.1.
- Out: `notebooks/01_data_qa.ipynb`, `results/tables/data_qa.md`, figure F2.
- Steps. Per season × session type:
  1. status counts (ok / failed / car-only);
  2. the clean-lap funnel (counts after each §3.3 step), from `lap_flags`;
  3. the median sample interval of car and position data;
  4. the share of throttle > 100 and of gear outside 0..8;
  5. the number of drivers per team-session.

  Also plot the funnel (F2) and one example lap from 2018 and one from 2025.
- Done when: the failed sessions are listed in `docs/decisions.md` (they are excluded), and the
  funnel is within ±15% of 843 clean laps per race and 73 per Q session. Explain any season outside
  that.
- Commit: `Add 1.4 data quality report and cleaning funnel`

**P1.5 The 2026 season (for E25 and the P11.5 case studies).** Owner A. Needs: P1.2, P2.1. Run on Mon 9 Nov.
- Out:
  - `data/manifest_2026.csv` (D1 schema; `in_pilot=False`, `machine=A`);
  - the raw files in `data/raw/`;
  - `data/processed/laps_2026.csv.gz`, `X_lap_2026.npy`, `session_means_2026.npz`.
- Steps:
  1. `scripts/00_manifest.py --season 2026`. Rows = the 2026 R/Q/S sessions whose
     `Session{k}DateUtc` is before the fetch day. Circuit keys come from `ids.circuit_key`; Madrid
     and Kuala Lumpur are new and need no fold group.
  2. `scripts/01_download.py --manifest data/manifest_2026.csv` (same budget).
  3. `scripts/02_build_dataset.py --season 2026`, the same code writing to the `_2026` files.
     **These are never mixed into the 2018–25 files**, so T1–T4 and every earlier result stay frozen.
- Done when:
  - every session is `ok`;
  - every 2026 team maps in `LINEAGE` (Audi → SAU, Cadillac → CAD);
  - clean race laps ≈ 780 per race (measured on 2026 R01: 778).
- Commit: `Add 1.5 2026 season fetch into a separate lap table`

### Phase P2: dataset build

**P2.1 Lap table and R-lap arrays.** Owner A. Needs: P1.1 (pilot subset), P1.3 (full data).
- Out:
  - `f1style/clean.py`, `f1style/features.py`, `f1style/laps.py`, the first part of
    `f1style/lineups.py` (`add_lineups`), `scripts/02_build_dataset.py [--subset pilot]`;
  - in `data/processed/`:
    - `laps.csv.gz` (D2, one row per relaxed lap);
    - `X_lap.npy` (float16 `(n,1024,5)`, row i ↔ lap-table row i);
    - `session_means.npz` (`m_s` per `session_id`, float32 `(1024,5)`);
    - `BUILD_INFO.json` (git commit, date, subset, row counts, seconds).
- Steps:
  1. For every manifest row with `status == ok` (and `in_pilot` under `--subset pilot`), call
     `laps.build_session(stem)` (B3b, which uses B2, B3 and C1).
  2. Concatenate the rows. Write `X_lap.npy` with `np.lib.format.open_memmap`, so the full array is
     never held twice in RAM.
  3. `lineups.add_lineups(laps)` (B10), then `push_k` and `clean_air` (§3.3).
  4. Session means over clean laps.
- Done when:
  - `--subset pilot` reproduces the **Appendix G1 counts exactly**;
  - there are no NaN in `X_lap`;
  - full data: relaxed laps within ±15% of 195k; clean R laps per season within ±15% of 843 × races;
  - the full build takes ≤ 20 min (mains);
  - both laptops write identical `BUILD_INFO.json` counts.
- Commit: `Add 2.1 lap table and line-aligned 1024-point lap arrays`

**P2.2 Lap features check and centring.** Owner A. Needs: P2.1.
- Out: `classical.centre()`, `results/tables/features.md` (`describe()` of the 12 + 3 features on
  clean laps).
- Done when:
  - the NaN share per feature is < 2% (laps with NaN are dropped only in models that need that
    feature);
  - pilot-subset medians match Appendix G2 to 3 significant figures.
- Commit: `Add 2.2 lap feature report and session centring`

**P2.3 Braking zones.** Owner A. Needs: P2.1. Moved into W2, because P4.4 needs it.
- Out:
  - `f1style/zones.py`, `scripts/02_build_dataset.py --zones`;
  - in `data/processed/`:
    - `zones.csv` (`session_id, zone_idx, zone_rel, apex_speed_kmh, corner_number` = the nearest
      metadata corner if `corners` exists, else NaN);
    - `X_zone.npy` (float16 `(n_windows,100,5)`);
    - `zone_index.csv.gz` (window row → `lap_uid, zone_idx`);
    - `zone_features.csv.gz` (`lap_uid, zone_idx` + the 10 F-zone features);
  - F-zone-agg columns `zf_<name>` added to `laps.csv.gz`.
- Steps:
  1. Per session: `braking_zones(m_s[:, 0])` (B4).
  2. Per driver: `clean_car`, then `session_distance` (B4b).
  3. Per clean lap: `zone_windows` and `zone_features` (B4b, C2).
  4. F-zone-agg = the NaN-mean over the lap's zones.
- Done when:
  - R sessions have 6–12 zones, mean ≈ 8;
  - ≈ 5% of windows cross the line;
  - the within-driver sd of `brake_onset_m` has a median of 12–20 m (pilot: 15.5);
  - a figure overlays the zones on the X/Y track map for 2023 Monaco, Monza and Silverstone, and
    they visibly sit at the braking points.
- Commit: `Add 2.3 braking-zone detection, zone windows and zone features`

**P2.4 Season tables and the teammate graph.** Owner A. Needs: P2.1.
- Out: `lineups.season_tables`, `lineups.q3_pairings`, and in `data/processed/` `pairs.csv`
  (`pair_season, year, lineage, A, B, n_sessions, n_clean_laps`), `moves.csv` and `q3_pairings.csv`
  (`season, A, B, linked, predictable, movers, graph_distance`).
- Steps: B10.
  - Print every distinct `Team` string with its lineage, and every pair-season.
  - Hand-check the 2019 Gasly/Albon swap, 2023 AlphaTauri (de Vries, Ricciardo, Lawson) and 2025 Red
    Bull/Racing Bulls (Lawson, Tsunoda).
- Done when:
  - pilot subset: 35 pair-seasons (Appendix G1);
  - full data: ~26 movers, and ~16 predictable first-time pairings, ~12 of them with a mover.
    Explain differences in `docs/decisions.md`; per-session lineups see mid-season swaps that the
    season-level v1 count didn't.
- Commit: `Add 2.4 season lineups, movers and teammate graph`

**P2.5 T2b and T3 split files.** Owner A. Needs: P2.4 on full data.
- Out: `splits/t2b_pairs.csv` (`circuit, year, lineage, A, B`) and `splits/t3.json` (season → list of
  `[A, B]`).
- Steps: `splits.t2b_pairs(laps)`, applying the layout rule of §3.6; `splits.t3_seasons(pairings)`.
- Done when: committed, with the excluded layout changes listed in `docs/decisions.md`.
- Commit: `Add 2.5 frozen T2b and T3 split files`

### Phase P3: evaluation harness

**P3.1 `evaluate.py`.** Owner A; N reviews. Needs: P2.1.
- Out:
  - `f1style/evaluate.py`: B6, plus `scored_laps`, `write_preds`, `summarise_exp`, `nway_metrics`,
    `retrieval_metrics`;
  - `tests/test_evaluate.py`.
- `scored_laps(laps, folds)`: for every fold k, the clean test laps at the test groups (R and Q) whose
  `pair_season` is set and has ≥ 100 clean R+S training laps in fold k.
  - Returns `lap_uid, fold, split` with `split ∈ {R, Q}`.
  - `R_clean_air` is derived at scoring time.
- `summarise_exp(exp_id)` reads every prediction file of the experiment.
  - It groups by `(model, variant, seed, split)` and keeps the scored laps only. A missing scored
    lap is an **error**: every model must score the whole set.
  - It calls `summarise` and appends rows to `results/summary.csv` (D4), with `git rev-parse HEAD`
    (plus `-dirty` if `f1style/` or `scripts/` have uncommitted changes). It records a hash of the
    prediction files in `results/summary_inputs.json`, which is how `60_tables.py` knows what is new.
- `summarise_nway(exp_id)` does the same for N-way experiments (T4, `evaluate.NWAY`): top1, top3,
  teammate_share and chance_share on the scored R laps, with circuit-bootstrap CIs.
- `report_row(summary, ...)`: the number tables and figures show. One seed: its row. Several seeds:
  the mean, ± the sd over seeds (§3.10), with the seeds' CI bounds averaged.
- Tests (plain asserts, on the pilot-subset lap table with synthetic scores):
  - perfect → 1.0;
  - sign-flipped → 0.0;
  - random → 0.5 ± 0.02, with permutation p > 0.05;
  - 30% exact zeros, otherwise perfect → single 0.85 ± 0.01;
  - vectorised `summarise` = the reference `pair_metrics` to 1e-9;
  - same-lap pairs skip laps without a partner.
- Done when: `python tests/test_evaluate.py` passes, and one summary of ~45k laps takes ≤ 30 s.
- Commit: `Add 3.1 shared evaluation with circuit bootstrap and permutation test`

**P3.2 Table generator.** Owner A. Needs: P3.1.
- Out: `scripts/60_tables.py [--mid]`. It calls `summarise_exp` (`summarise_nway` for N-way experiments) for
  prediction files whose content changed since they were last summarised, then writes
  `results/tables/{exp_id}.md` from `summary.csv`. Each cell is `0.851 [0.838, 0.862]`; a model run with
  several seeds also gets a mean ± sd row.
- Done when: on the pilot-subset E01/E02 predictions it writes `results/tables/E01.md` and `E02.md`, and their numbers equal Appendix G3.
- Commit: `Add 3.2 results table generator`

### Phase P4: classical branch (owner A)

**P4.1 E01: pace baseline and per-pair classical models on T1.** Needs: P2.2, P3.1.
- Out: `classical.fit_pair_models`, `scripts/10_classical.py --exp E01`.
- Steps, for each fold k:
  1. Training laps = clean R+S laps at the train groups. Features = `centre()`d `STYLE`, plus
     `lap_time_s` for C0.
  2. For each pair-season with ≥ 100 training laps of both drivers together:
     - standardise on those laps;
     - fit C0 (LR on `lap_time_s`) and the four C1 models (§3.8), with `y = (driver == A)`;
     - score **only the scored test laps of that pair-season** (R and Q).
  3. Write the prediction files: models `C0`, `C1-LR`, `C1-LDA`, `C1-SVM`, `C1-RF`; variant `style`;
     splits R and Q.
- Done when: the pilot subset matches Appendix G3 within ±0.01; then the full-data table
  `results/tables/E01.md`.
- Commit: `Add 4.1 classical per-pair baselines on unseen circuits`

**P4.2 E02: global masked logistic regression (C2).** Needs: P4.1.
- Out: `classical.fit_c2`, `classical.c2_scores` (B5), `scripts/10_classical.py --exp E02`.
- Steps:
  1. Driver index = sorted drivers of the lap table.
  2. Mask = the drivers of the lap's team-session.
  3. Choose λ on fold 0's validation laps (§3.8) and write it to `docs/decisions.md`.
  4. Fit per fold on the training laps, and score all scored test laps with s = (W_A − W_B)·x.
- Done when: the pilot subset matches Appendix G3 within ±0.01.
- Commit: `Add 4.2 global teammate-masked logistic regression`

**P4.3 Classical controls (E05, E06, E07).** Needs: P4.2.
- **E05:** E01/E02 scored on the `R_clean_air` split. No retraining.
- **E06:** the Q split of E01/E02.
- **E07:** feature families, each trained and evaluated separately with C1-LR and C2:
  - `PEDAL` (9);
  - `GEAR_RPM` (3);
  - `STYLE` (12);
  - `STYLE+PACE` (15);
  - `STYLE` without centring.
- Out: `scripts/10_classical.py --exp E05 E06 E07`. Prediction files use `variant` ∈ {pedal, gear_rpm, style,
  style_pace, style_uncentred}.
- Done when:
  - `results/tables/E05.md`, `E06.md` and `E07.md` exist;
  - on the pilot subset, the E05/E06 rows equal G3's clean-air and Q columns for C1-LR and C2.
- Commit: `Add 4.3 classical controls: traffic, race-to-quali, feature families`

**P4.4 Zone features and eigen-braking-zones (E08, E09).** Needs: P2.3.
- **E08:** C1-LR and C2 on `STYLE` + the 10 `zf_` columns.
- **E09 (C3):**
  1. Take R-zone windows (speed, throttle, brake).
  2. Centre each window by its (session, zone) mean window, then standardise per channel with
     training statistics.
  3. Fit sklearn `PCA(8)` on ≤ 50k training windows (seed 0).
  4. Plot PCs 1–4 as mean ± 2 sd traces (figure F-PCA). Name them only if the shape is obvious
     ("brakes later", "carries more speed", …).
  5. Per lap, average each PC score over its zones; then per-pair LR on those 8 scores.
  6. Report per-driver mean PC scores with CIs for 3 pairs.
- Out: `scripts/10_classical.py --exp E08 E09`, `results/figures/F-PCA.png`.
- Done when: E08 and E09 rows for all 5 folds are in `summary.csv`, and the PC figure shows the explained
  variance of PCs 1–4.
- Commit: `Add 4.4 braking-zone features and eigen-zone PCA`

**P4.5 E15: 1-NN and the DTW window sweep on T2b.** Needs: P2.5.
- Steps, per T2b row (pair, circuit, y→y+1):
  1. Draw up to 60 clean R laps per driver per side (seed 0).
  2. Centre each session's traces by the mean over both drivers' laps in that session (label-free).
  3. Run 1-NN with B8, speed channel only, at windows {0, 1, 2, 5, 10} on a 200-point grid
     (interpolated from the 1024 grid) and {0, 5, 10, 25, 50} on the 1024 grid.
  4. Dependent multichannel DTW (speed, throttle, brake, standardised; costs summed) at w ∈ {0, 10}
     on the 200 grid.
  5. Score: balanced accuracy per row; the mean with a bootstrap CI over circuits.
- Done when: figure F13 (accuracy against window in metres) exists. Pilot: 0.572 falling to 0.549.
- Out: `f1style/dtw.py`, `scripts/10_classical.py --exp E15`, `results/tables/E15.md`, figure F13.
- Commit: `Add 4.5 Euclidean and DTW nearest-neighbour baselines with window sweep`

### Phase P5: supervised deep models (owner N)

**P5.1 Torch dataset.** Needs: P2.1.
- Out: `f1style/data_torch.py` (`LapData`, B13).
- Options:
  - `channels` (subset of 0..4);
  - `centring ∈ {"session", "none", "team"}`. `team` uses the mean over both teammates' laps in the
    team-session, which is label-free;
  - `grid ∈ {1024, 200}`. For 200: before normalising, resample both the lap and its group mean along the
    distance axis with `np.interp` at bin centres `(i + 0.5)/200` of the 1024-point positions. μ, σ
    and σ_r are then computed on the 200-point version;
  - `max_laps_per_driver_session` (subsampling with the seed).
- Done when:
  - a batch of 256 builds in ≤ 50 ms on mains;
  - statistics come only from `train_idx` (assert it);
  - the shapes are `(B, 2·len(channels), T)`, or `(B, len(channels), T)` with `centring="none"`.
- Commit: `Add 5.1 lap dataset with on-the-fly session centring`

**P5.2 E03: CNN (M1) on T1.** Needs: P5.1, P3.1.
- Out: `f1style/models.py` (B11), `f1style/train.py` (B13),
  `scripts/20_supervised.py --model cnn --exp E03 --folds 0-4 --seed 0 [--subset pilot]`.
- Steps:
  1. Tune on fold 0 validation (§3.8) and record the choice.
  2. Run 5 folds.
  3. Save prediction files for R and Q (`split`) on the scored laps, the history (`runs/E03/`), the
     best epoch per fold and the cost.
- Done when:
  - the pilot subset matches Appendix G3 within ±0.03;
  - full data: single lap ≥ 0.85 and pairs ≥ 0.95;
  - about 10–15 min per fold on full data (mains).
- Commit: `Add 5.2 1D-CNN with teammate-restricted softmax on unseen circuits`

**P5.3 CNN controls, E23 and seeds.** Needs: P5.2.
- **E05 / E06:** score the clean-air and Q splits of E03. No retraining.
- **E07:** retrain with each of these variants:
  - `speed`;
  - `stb` (speed, throttle, brake; pilot 0.79);
  - `gear_rpm`;
  - `all`;
  - `all_uncentred` (`centring="none"`);
  - `team_centred`.
- **E23:** `grid=200`, with the same architecture.
- Then E03 with seeds 1 and 2.
- Out: prediction files for:
  - E05/E06 (rescored);
  - E07 (`variant` ∈ {speed, stb, gear_rpm, all, all_uncentred, team_centred});
  - E23 (`variant=grid200`);
  - E03 at seeds 1 and 2.
- Done when: every variant is in `summary.csv` for 5 folds. On the pilot subset, `stb` should land near
  v1's 0.79 single lap (±0.05).
- Commit: `Add 5.3 CNN controls, channel ablations and grid-resolution ablation`

**P5.4 E04: patch Transformer (M2) and InceptionTime-lite (M1b).** Needs: P5.2.
- Steps:
  1. B11 `PatchTransformer`, same trainer.
  2. lr ∈ {2.5e-4, 5e-4} on fold 0 validation; linear warm-up over epoch 1.
  3. `max_laps_per_driver_session=25` for training.
  4. Record parameters, s/epoch and ms/lap for E24.
  5. M1b: B11b `InceptionLite` (~255k parameters, ~83 s per 30k-lap epoch on mains), lr ∈ {1e-3, 2e-3} on
     fold 0 validation, the B13 recipe, 5 folds at seed 0.
- Done when: 5 folds at seed 0 are in `summary.csv`.
- Out: `scripts/20_supervised.py --model transformer|inception --exp E04`, prediction files, E24 cost rows.
- Commit: `Add 5.4 patch Transformer and InceptionTime-lite on unseen circuits`

**P5.5 E10: car confound (T4).** Owners N and A. Needs: P5.2.
- Steps:
  1. The same CNN with an **unmasked** softmax over all drivers of the lap's season (the mask = every
     driver with laps that season).
  2. A team-ID CNN (classes = lineage).
  3. The C2 analogue: sklearn multinomial `LogisticRegression(C=0.3, max_iter=2000)` on standardised
     centred `STYLE`.
  4. Report top-1 and top-3, the confusion matrix (F8), and the share of errors that go to the
     teammate against chance (pilot: 26% vs 7%).
- Out:
  - `scripts/20_supervised.py --exp E10 --head nway|team` and `scripts/10_classical.py --exp E10`;
  - prediction files with `logit_<DRV>` columns;
  - figure F8.
- Done when: top-1, top-3 and the teammate-error share for M1 and C2 are in `summary.csv`, and F8 exists.
- Commit: `Add 5.5 all-driver identification and teammate-confusion analysis`

**P5.6 E26 (optional): zone-set attention model (M3).** Owner N. Needs: P2.3, P5.2. Only if Gate 3 was
met on time.
- Model:
  1. A small CNN encodes each R-zone window to 32-d: B11 blocks, width 16, channels 10 → 16 → 32,
     strides 2 and 2, then a global average. Windows are normalised as in §3.4, centred on the
     (session, zone) mean window.
  2. **Attention pooling** over the lap's zones: a learned 32-d query, softmax weights, a weighted
     sum. Then 32 → 64-d embedding → `DriverHead`.
  3. The B13 recipe on T1.
- Report: T1 accuracy, plus the mean attention weight per zone, compared with E20 (IG zone mass) and
  E21 (single-zone accuracy).
- Out: `scripts/20_supervised.py --model zoneset --exp E26`, prediction files, `results/tables/E26.md`.
- Done when: 5 folds at seed 0 are in `summary.csv`.
- Commit: `Add 5.6 zone-set attention model (optional)`

### Phase P6: mid-evaluation package (both; numbers frozen Thu 29 Oct)

**P6.1 Mid-eval tables.** Needs: E01–E03, E05, E06 (and E04, E07–E10, E23 if done by the freeze).
- `scripts/60_tables.py --mid` writes `report/midterm/tables.md` with:
  - the T1 table: rows C0, C1 ×4, C2, M1; columns R single and pairs with CIs, Q single and pairs;
    one line saying "pilot subset" or "full data";
  - the controls table;
  - the per-pair heatmap (F5).
- Out: `report/midterm/tables.md`.
- Done when: every number in it comes from `summary.csv` (the generator writes nothing else).

**P6.2 Mid-eval report and slides.**
- **The deck:** 9–10 slides, ~10 min (outline in §9.1). Ask Sai Aditya about the format and length.
- **The report:** the results so far, about 4–6 pages, in the final report's section order (§9.2)
  so that it becomes the base of the final report (P10.3).
- **Drafted early:** `report/midterm/` holds the drafts from 20 Oct on. They are updated whenever a
  result lands, so W3 only finishes them.
- Needs: P6.1, P6.4.
- Out: `report/midterm/report.md` and its PDF; `report/slides/midterm.pdf` (and the editable deck,
  or its link in the README).
- Done when: rehearsed in under 10 min, with every number taken from `tables.md`.

**P6.3 Rehearsal and viva prep.** Each person explains the other's half. The AI policy says code you
can't explain counts as plagiarism.
- Needs: P6.2. Done when: each person has explained the other's half once, out loud, including the
  theory of every method on the slides (`docs/viva_notes.md`, part 1).
- Commit: `Add mid-evaluation tables, slides and summary`

**P6.4 Mid-eval visuals (V1–V6).** Owner A. Needs: P4.4, P6.1.
- Out: `scripts/80_visuals.py`, the helpers in `f1style/plots.py`, `results/figures/V1–V6` and two
  GIFs.
- Steps: follow `docs/VISUALS.md` §0 and §1, in the order of its §3.
- Done when: every check listed under each visual passes, and the deck uses the figures.
- Commit: `Add 6.4 mid-evaluation figures`

### Phase P7: representation learning (N leads)

**P7.1 E11: masked-reconstruction pretraining (M4).** Needs: P5.2.
- Data: **relaxed** laps of R, Q and S at the fold's **train** groups only. Validation and test
  groups are never seen, not even unlabelled.
- Model:
  - trunk = `CNN.f` (B11) on the normal 10-channel input;
  - decoder = B12 `Decoder`;
  - objective = B12 (30% of the length masked in 32-point spans, MSE on the masked part only);
  - AdamW lr 1e-3, batch 256, 20 epochs; the checkpoint is saved per fold.
- Evaluate:
  - **linear probe**: C2 (`fit_c2`, λ chosen on validation) on the frozen, standardised 128-d pooled
    trunk output;
  - **fine-tuning**: a CNN whose trunk starts from the checkpoint, lr 5e-4, the B13 recipe.
- Time: ~125k laps per fold, ~2 min per epoch on mains, so ~40 min per fold and ~3.5 h for all folds.
  Run fold 0 first, then the rest overnight.
- Out:
  - `f1style/ssl.py`, `scripts/30_ssl.py --exp E11`;
  - `runs/E11/f{k}.pt`;
  - prediction files for models `M4-probe` and `M4-ft`.
- Done when: the reconstruction loss decreases over epochs (logged per fold), and the probe and fine-tune
  rows for 5 folds are in `summary.csv`.
- Commit: `Add 7.1 masked-reconstruction pretraining, probe and fine-tuning`

**P7.2 E12: learning curves (the data-efficiency axis).** Needs: P7.1, P4.2, P2.3.
- Keep at most k clean training laps per (driver, season), for k ∈ {10, 25, 50, 100, 200, all}.
  - Use `default_rng(0)`, and the same subsets for every model.
  - The validation set stays complete.
- Models: C2 on `STYLE`, C2 on `STYLE` + `zf_`, M1 from scratch, M4 probe, M4 fine-tuned. 5 folds,
  seed 0.
- Plot figure F7: accuracy against k on a log axis, with CIs.
- Done when: the crossing point, or its absence, is written in the E12 table notes.
- Out: `scripts/30_ssl.py --exp E12` (`variant = k{k}`), `results/figures/F7.png`.
- Commit: `Add 7.2 learning curves for both branches with and without pretraining`

**P7.3 E13: triplet style embedding (M5).** Needs: P5.2.
- Batches of 256 anchors from the training laps:
  - **positive** = a clean training lap of the same driver from a **different session**;
  - **negative** = with probability 0.7, a lap of the anchor's teammate in the **same session**
    (when one exists); otherwise a lap of a random driver from another team.
- Loss: `nn.TripletMarginLoss(margin=0.2)` on L2-normalised `CNN.embed` outputs.
- Training: start from that fold's E03 model, lr 5e-4, 5 epochs.
- Evaluate:
  - prototype scores: prototype = the normalised mean training embedding per driver-season;
    s = cos(z, p_A) − cos(z, p_B) → `evaluate`;
  - 10-NN accuracy and retrieval mAP (§3.7);
  - figure F9: a 2-D PCA of the prototypes, with teammates joined by lines.
- Out: `f1style/metric.py`, `scripts/31_metric.py --exp E13`, figure F9, and the driver-season
  prototypes in `runs/E13/prototypes.csv` (for P11.3 (c)).
- Done when: prototype-score predictions for 5 folds, plus `knn10` and `map` rows, are in `summary.csv`.
- Commit: `Add 7.3 triplet style embedding with teammate hard negatives`

**P7.4 E14 (optional): contrastive pretraining and the augmentation study.** Owner N. Needs: P7.1. Only if
Gate 3 was met on time.
- Objective: SimCLR on the M1 trunk, with the E11 data.
  - Two augmented views per lap; NT-Xent loss, temperature 0.1.
  - Projection head 128 → 128 → 64; batch 256; 20 epochs; fold 0 only, unless time allows all 5.
- Two augmentation sets, applied in normalised units:
  - **safe**: per-channel amplitude scaling ×U(0.98, 1.02), Gaussian noise σ = 0.05, channel
    dropout p = 0.2;
  - **proposal**: a distance warp (resample with a random monotone map of the grid positions, at most
    ±3% shift) and a sector crop (a random contiguous 50% of the lap, resampled to 1024).
- Compare the linear-probe accuracy (C2 on the frozen trunk) for safe, proposal and E11's masked
  reconstruction. The expectation is that warp and crop hurt; either outcome is reported.
- Out: `scripts/30_ssl.py --exp E14`, `results/tables/E14.md`.
- Done when: the three probe accuracies are in `summary.csv`.
- Commit: `Add 7.4 contrastive pretraining and augmentation study (optional)`

### Phase P8: transfer (both)

**P8.1 E16: unseen circuit and future season (T2a).** Owner A for C2, N for M1. Needs: P4.2, P5.2.
- Train on seasons 2018–23 at the T1 train groups (validation = T1 validation groups, 2018–23).
- Test on 2024–25 laps at the T1 test groups.
- Scored laps: 2024–25 pair-seasons whose two drivers each have ≥ 200 training laps and are
  linked in the 2018–23 teammate graph.
- Report:
  - the T2a numbers;
  - the T1 numbers on the same laps;
  - the drop.
- Out: `scripts/10_classical.py --exp E16`, `scripts/20_supervised.py --exp E16`, and a `t2a` option in
  `evaluate.scored_laps`.
- Done when: E16 rows for C2 and M1 are in `summary.csv`, plus the T1 numbers on the same laps.
- Commit: `Add 8.1 unseen-circuit plus future-season evaluation`

**P8.2 E17–E19: Q3.** Owners A and N. Needs: P2.5, P4.2, P5.2.
- **E17 (main).** For each season s in `splits/t3.json`, using the §3.8 Q3 recipe:
  1. Train C2 and M1, each in the full and car-agnostic variants, on all clean R+S laps of seasons
     < s. M1 runs for E epochs.
  2. Score every predictable pairing's clean R and Q laps in s with s = (W_A − W_B)·z.
  3. Per pairing, report:
     - single-lap and same-lap pair accuracy (`evaluate.pair_table`);
     - whether it involves a mover, and the graph distance;
     - the pairing's own T1 accuracy from E03 as an upper bound.
  4. Summary:
     - the mean over pairings with a bootstrap CI over pairings;
     - a **sign-flip test** on (acc − 0.5): exact over all 2ⁿ patterns if n ≤ 20;
     - mover vs non-mover means.
  5. Figure F10: a dot plot per pairing, both variants.
- **E18 (first attempt, kept on purpose).** Pair-classifier transfer, as the pilot's `q3_probe.py`.
  1. For each driver d with a member teammate o in s−1 and a different teammate in s: train a
     same-lap difference classifier on season s−1. It uses d − o centred `STYLE` differences with
     random sign flips, and LR C=0.3 on standardised features.
  2. Apply it to d vs the new teammate's same-lap pairs in s, averaging both orientations.
  3. Group drivers as control (same teammate), new teammate in the same team, or moved team. The
     pilot showed the confound: RUS vs ANT 0.10.
- **E19 (control).** Stayers: a pair (lineage, A, B) present in y and y+1.
  - Train C1-LR on all their clean R laps in y, and test on y+1. Write it with a gap k (default
    1): P11.3 reuses it for k = 2, 3.
  - Compare with the pair's T1 accuracy in y+1 (e.g. VER–PER across the 2022 regulation change).
- Out: `scripts/40_q3.py --exp E17 E18 E19`, `results/tables/E17.md` (one row per pairing × model × variant),
  `E18.md`, `E19.md`, figure F10.
- Done when: every predictable pairing in `splits/t3.json` has a row for each model and variant, and the
  sign-flip p is reported for each model and variant.
- Commit: `Add 8.2 Q3 first-time pairing test, pair-transfer baseline and stayer control`

**P8.3 E25: does style survive the 2026 regulation reset?** Owners A (C2) and N (M1). Needs: P1.5, P8.2.
- Why: in 2026 every car is new. A pair whose ordering survives the reset carries style, not car.
- Train: all clean R+S laps of 2018–2025, using the E17 recipe (§3.8: fixed E epochs; full and
  car-agnostic variants).
- Test: 2026 clean R and Q laps of scorable team-sessions (B10 on the 2026 table) whose two drivers
  each have ≥ 200 clean laps in 2018–25 and are linked in the 2018–25 teammate graph.
- Two groups:
  - **continuing pairs**: the same two drivers were teammates in 2025;
  - **first-time pairs**: never teammates before.
- Report:
  - per pair: single-lap and same-lap pair accuracy, its group, and its 2025 T1 accuracy where that
    exists;
  - per group: the mean with a bootstrap CI over pairs, and the sign-flip test;
  - figure F14: a dot plot by group and variant.
- Out: `scripts/40_q3.py --exp E25`, `results/tables/E25.md`, F14.
- Done when: every eligible 2026 pair has a row for each model and variant.
- Commit: `Add 8.3 regulation-reset test on the 2026 season`

### Phase P9: interpretability

**P9.1 E20: integrated gradients (M6).** Owner N. Needs: P5.3, P2.3.
- Inputs: each fold's E03 seed-0 model, and its scored R test laps.
- Steps:
  1. Run B9 with **baseline = the session mean lap**, normalised the same way: first half
     (m_s − μ)/σ, second half 0. Use 32 steps.
  2. **Completeness:** on 20 laps, |ΣIG − (f(x) − f(base))| ≤ 5% of |f(x) − f(base)|.
  3. Per lap, sum |IG| over channels to get one value per grid point.
  4. **Zone mass** = the sum over the grid points inside each zone window (`zone_rel·L` −300 m to
     +195 m, converted to grid indices via `length_m`). "Straights" = the rest.
  5. Average per (pair-season, circuit, zone).
- Figure F11: track maps for 3 pairs × 2 circuits.
  - Use the X/Y of the session's fastest clean lap that has position data, resampled to 1024
    relative-distance points (time → distance via the car samples).
  - Colour by the mean |IG| of the pair.
- Out: `f1style/attribution.py`, `scripts/50_attribution.py --exp E20`,
  `data/processed/ig_zone_mass.csv.gz`, figure F11.
- Done when: the completeness check passes, and F11 exists.
- Commit: `Add 9.1 integrated gradients and zone-level attribution maps`

**P9.2 E21: single-zone accuracy (classical).** Owner A. Needs: P2.3.
- Train C1-LR per pair-season on one sample per (lap, zone) at the train groups: the 10 F-zone
  features, centred by (session, zone), standardised.
- Score each test zone separately, giving the **single-zone accuracy** per (pair-season, circuit,
  zone). It needs ≥ 10 laps per driver.
- **Readable differences:** per (pair-season, session, zone), the A − B mean difference of
  `brake_onset_m`, `v_apex` and `thr_on_m`, with Welch's t. Table the top 10 by |t| in the form "LEC
  starts braking 16.8 ± 2.4 m later than SAI into Bahrain T1 (n = 50 laps, t = 7.0)". Corner number
  from metadata when available.
- Out: `scripts/50_attribution.py --exp E21`, `results/tables/E21.md` (single-zone accuracy) and
  `E21_differences.md`.
- Done when: both tables cover every pair-season with ≥ 10 laps per driver per zone.
- Commit: `Add 9.2 single-corner accuracy and readable per-pair differences`

**P9.3 E22 and case studies.** Owners A and N. Needs: P9.1, P9.2.
- Within each (pair-season, circuit) with ≥ 5 zones: the Spearman correlation across zones between
  E20 zone mass and E21 single-zone accuracy. Report its distribution (F12).
- Case studies: overlay the two teammates' mean windows (±95% CI) at the top-2 zones, for 3 pairs (F3).
- Out: `results/tables/E22.md`, figures F12 and F3.
- Done when: the Spearman distribution (median, IQR, share > 0) is reported.
- Commit: `Add 9.3 agreement between learned and hand-built corner importance`

### Phase P11: added questions (Q6–Q9)

Added on Wed 14 Oct from the "questions we could still add" in `research_questions.pdf`. They are
numbered after that document's Q4 ("where style lives") and Q5 ("classical or modern"). They reuse
the lap table, the zone features and the T1 models, and each takes one or two days. In the calendar
P11 comes before P10; it is numbered 11 only because P10 already existed.

Measured on 14 Oct to size them:
- **Long pairings.** 25 teammate pairs share ≥ 2 seasons, and 9 of them share ≥ 3:
  - HAM–BOT 2018–21, VER–PER 2021–24, LEC–SAI 2021–24;
  - GIO–RAI 2019–21, GRO–MAG 2018–20, BOT–ZHO 2022–24;
  - HAM–RUS 2022–24, ALO–STR 2023–25, NOR–PIA 2023–25.
- **Wet laps.** 35 sessions have ≥ 40 relaxed laps on intermediates or wets (16 R, 16 Q, 3 S).
  - In all, 9,705 relaxed laps are wet, but §3.3 keeps only 2,593 of them as clean.
  - The 107% rule measures against the session's best lap, which in a drying race is on slicks, so
    it drops nearly every wet lap: 2019 German GP 411 wet relaxed laps, 0 clean; Canada 2024 657, 0;
    Silverstone 2025 300, 0.
  - P11.4 fixes this, for E30 only.
- **Track limits.** The `Deleted` column is False on every lap of every session. FastF1 fills it
  from the race-control messages, which P1.2 did not load. So §3.3's `deleted` check never fires,
  and laps deleted for track limits sit among the clean laps. P11.2 fetches the messages to
  validate its risk index.

**P11.1 E28: do long-term teammates converge?** Owner A. Needs: P4.1 (and P5.2 for the M1
measure). Week W2, before the mid-eval; a first look goes on a backup slide.
- Pairs: every (A, B) that shares ≥ 2 seasons (25 pairs).
- Three measures per pair-season:
  1. **Fixed-budget accuracy.** C1-LR on centred `STYLE` with the T1 folds, as in E01, but with
     each pair-season's training laps subsampled to 250 per driver per fold (`default_rng(0)`).
     Without that, a season with more races looks more separable just from having more data. A
     pair-season-fold with fewer laps is skipped. Add a `max_per_driver` option to
     `classical.fit_pair_models` for this.
  2. **Distance.** The Mahalanobis distance between the two drivers' mean centred `STYLE` vectors,
     with the pooled within-driver covariance, and a bootstrap CI over sessions. It needs no
     training.
  3. **M1.** The pair-season's single-lap accuracy in E03's predictions, once E03 exists. There is
     no retraining.
- **Test.** Per pair, take the OLS slope of each measure against years together. Report the mean
  slope with a bootstrap CI over pairs, and a sign test over the 25 pairs. Convergence predicts
  slopes below 0.
- Also, descriptively:
  - **within a season:** measure 2 in the first half against the second half, for every
    pair-season;
  - **a new teammate:** a driver's separation from the old teammate in their last year together,
    against the new teammate in their first year. The cases are HAM: BOT 2021 → RUS 2022; NOR: RIC
    2022 → PIA 2023; LEC: SAI 2024 → HAM 2025; SAI: LEC 2024 → ALB 2025; VER: PER 2024 → TSU 2025.
- **Caveat** for the table notes: years together come with car changes and with experience. For
  example, the 2022 regulations fall inside VER–PER and LEC–SAI. One pair is not evidence; the sign
  test over pairs is.
- Out: `scripts/70_questions.py --exp E28`, `results/tables/E28.md`, figure F15 (measure 1
  against years together, one line per pair with ≥ 3 seasons).
- Done when: every pair has a slope for measures 1 and 2, and for 3 once E03 exists; the sign-test
  p is in the table.
- Commit: `Add 11.1 teammate convergence over long pairings`

**P11.2 E29: consistency, pace and a per-lap risk index.** Owner A. Needs: P2.3, P4.1. Week W4,
after our mid-eval slot.
- **Consistency**, per (driver, session), R and S only, on clean-air clean laps (≥ 8 of them):
  - **`sd_lap`:** the robust SD (1.4826 × MAD) of the residuals of `lap_time_s` after a linear fit on
    `tyre_life` within each stint (a run of one compound with rising `tyre_life`). This removes fuel
    burn and tyre wear together.
  - **`sd_corner`:** the mean over zones of the SD, across the driver's laps, of `brake_onset_m`,
    `v_apex` and `thr_on_m`. Each SD is divided by that (session, zone)'s SD over all drivers, so
    below 1 means steadier than the field's spread.
- **Risk index**, per clean lap of R, Q and S. It has two parts and a sum:
  - **Commitment `C`.** For each zone of the lap, take the percentile rank of late braking
    (−`brake_onset_m`), apex speed (`v_apex`) and early throttle (−`thr_on_m`) among all clean
    laps of that session and zone. `C` is the mean over the lap's zones.
    - 0.5 means the field's median lap. Near 1 means braking later, carrying more speed and getting
      back on the throttle earlier than almost anyone that day.
    - In R, `C` rises over a race as the fuel burns, so R comparisons stay within a session, between
      teammates.
  - **Corrections `K`.** The number of atypical lifts on the 1024 grid.
    - A lift is the throttle falling from ≥ 80% to ≤ 50% and back to ≥ 80% within 100 m, with the
      brake off. That catches a snap or a moment. It does not catch lift-and-coast, which never comes
      back on the throttle before the braking zone.
    - A lift is atypical if fewer than 20% of the session's clean laps lift within ±25 m of the same
      place. This removes the corners where everyone lifts.
  - **`risk` = ½ (z(C) + z(K))**, with the z-scores taken within the session. `C`, `K` and `risk`
    are all kept: `C` is partly pace by construction, and `K` isn't.
  - **Line margin** (a try; keep it only if it works). This is the lateral offset of the lap's X/Y
    from the session's median line at each corner exit, towards the outside, i.e. how much of the
    track the lap used. Use it only if the position data resolve a line to about 1 m: first check, on
    3 sessions, that one driver's laps along a straight scatter by less than that. Record the check
    in `docs/decisions.md` either way.
- **Validation** (in the table notes, whatever it shows):
  - **Track limits.** Fetch the race-control messages for the 2022–25 Q sessions with FastF1
    `load(laps=False, telemetry=False, weather=False, messages=True)`, under the downloader's budget.
    Measure the calls on one session first. Mark the laps deleted for track limits. Within the same
    driver and Q session, deleted laps should have a higher `risk` than the kept ones: report the AUC
    with a bootstrap CI over sessions.
  - **Pole laps.** Split each Q session into Q1/Q2/Q3 at the two longest gaps between lap end times.
    Give each pole lap's `risk` rank among that session's Q3 laps, and table the 10 riskiest pole laps
    of 2018–25 with their `C` and `K`.
- **Questions:**
  1. **Is the faster teammate also the more consistent one?** "Faster" means the lower median
     clean-air lap time in the team-session.
     - Per pair-season, take the share of team-sessions where the faster driver has the lower
       `sd_lap`, and separately the lower `sd_corner`.
     - Run a sign test of (share − 0.5) over pair-seasons.
     - Compute the Spearman correlation between the pace gap and the consistency gap over
       team-sessions, with a bootstrap over pair-seasons.
  2. **Does the faster teammate take more risk?** The same test, with `K` and `risk`.
  3. **Who commits without corrections?** Plot `C` against `K` per driver, with E27's named drivers
     labelled.
- Out:
  - `f1style/risk.py` (`stints`, `lap_consistency`, `corner_consistency`, `commitment`,
    `corrections`, `risk_index`, `q_segments`);
  - `scripts/70_questions.py --exp E29`;
  - `data/processed/lap_risk.csv.gz` (`lap_uid, C, K, risk`);
  - `results/tables/E29.md` and `E29_pole_laps.md`;
  - figures F16 (pace gap against consistency gap) and F17 (`C` against `K` per driver).
- Done when:
  - every clean lap has `C`, `K` and `risk`;
  - both sign tests are reported;
  - the validation result is in the table notes, or why it could not run.
- Commit: `Add 11.2 consistency, pace and a per-lap risk index`

**P11.3 E27: does a driver's style drift?** Owner A; N adds the M5 view. Needs: P11.1, P8.2
(E19's code). Week W5.
- **(a) Within a season.** This covers every pair-season with ≥ 8 races in which both drivers have
  ≥ 10 clean R laps.
  1. Order the races by round. "Early" is the first half and "late" the second.
  2. Train C1-LR (as in E01) on early and test on late (forward), and the reverse (backward).
  3. Control: train on odd-numbered races and test on even ones, and the reverse (interleaved: the
     same sizes, but no time gap).
  4. Subsample the training laps so that all four training sets have the same size per driver
     (`default_rng(0)`).
  5. Drop test races at a circuit that is already among the training races, so every variant tests
     unseen circuits, as T1 does.
  6. Drift = interleaved − mean(forward, backward), per pair-season. Report the mean with a bootstrap
     CI over pair-seasons, and a sign test.
- **(b) Across years, for pairs that stay together.** This covers every (A, B) together in y and
  y+k, for k = 1, 2, 3.
  - Use the T1 folds with 250 laps per driver per fold, as in E28. Train on the pair's y laps at the
    fold's train groups, and test on their y+k laps at the fold's test groups.
  - Retention(k) = that accuracy ÷ E28's fixed-budget accuracy in y+k. The denominator is the same
    unseen-circuit test, but trained on the same season.
  - Plot the mean over pairs against k, with a bootstrap CI (F18). Mark the pairs that cross the
    2021→2022 regulation change.
  - E19 is the k = 1 case with every lap, and keeps its own table.
- **(c) Same driver, or same car?** This is the "Verstappen 2018 vs 2025" question.
  - **Profile.** For each driver-season (member, ≥ 200 clean R laps), take the mean of the centred,
    standardised `STYLE` features over the driver's clean R laps. It is centred on the field, so it
    holds both car and driver.
  - **Two similarities,** for each driver with ≥ 2 seasons:
    - self-similarity: the correlation between the driver's own profiles in two seasons (often a
      different car);
    - car similarity: the correlation with the teammate's profile in the same season (the same car,
      a different driver).
  - **Test.** If the driver matters more than the car, self-similarity beats car similarity, even
    across team changes. Run a sign test over drivers on (mean self − mean car).
  - **Who is shown.** Season × season heatmaps (F19) for VER, LEC, HAM and NOR, plus ALO and RUS,
    who both changed teams. Every other driver with ≥ 2 seasons goes in the table.
  - **M5 view (N).** Once P7.3 is done, repeat with the cosine between M5's driver-season
    prototypes.
- Out: `scripts/70_questions.py --exp E27`, `results/tables/E27.md`, figures F18, F19 and F20
  (drift per pair-season, for (a)).
- Done when:
  - (a) covers every eligible pair-season, (b) every eligible pair, and (c) every driver with ≥ 2
    seasons;
  - the three tests are in the table.
- Commit: `Add 11.3 style drift within seasons and across years`

**P11.4 E30: is style more or less distinctive in the rain?** Owner N. Needs: P5.2, P2.3. Week W4,
after our mid-eval slot, while E11 runs at night.
- **Wet laps.** A lap is wet if its compound is INTERMEDIATE or WET. A session is wet if it has ≥ 40
  wet relaxed laps (35 sessions on 14 Oct).
- **`wet_clean`** (E30 only; §3.3 is unchanged): the §3.3 filters, but with `best` taken per tyre
  class within the session (slicks; inters and wets). Wet laps in a drying race then survive.
- **Centring** is per (session, tyre class): the mean trace and feature means over that class's clean
  laps. The session mean of a mixed race averages wet and dry laps and fits neither.
- **Zone windows and features** (B4b) for the `wet_clean` laps that aren't already clean.
- **Distinctiveness.** Score the `wet_clean` laps with each fold's T1 models:
  - C1-LR and C2, refit exactly as in E01/E02 (they are deterministic);
  - M1 from E03's fold checkpoints (`runs/E03/`). If those weren't kept, retrain at seed 0, which
    takes about 1 h.
- **Comparison.** Compare with the dry clean laps of the same pair-seasons and, where a weekend has
  both, with its dry sessions.
  - Use the §3.6 scored-lap rule, with ≥ 10 wet laps per driver for eligibility, since wet laps are
    scarce.
  - Report wet against dry single-lap accuracy, the paired difference with a bootstrap CI over
    sessions, and a per-session table.
  - Also report E28's distance (measure 2) per team-session, wet against dry, at the same events.
- **Descriptive, with no expected direction.** There are about 35 sessions. The rain could make style
  more visible (the limit is lower, so choices matter more) or less (everyone keeps a margin).
- Out: `f1style/wet.py` (`wet_flags`, `wet_clean`), `scripts/72_wet.py --exp E30`,
  `data/processed/wet_laps.csv.gz`, `results/tables/E30.md`.
- Done when: every eligible pair-season has wet and dry accuracies for C1-LR, C2 and M1.
- Commit: `Add 11.4 wet laps and style distinctiveness in the rain`

**P11.5 E30 case studies: what set the best wet drives apart?** Owner N. Needs: P11.4, P11.2, P1.5
(for 2026), P9.1 (`plots.track_map`). Week W6, after Mon 9 Nov's fetch.
- Races:
  - **VER, São Paulo 2024** (`2024_21_R`): from 17th on the grid to the win, wet all race (652 clean
    wet laps in the session);
  - **HAM, Turkey 2020** (`2020_14_R`): from 6th to the win on intermediates, and the seventh title;
  - **HUL, Silverstone 2025** (`2025_12_R`): from 19th to 3rd in a mixed race. It needs `wet_clean`,
    since none of its wet laps are clean under §3.3;
  - **2026: the rain-hit race at Sepang on 4 Oct.** Reported: VER won, HAM went from 18th to 3rd.
    Check the compounds in the data;
  - **a dry contrast: ANT, Monza 2026** (6 Sep): from 19th to the win in the dry; the lap-1 red flag
    let him change tyres.
- Per race, against the teammate and against the field:
  1. position by lap (the raw `Position` column);
  2. pace per stint: the median gap to the median of the top five on the same tyre class, on green
     laps;
  3. where the time came from: time per zone and per straight from the 1024-grid speed (Δt = ∫ ds/v),
     against the teammate and against the field median, drawn on a track map;
  4. style: the zone features against the field, `sd_lap`, `sd_corner` and the risk parts (E29);
  5. a three-line "what set them apart" that cites only these numbers.
- Comebacks are mostly driven in traffic. So the pace parts use every green-flag relaxed lap, not
  only clean-air ones, and the table says so.
- Out: `scripts/72_wet.py --cases`, `results/tables/E30_cases.md`, figure F21 (per race: the
  position chart and the time-gain track map).
- Done when: every listed race has all five parts, or a line saying why one couldn't be done.
- Commit: `Add 11.5 wet-race case studies`

### Phase P10: final

**P10.1 Freeze and final runs.** From a clean `git status`, add seeds {1, 2} for the deep experiments
listed below. Tag `v1.0-results`.
- Needs: Gate 4.
- Seeds {1, 2} are added for: E03; E07 (`stb` and `all` only); E11 (probe and fine-tune); E17 (M1, both
  variants). E12 stays at seed 0.
- Done when: `summary.csv` has seeds {0, 1, 2} for those rows; the tag is pushed.
- Commit: `Run 10.1 final seeds for the never-cut deep experiments`

**P10.2 Tables and figures.** `notebooks/07_final_figures.ipynb` builds F1–F21, F-PCA and the tables from
`results/` only.
- Needs: P10.1. Out: `notebooks/07_final_figures.ipynb`, `results/figures/F1–F21`.
- Done when: running the notebook top to bottom regenerates every figure from `results/` only.

**P10.3 Report** (§9.2). Full draft Sun 22 Nov, before the exam week; final version in W8.
- Needs: P10.2. Out: `report/final/main.pdf`.
- Done when: every number in the report has its source table named in a `.tex` comment.

**P10.4 Slides and video** (§9.3, §9.4).
- Needs: P10.2. Out: `report/slides/final.pdf`, plus the video link in the README.
- Done when: rehearsed in under 12 min.

**P10.5 Repo cleanup.**
- README: a results summary, reproduction steps (Appendix E) and the AI-usage paragraph.
- Export `claude_code_chat_history.md` the A1 way.
- Delete `docs/NEEL_SETUP.md` (temporary onboarding notes).
- Reproduction check: a fresh clone plus `--quick` for every script, on Neel's machine.
- Needs: P10.3, P10.4.
- Done when: the fresh-clone check passes on Neel's machine, and the `git log` trailer check in Appendix F returns nothing.
- Commit: `Finalise README, reproduction steps and AI usage record`

---

## 7. Experiment registry and compute budget

### 7.1 Registry
| ID | Question | Split | Models | Output | Owner | Week | Priority |
|---|---|---|---|---|---|---|---|
| E01 | Q1/Q2 main, classical | T1 | C0, C1 | Table 1, F4, F5 | A | W0 pilot / W1 full | never cut |
| E02 | Global classical | T1 | C2 | Table 1 | A | W0 / W1 | never cut |
| E03 | Q1/Q2 main, modern | T1 | M1 | Table 1, F4 | N | W0 / W1 | never cut |
| E04 | Other architectures | T1 | M2, M1b | Table 1, E24 | N | W2–W3 | core |
| E05 | Traffic control | T1 clean air | all | Table 2 | A, N | W1 | never cut |
| E06 | Race→quali transfer | T1 Q laps | all | Table 2 | A, N | W1 | never cut |
| E07 | Channel / feature-family ablation | T1 | C1-LR, C2, M1 | Table 2, F6 | A, N | W1 | never cut |
| E08 | Zone features | T1 | C1-LR, C2 | Table 1 | A | W2 | core |
| E09 | Eigen-braking-zones | T1 | C3 | F-PCA | A | W2 | core |
| E10 | Car confound | T4 | M1, C2 (unmasked) | F8 | N, A | W1 | never cut |
| E11 | SSL pretraining | T1 | M4 | Table 3 | N | W4 | never cut |
| E12 | Learning curves | T1 | C2, M1, M4 | F7 | N | W5 | never cut |
| E13 | Style embedding | T1 | M5 | Table 3, F9 | N | W5 | core |
| E14 | Augmentation / contrastive study | T1 | contrastive | backup slide | N | W6 | optional |
| E15 | Nearest neighbour / DTW probe | T2b | C4 | F13 | A | W4 | core |
| E16 | Unseen circuit + future season | T2a | C2, M1 | Table 1 column | A, N | W5 | core |
| E17 | Q3 first-time pairings | T3 | C2, M1 × 2 variants | Table 4, F10 | A, N | W5 | never cut |
| E18 | Q3 pair transfer (confounded first attempt) | T3-style | C1-LR | Table 4 note | A | W5 | core |
| E19 | Stayer stability control | T3-style | C1-LR | Table 4 | A | W5 | core |
| E20 | Integrated gradients | T1 | M1 | F11 | N | W6 | never cut |
| E21 | Single-corner accuracy, readable differences | T1 | C1-LR on F-zone | Table 5 | A | W6 | never cut |
| E22 | Learned vs hand-built agreement | T1 | E20 × E21 | F12 | A, N | W6 | never cut |
| E23 | 200 vs 1024 grid | T1 | M1 | Table 2 | N | W1 | core |
| E24 | Cost (parameters, train time, ms/lap) | all | all | five-axis table | N | W6 | never cut |
| E25 | 2026 regulation reset | T5 | C2, M1 × 2 variants | Table 4b, F14 | A, N | W6 | core |
| E26 | Zone-set attention model | T1 | M3 | Table 1 row | N | W6 | optional |
| E27 | Q6 style drift: within a season, across years, same driver or same car | T1-style time splits; stayers y → y+k | C1-LR, M5 prototypes | Table 6, F18–F20 | A (N: M5 view) | W5 | core |
| E28 | Q7 teammate convergence | T1, fixed budget per pair-season | C1-LR, M1 (E03 preds) | Table 6, F15 | A | W2 | core |
| E29 | Q8 consistency, pace and the per-lap risk index | all clean laps | per-lap measures, sign tests | Table 6, F16, F17 | A | W4 | core |
| E30 | Q9 wet weather, and the best wet drives | T1 on `wet_clean` laps; case-study races | C1-LR, C2, M1 | Table 7, F21 | N | W4 / W6 | core |

The optional experiments (E14, E26) run only if Gate 3 was met on time, and they are the first things
cut.

### 7.2 Compute budget (8 threads, mains power, scaled from §2)
| Job | Estimate |
|---|---|
| Download | 4.5 h (A) and 5.7 h (B), in parallel, unattended |
| Dataset build (370 sessions), then zones | ~10 min, then ~15 min |
| All classical T1 experiments | < 30 min in total (the SVM dominates) |
| M1, 5 folds, 1 seed | ~1 h. E03 ×3 seeds, E07 ×6 variants, E23, E10 ×2 ≈ 12 h (3–4 nights) |
| M2, 5 folds, 1 seed, capped at 25 laps per driver-session | ~2.5 h |
| M1b InceptionTime-lite, 5 folds, 1 seed | ~4 h |
| M4: pretraining ~3.5 h, then probe and fine-tuning ~1.5 h | ~5 h (one night) |
| E12 learning curves | ~3 h |
| E13 metric learning | ~1 h |
| E17 Q3 (≈4 seasons × 2 variants × M1) | ~2 h |
| E20 integrated gradients (~30k test laps at ≤ 49 ms) | ~30 min |
| 2026 fetch (~43 sessions) and build; E25 (C2 + M1 × 2 variants) | ~1.7 h + ~1 h |
| E27–E30: classical refits, per-lap measures, M1 scoring of the wet laps | < 1 h |
| Race-control messages for the 2022–25 Q sessions (E29's validation) | ~1 h of paced fetching |
| Optional E14 + E26 | ~4 h |
| **Total** | **~40 CPU-hours**, about 12 nights over 6 weeks. Colab/Ada are optional |

RAM stays under 8 GB. Disk:
- raw ~2.6 GB (the 77 pilot sessions are hard-linked, not copied);
- processed ~3.4 GB (`X_lap` 2.0 GB; `X_zone` ~1.3 GB, i.e. ~1.3M windows × 100 × 5 float16);
- 2026 data and checkpoints < 1.5 GB.

About 7 GB in total; 22 GB were free on 8 Oct.

---

## 8. Risks, fallbacks and the cut list

| Risk | Sign | Fallback |
|---|---|---|
| The download isn't finished by Gate 1 (Sun 11 Oct) | Manifest still shows `todo` | W1 starts on the pilot subset, where every number is already reproducible (Appendix G). The mid-eval needs full data by Gate 2, so 2022–25 is fetched first. If 2018–21 lags, run the benchmark on 2021–25 and record that in `docs/decisions.md` |
| The FastF1 archive has outages or broken sessions | Rising `failed` count | 2022–25 are fetched first. Worst case: run the project on 2021–25 (still 4+ long-running pairs) |
| Laptop on battery or power-saver | Epochs ~3× slower (§2.2) | Long runs only on mains with the performance profile |
| Laptop restarts mid-run | `/tmp` is wiped; jobs die | Keep everything under the repo or `data/`, never `/tmp`. Training scripts save a checkpoint each epoch and resume with `--resume` |
| Deep training too slow on Neel's laptop | An epoch over 3 min | `max_laps_per_driver_session=25`; Colab; run on Aakarsh's laptop overnight |
| "Is it style?" challenged at an evaluation | — | E05, E06, E07 and E10 are first-class results. Say "car-controlled", never "identical car" |
| Leakage | T1 single-lap close to 1.0 | Assert that no test fold group appears in training; statistics from training only; the permutation test |
| Q3 has small n (~16) | Wide CIs | Report per pairing; sign-flip test; claim only what p supports. A negative Q3 is an acceptable result |
| SSL gives no gain | E12 curves overlap | That's a result: "on this data, supervision across circuits is enough" |
| Partner availability or merge conflicts | — | Module ownership (§4.3). Shared modules (`evaluate.py`, `splits.py`, `ids.py`) are changed directly on `main`, no PR: pull first, run `tests/test_evaluate.py`, and say in the commit body what changed so the other person sees it on their next pull |
| Commit-policy penalty | Commits bunched together | Retired on 9 Nov: the TA and the professor confirmed the commit history doesn't count for the project |
| Too few wet laps for a test | < 10 wet laps per driver in most pair-seasons | E30 stays descriptive: the per-session table and the case studies |
| The risk index only measures pace | `C` tracks lap time almost one for one; deleted laps don't score higher | Report `K` on its own and `risk` residualised on lap-time rank. A failed validation is a result |

**Cut list.** Drop from the top when behind:
1. The optional extras: E14 and E26.
2. P11.5 reduced to two races (VER São Paulo 2024 and the 2026 Sepang race); E29 without the
   line-margin try.
3. E13 reduced to prototype accuracy and F9 (no retrieval mAP).
4. E04: M1b dropped, M2 at seed 0 only.
5. E09 reduced to one figure.
6. E15 reduced to the 1024 grid, speed only.
7. E16 at seed 0 only.
8. E27 (b) dropped (E19 still gives k = 1).
9. E19 dropped.
10. E25 reduced to the car-agnostic variant.

**Never cut:** E01–E03, E05–E07, E10, E11 + E12 (at least one curve with and without pretraining),
E17, E20–E22, E24.

---

## 9. Report and presentation plan

### 9.1 Mid-evaluation deck (Mon 2 – Wed 4 Nov; 9–10 slides, ~10 min; A: slides 1–5, N: slides 6–10)
Ask Sai Aditya early about the expected format and length, and adjust this outline. The deck and the
mid-eval report are drafted in `report/midterm/` and kept current as results land. Their figures
are V1–V6 (`docs/VISUALS.md`).
1. **Title and the answer so far.** "Yes: from a single lap, on circuits never seen in training."
   Give the headline full-data number.
2. **The trap.** Predicting the driver = recognising the car. Our fix: restrict to teammates. E10:
   the share of errors that go to the teammate, against chance.
3. **Data.**
   - sessions, clean laps, ~4 Hz;
   - the cleaning funnel (F2);
   - why 1024 line-aligned points and not 200 (the apex-scatter number from §2.2).
4. **Benchmark.** Circuit folds, metrics, the pace-only row, the permutation test.
5. **Classical results.** The C0/C1/C2 table, the per-pair heatmap (F5), and a first look at the
   zone features and eigen-zones (E08, E09).
6. **Modern results.** CNN vs Transformer vs InceptionTime-lite vs classical, with CIs (F4) and cost.
7. **Is it really style?** Clean air, race→quali, S/T/B-only, the grid ablation, the permutation p
   (F6).
8. **What we changed from the proposal and why** (4 lines).
9. **Plan to the final.**
    - SSL pretraining (E11), learning curves and the style embedding;
    - unseen circuit + future season (E16);
    - Q3: first-time pairings (n ≈ 16) and the 2026 regulation reset (E25);
    - integrated-gradients track maps;
    - four added questions (Q6–Q9): style drift, teammate convergence, consistency and a per-lap
      risk index, and wet weather with the best wet drives;
    - the timeline to the first week of December.
10. **Backup: teammate convergence, first look** (E28, F15).

### 9.2 Final report (LaTeX, ~8–10 pages plus appendix; `report/final/`)
- Abstract
- 1 Introduction: the question and the car-confound argument
- 2 Related work:
  - driver fingerprinting on road cars;
  - time-series classification;
  - InceptionTime, TS2Vec, FaceNet, integrated gradients.
- 3 Data: source, 4 Hz, the cleaning funnel, line alignment, representations
- 4 Benchmark: tasks T1–T4, metrics, controls, leakage safeguards
- 5 Methods
  - 5.1 Classical
  - 5.2 Modern: the shared head, CNN/Transformer, SSL, metric learning, integrated gradients
- 6 Results
  - 6.1 Q1/Q2
  - 6.2 Is it style?
  - 6.3 Data efficiency and pretraining
  - 6.4 Embedding and car confound
  - 6.5 Q3 and the 2026 regulation reset
  - 6.6 Where style lives
  - 6.7 Added questions: style drift, teammate convergence, consistency and risk, and the rain
    (with the case studies)
- 7 **Five-axis comparison and recommendation:** accuracy, data efficiency, transfer, interpretability
  and cost. This is the proposal's promised "which method we would actually use"
- 8 Limitations: transductive centring, setups and engine maps, small Q3 n, 4 Hz resolution, layout
  changes, and a risk index that is a proxy (4 Hz throttle, no distance to the wall)
- 9 Conclusion
- AI-usage statement
- Appendix: per-pair tables, the DTW sweep, the grid ablation, the alignment check

**Figures.**
- F1 pipeline
- F2 cleaning funnel
- F3 teammate traces at one zone
- F4 T1 bar chart
- F5 per-pair heatmap
- F6 controls
- F7 learning curves
- F8 N-way confusion
- F9 prototype PCA
- F10 Q3 dot plot
- F11 track maps
- F12 agreement
- F13 DTW window curve
- F14 2026 reset dot plot
- F15 teammate convergence
- F16 pace gap against consistency gap
- F17 commitment against corrections, per driver
- F18 drift retention against years apart
- F19 same driver or same car: self-similarity heatmaps
- F20 within-season drift per pair-season
- F21 wet-race case studies
- F-PCA eigen-zones

The slide versions of these (V1–V14), and how to build each one, are planned in `docs/VISUALS.md`.

### 9.3 Final deck (15–16 slides, ~14 min + Q&A, trimmed to the slot; built from the report figures in the proposal deck's visual style)
1. Title and question
2. The trap (car confound, F8)
3. Data and pipeline (F1, F2)
4. Benchmark and controls design
5. Q1/Q2 headline (F4)
6. Is it style? (F6)
7. Where style lives (F11 track map)
8. A readable example: one pair, one corner, metres with a CI (E21)
9. Data efficiency and pretraining (F7)
10. Style embedding (F9)
11. Q3: does style follow the driver to a new team (F10), and through the 2026 reset (F14)?
12. Added questions: drift (F18, F19), convergence (F15), consistency and risk (F16, F17)
13. The best wet drives: what set them apart (F21)
14. **Five-axis table: what we'd use**
15. Limitations and next steps
16. Backup slides: DTW sweep, grid ablation, per-pair table, compute

Split: A presents 1–4, 8, 12 and 14; N presents 5–7, 9–11 and 13; both take Q&A.

### 9.4 Video (if required, like the proposal)
6–8 min, narrated over the final deck (OBS or a Google Slides recording), both voices. Upload it to
Drive and link it from the README and the report's title page.

### 9.5 Viva readiness (AI policy)
- The evals ask about results, findings and the theory of the methods, not the code (a TA, 20 Oct).
- In W6, each person walks through the other's modules and can re-derive the key choices: masked
  softmax, centring, line alignment, splits, integrated gradients.
- `docs/viva_notes.md` has three parts:
  1. what to understand for the mid-eval, with a time estimate per topic;
  2. what to add for the final;
  3. the 10 most likely questions with short answers (written in W6):
     - Why teammates?
     - Why is centring not leakage?
     - Why not DTW?
     - What does 0.99 on pairs mean?
     - Why does Q3 need the graph?
     - Why line-aligned grids?
     - …

---
## Appendix A: `AGENTS.md` (copy verbatim into the repo)

> The text below is the 7 Oct original. The repo's `AGENTS.md` is authoritative: rules 2 and 5 were
> updated on 9 Nov (TODO list, no card ownership, push after every commit, `main` only).

```markdown
# Rules for coding agents in this repository

1. Read docs/PLAN.md §3 (fixed decisions), §4 (conventions) and Appendix B (reference code) first.
   Do not change splits, metrics, lap filters, IDs or the input definition. If a change seems
   necessary, stop and write the proposal in docs/decisions.md for the humans to decide.
2. Work on one task card (docs/PLAN.md §6) at a time. When its "Done when" checks pass, update
   docs/STATUS.md and commit.
3. Port Appendix B code as printed; it was executed as written. Don't redesign it. If a block is
   wrong, one person may fix it alone, but only once the fix is fully verified: show what the old
   code got wrong, rerun the pilot (Appendix G) and every full-data result the block feeds, and
   write the change, the checks and the numbers that moved in docs/decisions.md.
4. Run every data/model script with --subset pilot first and compare with Appendix G. A mismatch
   beyond the stated tolerance is a bug: find it before running on full data.
5. Git: you commit as the human who owns this laptop, through the repository's git config
   identity only (PLAN §4.5). Commit only that person's cards. Never add Co-Authored-By,
   Claude-Session, "Generated with ..." lines or emojis, in commits or PR descriptions; never use
   --author / --trailer / GIT_AUTHOR_* overrides or --no-verify. If the commit-msg hook rejects a
   commit, fix the message. Subject: imperative, <= 70 chars, names the task (e.g. "Add 2.3
   braking-zone detection ..."). Body: wrapped at 80 columns, explains why.
6. Never commit data/, runs/, *.npz, *.npy, *.pt, FastF1 caches or notebook outputs over 1 MB.
   Never keep anything you need in /tmp (it is wiped on reboot).
7. Libraries: numpy, pandas, scipy, matplotlib, scikit-learn, torch, fastf1. Nothing else without a
   decision entry. Code should read like a strong student's: short functions, plain names, comments
   that say why, no framework layers.
8. Every script supports --quick (finishes in < 2 min) and --subset pilot. Run --quick before any
   full run.
9. Never use test-fold results to choose anything. Hyperparameters and early stopping use the
   validation circuits in splits/.
10. Seed everything (numpy Generator, torch.manual_seed) and write the seed into outputs.
11. Reported numbers come only from f1style.evaluate via results/summary.csv, never from ad hoc
    notebook code. Every model is scored on the same scored-lap set.
12. Long runs: nohup, mains power, log to runs/<exp_id>/log.txt, at most 8 CPU threads.
13. FastF1: never run two downloaders on one machine; never raise the budget above 350 calls/hour.
14. Report results faithfully, including bad ones. Do not keep tuning until a number "looks right".
```

## Appendix B: reference implementations

Every block below was executed **exactly as printed** on 7 Oct, by
`~/ff1_pilot_research/verify_2026-10-07/test_plan_b.py`. That script parses this file, runs the
blocks on the pilot data, and produced the numbers in Appendix G.

**Where each block goes:**
- B1 → `download.py`
- B2, B3 → `clean.py`; B3b → `laps.py`; B3c → `features.py`
- B4, B4b → `zones.py`
- B5:
  - `DriverHead` and `masked_ce` → `models.py`;
  - `teammate_mask`, `centre`, `fit_c2`, `c2_scores` and `fit_pair_models` → `classical.py`
- B6 → `evaluate.py`; B8 → `dtw.py`; B9 → `attribution.py`
- B10:
  - `ALIAS`, `FOLD_GROUP`, `circuit_key` and `LINEAGE` → `ids.py`;
  - the rest → `lineups.py`
- B11, B11b → `models.py`; B12 → `models.py` (`Decoder`) and `ssl.py` (`masked_recon_loss`)
- B13:
  - `group_means` and `LapData` → `data_torch.py`;
  - `predict`, `masked_acc`, `train_supervised` and `pair_scores` → `train.py`
- B14 → `splits.py`

All blocks assume these imports:
```
import os, json, time, copy, pickle, shutil, tempfile, collections
import numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F
import fastf1, fastf1.req as req
from scipy.signal import find_peaks
from sklearn.linear_model import LogisticRegression
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
```

### B1. Downloader: child fetch and parent pacing (unchanged from v1; re-run 7 Oct on 2018 R01 and 2021 S10)
```python
LAPCOLS = ["Time", "Driver", "DriverNumber", "LapTime", "LapNumber", "Stint", "PitOutTime", "PitInTime",
           "Sector1Time", "Sector2Time", "Sector3Time", "SpeedI1", "SpeedI2", "SpeedFL", "SpeedST",
           "IsPersonalBest", "Compound", "TyreLife", "FreshTyre", "Team", "LapStartTime", "TrackStatus",
           "Position", "Deleted", "IsAccurate"]

def fetch_one(year, rnd, ses, raw_dir):              # child: python -m f1style.download one 2019 10 Q
    cache = tempfile.mkdtemp(prefix="ff1_")             # fresh cache per session, deleted below
    fastf1.Cache.enable_cache(cache); fastf1.set_log_level("ERROR")
    calls = [0]; orig = req._SessionWithRateLimiting.send
    def send(self, r, **kw):
        calls[0] += 1
        return orig(self, r, **kw)
    req._SessionWithRateLimiting.send = send
    stem = f"{raw_dir}/{year}_{rnd:02d}_{ses}"
    try:
        s = fastf1.get_session(year, rnd, ses); s.load(weather=False, messages=False)
        laps = pd.DataFrame(s.laps[[c for c in LAPCOLS if c in s.laps.columns]])  # raises if load failed silently
        if laps.empty:
            raise RuntimeError("no laps")
        arrs = {}
        for d in s.drivers:
            if d in s.car_data:
                c = s.car_data[d]
                arrs[f"car_{d}"] = np.column_stack([c.SessionTime.dt.total_seconds(), c.Speed, c.RPM, c.nGear,
                                                    c.Throttle, c.Brake.astype(float), c.DRS]).astype(np.float32)
            if d in s.pos_data:                          # absent e.g. for 2018 Australia R
                p = s.pos_data[d]
                arrs[f"pos_{d}"] = np.column_stack([p.SessionTime.dt.total_seconds(), p.X, p.Y, p.Z]).astype(np.float32)
        try:
            corners = s.get_circuit_info().corners[["Number", "Letter", "Distance", "X", "Y"]]
        except Exception:
            corners = None                               # e.g. 2020 Sakhir outer loop
        with open(stem + ".pkl.tmp", "wb") as f:
            pickle.dump(dict(laps=laps, corners=corners, event=s.event.EventName, year=year, round=rnd, session=ses), f)
        with open(stem + ".npz.tmp", "wb") as f:
            np.savez_compressed(f, **arrs)
        os.replace(stem + ".pkl.tmp", stem + ".pkl"); os.replace(stem + ".npz.tmp", stem + ".npz")
        out = dict(status="ok", laps=len(laps), drivers=sum(k.startswith("car_") for k in arrs),
                   has_pos=any(k.startswith("pos_") for k in arrs), has_corners=corners is not None)
    except Exception as e:
        out = dict(status=f"failed:{type(e).__name__}", error=str(e)[:200])
    shutil.rmtree(cache, ignore_errors=True)
    print(json.dumps(dict(out, calls=calls[0])))

def wait_for_budget(ledger, budget=350, worst_case=22):  # parent
    while True:
        led = pd.read_csv(ledger) if os.path.exists(ledger) else pd.DataFrame(columns=["t", "calls"])
        used = led.loc[led.t > time.time() - 3600, "calls"].sum()
        if used + worst_case <= budget:
            return
        time.sleep(60)
# parent loop: for each row to fetch: wait_for_budget(); r = subprocess.run([sys.executable, "-m", "f1style.download",
# "one", str(y), str(rnd), ses], timeout=900, capture_output=True, text=True); parse the last stdout line as JSON
# (on timeout: status="failed:timeout", calls=22); append (time.time(), calls) to the ledger; update and save the manifest.
```

### B2. Lap-level flags (§3.3 steps 1–2)
```python
def gap_to_car_ahead(laps):
    """Seconds since the previous car (any car) crossed the line. A cheap traffic proxy."""
    t = laps["Time"].dt.total_seconds().to_numpy(); order = np.argsort(t)
    gap = np.full(len(t), np.nan); gap[order[1:]] = np.diff(t[order]); return gap

def lap_flags(laps, ses):
    """Lap-level columns plus one boolean column per check (True = fails it). Use f["first"], not f.first."""
    L = laps.copy()
    L["t_end"] = L["Time"].dt.total_seconds(); L["t_start"] = L["LapStartTime"].dt.total_seconds()
    L["lap_time_s"] = L["LapTime"].dt.total_seconds(); L["gap_end"] = gap_to_car_ahead(L)
    L = L.sort_values(["Driver", "LapNumber"]); L["gap_start"] = L.groupby("Driver")["gap_end"].shift(1)
    f = pd.DataFrame(index=L.index)
    f["pit"] = L["PitInTime"].notna() | L["PitOutTime"].notna()
    f["status"] = L["TrackStatus"].astype(str) != "1"
    f["first"] = (L["LapNumber"] <= 1) | L["lap_time_s"].isna()
    f["inaccurate"] = ~L["IsAccurate"].eq(True)
    f["deleted"] = L["Deleted"].eq(True) if "Deleted" in L else False
    best = L.loc[~f[["pit", "status", "first", "inaccurate", "deleted"]].any(axis=1), "lap_time_s"].min()
    f["slow"] = ~(L["lap_time_s"] < (1.07 if ses in ("R", "S") else 1.03) * best)
    return L, f
```

### B3. Channel cleaning and the line-aligned 1024-point grid (§3.3 step 4, §3.4)
```python
N = 1024; GRID = (np.arange(N) + 0.5) / N

def clean_car(car):
    """Fix the feed's error codes once per driver: throttle 104 -> interpolated, gear outside 0..8 -> held."""
    c = car.astype(np.float64)
    thr = np.where(c[:, 4] > 100, np.nan, c[:, 4])
    c[:, 4] = pd.Series(thr).interpolate(limit_direction="both").to_numpy()
    gear = np.where((c[:, 3] < 0) | (c[:, 3] > 8), np.nan, c[:, 3])
    c[:, 3] = pd.Series(gear).ffill().bfill().to_numpy()
    return c

def lap_channels(car, t0, t1):
    """car: one driver's cleaned (n, 7) array; t0, t1: the lap's line crossings (session seconds).
    Returns (grid (1024, 5) = speed, throttle, brake, gear, rpm; length_m; inner rows) or None."""
    i0 = np.searchsorted(car[:, 0], t0) - 1; i1 = np.searchsorted(car[:, 0], t1, side="right") + 1
    if i0 < 0 or i1 > len(car):
        return None                                   # no sample before the start or after the end
    c = car[i0:i1]; inner = c[(c[:, 0] > t0) & (c[:, 0] < t1)]
    if len(inner) < 50 or np.diff(c[:, 0]).max() > 2:
        return None
    tt = np.concatenate([[t0], inner[:, 0], [t1]])    # add samples at exactly the two line crossings
    ch = [np.interp(tt, c[:, 0], c[:, j]) for j in (1, 4, 5, 3, 2)]
    ch[3] = np.round(ch[3])                           # gear stays an integer at the crossings
    dist = np.concatenate([[0], np.cumsum(0.5 * (ch[0][1:] + ch[0][:-1]) / 3.6 * np.diff(tt))])  # trapezoid, m
    rel = dist / dist[-1]
    return np.column_stack([np.interp(GRID, rel, x) for x in ch]), dist[-1], inner
```

### B3b. One session → lap rows + R-lap array (§3.3 steps 3–6)
```python
def build_session(stem):
    meta = pickle.load(open(stem + ".pkl", "rb")); raw = np.load(stem + ".npz"); ses = meta["session"]
    L, f = lap_flags(meta["laps"], ses)
    relaxed = ~(f["pit"] | f["status"] | f["first"])
    is_clean = ~(f["inaccurate"] | f["deleted"] | f["slow"])
    cars, got = {}, []
    for i, lap in L[relaxed].iterrows():
        key = f"car_{lap.DriverNumber}"
        if key not in raw.files:
            continue
        if key not in cars:
            cars[key] = clean_car(raw[key])
        r = lap_channels(cars[key], lap.t_start, lap.t_end)
        if r is not None:
            got.append((i, *r))
    lengths = [length for i, _, length, _ in got if is_clean[i]]
    if not lengths:
        return pd.DataFrame(), np.zeros((0, N, 5), np.float16)
    med = np.median(lengths)
    sid = f"{meta['year']}_{meta['round']:02d}_{ses}"
    rows, X = [], []
    for i, grid, length, inner in got:
        if abs(length / med - 1) > 0.03:
            continue
        lap = L.loc[i]
        rows.append(dict(lap_uid=f"{sid}_{lap.Driver}_{int(lap.LapNumber):03d}", session_id=sid, year=meta["year"],
                         rnd=meta["round"], ses=ses, event=meta["event"], driver=lap.Driver,
                         driver_number=str(lap.DriverNumber), team=lap.Team, lap=int(lap.LapNumber),
                         t_start=lap.t_start, t_end=lap.t_end, lap_time_s=lap.lap_time_s, compound=lap.Compound,
                         tyre_life=lap.TyreLife, gap_start=lap.gap_start, gap_end=lap.gap_end, length_m=length,
                         clean=bool(is_clean[i]), **lap_features(inner)))
        X.append(grid.astype(np.float16))
    return pd.DataFrame(rows), np.stack(X)
# build_all: concatenate all sessions; add circuit and fold_group from the manifest; add_lineups (B10);
# push_k = laps[clean].groupby(["session_id", "driver"]).t_end.rank(method="first"); clean_air = (gap_start >= 2) & (gap_end >= 2)
```

### B3c. The 12 lap aggregates + 2 pace features (Appendix C1; the pilot's `lap_features`)
```python
STYLE = ["full_thr", "partial_thr", "coast", "brake_frac", "brake_events_km", "thr_mean",
         "thr_jerk", "upshift_rpm", "downshift_rpm", "decel_mean", "brake_to_thr_s", "min_gear_mean"]
PEDAL = ["full_thr", "partial_thr", "coast", "brake_frac", "brake_events_km", "thr_mean", "thr_jerk",
         "brake_to_thr_s", "decel_mean"]
GEAR_RPM = ["upshift_rpm", "downshift_rpm", "min_gear_mean"]
PACE = ["lap_time_s", "v_max", "v_mean"]

def lap_features(car):                                # native samples strictly inside the lap
    t, v, rpm, gear, thr, brk, drs = car.T
    thr = np.clip(thr, 0, 100)
    dt = np.diff(t, append=t[-1]); ds = v / 3.6 * dt; dist = np.cumsum(ds); L = dist[-1]
    w = ds / max(L, 1); on = brk > 0.5
    starts = np.flatnonzero(on[1:] & ~on[:-1]) + 1
    up = np.flatnonzero(np.diff(gear) > 0); dn = np.flatnonzero(np.diff(gear) < 0)
    acc = np.gradient(v / 3.6, t)
    b2t = []                                          # time from brake release to throttle >= 50 %
    for r in np.flatnonzero(~on[1:] & on[:-1]) + 1:
        k = np.flatnonzero(thr[r:] >= 50)
        if len(k):
            b2t.append(t[r + k[0]] - t[r])
    mins = [gear[i:j].min() for i, j in zip(starts, list(starts[1:]) + [len(gear)]) if j > i]
    return dict(
        full_thr=np.sum(w * (thr >= 98)), partial_thr=np.sum(w * ((thr > 10) & (thr < 98))),
        coast=np.sum(w * ((thr <= 10) & ~on)), brake_frac=np.sum(w * on),
        brake_events_km=len(starts) / (L / 1000), thr_mean=np.sum(w * thr),
        thr_jerk=np.mean(np.abs(np.diff(thr))),
        upshift_rpm=rpm[up].mean() if len(up) else np.nan,
        downshift_rpm=rpm[dn].mean() if len(dn) else np.nan,
        decel_mean=-acc[on].mean() if on.any() else np.nan,
        brake_to_thr_s=np.median(b2t) if b2t else np.nan,
        min_gear_mean=np.mean(mins) if mins else np.nan,
        v_max=v.max(), v_mean=np.sum(w * v))
```

### B4. Braking zones (unchanged from v1)
```python
def braking_zones(mean_speed):                       # (1024,) speed channel of the session mean trace
    v3 = np.concatenate([mean_speed] * 3)            # periodic lap: a minimum near the line must still be found
    pk, _ = find_peaks(-v3, prominence=15, distance=15)
    return np.sort(pk[(pk >= N) & (pk < 2 * N)] - N)  # grid indices; zone_rel = (idx + 0.5) / N
```

### B4b. Zone windows from continuous telemetry, and the 10 zone features (Appendix C2)
*Changed 26 Oct: the apex is searched within ±50 m of the zone (`APEX`), not the whole window. The whole-window
search found the next, slower corner when two zones are < ~200 m apart, in 26% of the full data's windows
(`docs/decisions.md`, 26 Oct). G4 lists the numbers before and after.*
```python
OFF = np.arange(-300, 200, 5.0)                       # 100 points, 5 m apart, around the zone position
APEX = slice(50, 71)                                  # -50 m to +50 m: where this zone's apex can be

def session_distance(car):
    """Cumulative distance (m) over a driver's whole session, so a window may cross the start/finish line."""
    t, v = car[:, 0], car[:, 1]
    return np.concatenate([[0], np.cumsum(0.5 * (v[1:] + v[:-1]) / 3.6 * np.diff(t))])

def zone_windows(car, cum, t_start, length_m, zone_rel):
    """(n_zones, 100, 5) windows [speed, throttle, brake, gear, rpm] of one lap; NaN if outside the data."""
    d0 = np.interp(t_start, car[:, 0], cum)
    out = np.full((len(zone_rel), len(OFF), 5), np.nan)
    for k, zr in enumerate(zone_rel):
        d = d0 + zr * length_m + OFF
        if d[0] >= cum[0] and d[-1] <= cum[-1]:
            out[k] = np.column_stack([np.interp(d, cum, car[:, j]) for j in (1, 4, 5, 3, 2)])
    return out

def zone_features(w):
    """F-zone (Appendix C2) from one (100, 5) window, relative to the lap's own apex (speed minimum)."""
    v, thr, brk, gear, rpm = w.T
    if np.isnan(v).any():
        return None
    ia = APEX.start + int(np.argmin(v[APEX])); on = brk > 0.5; ms = v / 3.6
    acc = ms * np.gradient(ms, 5.0)                   # a = v dv/ds, m/s^2
    b = np.flatnonzero(on[:ia + 1])                   # braking points up to the apex
    if len(b):
        s0 = b[-1]
        while s0 > 0 and on[s0 - 1]:
            s0 -= 1                                   # back to the start of the last braking run
        onset = (ia - s0) * 5.0
    else:
        onset = np.nan                                # lift-only corner
    after = np.arange(len(v)) > ia
    def dist_after_apex(cond):
        k = np.flatnonzero(cond & after)
        return (k[0] - ia) * 5.0 if len(k) else np.nan
    g = np.round(gear); dn = np.flatnonzero(np.diff(g) < 0) + 1
    return dict(brake_onset_m=onset, brake_len_s=np.sum(5.0 / np.maximum(ms[on], 1.0)),
                decel_mean=-acc[on].mean() if on.any() else np.nan,
                decel_peak=-acc[on].min() if on.any() else np.nan, v_apex=v[ia],
                thr_on_m=dist_after_apex(thr >= 20), thr_full_m=dist_after_apex(thr >= 95),
                coast_m=5.0 * np.sum((thr[:ia] <= 10) & ~on[:ia]),
                downshift_rpm=rpm[dn].mean() if len(dn) else np.nan, gear_min=g.min())
```

### B5. Teammate-masked head, C2, per-pair C0/C1, centring
```python
class DriverHead(nn.Module):
    def __init__(self, dim, n_drivers):
        super().__init__(); self.W = nn.Linear(dim, n_drivers, bias=False)
    def forward(self, z):
        return self.W(z)                              # raw logits; the mask is applied in the loss

def masked_ce(logits, y, mask):                       # mask[i, d]: driver d is in lap i's team-session
    return F.cross_entropy(logits.masked_fill(~mask, -1e9), y)

def teammate_mask(laps, drivers):
    D = {d: i for i, d in enumerate(drivers)}
    mask = np.zeros((len(laps), len(drivers)), bool)
    drv = laps.driver.to_numpy()
    for _, rows in laps.groupby("team_session").indices.items():
        mask[np.ix_(rows, sorted({D[d] for d in drv[rows]}))] = True
    return mask

def centre(laps, cols):
    """Subtract each feature's mean over the session's clean laps; NaN becomes 0 (= the session mean)."""
    mean = laps[laps.clean].groupby("session_id")[cols].mean()
    return (laps[cols] - mean.reindex(laps.session_id).to_numpy()).fillna(0.0)

def fit_c2(X, y, mask, lam):
    """Global teammate-masked logistic regression: W (n_features, n_drivers), no bias, L-BFGS."""
    W = torch.zeros(X.shape[1], mask.shape[1], requires_grad=True)
    Xt, yt, mt = torch.tensor(X, dtype=torch.float32), torch.tensor(y), torch.tensor(mask)
    opt = torch.optim.LBFGS([W], max_iter=200, line_search_fn="strong_wolfe")
    def closure():
        opt.zero_grad(); loss = masked_ce(Xt @ W, yt, mt) + lam * (W ** 2).sum(); loss.backward(); return loss
    opt.step(closure)
    return W.detach().numpy()

def c2_scores(X, W, a, b):                            # a, b: driver indices of each lap's A and B
    L = X @ W
    return L[np.arange(len(X)), a] - L[np.arange(len(X)), b]

def fit_pair_models(train, test, feats, seed=0):
    """Per pair-season C0/C1. Each model scores ONLY its own pair-season's test laps (v1's bug was not doing this)."""
    makers = {"C1-LR": lambda: LogisticRegression(C=0.3, max_iter=2000), "C1-LDA": LinearDiscriminantAnalysis,
              "C1-SVM": lambda: SVC(C=1, gamma="scale"),
              "C1-RF": lambda: RandomForestClassifier(300, min_samples_leaf=5, random_state=seed, n_jobs=8)}
    out = []
    for ps, g in train[train.pair_season.notna()].groupby("pair_season"):
        t = test[test.pair_season == ps]
        y = (g.driver == ps.split("_")[2]).to_numpy()
        if len(g) < 100 or len(t) == 0 or y.all() or not y.any():
            continue
        for name, cols, make in [("C0", ["lap_time_s"], LogisticRegression)] + [(n, feats, m) for n, m in makers.items()]:
            sc = StandardScaler().fit(g[cols]); m = make().fit(sc.transform(g[cols]), y); Z = sc.transform(t[cols])
            s = m.predict_proba(Z)[:, 1] - 0.5 if name == "C1-RF" else m.decision_function(Z)
            out.append(pd.DataFrame({"lap_uid": t.lap_uid.to_numpy(), "model": name, "s": s}))
    return pd.concat(out, ignore_index=True)
```

### B6. Evaluation: scored set, pair metrics, circuit bootstrap, permutation test (replaces v1 B6/B7)
```python
def scored_laps(laps, folds, min_train=100):
    """T1 scored set: clean R/Q test laps whose pair-season has >= 100 clean R+S training laps in that fold."""
    c = laps[laps.clean]; out = []
    for k, f in folds.items():
        n = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["train"])].pair_season.value_counts()
        te = c[c.fold_group.isin(f["test"]) & c.ses.isin(["R", "Q"]) & c.pair_season.isin(n.index[n >= min_train])]
        out.append(pd.DataFrame({"lap_uid": te.lap_uid.to_numpy(), "fold": int(k), "split": te.ses.to_numpy()}))
    return pd.concat(out, ignore_index=True)

def hit(x):                                           # a lap or pair is right if x > 0; a tie counts half
    return (x > 0) + 0.5 * (x == 0)

def pair_metrics(p):
    """Reference (slow) version. p: pair_season, team_session, fold_group, driver, key, s (A minus B)."""
    out = []
    for ps, g in p.groupby("pair_season"):
        isA = (g.driver == ps.split("_")[2]).to_numpy()
        a = g[isA].set_index(["team_session", "key"]).s; b = g[~isA].set_index(["team_session", "key"]).s
        j = a.to_frame("a").join(b.to_frame("b"), how="inner")
        out.append(dict(pair_season=ps, single=0.5 * (hit(g.s[isA]).mean() + hit(-g.s[~isA]).mean()),
                        pairs=hit(j.a - j.b).mean() if len(j) else np.nan, n=len(g), n_pairs=len(j)))
    return pd.DataFrame(out)

def _counts(p):
    """Per (fold_group, pair_season): laps and hits of A and B, same-lap pairs and pair hits."""
    isA = p.driver.to_numpy() == p.pair_season.str.split("_").str[2].to_numpy()
    p = p.assign(isA=isA, ok=hit(np.where(isA, p.s, -p.s)))
    g = p.groupby(["fold_group", "pair_season", "isA"]).ok.agg(["size", "sum"]).unstack("isA", fill_value=0)
    a = p[p.isA].set_index(["team_session", "key"]); b = p[~p.isA].set_index(["team_session", "key"])
    j = a[["fold_group", "pair_season", "s"]].join(b[["s"]].rename(columns={"s": "sb"}), how="inner")
    pr = j.assign(win=hit(j.s - j.sb)).groupby(["fold_group", "pair_season"]).win.agg(["size", "sum"])
    st = pd.DataFrame({"nA": g[("size", True)], "cA": g[("sum", True)], "nB": g[("size", False)], "cB": g[("sum", False)]})
    return st.join(pr.rename(columns={"size": "nP", "sum": "cP"})).fillna(0)

def _macro(M):                                        # M: (..., n_pair_seasons, 6) summed counts
    with np.errstate(invalid="ignore", divide="ignore"):
        single = 0.5 * (M[..., 1] / M[..., 0] + M[..., 3] / M[..., 2]); pairs = M[..., 5] / M[..., 4]
    return np.nanmean(single, -1), np.nanmean(pairs, -1)

def summarise(p, n_boot=1000, n_perm=1000, seed=0, min_laps=20):
    """Macro single-lap and same-lap-pair accuracy over eligible pair-seasons, circuit bootstrap CIs, permutation p."""
    rng = np.random.default_rng(seed)
    st = _counts(p); tot = st.groupby("pair_season").sum()
    keep = tot.index[(tot.nA >= min_laps) & (tot.nB >= min_laps)]
    st = st[st.index.get_level_values("pair_season").isin(keep)]
    grp = st.index.get_level_values("fold_group").unique()
    T = np.zeros((len(grp), len(keep), 6))
    T[grp.get_indexer(st.index.get_level_values("fold_group")), keep.get_indexer(st.index.get_level_values("pair_season"))] = \
        st[["nA", "cA", "nB", "cB", "nP", "cP"]].to_numpy()
    single, pairs = _macro(T.sum(0))
    W = rng.multinomial(len(grp), np.ones(len(grp)) / len(grp), size=n_boot)   # how often each circuit is drawn
    bs, bp = _macro(np.einsum("bc,cpk->bpk", W, T))
    q = p[p.pair_season.isin(keep)].reset_index(drop=True)                      # permutation test
    ts = pd.factorize(q.team_session)[0]; code, names = pd.factorize(q.pair_season)
    isA = q.driver.to_numpy() == names.str.split("_").str[2].to_numpy()[code]
    sv = q.s.to_numpy(); pos, neg = hit(sv), hit(-sv)
    order = np.argsort(ts, kind="stable"); null = np.empty(n_perm)
    for k in range(n_perm):
        perm = np.lexsort((rng.random(len(q)), ts))  # positions grouped by team-session, shuffled within
        lab = np.empty(len(q), bool); lab[perm] = isA[order]                    # same label counts per team-session
        ok = np.where(lab, pos, neg)
        nA = np.bincount(code, lab, len(names)); cA = np.bincount(code, lab * ok, len(names))
        nB = np.bincount(code, ~lab, len(names)); cB = np.bincount(code, ~lab * ok, len(names))
        with np.errstate(invalid="ignore", divide="ignore"):
            null[k] = np.nanmean(0.5 * (cA / nA + cB / nB))
    return dict(single=single, single_lo=np.percentile(bs, 2.5), single_hi=np.percentile(bs, 97.5),
                pairs=pairs, pairs_lo=np.nanpercentile(bp, 2.5), pairs_hi=np.nanpercentile(bp, 97.5),
                perm_p=(1 + np.sum(null >= single)) / (n_perm + 1), n_pair_seasons=len(keep),
                n_laps=int(T[..., [0, 2]].sum()), n_pairs=int(T[..., 4].sum()))
# Before calling summarise: join the prediction file to the lap table (pair_season, team_session, fold_group, driver)
# and set key = lap for R/S and push_k for Q.
```

### B8. Banded DTW, vectorised over all (test, train) pairs (unchanged from v1)
```python
def dtw_all(A, B, w):                                # A (n, L), B (m, L); squared cost; Sakoe-Chiba band w
    n, L = A.shape; m = B.shape[0]
    a = np.repeat(A, m, axis=0); b = np.tile(B, (n, 1))
    prev = np.full((len(a), L + 1), np.inf); prev[:, 0] = 0
    for i in range(1, L + 1):
        cur = np.full((len(a), L + 1), np.inf)
        for j in range(max(1, i - w), min(L, i + w) + 1):
            cur[:, j] = (a[:, i - 1] - b[:, j - 1]) ** 2 + np.minimum(np.minimum(prev[:, j], cur[:, j - 1]), prev[:, j - 1])
        prev = cur
    return prev[:, L].reshape(n, m)                  # w = 0 is plain squared Euclidean distance
```

### B9. Integrated gradients (unchanged from v1)
```python
def integrated_gradients(model, x, base, a, b, steps=32):
    alphas = torch.linspace(0, 1, steps).view(-1, 1, 1)
    path = (base + alphas * (x - base)).requires_grad_(True)    # (steps, C, T)
    logits = model(path)
    (logits[:, a] - logits[:, b]).sum().backward()
    return (x - base) * path.grad.mean(0, keepdim=True)         # (1, C, T); sum ≈ f(x) - f(base)
# base = the session-mean lap normalised the same way: first half (m_s - mu)/sigma, residual half 0
```

### B10. Circuit keys, lineages, lineups and the teammate graph (§3.1, §3.5)
```python
ALIAS = {"Miami Gardens": "Miami", "Yas Marina": "Yas Island", "Marina Bay": "Singapore", "Monte Carlo": "Monaco"}
FOLD_GROUP = {"Sakhir Outer": "Sakhir"}

def circuit_key(location, event_name):
    return "Sakhir Outer" if event_name == "Sakhir Grand Prix" else ALIAS.get(location, location)

LINEAGE = {"Mercedes": "MER", "Ferrari": "FER", "Red Bull Racing": "RBR", "Red Bull": "RBR", "McLaren": "MCL",
           "Williams": "WIL", "Haas F1 Team": "HAA", "Haas": "HAA",
           "Force India": "AMR", "Racing Point Force India": "AMR", "Racing Point": "AMR", "Aston Martin": "AMR",
           "Sauber": "SAU", "Alfa Romeo Racing": "SAU", "Alfa Romeo": "SAU", "Kick Sauber": "SAU",
           "Stake F1 Team Kick Sauber": "SAU", "Audi": "SAU", "Toro Rosso": "RB2", "Scuderia Toro Rosso": "RB2",
           "AlphaTauri": "RB2", "Scuderia AlphaTauri": "RB2", "RB": "RB2", "RB F1 Team": "RB2",
           "Visa Cash App RB": "RB2", "Racing Bulls": "RB2", "Renault": "ALP", "Alpine": "ALP", "Alpine F1 Team": "ALP",
           "Cadillac": "CAD", "Cadillac F1 Team": "CAD"}

def add_lineups(laps):
    """Adds lineage, team_session and pair_season (NaN unless the team-session is scorable, §3.5)."""
    laps = laps.copy()
    laps["team"] = laps.groupby(["session_id", "driver"]).team.transform(lambda s: s.ffill().bfill())
    unknown = sorted(set(laps.team.dropna()) - set(LINEAGE))
    if unknown or laps.team.isna().any():
        raise KeyError(f"unmapped or missing team names {unknown}: extend LINEAGE")
    laps["lineage"] = laps.team.map(LINEAGE)
    laps["team_session"] = laps.session_id + "_" + laps.lineage
    ts = laps.drop_duplicates(["team_session", "driver"])
    n_ts = ts.groupby(["year", "lineage", "driver"]).size()     # team-sessions per driver and team-season
    def pair(g):
        d = sorted(g.driver)
        y, lin = g.year.iloc[0], g.lineage.iloc[0]
        if len(d) != 2 or min(n_ts[(y, lin, x)] for x in d) < 3:
            return np.nan
        return f"{y}_{lin}_{d[0]}_{d[1]}"
    laps["pair_season"] = laps.team_session.map(ts.groupby("team_session")[["year", "lineage", "driver"]].apply(pair))
    return laps

def season_tables(laps):
    """Primary lineage per (driver, year), teammate edges per year, and season-to-season moves."""
    ts = laps.drop_duplicates(["team_session", "driver"])
    cnt = ts.groupby(["driver", "year", "lineage"]).agg(n=("team_session", "size"), last=("session_id", "max")).reset_index()
    primary = cnt.sort_values(["n", "last"]).groupby(["driver", "year"]).lineage.last()
    e = laps.pair_season.dropna().drop_duplicates().str.split("_", expand=True)
    edges = pd.DataFrame({"year": e[0].astype(int), "lineage": e[1], "A": e[2], "B": e[3]}).reset_index(drop=True)
    moves = []
    for d, g in primary.groupby(level="driver"):
        items = list(g.droplevel("driver").sort_index().items())
        for (y0, l0), (y1, l1) in zip(items, items[1:]):
            moves.append(dict(driver=d, year=y1, prev_year=y0, prev=l0, lineage=l1, mover=l0 != l1))
    return primary, edges, pd.DataFrame(moves)

def graph_distance(edges, a, b):
    """Teammate links between a and b in an edge list [(A, B), ...]; None if not connected."""
    g = collections.defaultdict(set)
    for x, y in edges:
        g[x].add(y); g[y].add(x)
    dist, frontier = {a: 0}, [a]
    while frontier:
        nxt = []
        for u in frontier:
            for v in g[u] - dist.keys():
                dist[v] = dist[u] + 1; nxt.append(v)
        frontier = nxt
    return dist.get(b)

def q3_pairings(laps, min_laps=200):
    """First-time pairings per season; predictable = linked in earlier seasons and >= 200 earlier clean laps each."""
    primary, edges, moves = season_tables(laps)
    n_clean = laps[laps.clean].groupby(["driver", "year"]).size()
    mover = set(map(tuple, moves.loc[moves.mover, ["driver", "year"]].to_numpy())) if len(moves) else set()
    def prior(d, s):
        return int(n_clean[d][n_clean[d].index < s].sum()) if d in n_clean.index.get_level_values(0) else 0
    out = []
    for s in sorted(edges.year.unique()):
        past = edges[edges.year < s]; seen = set(zip(past.A, past.B))
        for r in edges[edges.year == s].itertuples():
            if (r.A, r.B) in seen:
                continue
            dist = graph_distance(list(zip(past.A, past.B)), r.A, r.B)
            out.append(dict(season=s, lineage=r.lineage, A=r.A, B=r.B, linked=dist is not None, graph_distance=dist,
                            predictable=dist is not None and min(prior(r.A, s), prior(r.B, s)) >= min_laps,
                            movers=",".join(d for d in (r.A, r.B) if (d, s) in mover)))
    return pd.DataFrame(out)
```

### B11. Architectures (unchanged from v1)
```python
def block(i, o, k, s):
    return nn.Sequential(nn.Conv1d(i, o, k, s, k // 2), nn.BatchNorm1d(o), nn.ReLU())

class CNN(nn.Module):                                # ~140k params with 50 driver rows
    def __init__(self, c_in=10, n_drivers=50, width=32):
        super().__init__(); w = width
        self.f = nn.Sequential(block(c_in, w, 9, 2), block(w, 2 * w, 7, 2), block(2 * w, 2 * w, 5, 1),
                               block(2 * w, 4 * w, 5, 2), block(4 * w, 4 * w, 3, 1))
        self.emb = nn.Linear(4 * w, 64); self.head = DriverHead(64, n_drivers)
    def embed(self, x):
        return self.emb(self.f(x).mean(-1))          # global average pool over distance
    def forward(self, x):
        return self.head(self.embed(x))

class PatchTransformer(nn.Module):                   # ~635k params
    def __init__(self, c_in=10, n_drivers=50, p=16, d=128, layers=3, heads=4, T=1024):
        super().__init__(); self.p, self.T = p, T
        self.proj = nn.Linear(c_in * p, d); self.pos = nn.Parameter(torch.zeros(1, T // p, d))
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, 0.1, batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers)
        self.emb = nn.Linear(d, 64); self.head = DriverHead(64, n_drivers)
    def embed(self, x):
        b = x.shape[0]
        z = x.unfold(2, self.p, self.p).permute(0, 2, 1, 3).reshape(b, self.T // self.p, -1)
        return self.emb(self.enc(self.proj(z) + self.pos).mean(1))
    def forward(self, x):
        return self.head(self.embed(x))
```

### B11b. InceptionTime-lite (M1b; tested 8 Oct: 254,528 parameters, ~83 s per 30k-lap epoch on mains)
```python
class Inception(nn.Module):
    def __init__(self, c_in, nf=32, ks=(9, 19, 39)):
        super().__init__()
        self.bottleneck = nn.Conv1d(c_in, nf, 1, bias=False)
        self.convs = nn.ModuleList([nn.Conv1d(nf, nf, k, padding=k // 2, bias=False) for k in ks])
        self.pool = nn.Sequential(nn.MaxPool1d(3, 1, 1), nn.Conv1d(c_in, nf, 1, bias=False))
        self.bn = nn.BatchNorm1d(nf * (len(ks) + 1))
    def forward(self, x):
        b = self.bottleneck(x)
        return F.relu(self.bn(torch.cat([c(b) for c in self.convs] + [self.pool(x)], 1)))

class InceptionLite(nn.Module):                      # M1b: stride-4 stem, 3 inception blocks, one residual
    def __init__(self, c_in=10, n_drivers=50, nf=32):
        super().__init__()
        self.stem = block(c_in, 4 * nf, 9, 4)          # 1024 -> 256 points
        self.blocks = nn.Sequential(Inception(4 * nf, nf), Inception(4 * nf, nf), Inception(4 * nf, nf))
        self.emb = nn.Linear(4 * nf, 64); self.head = DriverHead(64, n_drivers)
    def embed(self, x):
        h = self.stem(x)
        return self.emb(F.relu(self.blocks(h) + h).mean(-1))
    def forward(self, x):
        return self.head(self.embed(x))
```

### B12. Masked-span reconstruction (SSL)
```python
class Decoder(nn.Module):                            # CNN.f output (B, 4w, T/8) -> (B, C, T)
    def __init__(self, c_out=10, width=32):
        super().__init__(); self.net = nn.Sequential(nn.Upsample(scale_factor=8), nn.Conv1d(4 * width, c_out, 5, padding=2))
    def forward(self, h):
        return self.net(h)

def masked_recon_loss(trunk, decoder, x, frac=0.3, span=32):
    keep = (torch.rand(x.shape[0], 1, x.shape[2] // span) > frac).repeat_interleave(span, 2)   # (B, 1, T)
    recon = decoder(trunk(x * keep))
    return (((recon - x) ** 2) * ~keep).sum() / ((~keep).sum() * x.shape[1])  # loss on masked positions only
```

### B13. Torch data and the supervised training loop
```python
def group_means(laps, X, key="session_id"):
    """Mean trace over the clean laps of each group (session or team-session); returns (means, group index per lap)."""
    names, idx = np.unique(laps[key].to_numpy(), return_inverse=True)
    M = np.zeros((len(names), X.shape[1], X.shape[2]), np.float32); clean = laps.clean.to_numpy()
    for g in range(len(names)):
        r = np.flatnonzero((idx == g) & clean)
        M[g] = X[r if len(r) else np.flatnonzero(idx == g)].astype(np.float32).mean(0)
    return M, idx

class LapData:
    """Normalised (C, 1024) inputs built on the fly (§3.4). Statistics come from train_idx only."""
    def __init__(self, laps, X, train_idx, drivers, channels=(0, 1, 2, 3, 4), centring="session", seed=0):
        self.X, self.ch, self.centring = X, list(channels), centring
        self.y = laps.driver.map({d: i for i, d in enumerate(drivers)}).to_numpy()
        self.mask = teammate_mask(laps, drivers)
        if centring != "none":
            self.M, self.g = group_means(laps, X, "session_id" if centring == "session" else "team_session")
        sub = np.sort(np.random.default_rng(seed).choice(train_idx, min(5000, len(train_idx)), replace=False))
        x = X[sub].astype(np.float32)[:, :, self.ch]
        self.mu, self.sd = x.mean((0, 1)), x.std((0, 1)) + 1e-6
        if centring != "none":
            self.sdr = (x - self.M[self.g[sub]][:, :, self.ch]).std((0, 1)) + 1e-6
    def batch(self, idx):
        idx = np.sort(idx); x = self.X[idx].astype(np.float32)[:, :, self.ch]
        parts = [(x - self.mu) / self.sd]
        if self.centring != "none":
            parts.append((x - self.M[self.g[idx]][:, :, self.ch]) / self.sdr)
        z = np.ascontiguousarray(np.concatenate(parts, 2).transpose(0, 2, 1))
        return torch.from_numpy(z), torch.from_numpy(self.y[idx]), torch.from_numpy(self.mask[idx]), idx

def predict(model, data, idx, bs=1024):
    model.eval(); idx = np.sort(idx); out = []
    with torch.no_grad():
        for k in range(0, len(idx), bs):
            out.append(model(data.batch(idx[k:k + bs])[0]))
    model.train()
    return torch.cat(out).numpy(), idx

def masked_acc(model, data, idx):
    L, idx = predict(model, data, idx); L[~data.mask[idx]] = -np.inf
    return float((L.argmax(1) == data.y[idx]).mean())

def train_supervised(model, data, tr_idx, va_idx, lr, seed=0, max_epochs=15, patience=2, fixed_epochs=None,
                     warmup=False, log=print):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    opt = torch.optim.AdamW(model.parameters(), lr, weight_decay=1e-2)
    steps = max(1, len(tr_idx) // 256)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda st: min(1.0, (st + 1) / steps)) if warmup else None
    best, bad, state, hist = -1.0, 0, None, []
    for ep in range(fixed_epochs or max_epochs):
        t0 = time.time(); perm = rng.permutation(tr_idx); tot = 0.0
        for k in range(0, len(perm), 256):
            x, y, m, _ = data.batch(perm[k:k + 256])
            loss = masked_ce(model(x), y, m); opt.zero_grad(); loss.backward(); opt.step(); tot += loss.item() * len(y)
            if sched:
                sched.step()
        acc = masked_acc(model, data, va_idx) if fixed_epochs is None else np.nan
        hist.append(dict(epoch=ep, loss=tot / len(perm), val_acc=acc, sec=round(time.time() - t0, 1))); log(hist[-1])
        if fixed_epochs is None:
            if acc > best:
                best, bad, state = acc, 0, copy.deepcopy(model.state_dict())
            else:
                bad += 1
                if bad >= patience:
                    break
    if state is not None:
        model.load_state_dict(state)
    return model, pd.DataFrame(hist)

def pair_scores(model, data, idx, laps, drivers):
    """s = logit_A - logit_B for each lap's pair-season (A = alphabetically first driver)."""
    L, idx = predict(model, data, idx); D = {d: i for i, d in enumerate(drivers)}
    ps = laps.pair_season.to_numpy()[idx]
    a = np.array([D[p.split("_")[2]] for p in ps]); b = np.array([D[p.split("_")[3]] for p in ps])
    return pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[idx], "s": L[np.arange(len(idx)), a] - L[np.arange(len(idx)), b]})
```

### B14. T1 folds from the manifest (§3.6)
```python
def t1_folds(manifest, k=5):
    """Greedy circuit folds from session counts alone. Returns {"0": {"test", "val", "train"}, ...}."""
    n = manifest.ses.map({"R": 850, "S": 300, "Q": 0}).groupby(manifest.fold_group).sum()
    n = n.sort_index().sort_values(ascending=False, kind="stable")      # largest first, ties by name
    folds, tot = [[] for _ in range(k)], np.zeros(k)
    for g, laps in n.items():
        i = int(np.argmin(tot)); folds[i].append(g); tot[i] += laps
    out = {}
    for i in range(k):
        nxt = n[sorted(folds[(i + 1) % k])]
        val = sorted((nxt - nxt.median()).abs().sort_values(kind="stable").index[:3])
        out[str(i)] = dict(test=sorted(folds[i]), val=val, train=sorted(set(n.index) - set(folds[i]) - set(val)))
    return out
```

## Appendix C: feature definitions

### C1. The 12 lap aggregates (code: B3c)
All fractions are distance-weighted (weight = sample distance / lap length), on the lap's native
samples strictly inside the lap.

| Feature | Definition | Family |
|---|---|---|
| `full_thr` | share of distance with throttle ≥ 98% | PEDAL |
| `partial_thr` | share with 10% < throttle < 98% | PEDAL |
| `coast` | share with throttle ≤ 10% and brake off | PEDAL |
| `brake_frac` | share with brake on | PEDAL |
| `brake_events_km` | brake-on events per km | PEDAL |
| `thr_mean` | distance-weighted mean throttle | PEDAL |
| `thr_jerk` | mean absolute throttle change per sample | PEDAL |
| `brake_to_thr_s` | median time from brake release to throttle ≥ 50% | PEDAL |
| `decel_mean` | mean deceleration (m/s²) while braking, from the speed gradient | PEDAL |
| `upshift_rpm` | mean RPM at samples where the gear goes up | GEAR_RPM |
| `downshift_rpm` | mean RPM at samples where the gear goes down | GEAR_RPM |
| `min_gear_mean` | mean over braking events of the minimum gear until the next braking event | GEAR_RPM |

Pace (kept separate): `lap_time_s`, `v_max`, `v_mean`.

### C2. Per-zone features (code: B4b)
Computed on each 100-point window (5 m spacing). Apex = the lap's own speed minimum in the window.

| Feature | Definition |
|---|---|
| `brake_onset_m` | distance from the start of the last braking run before the apex to the apex. Smaller = brakes later. NaN for lift-only corners |
| `brake_len_s` | time with the brake on in the window |
| `decel_mean`, `decel_peak` | mean and peak deceleration while braking (a = v dv/ds) |
| `v_apex` | apex speed |
| `thr_on_m` | distance after the apex to throttle ≥ 20% |
| `thr_full_m` | distance after the apex to throttle ≥ 95% |
| `coast_m` | distance with throttle ≤ 10% and the brake off, before the apex |
| `downshift_rpm` | mean RPM at downshifts in the window |
| `gear_min` | minimum gear in the window |

## Appendix D: file schemas

- **D1 `data/manifest.csv`:** year, rnd, event, location, circuit, fold_group, ses, in_pilot, machine,
  status (`todo`, `ok`, `failed:<reason>`), attempts, laps, drivers, has_pos, has_corners, calls,
  fetched_at, sha1.
- **D2 `data/processed/laps.csv.gz`.** One row per relaxed lap; row i ↔ `X_lap[i]`. Columns:
  - IDs: lap_uid, session_id, year, rnd, ses, event, circuit, fold_group, driver, driver_number,
    team, lineage, team_session, pair_season, lap;
  - lap timing and condition: t_start, t_end, lap_time_s, compound, tyre_life, gap_start, gap_end,
    clean, clean_air, push_k, length_m;
  - features: the 12 `STYLE`, v_max, v_mean, and after P2.3 the 10 `zf_*`.
- **D3 `results/preds/*.csv.gz`:** lap_uid, s, exp_id, model, variant, fold, seed, split (R, Q,
  R_clean_air is derived) [, logit_<DRV> … for N-way].
- **D4 `results/summary.csv`:** exp_id, model, variant, seed, split, metric (single, pairs, top1, top3,
  teammate_share, chance_share, knn10, map, …), value, ci_lo, ci_hi, perm_p, n_pair_seasons, n_laps,
  n_pairs, git_commit (`-dirty` if the code had uncommitted changes), date (local time).
  `results/summary_inputs.json` holds, per experiment, the hash of the prediction files its rows came from.
- **D5 2026 files** (P1.5): `data/manifest_2026.csv` (D1 schema), `data/processed/laps_2026.csv.gz` (D2
  schema), `X_lap_2026.npy`, `session_means_2026.npz`.

## Appendix E: run order (command cheat sheet)

```bash
# once per machine
export F1STYLE_DATA=$PWD/data
python scripts/00_manifest.py                  # manifest + splits/t1_folds.json + t2a.json (committed)
nohup python scripts/01_download.py --machine A > runs/download_A.log 2>&1 &   # B on Neel's laptop
# pilot subset first (no download needed), then again without --subset after the merge (P1.3)
python scripts/02_build_dataset.py --subset pilot
python scripts/10_classical.py --exp E01 E02 --subset pilot
python scripts/20_supervised.py --model cnn --exp E03 --folds 0-4 --seed 0 --subset pilot
python scripts/60_tables.py                    # compare with Appendix G
# full data
python scripts/02_build_dataset.py && python scripts/02_build_dataset.py --zones
python scripts/03_make_splits.py               # T2b + T3 (only once, then committed)
python scripts/10_classical.py --exp E01 E02 E05 E06 E07
python scripts/20_supervised.py --model cnn --exp E03 --folds 0-4 --seed 0
python scripts/30_ssl.py --exp E11 --folds 0-4
python scripts/31_metric.py --exp E13
python scripts/40_q3.py --exp E17 E18 E19
python scripts/70_questions.py --exp E28       # W2: first look for the mid-eval
python scripts/70_questions.py --exp E29 E27   # W4, W5
python scripts/72_wet.py --exp E30             # W4
# W5 (Mon 9 Nov): the 2026 season, for E25 and the wet-race case studies
python scripts/00_manifest.py --season 2026
python scripts/01_download.py --manifest data/manifest_2026.csv
python scripts/02_build_dataset.py --season 2026
python scripts/40_q3.py --exp E25
python scripts/72_wet.py --cases
python scripts/50_attribution.py --exp E20 E21 E22
python scripts/60_tables.py
# every script: add --quick first
```

## Appendix F: checklists

**Mid-eval (Mon 2 – Wed 4 Nov; numbers frozen Thu 29 Oct).**
- [ ] Appendix G reproduced on the pilot subset (E01, E02, E03)
- [ ] Full data built (Gate 2), and the Gate 3 experiments in `summary.csv`
- [ ] E01–E07, E10, E23, E04, E08 and E09 in `summary.csv`
- [ ] E28 first look on the backup slide
- [ ] A pace-only row in every table
- [ ] Permutation p reported
- [ ] Slides use numbers from `results/` only
- [ ] V1–V6 built (`docs/VISUALS.md`), and the mid-eval report (`report/midterm/`)
- [ ] Both can explain the theory of every method on the slides (`docs/viva_notes.md`, part 1)
- [ ] Commits spread over at least 3 weeks, by both

**Final (first week of December; experiments frozen Wed 18 Nov).**
- [ ] Every never-cut experiment; deep ones on 3 seeds
- [ ] Five-axis table filled with evidence
- [ ] Q3 per-pairing table (both variants), and the E25 2026 table
- [ ] E27–E30 tables, F15–F21, and the risk index's validation (or why it couldn't run)
- [ ] Track maps
- [ ] Report PDF, slides and video link in the README
- [ ] Fresh-clone `--quick` run passes
- [ ] `claude_code_chat_history.md` and the README AI paragraph
- [ ] No data or checkpoints in git
- [ ] No AI trailers in any commit (`git log --format=%B | grep -i co-authored` returns nothing)

## Appendix G: expected numbers on the pilot subset (the regression test)

Produced on 7 Oct by running the Appendix B blocks exactly as printed
(`verify_2026-10-07/test_plan_b.py` and `cnn_g3.py`). Use them as follows:
1. Run your implementation with `--subset pilot`.
2. Compare it with these numbers.
3. **Counts must match exactly. Classical accuracies must match to ±0.01, deep ones to ±0.03.**
4. If something differs, find out why before running on full data.

### G0. The manifest and the frozen T1 folds
- **Manifest:** 370 rows, 32 circuits, 31 fold groups.
- **77 `in_pilot` rows:**
  - 2023: R 22 and Q 22;
  - 2024: R 22 (every round except 5 and 7) and Q 1 (round 1);
  - 2025: R 10 (rounds 1–10).
- **`splits/t1_folds.json` must equal this exactly.** The last column is the expected race-type laps
  (850 × R + 300 × S):

| Fold | Test fold groups | Validation | Expected laps |
|---|---|---|---|
| 0 | Hockenheim, Jeddah, Montréal, Sochi, Spielberg, Yas Island | Melbourne, Miami, Singapore | 30,650 |
| 1 | Budapest, Istanbul, Melbourne, Miami, Silverstone, Singapore | Barcelona, Mexico City, Suzuka | 30,650 |
| 2 | Barcelona, Las Vegas, Le Castellet, Mexico City, Sakhir, Suzuka | Baku, Lusail, Zandvoort | 31,450 |
| 3 | Austin, Baku, Lusail, Mugello, Nürburgring, São Paulo, Zandvoort | Imola, Monaco, Shanghai | 30,800 |
| 4 | Imola, Monaco, Monza, Portimão, Shanghai, Spa-Francorchamps | Jeddah, Montréal, Sochi | 30,700 |

Train = every other fold group. Each fold group is validation in exactly one fold. `Sakhir` includes
the 2020 `Sakhir Outer` race.

### G1. Lap table (P2.1)
- **Rows:** 54,064 relaxed laps, 47,230 of them clean.
  - R: 45,547 clean + 5,274 non-clean;
  - Q: 1,683 clean + 1,560 non-clean.
- **Per session (mean):**
  - R: 941.1 relaxed / 843.5 clean;
  - Q: 141.0 / 73.2.
- **Other checks:**
  - no NaN in `X_lap`; `lap_uid` unique;
  - 768 team-sessions and **35 pair-seasons**;
  - lineages: ALP, AMR, FER, HAA, MCL, MER, RB2, RBR, SAU, WIL.
- **Build time:** 30 s on mains (8 threads).
- **Race funnel** (laps left after each check, in order): raw 60,020 → pit 55,908 → status 51,601
  → first 51,054 → inaccurate 51,019 → deleted 51,019 → slow 45,708 → telemetry + length 45,547.
- **Quali funnel:** 7,686 → 3,490 → 3,299 → 3,250 → 3,250 → 3,250 → 1,688 → 1,683.

### G2. Lap features (clean R laps, medians)
| Feature | Median | Feature | Median |
|---|---|---|---|
| full_thr | 0.626 | upshift_rpm | 10,924 |
| partial_thr | 0.180 | downshift_rpm | 9,974 |
| coast | 0.043 | decel_mean | 14.75 |
| brake_frac | 0.164 | brake_to_thr_s | 1.18 |
| brake_events_km | 1.664 | min_gear_mean | 3.667 |
| thr_mean | 73.28 | v_max | 311.0 |
| thr_jerk | 5.368 | v_mean | 229.7 |

The largest NaN share in any feature on clean laps is 0.0.

### G3. T1 results (manifest folds, 5 folds pooled, seed 0)
- **Scored set:** 44,967 laps (R 43,313 in 34 eligible pair-seasons; Q 1,520 in 10). **Every model
  scores all of them.**
- **C2 λ** on fold-0 validation: 0 → 0.8220, **1e-5 → 0.8221 (chosen)**, 1e-4 → 0.8151,
  1e-3 → 0.8044.
- Each cell is single-lap / same-lap pairs, with the 95% CI of the single-lap number:

| Model | R | Q | R clean air |
|---|---|---|---|
| C0 pace | 0.530 [0.520, 0.540] / 0.592 | 0.554 / 0.618 | 0.521 / 0.604 |
| C1-LR | **0.851** [0.839, 0.862] / **0.926** | 0.770 / 0.848 | 0.841 / 0.910 |
| C1-LDA | 0.857 [0.844, 0.867] / 0.932 | 0.779 / 0.841 | 0.846 / 0.915 |
| C1-SVM | 0.838 [0.820, 0.849] / 0.913 | 0.777 / 0.843 | 0.830 / 0.897 |
| C1-RF | 0.836 [0.823, 0.845] / 0.910 | 0.761 / 0.825 | 0.829 / 0.895 |
| C2 | **0.834** [0.825, 0.845] / **0.923** | 0.764 / 0.818 | 0.831 / 0.915 |
| M1 (CNN) | **0.924** [0.912, 0.932] / **0.990** | 0.841 / 0.909 | 0.918 / 0.990 |

- Permutation p = 0.001 (= 1/1001, the floor) for every row.
- Runtime: E01 + E02 over 5 folds, 61 s.
- M1 per fold (best epoch, validation masked accuracy, s per epoch), with B13 as printed (lr 2e-3, width 32,
  patience 2): (2, 0.926, 22), (2, 0.951, 22), (5, 0.912, 22), (2, 0.932, 25), (1, 0.924, 26).
  That's about 2 min per fold for ~30k training laps on mains. Validation accuracy is noisy, which is
  why the lr tuning in §3.8 happens before E03's full run.

### G4. Other blocks
- **Braking zones (54 races):** 6–12 zones per race, mean 7.93.
- **Zone windows** (5 races: 2023 Bahrain, Monaco, Spa, Monza, São Paulo), with B4b's ±50 m apex search
  (26 Oct; the whole-window search of 7 Oct in brackets):
  - 31,162 windows; 4.9% cross the line;
  - median brake onset 125 m before the apex (125 m);
  - within-driver sd median 15.7 m, IQR 10.5–29.2 (15.5 m, 10.6–27.3).
- **NaN share of the zone features** (the same 5 races):
  - `thr_full_m` 10.4% (15.6%): full throttle not reached within +195 m;
  - `thr_on_m` 0.0% (4.5%);
  - `brake_onset_m` 0.1% (3.7%). The 7 Oct search's "lift-only corners" were mostly a wrong apex placed
    before the braking;
  - `downshift_rpm` 3.1% (3.1%; it doesn't depend on the apex);
  - the others ≈ 0.
- **Lineups (pilot):**
  - 35 edges;
  - 6 movers, all in 2025: COL WIL→ALP, HAM MER→FER, HUL HAA→SAU, OCO ALP→HAA, SAI FER→WIL,
    TSU RB2→RBR;
  - no predictable pairings, as expected: the pilot has no earlier seasons, so nothing is linked.
- **Parameters** (50 driver rows): CNN 140,512; Transformer 635,072; InceptionTime-lite 254,528.
  Per batch of 256 on mains: CNN 171 ms, InceptionTime-lite 705 ms.
- **2026 (B1 + B3b, 7 Oct):**
  - 2026 R01: 832 relaxed / 778 clean laps; the first 2026 sprint: 129 / 125;
  - no NaN;
  - new team names Audi and Cadillac.
- **Other checks:**
  - `dtw_all` with w = 0 equals squared Euclidean distance;
  - integrated gradients sum to within 1% of f(x) − f(base) (64 steps, two runs: 0.0307 vs 0.0309, 0.0542 vs 0.0548);
  - masked-reconstruction loss is finite;
  - a batch of 256 builds in 7–15 ms on mains.
