# Status

> **Frozen on Mon 9 Nov 2026.** From then on, progress is tracked in `docs/TODO.md`, the one
> ordered list for the rest of the project. Every row still `todo` below is an item there.

One line per task card in docs/PLAN.md §6: `card | status | date | note`.

| Card | Status | Date | Note |
|---|---|---|---|
| P0.1 Create the repo and skeleton | done | 2026-10-08 | layout, stubs, plan copy |
| P0.2 Environment | done | 2026-10-21 | machines A and B; specs in decisions.md |
| P0.3 Agent rules and tracking files | done | 2026-10-08 | |
| P1.1 Session manifest and frozen T1/T2a splits | done | 2026-10-08 | 370 rows; folds = Appendix G0 |
| P1.2 Paced, resumable downloader | done | 2026-10-12 | 369/370 ok; 2018 R14 R fails to load |
| P1.3 Merge the two halves | done | 2026-10-21 | checksums and builds match on both laptops |
| P1.4 Data QA notebook | done | 2026-10-20 | R 2018/2020/2021 and Q 2018 below ±15%, explained in decisions.md |
| P1.5 The 2026 season (for E25 only) | todo | | |
| P2.1 Lap table and R-lap arrays | done | 2026-10-13 | pilot = G1 exactly; full 181,865 relaxed in 138 s |
| P2.2 Lap features check and centring | done | 2026-10-13 | pilot medians = G2; max NaN share 0.13% (full) |
| P2.3 Braking zones | done | 2026-10-26 | pilot = G4; full 1,218,274 windows, 8.18 zones per race; apex searched within ±50 m since 26 Oct (G4 updated) |
| P2.4 Season tables and the teammate graph | done | 2026-10-13 | pilot = G4; full 95 pair-seasons, 30 movers, 11 predictable |
| P2.5 T2b and T3 split files | done | 2026-10-13 | T2b 450 tests, 29 circuits, 3 layout skips; T3 11 pairings |
| P3.1 `evaluate.py` | done | 2026-10-26 | tests pass; ~5 s per 43k-lap summary; Neel's review fixed 26 Oct (stamps, hashes, seeds, N-way rows) |
| P3.2 Table generator | done | 2026-10-13 | pilot E01.md, E02.md = G3 |
| P4.1 E01: pace baseline and per-pair classical models on T1 | done | 2026-10-13 | pilot = G3 (max diff 0.0005); full C1-LR 0.872, C0 0.520 |
| P4.2 E02: global masked logistic regression (C2) | done | 2026-10-13 | pilot = G3 (λ 1e-5); full 0.836 (λ 0) |
| P4.3 Classical controls (E05, E06, E07) | done | 2026-10-13 | pilot E05/E06 = G3; full: clean air 0.870, Q 0.787, pedal-only 0.787 (C1-LR) |
| P4.4 Zone features and eigen-braking-zones (E08, E09) | done | 2026-10-26 | rerun after the apex fix: E08 C1-LR 0.884, C2 0.854; E09 C3 0.663; F-PCA |
| P4.5 E15: 1-NN and the DTW window sweep on T2b | todo | | |
| P5.1 Torch dataset | done | 2026-10-21 | tests/test_data_torch.py passes; batch of 256 in 8.5 ms (battery); grid 200 and per driver-session cap added |
| P5.2 E03: CNN (M1) on T1 | done | 2026-10-22 | pilot = G3 (diff 0.0005); full 0.930 / 0.986 (R), 7.8-13.9 min per fold; lr 2e-3 width 32 (decisions.md) |
| P5.3 CNN controls, E23 and seeds | done | 2026-10-28 | E03 over seeds 0-2: R 0.932 ± 0.002 (pairs 0.987 ± 0.001), Q 0.863 ± 0.005; E05/E06 carry all three seeds; E07 and E23 at seed 0 (machine B) |
| P5.4 E04: patch Transformer (M2) and InceptionTime-lite (M1b) | done | 2026-10-29 | R single / pairs at seed 0: M2 0.899 / 0.968 (lr 2.5e-4), M1b 0.915 / 0.985 (lr 2e-3), M1 0.930 / 0.986; cost rows in E04_folds.csv |
| P5.5 E10: car confound (T4) | done | 2026-10-29 | classical half done (A): C2 top-1 0.484, 17.2% of errors to the teammate vs 4.9%; M1 (N): top-1 0.874, 46.4% vs 4.9%; F8 drawn. Team-ID CNN (step 2) deferred to after the mid-eval |
| P5.6 E26 (optional): zone-set attention model (M3) | todo | | |
| P6.1 Mid-eval tables | done | 2026-10-29 | frozen 29 Oct: `60_tables.py --mid` → report/midterm/tables.md + F5 with every N row (M1 3 seeds, M2, M1b, E07/E23 M1, E10 M1); identical on a second run |
| P6.2 Mid-eval report and slides | in progress | 2026-10-20 | drafts in report/midterm/ (classical half filled in); updated as results land |
| P6.3 Rehearsal and viva prep | todo | | |
| P6.4 Mid-eval visuals (V1–V6) | done | 2026-10-29 | V1–V6 built (80_visuals.py; GIFs for V1, V5); V6 and V4 redrawn at the freeze with the M1, M2, M1b rows (V4: 16 dots checked) |
| P7.1 E11: masked-reconstruction pretraining (M4) | todo | | |
| P7.2 E12: learning curves (the data-efficiency axis) | todo | | |
| P7.3 E13: triplet style embedding (M5) | todo | | |
| P7.4 E14 (optional): contrastive pretraining and the augmentation study | todo | | |
| P8.1 E16: unseen circuit and future season (T2a) | todo | | |
| P8.2 E17–E19: Q3 | todo | | |
| P8.3 E25: does style survive the 2026 regulation reset? | todo | | |
| P9.1 E20: integrated gradients (M6) | todo | | |
| P9.2 E21: single-zone accuracy (classical) | todo | | |
| P9.3 E22 and case studies | todo | | |
| P11.1 E28: do long-term teammates converge? | done | 2026-10-21 | no clear convergence: acc slope −0.022/season, 13 of 23 < 0 (p 0.68); distance 15 of 23 (p 0.21); M1 measure waits on E03 |
| P11.2 E29: consistency, pace and a per-lap risk index | todo | | |
| P11.3 E27: does a driver's style drift? | todo | | |
| P11.4 E30: is style more or less distinctive in the rain? | todo | | |
| P11.5 E30 case studies: what set the best wet drives apart? | todo | | |
| P10.1 Freeze and final runs | todo | | |
| P10.2 Tables and figures | todo | | |
| P10.3 Report | todo | | |
| P10.4 Slides and video | todo | | |
| P10.5 Repo cleanup | todo | | |

## Understood

One line per week in docs/PLAN.md §5: tick when you can answer that week's **Understand** list
for both halves (yours and the other person's).

| Week | Aakarsh | Neel | Note |
|---|---|---|---|
| W0 The question, the data and the splits | | | |
| W1 Clean laps, features and the first models | | | |
| W2 Corners, other architectures, catching up | | | |
| W3 The mid-eval package (Fri 30 – Sat 31 Oct: docs/viva_notes.md part 1) | | | |
| W4 Mid-evaluation; then DTW, risk, wet laps, SSL | | | |
| W5 Transfer, learning curves, embeddings, drift | | | |
| W6 Interpretability, the 2026 reset, the wet drives; report draft | | | |
| W7 Light | | | |
| W8 Rehearsal | | | |
