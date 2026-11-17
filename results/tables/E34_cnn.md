# E34, step 4: the CNN within one season (T37)

Clean race laps, rounds <= 20, at most 609 laps per driver (one draw), 5 of 5 folds over the season's circuits. M1: E03's recipe, one model per fold for the whole season, early stopping on one of the other folds, a check every 380 batches; where a season has several seeds, a pair's accuracy is the mean over them. C1-LR: one model per pair, the other four folds. Mean over the pair-seasons both models score ± the standard error over pairs.

| season | pair-seasons | CNN seeds | C1-LR | M1 (CNN) | M1 − C1-LR |
|---|---|---|---|---|---|
| 2018 | 10 | 1 | 0.912 ± 0.021 | 0.957 ± 0.012 | +0.045 ± 0.022 |
| 2019 | 12 | 1 | 0.855 ± 0.029 | 0.899 ± 0.014 | +0.044 ± 0.022 |
| 2020 | 11 | 1 | 0.821 ± 0.043 | 0.873 ± 0.024 | +0.052 ± 0.028 |
| 2021 | 11 | 1 | 0.874 ± 0.025 | 0.923 ± 0.015 | +0.049 ± 0.021 |
| 2022 | 10 | 1 | 0.881 ± 0.023 | 0.942 ± 0.022 | +0.061 ± 0.016 |
| 2023 | 12 | 1 | 0.857 ± 0.033 | 0.938 ± 0.014 | +0.081 ± 0.022 |
| 2024 | 11 | 1 | 0.839 ± 0.029 | 0.932 ± 0.015 | +0.093 ± 0.028 |
| 2025 | 11 | 3 | 0.907 ± 0.020 | 0.974 ± 0.007 | +0.067 ± 0.018 |
| 2026 | 13 | 3 | 0.759 ± 0.033 | 0.886 ± 0.016 | +0.127 ± 0.030 |

- C1-LR: 2026 is 0.759; the lowest other season is 2020 at 0.821. Gap +0.062, 1.1 standard errors of the difference (0.054): **no clear change yet**.
- M1: 2026 is 0.886; the lowest other season is 2020 at 0.873. Gap -0.013, -0.5 standard errors of the difference (0.029): **no clear change yet**.
