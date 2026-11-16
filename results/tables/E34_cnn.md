# E34, step 4: the CNN within one season (T37)

Clean race laps, rounds <= 20, at most 609 laps per driver (seed 0), 5 of 5 folds over the season's circuits. M1: E03's recipe, one model per fold for the whole season, early stopping on one of the other folds, a check every 380 batches. C1-LR: one model per pair, the other four folds. Mean over the pair-seasons both models score ± the standard error over pairs.

| season | pair-seasons | C1-LR | M1 (CNN) | M1 − C1-LR |
|---|---|---|---|---|
| 2025 | 11 | 0.907 ± 0.020 | 0.977 ± 0.006 | +0.070 ± 0.019 |
| 2026 | 13 | 0.759 ± 0.033 | 0.879 ± 0.017 | +0.120 ± 0.025 |

2025 minus 2026: C1-LR +0.148 ± 0.039, M1 +0.098 ± 0.018 (standard error of the difference between seasons).
