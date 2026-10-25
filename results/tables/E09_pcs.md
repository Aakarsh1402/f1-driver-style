# E09: per-driver mean eigen-zone scores

Fold 0's PCA, every clean race lap of the pair-season (training and test circuits). A lap's score is
the mean over its zones; each zone window was centred by its (session, zone) mean first, so 0 is the
field's average at that corner. 95% CI from 1000 bootstrap draws of races.

| pair-season | driver | PC1 | PC2 | PC3 | PC4 | laps | races |
|---|---|---|---|---|---|---|---|
| 2024_MCL_NOR_PIA | NOR | +0.45 [-0.26, +1.15] | +0.96 [+0.48, +1.34] | +0.03 [-0.36, +0.43] | -1.91 [-2.25, -1.49] | 1172 | 24 |
| 2024_MCL_NOR_PIA | PIA | -0.07 [-0.55, +0.44] | +0.97 [+0.59, +1.33] | -0.65 [-1.04, -0.38] | -1.48 [-1.96, -1.10] | 1169 | 24 |
| 2024_FER_LEC_SAI | LEC | +4.01 [+3.20, +4.86] | +1.02 [+0.64, +1.37] | -0.35 [-0.80, +0.04] | -0.81 [-1.30, -0.39] | 1113 | 22 |
| 2024_FER_LEC_SAI | SAI | +3.94 [+3.11, +4.87] | +0.85 [+0.41, +1.33] | -0.29 [-0.71, +0.13] | -0.19 [-0.71, +0.26] | 1093 | 23 |
| 2024_MER_HAM_RUS | HAM | +1.52 [+0.80, +2.31] | +0.73 [+0.36, +1.13] | +0.54 [-0.04, +1.23] | -0.48 [-0.89, -0.05] | 1069 | 23 |
| 2024_MER_HAM_RUS | RUS | +1.66 [+0.81, +2.55] | +0.57 [+0.15, +1.06] | -1.09 [-1.62, -0.45] | -0.88 [-1.25, -0.51] | 1094 | 23 |
