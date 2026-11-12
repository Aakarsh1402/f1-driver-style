# E13: triplet style embedding (M5)

Pilot subset, seed 0. Each fold's E03 CNN trained on for 5 epochs with TripletMarginLoss(0.2) on its unit-length embedding (lr 0.0005; teammate negatives with p = 0.7). Prototype score s = cos(z, p_A) − cos(z, p_B), with driver-season prototypes from the fold's training laps.

| split | M5 prototypes: single [95% CI] / pairs | M5 macro-F1 | E03 M1 (same seed): single / pairs |
|---|---|---|---|
| R | 0.943 [0.928, 0.953] / 0.990 | 0.942 | 0.924 / 0.990 |
| Q | 0.867 [0.841, 0.893] / 0.927 | 0.860 | 0.841 / 0.909 |
| R_clean_air | 0.938 [0.923, 0.951] / 0.991 | 0.939 | 0.918 / 0.990 |

## Retrieval (§3.7, cosine)

10-NN accuracy: each test lap gets the majority driver of its 10 nearest training laps (all drivers, not just the pair). mAP: 1,000 test queries per fold (seed 0) against that fold's test laps from other sessions; a lap of the same driver is a positive. Pooled over the folds; no CI.

| split | knn10 | mAP | test laps | queries |
|---|---|---|---|---|
| Q | 0.656 | 0.537 | 1,654 | 1,627 |
| R | 0.730 | 0.457 | 43,313 | 4,965 |

Per fold:

| fold | split | knn10 | mAP |
|---|---|---|---|
| 0 | R | 0.751 | 0.495 |
| 0 | Q | 0.635 | 0.584 |
| 1 | R | 0.781 | 0.526 |
| 1 | Q | 0.649 | 0.547 |
| 2 | R | 0.721 | 0.418 |
| 2 | Q | 0.690 | 0.575 |
| 3 | R | 0.736 | 0.474 |
| 3 | Q | 0.641 | 0.486 |
| 4 | R | 0.639 | 0.371 |
| 4 | Q | 0.652 | 0.461 |

Prototypes: 334 driver-seasons over 5 folds, `E13_prototypes.csv` (fold, driver, year, n_laps, z0–z63). They're comparable within a fold only: each fold has its own model.
