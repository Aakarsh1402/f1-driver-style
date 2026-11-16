# E12: learning curves (Q5, data efficiency)

Full data, seed 0, T1 (5 folds). At most k clean training laps per (driver, season), the same subset for every model (default_rng(0)); validation complete. 'all' = every training lap (median 587 per driver-season in fold 0). R single-lap accuracy [95% circuit-bootstrap CI]. M1 and M4-ft get equal updates at every k: validation every one k = all epoch of steps, at most 15 checks, patience 2 (decisions 12 Nov).

| model | 10 | 25 | 50 | 100 | 200 | all |
|---|---|---|---|---|---|---|
| C2, 12 lap features | 0.781 [0.772, 0.790] | 0.811 [0.804, 0.818] | 0.819 [0.811, 0.827] | 0.831 [0.823, 0.838] | 0.832 [0.824, 0.840] | 0.836 [0.827, 0.843] |
| C2 + zone features | 0.788 [0.777, 0.798] | 0.820 [0.810, 0.830] | 0.829 [0.819, 0.839] | 0.846 [0.835, 0.855] | 0.852 [0.842, 0.861] | 0.854 [0.845, 0.864] |
| M1, CNN from scratch | 0.844 [0.833, 0.855] | 0.900 [0.888, 0.911] | 0.920 [0.910, 0.930] | 0.922 [0.912, 0.933] | 0.926 [0.917, 0.936] | 0.930 [0.921, 0.940] |
| M4 probe (pretrained, frozen) | 0.598 [0.586, 0.611] | 0.639 [0.624, 0.656] | 0.659 [0.644, 0.673] | 0.672 [0.656, 0.689] | 0.682 [0.666, 0.696] | 0.690 [0.674, 0.705] |
| M4 fine-tuned | 0.776 [0.764, 0.787] | 0.840 [0.826, 0.853] | 0.879 [0.866, 0.891] | 0.901 [0.889, 0.912] | 0.917 [0.906, 0.926] | 0.915 [0.899, 0.929] |

## Where the curves cross

- M1, CNN from scratch is above C2, 12 lap features at every k (+0.063, +0.089, +0.101, +0.091, +0.094, +0.095).
- M4 fine-tuned is below M1, CNN from scratch at every k (-0.068, -0.060, -0.041, -0.021, -0.009, -0.015).
- M4 probe (pretrained, frozen) is below C2, 12 lap features at every k (-0.183, -0.172, -0.160, -0.158, -0.151, -0.146).
- M4 fine-tuned against C2, 12 lap features: 10 -0.005, 25 +0.029, 50 +0.059, 100 +0.070, 200 +0.085, all +0.080. It stays above from k = 25 on.
