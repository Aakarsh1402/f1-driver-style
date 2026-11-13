# Work for Neel's laptop (machine B), from Thu 12 Nov

Aakarsh assigned these on 12 Nov at about 14:15. Aakarsh's laptop (machine A) keeps working at the same time
on T01 (the weather fetch, then 2026), T15 (E12, tonight) and later T08, T13 and T18. The split below is
chosen so the two laptops never touch the same code file, and the shared result files merge by themselves.

**Neel: pull, then tell Claude "do the work in docs/NEEL_TASKS.md".**

**Claude on machine B: read §0 and the rules first, then do §1 to §4 in order. Don't take any other item from
`docs/TODO.md` while this file has open work.** About 8 h in all: T16 and T17's part are about 4.5 h, T22
about 3.5 h.

---

## Rules for this split

1. **Code files machine B may create or edit:**
   - `scripts/50_attribution.py`, `f1style/attribution.py` (T16, T17's E22 and F3);
   - new `f1style/metric.py`, new `scripts/31_metric.py` (T22);
   - new test files under `tests/`, if you add any.

   **Every other file under `f1style/`, `scripts/` and `tests/` belongs to machine A today. Don't edit it.**
   If one of your items really needs a change there (for example, to `models.py` or `evaluate.py`), don't make
   it. Write the change under "Requests for machine A" at the bottom of this file, commit, push, and go on with
   the next item.
2. **Shared files:**
   - `results/summary.csv`, `results/summary_inputs.json` (and their `results/pilot/` copies) and
     `docs/decisions.md` merge by union (`.gitattributes`, 12 Nov), so `git pull --rebase` keeps both laptops'
     lines.
     - Only append. In decisions.md, add new dated entries at the end, and never edit an older entry.
     - Union can keep two versions of one line. `tests/test_results_files.py` fails on a duplicate summary key
       or a duplicate JSON key, and it runs with every test file before each push. If it fails after a
       rebase, keep the newer line by hand, then rerun the tests.
   - **Don't run `scripts/60_tables.py`.** It rewrites tables shared by every experiment. Machine A runs it
     after pulling your results.
   - **Don't edit `docs/TODO.md`.** Keep the Status table at the bottom of this file up to date instead.
     Machine A copies it into TODO.md.
3. **Git, as always** (CLAUDE.md, AGENTS rule 5):
   - Commit and push after every unit: `git pull --rebase origin main`, every test file in `tests/`, then
     `git push origin main`. Use `main` only.
   - No AI trailers of any kind, no `--author`, no `--no-verify`. The commit goes out under machine B's own
     git identity.
   - Before starting a long run, commit and push everything under `f1style/` and `scripts/`, so its summary
     rows aren't stamped `-dirty`.
4. **Long runs** (TODO §0.2):
   - mains power, `systemd-inhibit --what=sleep:idle:handle-lid-switch --mode=block`, `nohup`;
   - at most 8 threads, `--resume` where the script has it, and a log in `runs/<exp>/log.txt`.
   - Order: `--quick`, then `--subset pilot`, then the full data (AGENTS rules 4 and 8).
   - While a long run goes, you may write code for a later item, as long as it's a file the run doesn't
     import. New files are always fine.
5. **No downloads on machine B today.** Machine A is running the T01 fetch with the F1TV sign-in, and nothing
   here needs new data.
6. Report results faithfully, including bad ones (AGENTS rule 14). Reported numbers come only from
   `f1style.evaluate` (rule 11). Anything surprising goes in decisions.md, with the numbers.

---

## 0. Check the laptop first (~10 min)

1. `git pull --rebase origin main`, then every test file in `tests/` (four now: `test_evaluate.py`,
   `test_data_torch.py`, `test_dtw.py`, `test_results_files.py`).
2. Check that `data/processed/BUILD_INFO.json` matches machine A:

   | key | value |
   |---|---|
   | `sessions` | 367 |
   | `relaxed` | 181865 |
   | `clean` | 151100 |
   | `zones.windows` | 1218274 |
   | `zones.laps_with_zf` | 151100 |
   | `zones.date` | after 2026-10-26 01:00 (the zones must come from after the apex fix, 5f48679) |

   If anything differs, rebuild (NEEL_SETUP §5): `python scripts/02_build_dataset.py && python
   scripts/02_lineups.py && python scripts/02_build_dataset.py --zones` (~10 min). Then check again and write
   what differed in decisions.md.
3. Check that E03's checkpoints are there:
   `ls runs/E03/model_M1_all_f{0,1,2,3,4}_s0.pt runs/E03_pilot/model_M1_all_f*_s0.pt`.
   - These exist only on this laptop, which is why T16 and T22 are yours.
   - The code expects `model_M1_all_f<k>_s0.pt` (TODO's T16 card calls them `model_cnn_all_...`).
     If they're there under another name, rename or symlink them rather than retraining, and say so in
     decisions.md.
   - If any are missing, T16 uses `--retrain` (below), and T22 trains from the retrained models in
     `runs/E20/`.

## 1. T16: E20, integrated gradients and track maps (long run, ~2–3 h)

- **Spec:** PLAN P9.1 and the TODO T16 card. The code is already written, by machine A on 11–12 Nov:
  `scripts/50_attribution.py --exp E20` (`e20()`) and `f1style/attribution.py` (B9, the session-mean baseline,
  zone masks). So far it has only run on `--quick` (a 1-epoch model), never on E03's real checkpoints.
- **Steps:**
  1. `python scripts/50_attribution.py --exp E20 --quick --threads 2`. It takes under 2 minutes and the output
     is discarded.
  2. `python scripts/50_attribution.py --exp E20 --subset pilot`. Check that the completeness test passes:
     |ΣIG − (f(x) − f(base))| ≤ 5% on 20 laps.
  3. The full run, under systemd-inhibit: `python scripts/50_attribution.py --exp E20`. Time fold 0 before
     trusting the estimate.
     - If the checkpoints are missing, add `--retrain`. It retrains E03 at seed 0 into `runs/E20/` and checks
       each fold's best validation accuracy against `E03_folds.csv` (±0.005).
     - Write in decisions.md that IG then uses a retrained model.
- **Done when:**
  - completeness passes;
  - `data/processed/ig_zone_mass.csv.gz`, `data/processed/ig_profiles.npz`, `results/tables/E20.md` and
    figure F11 exist.
- **Also commit a copy of the zone masses** as `results/tables/E20_zone_mass.csv.gz`, if it's under 1 MB.
  Machine A needs them later (T21, T23, T26), and `data/` is never committed.
  - Keep `ig_profiles.npz`; machine A may ask for a copy.
- **Commit + push:** `Add 9.1 integrated gradients and zone-level attribution maps`.
- While the full run goes, you can write T22's code (§3). Its files are new, so the run doesn't import them.

## 2. T17, the rest: E22 and F3 (light, ~1.5 h)

- **Spec:** PLAN P9.3.
- E21 and F24 are done on machine A. `results/tables/E21.csv` has the single-zone accuracy per (fold,
  pair_season, circuit, zone_idx) (column `single`), and `E21_differences.csv` has the readable differences.
- **Add `--exp E22` to `scripts/50_attribution.py`:**
  - **E22:** within each (pair-season, circuit) with ≥ 5 zones, compute the Spearman correlation across zones
    between E20's zone mass and E21's single-zone accuracy.
    - Report the distribution (median, IQR, share > 0) in `results/tables/E22.md`, and draw it as figure F12.
    - Use the same exclusions as E21: the 16 misaligned driver-sessions (`misaligned()`) and the merged
      braking runs. decisions.md, 12 Nov, has both. That keeps the two sides comparable.
  - **F3, case studies:** for 3 pairs, overlay the two teammates' mean braking windows (speed, throttle and
    brake, ±95% CI) at their top-2 zones by E20 zone mass.
    - Prefer pairs that also appear in F11 (`F11_PAIRS`) or in E21's readable differences, so the slides tell
      one story.
    - Say in E22.md how the zones were picked.
- **Done when:** the Spearman distribution (median, IQR, share > 0) is in E22.md, and F12 and F3 exist.
- **Commit + push:** `Add 9.3 agreement between learned and hand-built corner importance`.

## 3. T22: E13, the triplet style embedding (long run, ~3–4 h with the coding)

- **Spec:** PLAN P7.3 and the TODO T22 card.
  - TODO puts T22 below the cut line. It's taken now because it starts from each fold's E03 model, which only
    this laptop has, while everything above the cut line waits on machine A's data or runs.
  - It also lets T19's part (c) (the M5 view) be done later.
- **New files:** `f1style/metric.py` and `scripts/31_metric.py --exp E13`. Use `CNN.embed`, which already
  exists in `models.py`; don't edit `models.py`.
- **The retrieval metrics are already in `evaluate.py`** (corrected 12 Nov, ~19:00; the first version of
  this file said they weren't). `evaluate.retrieval_metrics(Z_train, y_train, Z_test, y_test, ses_test)`
  returns `knn10` and `map` (PLAN §3.7's definitions, cosine similarity), and `tests/test_evaluate.py`
  checks it.
  - Call it; don't write your own copy, and don't edit `evaluate.py`. So rule 11 holds, with no exception.
  - `metric.py` holds only the embedding training: the triplet loss, the hard negatives, the prototypes.
  - There's no helper that writes `knn10` and `map` rows to `summary.csv` yet. Build the rows in its format
    (copy one of `summarise_exp`'s rows, with `split` R and Q, and `metric` knn10 or map) and save them
    through `evaluate._save_rows`: import it, don't edit it.
  - The prototype scores are ordinary pair scores, so they go through `evaluate.write_preds` and
    `summarise_exp` as usual.
  1. `--quick`.
  2. `--subset pilot`, from `runs/E03_pilot`.
  3. The full run: 5 folds, seed 0, lr 5e-4, 5 epochs, `TripletMarginLoss(margin=0.2)` on L2-normalised
     embeddings, with teammate hard negatives (p = 0.7).
- **Outputs:**
  - the prototype-score prediction files for 5 folds, through `evaluate`, into `summary.csv`;
  - `knn10` and `map` rows;
  - figure F9;
  - `runs/E13/prototypes.csv`, plus a committed copy at `results/tables/E13_prototypes.csv` if it's under
    1 MB. Machine A needs it for T19(c).
- **Done when:** the prototype-score rows for 5 folds, `knn10` and `map` are in `summary.csv`, and F9 exists.
- **Commit + push:** `Add 7.3 triplet style embedding with teammate hard negatives`.

## Not today: T24

The team-ID CNN would need team labels in `data_torch.py` and its own scorer in `evaluate.py`, and both are
machine A's. If §1–§3 finish early, stop there and tell Neel. Don't start T24.

---

## Status (machine B's Claude keeps this up to date; machine A copies it into TODO.md)

| item | status | note |
|---|---|---|
| §0 checks | done | 13 Nov: tests pass, BUILD_INFO matches; E03 seed-0 checkpoints were under their 22 Oct names, now symlinked; they reproduce E03's validation accuracy exactly (decisions 13 Nov) |
| T16 (E20) | done | 13 Nov: completeness 20/20 on full data (largest 2.4%; pilot 19/20, decisions 13 Nov); zone windows 64.8% of the lap get 95.3% of \|IG\|; F11; zone masses in results/tables/E20_zone_mass.csv.gz |
| T17 part: E22, F3 | done | 13 Nov: median Spearman ρ +0.184 (IQR −0.143 to +0.478), ρ > 0 in 900 of 1,396 cells (64%, sign test p = 2.6e-29); F12, F3 |
| T22 (E13) | done | 13 Nov: R single 0.947 / pairs 0.988 against E03's 0.930 / 0.986, Q 0.887 against 0.861; knn10 R 0.664, Q 0.522; mAP R 0.359, Q 0.307; F9; prototypes in results/tables/E13_prototypes.csv (decisions 13 Nov) |

## Requests for machine A

(none yet)
