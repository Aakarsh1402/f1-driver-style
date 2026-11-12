# E12: learning curves (Q5, data efficiency)

Pilot subset, seed 0, T1 (5 folds). At most k clean training laps per (driver, season), the same subset for every model (default_rng(0)); validation complete. 'all' = every training lap (median 538 per driver-season in fold 0). R single-lap accuracy [95% circuit-bootstrap CI]. M1 and M4-ft get equal updates at every k: validation every one k = all epoch of steps, at most 15 checks, patience 2 (decisions 12 Nov).

| model | 10 | 25 | 50 | 100 | 200 | all |
|---|---|---|---|---|---|---|
| C2, 12 lap features | 0.768 [0.754, 0.785] | 0.802 [0.789, 0.815] | 0.818 [0.805, 0.829] | 0.827 [0.812, 0.839] | 0.830 [0.815, 0.842] | 0.834 [0.825, 0.845] |
| C2 + zone features | 0.782 [0.772, 0.796] | 0.807 [0.796, 0.823] | 0.821 [0.807, 0.836] | 0.836 [0.822, 0.854] | 0.843 [0.829, 0.859] | 0.848 [0.835, 0.862] |
| M1, CNN from scratch | 0.843 [0.826, 0.859] | 0.906 [0.895, 0.916] | 0.928 [0.917, 0.937] | 0.939 [0.929, 0.948] | 0.937 [0.927, 0.946] | 0.924 [0.912, 0.932] |
| M4 probe (pretrained, frozen) | 0.647 [0.628, 0.663] | 0.682 [0.662, 0.700] | 0.715 [0.690, 0.738] | 0.729 [0.704, 0.749] | 0.739 [0.715, 0.758] | 0.747 [0.722, 0.769] |
| M4 fine-tuned | 0.805 [0.782, 0.824] | 0.881 [0.868, 0.891] | 0.910 [0.898, 0.922] | 0.921 [0.908, 0.933] | 0.932 [0.922, 0.942] | 0.927 [0.915, 0.938] |

## Where the curves cross

- M1, CNN from scratch is above C2, 12 lap features at every k (+0.075, +0.104, +0.109, +0.113, +0.107, +0.089).
- M4 fine-tuned against M1, CNN from scratch: 10 -0.038, 25 -0.025, 50 -0.018, 100 -0.018, 200 -0.005, all +0.004. It stays above from k = all on.
- M4 probe (pretrained, frozen) is below C2, 12 lap features at every k (-0.121, -0.119, -0.104, -0.098, -0.092, -0.087).
- M4 fine-tuned is above C2, 12 lap features at every k (+0.037, +0.079, +0.092, +0.095, +0.102, +0.093).
