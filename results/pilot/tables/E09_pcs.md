# E09: per-driver mean eigen-zone scores

Fold 0's PCA, every clean race lap of the pair-season (training and test circuits). A lap's score is
the mean over its zones; each zone window was centred by its (session, zone) mean first, so 0 is the
field's average at that corner. 95% CI from 1000 bootstrap draws of races.

| pair-season | driver | PC1 | PC2 | PC3 | PC4 | laps | races |
|---|---|---|---|---|---|---|---|
| 2024_MCL_NOR_PIA | NOR | +0.59 [-0.08, +1.33] | +0.16 [-0.42, +0.63] | +2.24 [+1.67, +2.71] | +0.93 [+0.55, +1.31] | 1068 | 22 |
| 2024_MCL_NOR_PIA | PIA | +0.26 [-0.22, +0.76] | +0.52 [+0.13, +0.89] | +2.09 [+1.60, +2.70] | -0.03 [-0.37, +0.23] | 1068 | 22 |
| 2024_FER_LEC_SAI | LEC | +4.11 [+3.29, +4.93] | -0.18 [-0.60, +0.26] | +0.87 [+0.37, +1.39] | +0.52 [+0.08, +0.97] | 1010 | 20 |
| 2024_FER_LEC_SAI | SAI | +4.21 [+3.29, +5.13] | -0.21 [-0.80, +0.34] | +0.19 [-0.29, +0.72] | +0.50 [+0.11, +0.88] | 992 | 21 |
| 2023_MER_HAM_RUS | HAM | +0.36 [-0.31, +1.00] | -0.30 [-0.93, +0.26] | +1.32 [+0.69, +1.88] | +0.67 [+0.05, +1.35] | 1030 | 21 |
| 2023_MER_HAM_RUS | RUS | -1.38 [-3.94, +0.29] | -2.48 [-7.79, +0.33] | +2.30 [+0.85, +4.68] | +1.95 [+1.01, +3.31] | 967 | 21 |
