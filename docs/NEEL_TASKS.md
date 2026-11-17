# Work for Neel's laptop (machine B), from Mon 16 Nov

**One ordered list, B0 to B7. No dates and no time slots.** Do it whenever the laptop is free, from the top, **one
item at a time**: an item is finished, committed and pushed before the next one starts. Stopping in the middle is
fine, every long run has `--resume`.

**Neel: pull, then tell Claude "do the next item in docs/NEEL_TASKS.md". Keep the laptop on mains power while a run
is going.**

**Claude on machine B: read "Rules" and "What changed" first, then take the first item whose status at the bottom
is `todo`. Don't take any item from `docs/TODO.md` while this file has open work.**

**No deadline per item.** Runs may go on as late as Sat 28 Nov (29 and 30 Nov and part of 1 Dec are for the
presentation). The order is the priority: if time runs short, the items at the bottom are the ones left out.

---

## What changed since the 15 Nov version of this file

- The 15 Nov list (two overnight chains: E11 seeds 1 and 2, the GRU seeds, the E17 seeds) was never started. That
  version is in git history (2cb878f).
- On 15 Nov evening we had the whole design reviewed against the final evaluation (1 Dec), which is about what we
  did, why, what we found and why it's surprising. What it changes is in `docs/decisions.md` (16 Nov) and
  `docs/TODO.md` §3.2. For this laptop:
  - **E11 seeds 1 and 2 are cut.** They cost about 14 h to confirm a negative result (pretraining doesn't help, at
    full data or at any k of E12). One seed and one honest line is enough.
  - **The GRU and E17 seeds stay** (B1, B2). The model comparison is going to be shown as tiers with paired
    intervals, and the GRU is in the top tier, so its seed spread matters.
  - **Five short items are new** (B3 to B7). Each one answers a question we expect at the viva or fills a gap in
    the story.
- Machine A (Aakarsh's laptop) runs E30 and E25 (T09, T13), then the seat control, E17 team-centred with the
  portability figure, the laps-to-identify analysis, the 2026 analysis and the five-axis table (T32, T33, T34,
  T37, T21). Nothing below shares an output file with those. Machine A no longer runs E10b: it's B6 here.

---

## Rules for this split

1. **Code files machine B may edit:**
   - `scripts/20_supervised.py` (B3, B4, B7),
   - `f1style/attribution.py` and `scripts/50_attribution.py` (B5),
   - `f1style/data_torch.py` and `tests/test_data_torch.py` (B7 only, if it needs them).

   Machine A doesn't edit these while this file has open items. **Machine B doesn't edit anything else**, in
   particular not `f1style/evaluate.py`, `scripts/40_q3.py`, `scripts/72_wet.py` or `scripts/60_tables.py`. If an
   item seems to need one of those, write it under "Requests for machine A", commit, push, and go on to the next
   item.
2. **Shared files:**
   - `results/summary.csv`, `results/summary_inputs.json` (and their `results/pilot/` copies) and
     `docs/decisions.md` merge by union (`.gitattributes`), so `git pull --rebase` keeps both laptops' lines.
     - Only append. In decisions.md, add new dated entries at the end, and never edit an older entry.
     - Union can keep two versions of one line. `tests/test_results_files.py` fails on a duplicate summary key
       or a duplicate JSON key. If it fails after a rebase, keep the newer line by hand, then rerun the tests.
   - **Don't run `scripts/60_tables.py`.** Machine A runs it after pulling your results.
   - **Don't edit `docs/TODO.md`.** Keep the Status table at the bottom of this file up to date instead.
3. **Git, as always** (CLAUDE.md, AGENTS rule 5):
   - Commit and push after every unit: `git pull --rebase origin main`, every test file in `tests/`, then
     `git push origin main`. Use `main` only.
   - No AI trailers of any kind, no `--author`, no `--no-verify`. The commit goes out under machine B's own
     git identity.
   - Start every full run from a clean, pushed tree, so its summary rows aren't stamped `-dirty`.
4. **Order of runs** (AGENTS rules 4 and 8):
   - an item with **new code**: `--quick`, then `--subset pilot`, then the full data. Commit the code with its
     pilot before the full run starts;
   - a **new seed** of a run that already exists: `--quick` only (the pilot passed at seed 0 on this code, and a
     new seed changes nothing a pilot checks).
5. **Long runs** (TODO §0.2): mains power, `systemd-inhibit --what=sleep:idle:handle-lid-switch --mode=block`,
   `nohup`, at most 8 threads, nothing else running beside them, `--resume` on every full run. One run at a time.
   A run that fails doesn't block the list: write what failed in the status row and take the next item.
6. **No downloads on machine B.** Nothing here needs new data. The 2026 laps and the weather tables are only on
   machine A, which is why E25, E30 and the 2026 analysis aren't in this list.
7. **Report results faithfully** (AGENTS rule 14), whichever way they come out. Reported numbers come only from
   `f1style.evaluate` (rule 11). Every item says what we expect and why. That is a hypothesis to test, not a
   target. **The numbers marked "scratch" below come from read-only scripts on machine A that never went through
   the evaluator. Never copy one into a table, a decisions entry or a status row.**
8. Each finished item gets a decisions.md entry with its numbers and run time, saying it ran on machine B.
   **Machine B's timings don't go into T21's cost table** (E24 is timed on machine A).

---

## B0. Check the laptop (~10 min)

1. `git pull --rebase origin main`, then every test file in `tests/` (`test_evaluate.py`, `test_data_torch.py`,
   `test_dtw.py`, `test_results_files.py`, `test_wet.py`).
2. `data/processed/BUILD_INFO.json` should still match machine A (13 Nov check: 367 sessions, 151,100 clean laps,
   1,218,274 zone windows). If it doesn't, stop and tell Neel.

## B1. The GRU, seeds 1 and 2 (TODO T25; ~1.5 h each, no code)

**Why.** The GRU is our best T1 model at seed 0 (R single 0.943 against the CNN's 0.930 to 0.933 over three
seeds). T21 will group the models into tiers, and that needs the GRU's own seed spread.

1. `python scripts/20_supervised.py --model gru --exp E04 --quick --seed 1`
2. One after the other:
   ```
   python scripts/20_supervised.py --model gru --exp E04 --variant all --lr 0.002 --hidden 64 --folds 0-4 --seed 1 --resume
   python scripts/20_supervised.py --model gru --exp E04 --variant all --lr 0.002 --hidden 64 --folds 0-4 --seed 2 --resume
   ```
   These are seed 0's settings from T05 (lr 2e-3, 64 units, stem 4, mean+max pooling). Only `--seed` changes.
3. **Commit + push:** `Run 10.1 final seeds 1-2 for the GRU (T25)`: the prediction files, the summary rows,
   `E04_folds.csv`. The decisions entry gives R and Q single for each seed next to seed 0's, and the mean and
   spread over the three.

**Done when:** `summary.csv` has E04 M7-GRU `all` at seeds 1 and 2.

## B2. E17, seeds 1 and 2 (TODO T25; ~30 min each, no code)

**Why.** E17 (first-time pairings) is one rung of the portability figure, and its CNN ran for a fixed number of
epochs at one seed.

1. `python scripts/40_q3.py --exp E17 --quick --threads 2 --seed 1`
2. `python scripts/40_q3.py --exp E17 --seed 1`, then `python scripts/40_q3.py --exp E17 --seed 2`.
   - C2 is refitted too. Its fit has no random part, so its accuracy should equal seed 0's (only the bootstrap
     CIs may move). Say so in the entry if it doesn't.
   - Tables go to `results/tables/E17_s<seed>.*` and the figure to `F10_s<seed>`, so seed 0's aren't touched.
3. **Commit + push:** `Run 10.1 final seeds 1-2 for E17 (T25)`, with the decisions entry as in B1.

**Done when:** `summary.csv` has E17 M1 at seeds 1 and 2, for every variant the script runs.

## B3. The team-centred CNN on a future season (TODO T33, E16 `team_centred`; ~1.5 h, a few lines of code)

**Why.** The "car-agnostic" input of E17 dropped gear and RPM, and first-time-pairing accuracy fell (0.750 to
0.658). So it removed the wrong thing. The team-centred input (each lap minus its team-session's mean lap, both
teammates) removes what the two cars share instead, and on T1 it is in the top group (E07 `team_centred`, R single
0.943). It was never run on the transfer splits. This puts it on E16: trained on 2018–23, tested on 2024–25 at
unseen circuits.

**Code** (`scripts/20_supervised.py`, the E16 block near the end of the fold loop). E16 writes, next to each run,
the T1 scores of the same laps (`all_t1`, copied from E03's files), which is the other side of the drop. For
`team_centred` that comparison has to come from the team-centred T1 run:
- when the variant is `team_centred`, copy from `E07__M1__team_centred__f{k}__s{seed}.csv.gz` and write the
  variant as `team_centred_t1`;
- `all` keeps reading E03 (the RNNs: E04), exactly as now. Check that rerunning nothing changes E16's `all` rows.

**Runs.**
```
python scripts/20_supervised.py --model cnn --exp E16 --variant team_centred --quick
python scripts/20_supervised.py --model cnn --exp E16 --variant team_centred --subset pilot
python scripts/20_supervised.py --model cnn --exp E16 --variant team_centred --resume
```
The pilot needs `E07 team_centred` pilot files. If they aren't on this laptop, the pilot only has to finish
cleanly and write the `team_centred` rows; say that the `_t1` side was checked on full data instead.

**What to write down:** R single for `team_centred` and `team_centred_t1`, and the share of the above-chance
signal kept, (score − 0.5) / (T1 on the same laps − 0.5), next to the same share for `all` (0.871 against 0.953).
We have no prediction for which input keeps more. Either answer goes on the portability slide.

**Commit + push:** `Add the team-centred CNN to 8.1's future-season test (E16)`.

**Then the ladder** (added 16 Nov; 5 s, no training): `python scripts/77_portability.py` reads the new files and
fills the "later seasons, team-centred" row of `results/tables/portability.md` and the hollow dot in F26. Commit
`portability.md`, `portability.csv`, `F26.png` and `F26.pdf` as `Add the team-centred E16 row to the portability
ladder`. If the row still says "not run yet", the prediction files aren't where the script looks
(`results/preds/E16__M1__team_centred__f*__s0.csv.gz`).

**Done when:** `summary.csv` has E16 M1 `team_centred` and `team_centred_t1`, and E16's `all` rows are unchanged.

## B4. Gear-only and speed + gear CNNs (TODO T35, E07 variants `gear` and `speed_gear`; ~2 h chain)

**Why.** E07's `gear_rpm` CNN scores 0.923 from the two channels that look most like "the car", and somebody will
ask about it. Our hypothesis: RPM in a known gear is speed, so gear + RPM is really the speed trace plus the
driver's gear choice. Speed alone gives 0.709, so *when he shifts* may carry most of it. That hasn't been
measured. Two runs settle it.

**Code** (`scripts/20_supervised.py`, the `VARIANTS` dict only; channels are speed 0, throttle 1, brake 2, gear 3,
RPM 4):
```
"gear": dict(channels=(3,)), "speed_gear": dict(channels=(0, 3)),
```
Don't add them to `DEFAULT["E07"]`, so nobody reruns them by accident.

**Runs.**
```
python scripts/20_supervised.py --model cnn --exp E07 --variant gear speed_gear --quick
python scripts/20_supervised.py --model cnn --exp E07 --variant gear speed_gear --subset pilot
python scripts/20_supervised.py --model cnn --exp E07 --variant gear speed_gear --resume
```

**How to read it** (fixed here, before any number exists):
- `speed_gear` within the CNN's seed spread of `gear_rpm` (0.923): RPM adds nothing beyond speed and gear.
- `gear` alone well above `speed` (0.709): the shift pattern carries identity on its own.
- `gear` alone near `speed` or below: it's the two together, and the slide says so.

**Commit + push:** `Add 5.3 gear-only and speed-plus-gear CNN inputs (E07)`.

**Done when:** `summary.csv` has E07 M1 `gear` and `speed_gear` at seed 0, and the decisions entry says which of
the three readings held.

## B5. The zone share of the attributions, compared fairly (TODO T36, E20; 30 min, or ~3 h if IG is rerun)

**Why.** E20's headline is "the braking-zone windows cover 64.8% of the lap and get 95.3% of |IG|". Two things
make that comparison too generous:
1. **The two shares aren't computed by the same rule.** `attribution.zone_mass` sums each window on its own
   (`M @ a`), so a grid point that lies in two overlapping windows counts twice in the zones' total. Check how the
   64.8% is computed in `50_attribution.py`, and say in the entry whether it has the same double count.
2. **There is no null.** A lap differs from its session's mean lap mostly in the corners, so |x − base| alone
   already puts a large share in the windows, before any model is involved.

Scratch estimates from machine A, to be checked and not copied: a uniform map scores about 70% under the summed
rule, and the input deviation alone about 82%.

**Steps.**
1. `attribution.py`: add `zone_share(a, zone_rel, length_m)`, the share of a per-point map `a` that falls in the
   **union** of the windows, every grid point counted once. Leave `zone_mass` as it is: E22 and F11 use its
   per-zone masses, and those are right as per-zone numbers.
2. For every scored lap, three shares by that one function:
   - a uniform map (this is the coverage);
   - the input deviation: |x − base| in the model's units, summed over channels and over both input halves;
   - |IG| summed over channels.
3. If the per-point attributions weren't kept, rerun `50_attribution.py --exp E20` from E03's seed-0 checkpoints
   (they're on this laptop). **First check that the old numbers reproduce** (64.8% and 95.3%), then add the new
   columns.
4. `E20.md`: the three shares overall and per circuit, plus the old figure labelled "windows summed one by one".
   The sentence to keep is the one that survives: how far |IG| is above the input deviation, not above the
   coverage.
5. Nothing in E21 or E22 should move. Check E22's median ρ (+0.184) is unchanged.

**Commit + push:** `Correct 9.1's zone share and add the input-deviation null (E20)`.

**Done when:** `E20.md` gives coverage, deviation share and IG share by one rule, the decisions entry says what
moved, and the status row has the three numbers.

## B6. The team-ID CNN (TODO T24, E10b; ~1.5 h, no code)

**Why.** "Can the same CNN name the *team* from one lap?" If it can, easily, that is the trap slide (V7): the car
is very visible in the data, which is exactly why every other result compares teammates only. The code has been
on `main` since 12 Nov (3fed85d); only its runs are missing.

```
python scripts/20_supervised.py --model cnn --exp E10b --quick
python scripts/20_supervised.py --model cnn --exp E10b --subset pilot
python scripts/20_supervised.py --model cnn --exp E10b --resume
```
The pilot only has to finish cleanly with top-1 above chance (the quick run on machine A gave 0.163 against
0.100 after one epoch on three sessions).

**Commit + push:** `Run 5.5 team-ID CNN on the pilot and on full data (E10b)`.

**Done when:** `summary.csv` has E10b's top-1, top-3 and chance rows.

## B7. Full throttle clipped to 100 (TODO T38, E07 variant `all_thrclip`; ~1 h chain)

**Why.** A real sensor artefact exists: on some cars full throttle reads 99, not 100, and it follows the team from
year to year, not the driver (scratch finding, machine A). Teammates can differ in it within a season. On machine
A, T32 measures how far a classifier gets on such artefacts alone. This is the other half: remove the artefact
from the input and see whether the CNN cares.

**Code.** One new E07 variant, `all_thrclip`: every throttle reading of 95 or more becomes 100, **before** the
session means are taken, so the mean lap is clipped the same way. Use the smallest change that does it (an option
of `LapData`, or a clipped copy of `X` in the script). If `LapData` changes, add a case to
`tests/test_data_torch.py`: with the option off, a batch is identical to today's.

**Runs:** `--quick`, `--subset pilot`, then
`python scripts/20_supervised.py --model cnn --exp E07 --variant all_thrclip --resume`.

**How to read it** (fixed here): inside the CNN's three-seed range (0.930 to 0.933) means the CNN doesn't lean on
the artefact. A clear drop means part of the 0.93 was calibration, and that goes in the talk as it is.

**Commit + push:** `Add a full-throttle clip control to E07 (throttle calibration)`.

**Done when:** `summary.csv` has E07 M1 `all_thrclip` at seed 0.

---

## Status (machine B's Claude keeps this up to date; machine A copies it into TODO.md)

| item | status | note |
|---|---|---|
| B0 checks (16 Nov list) | done | 16 Nov: all 5 test files pass; BUILD_INFO matches (367 sessions, 151,100 clean laps, 1,218,274 zone windows) |
| B1 GRU seeds 1, 2 (T25) | done | 16 Nov: R single 0.943 / 0.938 / 0.939 for seeds 0–2 (mean 0.940, sd 0.003), Q 0.872 / 0.867 / 0.865 (mean 0.868); pairs R 0.986 at every seed (decisions 16 Nov) |
| B2 E17 seeds 1, 2 (T25) | done | 16 Nov: M1 R single full 0.750 / 0.763 / 0.750 (mean 0.754), car_agnostic 0.658 / 0.715 / 0.694 (mean 0.689) for seeds 0–2; C2 identical at every seed; E17 writes tables, not summary rows (decisions 16 Nov) |
| B3 E16 team-centred (T33) | done | 16 Nov: R single team_centred 0.874 against team_centred_t1 0.957, share kept 0.819 (all: 0.871 / 0.953, 0.821); ladder row 83% (82% against its own T1 model); E16 all rows unchanged (decisions 16 Nov) |
| B4 gear-only, speed + gear (T35) | done | 17 Nov: R single gear 0.822, speed_gear 0.888 (speed 0.709, gear_rpm 0.923); gear alone well above speed, so the shift pattern carries identity on its own; speed_gear 0.035 below gear_rpm, so RPM adds something beyond speed and gear (decisions 17 Nov) |
| B5 zone share corrected (T36) | done | 17 Nov: every grid point counted once: coverage 64.8%, input deviation 79.0%, \|IG\| 94.4%, so \|IG\| is 15.4 points above the null, higher on 99.9% of laps and at all 32 circuits; the old 95.3% (windows summed one by one) reproduces exactly; E22 median ρ +0.184 unchanged (decisions 17 Nov) |
| B6 team-ID CNN (T24) | done | 17 Nov: R top-1 0.946 [0.928, 0.961], top-3 0.992, chance 0.100 (126,343 laps; pilot 0.962); 51 min (decisions 17 Nov) |
| B7 throttle clip (T38) | done | 17 Nov: R single 0.935 [0.926, 0.943] against E03's 0.930 / 0.933 / 0.933 over seeds 0–2, Q 0.863 (0.859–0.868): no drop, so the CNN doesn't lean on the 99-vs-100 throttle calibration; 84.7 min (decisions 17 Nov) |
| E11 seeds 1, 2 | cut | 16 Nov: ~14 h for a negative result that one seed already shows (decisions 16 Nov) |
| §0 checks (12 Nov list) | done | 13 Nov: tests pass, BUILD_INFO matches; E03 seed-0 checkpoints were under their 22 Oct names, now symlinked; they reproduce E03's validation accuracy exactly (decisions 13 Nov) |
| T16 (E20) | done | 13 Nov: completeness 20/20 on full data (largest 2.4%; pilot 19/20, decisions 13 Nov); zone windows 64.8% of the lap get 95.3% of \|IG\|; F11; zone masses in results/tables/E20_zone_mass.csv.gz |
| T17 part: E22, F3 | done | 13 Nov: median Spearman ρ +0.184 (IQR −0.143 to +0.478), ρ > 0 in 900 of 1,396 cells (64%, sign test p = 2.6e-29); F12, F3 |
| T22 (E13) | done | 13 Nov: R single 0.947 / pairs 0.988 against E03's 0.930 / 0.986, Q 0.887 against 0.861; knn10 R 0.664, Q 0.522; mAP R 0.359, Q 0.307; F9; prototypes in results/tables/E13_prototypes.csv (decisions 13 Nov) |

## Requests for machine A

- 17 Nov (B5): E20's headline is now coverage 64.8%, input deviation 79.0%, |IG| 94.4% (every grid point
  counted once; decisions 17 Nov). `results/tables/hypotheses.md` H4 and the TODO T16 row still say "64.8% of
  the lap gets 95.3%", which sets two counting rules side by side. Please quote the three shares, or |IG| against
  the input deviation (+15.4 points), wherever the slides or viva notes use it.
