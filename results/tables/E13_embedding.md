# E13: triplet style embedding (M5)

Full data, seed 0. Each fold's E03 CNN trained on for 5 epochs with TripletMarginLoss(0.2) on its unit-length embedding (lr 0.0005; teammate negatives with p = 0.7). Prototype score s = cos(z, p_A) − cos(z, p_B), with driver-season prototypes from the fold's training laps.

| split | M5 prototypes: single [95% CI] / pairs | M5 macro-F1 | E03 M1 (same seed): single / pairs |
|---|---|---|---|
| R | 0.947 [0.938, 0.955] / 0.988 | 0.947 | 0.930 / 0.986 |
| Q | 0.887 [0.877, 0.897] / 0.964 | 0.881 | 0.861 / 0.955 |
| R_clean_air | 0.946 [0.938, 0.954] / 0.988 | 0.946 | 0.929 / 0.984 |

## Retrieval (§3.7, cosine)

10-NN accuracy: each test lap gets the majority driver of its 10 nearest training laps (all drivers, not just the pair). mAP: 1,000 test queries per fold (seed 0) against that fold's test laps from other sessions; a lap of the same driver is a positive. Pooled over the folds; no CI.

| split | knn10 | mAP | test laps | queries |
|---|---|---|---|---|
| Q | 0.522 | 0.307 | 11,305 | 4,986 |
| R | 0.664 | 0.359 | 126,379 | 4,995 |

Per fold:

| fold | split | knn10 | mAP |
|---|---|---|---|
| 0 | R | 0.667 | 0.366 |
| 0 | Q | 0.517 | 0.295 |
| 1 | R | 0.666 | 0.363 |
| 1 | Q | 0.536 | 0.319 |
| 2 | R | 0.668 | 0.367 |
| 2 | Q | 0.533 | 0.319 |
| 3 | R | 0.668 | 0.353 |
| 3 | Q | 0.519 | 0.298 |
| 4 | R | 0.647 | 0.346 |
| 4 | Q | 0.506 | 0.303 |

Prototypes: 862 driver-seasons over 5 folds, `E13_prototypes.csv` (fold, driver, year, n_laps, z0–z63). They're comparable within a fold only: each fold has its own model.
