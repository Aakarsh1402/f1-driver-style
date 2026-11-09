> **Finished on Sat 31 Oct; kept as history.** Don't follow it. From 9 Nov the plan is `docs/TODO.md`.

# Mid-eval sprint: Wed 28 Oct – Sat 31 Oct (hard stop Sun 1 Nov, 12:00)

Written 28 Oct, after Neel's push of P5.1 and P5.2 (44039b9). Coding and runs only: the report, slides
and the final figures for the deck are done Sun 1 – Tue 3 Nov and are not in this file.

**Agents: read this whole file before any card. Until Sun 1 Nov it overrides the calendar in PLAN §5
(W3) and the commit pacing rules. The cards themselves (PLAN §6) and every rule in AGENTS.md still hold.**

## 0. Where we are (checked 28 Oct)

- 23 of the 50 cards are done (46%). The plan's mid-eval target is 28 (56%). The 5 left are P5.3, P5.4,
  P5.5 (coding, this file) and P6.2, P6.3 (report, slides, rehearsal: Sun–Tue).
- E03 (M1, full data, seed 0): single lap 0.930 [0.921, 0.940], same-lap pairs 0.986 (R); Q 0.861 / 0.955;
  clean air 0.929 / 0.984. Re-summarised from the prediction files on machine A on 28 Oct: identical.
- Both test files pass (`tests/test_evaluate.py`, `tests/test_data_torch.py`).
- All remaining coding cards belong to N. A's mid-eval coding cards are all done.

## 1. Rules for the sprint

1. **Who touches what.** Nobody waits for or reviews the other person's work, and there are no pull
   requests. That works only because the two lists of files below don't overlap.
   - **N only:** `f1style/data_torch.py`, `f1style/models.py`, `f1style/train.py`,
     `scripts/20_supervised.py`, `tests/test_data_torch.py`, every `results/preds/` file of a model M*,
     `results/tables/E03*`, `E04*`, `E23*`, `results/figures/F8*`, and `results/summary.csv` +
     `results/summary_inputs.json` (**until N's last push on Sat 31**).
   - **A only:** every other script and module, `report/`, `results/figures/V*`, `results/tables/E0[125789]*`
     and `E10.md`, `report/midterm/tables.md`.
   - **Shared, changed by nobody before the freeze:** `f1style/evaluate.py`, `f1style/plots.py`. If N finds
     a real bug in one: pull, fix, run `tests/test_evaluate.py`, and say in the commit body what changed
     (PLAN §8).
   - `docs/STATUS.md` and `docs/decisions.md`: each person edits only their own lines/entries.
2. **No commit limits until Sat 31 Oct.** The "1–3 cards per session" pacing and the weekly rhythm are
   waived. Finish the work in as few sessions as it takes.
3. **N: commit very regularly, and push after every commit.** Not at the end of the day, not at the end
   of the card: **every commit is pushed straight away.** Before this sprint N had 3 commits against A's
   43, and finished work sat unpushed on the laptop for days (P5.1 and P5.2 were done 21–22 Oct and pushed
   28 Oct). The grade counts the commit timeline, and an unpushed result doesn't exist for the other person.
   - Commit as soon as a unit in §2 is done: code that works on `--quick` and the pilot, or one finished
     run with its results. §2 lists ~12 commit points; that's the minimum, not the maximum. Smaller honest
     commits are better than fewer big ones (a code change, then the run it enables, separately).
   - Each commit is one real unit of work with its own message. No empty, cosmetic or split-for-the-count
     commits, and never `//` or another placeholder as a message: imperative subject naming the card
     (`Add 5.3 ...`), body wrapped at 80 columns saying why (AGENTS.md rule 5).
   - **After every commit, run exactly this, in this order:**
     ```
     git pull --rebase origin main
     python tests/test_evaluate.py && python tests/test_data_torch.py
     git push origin main
     ```
     If the push fails (credentials, network), say so to Neel at once and fix it before starting the next
     unit. Never start a long run with an unpushed commit on the laptop.
   - A long run ends with results but no commit: as soon as it finishes (or at the start of the next
     session), commit and push them, one commit per finished experiment (§2).
4. **Long runs:** nohup, mains power, performance profile, at most 8 threads (already set in
   `20_supervised.py`), logged to `runs/<exp>/log.txt`, always with `--resume`. One job at a time: chain
   them in one shell script (§2), don't run two in parallel. Stop the laptop sleeping, including when the
   lid closes: start the chain under
   `systemd-inhibit --what=sleep:idle:handle-lid-switch --mode=block --why="F1 runs" bash runs/<chain>.sh`.
5. **Every new option goes `--quick` → `--subset pilot` → full data** (AGENTS.md rules 4 and 8). Tuning
   uses fold 0's validation circuits only (rule 9); record each choice in `docs/decisions.md`.
6. **Names are an interface.** `60_tables.py` and `80_visuals.py` already look up these exact
   (exp, model, variant) names; anything else won't appear in the mid-eval tables:
   - `E05/M1` (R_clean_air) and `E06/M1` (Q), any single variant;
   - `E07/M1/stb`, `E07/M1/gear_rpm`, `E07/M1/all_uncentred` (plus `speed` and `team_centred`, which the
     tables don't show yet);
   - `E23/M1/grid200`;
   - `E03/M1/all` at seeds 0, 1, 2 (the tables then show mean ± sd automatically);
   - `E04/M2` and `E04/M1b` (one variant each, `all`);
   - `E10/M1/all` with `logit_<DRV>` columns.

## 2. N's units, in order, with commit points

Compute, measured on machine B: one 5-fold M1 run ≈ 50 min (E03: 7.5–14 min a fold, 75–88 s an epoch).
In all, about 17 h of runs.

**There is no day-by-day schedule.** N and his agent finish the units whenever suits them, as fast as they
like; doing it all in one or two sessions is fine. The only deadline: everything pushed by **Sat 31 Oct,
18:00** (hard stop Sun 1 Nov, 12:00). Finishing early is better: it leaves time to rerun anything that
fails.
- The order below follows the dependencies and puts what the slides need most first. Parts A, B and C
  don't depend on each other, so they can be reordered; inside a part, keep the order.
- Only one long run at a time (rule 4), so the fastest route is to keep the laptop always running
  something: write and `--quick`-test the next part's code while a chain runs, and queue the next chain
  the moment one ends.
- How the runs are grouped into chains is up to N; the chains below are a suggestion.

### Part A: P5.3 (CNN controls, E23 and seeds)

**U1. E05/E06 for M1 (no retraining).** `ev.copy_split("E05", ["E03"], "R_clean_air")` and
`ev.copy_split("E06", ["E03"], "Q")`. These only add M1 rows; the classical E05/E06 rows stay (the
replace key includes the model).
- Check: `summary.csv` has `E05,M1` and `E06,M1` rows equal to E03's clean-air and Q numbers.
- **Commit + push:** `Add 5.3 E05 and E06 rows for the CNN (rescored E03)`

**U2. The variants in `20_supervised.py`.** Add `--exp E07 E23` (and E04, E10 later) and
`--variant`, mapping to `LapData` options (channel order is speed 0, throttle 1, brake 2, gear 3, rpm 4):

| variant | channels | centring | grid | `c_in` |
|---|---|---|---|---|
| `speed` | (0,) | session | 1024 | 2 |
| `stb` | (0, 1, 2) | session | 1024 | 6 |
| `gear_rpm` | (3, 4) | session | 1024 | 4 |
| `all_uncentred` | all 5 | none | 1024 | 5 |
| `team_centred` | all 5 | team | 1024 | 10 |
| `grid200` (E23) | all 5 | session | 200 | 10 |

- `c_in` must follow the variant (2 × channels, or 1 × with no centring), and `variant` must go into the
  file name, the fold table and the summary.
- E07 `all` isn't retrained: it is E03 at seed 0, same settings and seed. Say so in `decisions.md`.
- Check that the CNN runs on a 200-point input (the strides and global pooling should cope; verify the
  shapes in `--quick`).
- Gotcha: the "all folds present" check before `summarise_exp` globs every model of the experiment, and
  E07 already has classical files for all folds. Make the check per (model, variant), or it may try to
  summarise a half-finished variant.
- Runs: `--quick` for every variant; `--subset pilot` for `stb` (the card's check: near v1's 0.79 single
  lap, ±0.05) and for `grid200`.
- **Commit + push:** `Add 5.3 channel, centring and grid variants to the CNN script`
  (with the pilot rows it wrote and a `decisions.md` line on E07 `all`).

**Chain 1** (`runs/chain1.sh`, ≈ 7 h), each line `--folds 0-4 --resume`:
1. E07 `speed`, 2. E07 `stb`, 3. E07 `gear_rpm`, 4. E07 `all_uncentred`, 5. E07 `team_centred`,
6. E23 `grid200`, 7. E03 `--seed 1`, 8. E03 `--seed 2`.
Before starting it: everything committed **and pushed** (rule 3).

When it ends, commit its results one experiment at a time, **pushing after each**:

**U3.** `Add 5.3 CNN channel ablations (E07: speed, pedals, gears and RPM)`
**U4.** `Add 5.3 CNN centring ablations (E07: uncentred, team-centred)`
**U5.** `Add 5.3 grid-resolution ablation (E23: 200 points)`
**U6.** `Add 5.3 E03 seeds 1 and 2` + `docs/STATUS.md` P5.3 → done (note the mean ± sd).
- Rerun U1's two `copy_split` calls after E03's seeds land, so E05/E06 carry all three seeds too.
- Each: the prediction files, its `summary.csv` rows, the fold table; **push after each one.**
- If a run in the chain failed, commit what finished, fix, and rerun the rest.

### Part B: P5.5 (the CNN half of E10)

**U7. E10 M1: the all-driver head.** Same CNN, softmax **unmasked** over every driver with laps in that
season (the PLAN P5.5 step 1 mask), trained on the same folds and recipe as E03 (lr 2e-3, width 32).
- Predictions on the scored **R** laps: one `logit_<DRV>` column per driver in `drivers` (NaN for a driver
  absent from that fold's training, as the C2 file does), rounded to 4 decimals (otherwise ~50 MB a fold),
  and `s = logit_A − logit_B`. `ev.summarise_nway("E10", ...)` then scores M1 next to C2; `NWAY` already
  contains E10, so no `evaluate.py` change is needed.
- Pilot first (`summarise_nway` on the pilot); PLAN's pilot reference is 26% of errors to the teammate
  against 7% by chance. Then full data (≈ 1 h).
- **Commit + push** after the pilot works: `Add 5.5 all-driver head for the CNN (E10, pilot)`
- **Commit + push** after the full run: `Add 5.5 E10 for the CNN on the full data`

**U8. F8, the confusion figure.** Driver × driver confusion of E10 on full-data R laps, for C2 and M1,
drivers grouped by team, from the E10 prediction files. Code inside `20_supervised.py --exp E10` (or a
function it calls), writing `results/figures/F8.png`. Use `plots.py`'s style without changing it.
- **Commit + push:** `Add 5.5 F8 confusion figure` + STATUS P5.5 → done.
- **Deferred to after the mid-eval:** P5.5 step 2, the team-ID CNN. Scoring it needs new `evaluate.py`
  code, and its files under E10 would break `summarise_nway`, which reads every E10 file as a driver
  head. It isn't in the card's "Done when" and no mid-eval slide needs it.

### Part C: P5.4 (Transformer and InceptionTime-lite)

**U9. P5.4 code.** `--model transformer|inception` in `20_supervised.py`; both classes already exist in
`models.py` (B11, B11b), and `train_supervised` already takes `warmup`.
- M2 (`PatchTransformer`): `warmup=True` (linear over epoch 1), training laps capped with
  `data_torch.cap_laps(..., 25, seed)`, tuning grid lr ∈ {2.5e-4, 5e-4}.
- M1b (`InceptionLite`): the B13 recipe, tuning grid lr ∈ {1e-3, 2e-3}.
- `--tune` per model on fold 0 validation; the fold table already records params, s/epoch and
  ms/lap (E24).
- `--quick` and `--subset pilot` for both.
- **Commit + push:** `Add 5.4 Transformer and InceptionTime-lite options`
- Then run both `--tune` grids. Measure one epoch first: if a full-data M2 epoch
  takes over ~10 min even at 25 laps per driver-session, tune only lr 5e-4 and say so in decisions.md.
- **Commit + push:** `Add 5.4 fold-0 tuning for M2 and M1b` (the tune tables in `decisions.md`).

**Chain 2** (`runs/chain2.sh`): E04 M2 5 folds at the chosen lr, then E04 M1b 5 folds.
Everything pushed before it starts. When it ends:

**U10.** `Add 5.4 patch Transformer on unseen circuits (E04 M2)`
**U11.** `Add 5.4 InceptionTime-lite on unseen circuits (E04 M1b)` + STATUS P5.4 → done.
- Push after each.
- Any time left before the deadline is for rerunning whatever failed. Nothing new is started.

### Last: check and hand over (by Sat 31, 18:00 at the latest)

- `python tests/test_evaluate.py && python tests/test_data_torch.py`; `git status` clean; nothing
  unpushed (`git log origin/main..HEAD` empty).
- **U12.** Only if something is left (a STATUS line, a decisions entry): commit + push it.
- Tell Aakarsh "N is pushed". From then on N doesn't write `results/summary.csv`.

### If it runs late (PLAN §8 cut list, in this order)

1. M1b (InceptionTime-lite) moves to after the mid-eval; M2 stays at seed 0.
2. E03 seed 2 (seed 1 alone still gives a spread of two).
3. E07 `speed` and `team_centred` (the tables don't show them yet).

Never cut: E05/E06 M1, E07 `stb`, `gear_rpm`, `all_uncentred`, E23, E10 M1 (they're on the slides).
**Sun 1 Nov 12:00 is the hard stop:** whatever is pushed by then is the mid-eval.

## 3. A's units

A has no coding cards left for the mid-eval. A doesn't edit any of N's files and doesn't write
`results/summary.csv` before N says "N is pushed".

**A1, Sat 31 evening (or by Sun 12:00), after N's last push: the freeze.**
- `git pull`; both test files.
- `python scripts/60_tables.py --mid` (re-summarises only experiments whose prediction files changed),
  then `python scripts/80_visuals.py --fig V6 V4`: the M1, M2, M1b and E10 M1 rows and dots appear from
  the names in §1.6.
- Check that `report/midterm/tables.md` has every row of §1.6 filled, and every number in it is in
  `summary.csv`.
- **Commit + push:** `Freeze the mid-eval tables and figures` + STATUS P6.1, P6.4 notes.
- If N's push is late, A freezes at Sun 12:00 with what is there and writes "pending" for the rest.

## 4. After the sprint

From Sun 1 Nov the PLAN §5 calendar and the commit pacing rules apply again. Sun–Tue: P6.2 (report and
slides) and P6.3 (rehearsal), and the understanding lists (`docs/viva_notes.md`, part 1).
