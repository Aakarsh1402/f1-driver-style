# Work for Neel's laptop (machine B), from Sun 15 Nov

Aakarsh assigned these on 15 Nov at about 19:30: the final seeds 1 and 2 (TODO T25, PLAN P10.1) for E11, the GRU
and E17, as two overnight runs, Sunday and Monday night. Machine B's 12–13 Nov work (T16, T17's part, T22) is done;
its status rows are kept at the bottom, and that version of this file is in git history (19ab96b).

Machine A (Aakarsh's laptop) runs at the same time: E12 (T15) until ~21:00 on 15 Nov, then E30, E31, E25 and E10b
(T09, T10, T13, T24) overnight, and later E30's own seeds. Nothing below shares a code file or an output file with
those runs.

**Neel: pull, then tell Claude "do the work in docs/NEEL_TASKS.md". Keep the laptop on mains power overnight.**

**Claude on machine B: read the rules and §0 first, then §1 tonight and §2 on Monday night. Don't take any other
item from `docs/TODO.md` while this file has open work.**

---

## Rules for this split

1. **No code changes on machine B this time.** Every script below already ran at seed 0 on machine A, and the
   code is on `main`. If something fails and needs a code change, don't make it: write it under "Requests for
   machine A" at the bottom of this file, commit, push, and go on with the next run.
2. **Shared files:**
   - `results/summary.csv`, `results/summary_inputs.json` (and their `results/pilot/` copies) and
     `docs/decisions.md` merge by union (`.gitattributes`), so `git pull --rebase` keeps both laptops' lines.
     - Only append. In decisions.md, add new dated entries at the end, and never edit an older entry.
     - Union can keep two versions of one line. `tests/test_results_files.py` fails on a duplicate summary key
       or a duplicate JSON key. If it fails after a rebase, keep the newer line by hand, then rerun the tests.
   - The runs below also add rows to `results/tables/E04_folds.csv` and `results/tables/E11_folds.csv`, and write
     new seed-suffixed files (`E17_s1.*`, `F10_s1.*`). Machine A doesn't write any of these while your runs go.
   - **Don't run `scripts/60_tables.py`.** Machine A runs it after pulling your results.
   - **Don't edit `docs/TODO.md`.** Keep the Status table at the bottom of this file up to date instead.
3. **Git, as always** (CLAUDE.md, AGENTS rule 5):
   - Commit and push after every unit: `git pull --rebase origin main`, every test file in `tests/`, then
     `git push origin main`. Use `main` only.
   - No AI trailers of any kind, no `--author`, no `--no-verify`. The commit goes out under machine B's own
     git identity.
   - Start each night's chain from a clean, pushed tree, so its summary rows aren't stamped `-dirty`.
4. **Long runs** (TODO §0.2):
   - mains power, `systemd-inhibit --what=sleep:idle:handle-lid-switch --mode=block`, `nohup`;
   - at most 8 threads and nothing else running beside them; `--resume` on every full run;
   - queue a night's runs in one script, `runs/chain_t25_b.sh` (runs/ isn't committed), with a log line per
     START / OK / FAIL in `runs/chain_t25_b.log`. A failed run doesn't stop the next one.
   - **No pilots:** each script's pilot already passed at seed 0 on this code (machine A, 11–12 Nov), and a new
     seed changes nothing a pilot checks. Each night starts with `--quick` runs instead (< 2 min each, output
     discarded), which check that this laptop runs the code.
5. **No downloads on machine B.** Nothing here needs new data.
6. Report results faithfully (AGENTS rule 14). Reported numbers come only from `f1style.evaluate` (rule 11).
   Write the per-seed numbers and run times in decisions.md, and say that the seeds ran on machine B: seed 0 of
   E11, the GRU and E17 ran on machine A. **Machine B's timings don't go into T21's cost table** (E24 is timed on
   machine A).

---

## 0. Check the laptop first (~10 min)

1. `git pull --rebase origin main`, then every test file in `tests/` (five now: `test_evaluate.py`,
   `test_data_torch.py`, `test_dtw.py`, `test_results_files.py`, `test_wet.py`).
2. `data/processed/BUILD_INFO.json` should still match machine A (13 Nov check: 367 sessions, 151,100 clean laps,
   1,218,274 zone windows). If it doesn't, stop and tell Neel.

## 1. Sunday night (15 Nov): E11 seed 1, then the GRU seeds 1 and 2 (~9–10 h)

1. `--quick` checks (2 threads, output discarded):
   ```
   python scripts/30_ssl.py --exp E11 --quick --threads 2 --seed 1
   python scripts/20_supervised.py --model gru --exp E04 --quick --seed 1
   ```
2. The chain, in this order:
   ```
   python scripts/30_ssl.py --exp E11 --seed 1 --resume
   python scripts/20_supervised.py --model gru --exp E04 --variant all --lr 0.002 --hidden 64 --folds 0-4 --seed 1 --resume
   python scripts/20_supervised.py --model gru --exp E04 --variant all --lr 0.002 --hidden 64 --folds 0-4 --seed 2 --resume
   ```
   - **E11 seed 1** (~6–7 h; 7 h at seed 0 with other jobs beside it): masked-reconstruction pretraining of each
     fold's CNN trunk, then the linear probe (M4-probe) and the fine-tune (M4-ft). Its checkpoints go to
     `runs/E11/f<k>_s1.pt`, so nothing of seed 0's is touched. It summarises itself once all 5 folds exist.
   - **GRU seeds 1 and 2** (~1.5 h each): M7-GRU at T05's chosen settings (lr 2e-3, 64 units, stem 4, mean+max
     pooling), the same command as seed 0's except `--seed`.
3. In the morning, one commit per experiment, each pushed at once:
   - `Run 10.1 final seed 1 for E11 pretraining (T25)`: the prediction files, the summary rows, `E11_folds.csv`;
   - `Run 10.1 final seeds 1-2 for the GRU (T25)`: the same for E04 M7-GRU.
   - A decisions.md entry: R and Q single for each new seed next to seed 0's, the mean and spread over the three
     seeds, and the run times.
   - If the chain didn't finish (the laptop was needed), commit what's done; `--resume` carries on the next night
     from the last finished fold.

## 2. Monday night (16 Nov): E11 seed 2, then E17 seeds 1 and 2 (~7–8 h)

1. `--quick` check: `python scripts/40_q3.py --exp E17 --quick --threads 2 --seed 1`.
2. The chain, in this order (first anything left over from Sunday):
   ```
   python scripts/30_ssl.py --exp E11 --seed 2 --resume
   python scripts/40_q3.py --exp E17 --seed 1
   python scripts/40_q3.py --exp E17 --seed 2
   ```
   - **E17 seeds 1 and 2** (~30 min each): M1 on the T3 seasons, both variants (full and car-agnostic), for the
     same fixed number of epochs as seed 0. C2 is refitted too; its fit has no random part, so its accuracy should
     equal seed 0's (only the bootstrap CIs may move). Tables go to `results/tables/E17_s<seed>.*` and the figure to `F10_s<seed>`, so seed 0's aren't touched.
3. Commits: `Run 10.1 final seed 2 for E11 pretraining (T25)` and `Run 10.1 final seeds 1-2 for E17 (T25)`, plus
   the decisions.md entry as on Sunday.

**Done when:** `summary.csv` has seeds 1 and 2 for E11 (M4-probe, M4-ft), E04 M7-GRU and E17 M1 (both variants),
and the status rows below say so. The `v1.0-results` tag is machine A's, after E30's seeds.

---

## Status (machine B's Claude keeps this up to date; machine A copies it into TODO.md)

| item | status | note |
|---|---|---|
| §0 checks (15 Nov) | todo | |
| E11 seed 1 | todo | |
| GRU seeds 1, 2 | todo | |
| E11 seed 2 | todo | |
| E17 seeds 1, 2 | todo | |
| §0 checks (12 Nov list) | done | 13 Nov: tests pass, BUILD_INFO matches; E03 seed-0 checkpoints were under their 22 Oct names, now symlinked; they reproduce E03's validation accuracy exactly (decisions 13 Nov) |
| T16 (E20) | done | 13 Nov: completeness 20/20 on full data (largest 2.4%; pilot 19/20, decisions 13 Nov); zone windows 64.8% of the lap get 95.3% of \|IG\|; F11; zone masses in results/tables/E20_zone_mass.csv.gz |
| T17 part: E22, F3 | done | 13 Nov: median Spearman ρ +0.184 (IQR −0.143 to +0.478), ρ > 0 in 900 of 1,396 cells (64%, sign test p = 2.6e-29); F12, F3 |
| T22 (E13) | done | 13 Nov: R single 0.947 / pairs 0.988 against E03's 0.930 / 0.986, Q 0.887 against 0.861; knn10 R 0.664, Q 0.522; mAP R 0.359, Q 0.307; F9; prototypes in results/tables/E13_prototypes.csv (decisions 13 Nov) |

## Requests for machine A

(none yet)
