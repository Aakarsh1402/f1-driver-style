# E09: per-driver mean eigen-zone scores

Fold 0's PCA, every clean race lap of the pair-season (training and test circuits). A lap's score is
the mean over its zones; each zone window was centred by its (session, zone) mean first, so 0 is the
field's average at that corner. 95% CI from 1000 bootstrap draws of races.

| pair-season | driver | PC1 | PC2 | PC3 | PC4 | laps | races |
|---|---|---|---|---|---|---|---|
| 2024_MCL_NOR_PIA | NOR | +0.47 [-0.23, +1.16] | +0.99 [+0.50, +1.37] | +0.11 [-0.29, +0.51] | -1.87 [-2.20, -1.46] | 1172 | 24 |
| 2024_MCL_NOR_PIA | PIA | -0.05 [-0.53, +0.45] | +1.03 [+0.64, +1.39] | -0.55 [-0.93, -0.28] | -1.42 [-1.91, -1.05] | 1169 | 24 |
| 2024_FER_LEC_SAI | LEC | +4.04 [+3.24, +4.88] | +0.96 [+0.59, +1.31] | -0.36 [-0.81, +0.02] | -0.81 [-1.30, -0.39] | 1113 | 22 |
| 2024_FER_LEC_SAI | SAI | +3.95 [+3.11, +4.87] | +0.77 [+0.33, +1.26] | -0.40 [-0.80, +0.01] | -0.25 [-0.78, +0.20] | 1093 | 23 |
| 2024_MER_HAM_RUS | HAM | +1.52 [+0.81, +2.32] | +0.71 [+0.34, +1.11] | +0.52 [-0.06, +1.19] | -0.47 [-0.88, -0.03] | 1069 | 23 |
| 2024_MER_HAM_RUS | RUS | +1.67 [+0.82, +2.54] | +0.59 [+0.16, +1.08] | -1.04 [-1.57, -0.40] | -0.84 [-1.21, -0.46] | 1094 | 23 |
