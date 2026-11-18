# The T1 models in tiers (T21 step 0)

Full data, race laps, single-lap accuracy, 86 pair-seasons. Every difference is `evaluate.paired_diff`: a circuit bootstrap that draws the same circuits for both models, so the interval is for the difference (1000 draws).

**The rule** (written in decisions.md before the first number). A model's value is the mean over its seeds. Two models differ when the 95% interval excludes 0 on the same side for every pair of their seeds and the mean difference is outside the seed noise floor; otherwise they are in one tier. Walking down the ranking, a model joins the current tier unless it differs from the tier's first model. With several seeds, the difference shown is the mean over the seed pairs and the interval runs from the lowest lower bound to the highest upper bound.

**Seed noise floor: 0.0051**, the largest difference between two seeds of one model:

- M1: 1D CNN, seed 0 − seed 1: -0.0029 [-0.0107, +0.0044]
- M1: 1D CNN, seed 0 − seed 2: -0.0031 [-0.0079, +0.0022]
- M1: 1D CNN, seed 1 − seed 2: -0.0002 [-0.0089, +0.0094]
- M7-GRU: bidirectional GRU, seed 0 − seed 1: +0.0051 [+0.0010, +0.0094]
- M7-GRU: bidirectional GRU, seed 0 − seed 2: +0.0042 [+0.0013, +0.0069]
- M7-GRU: bidirectional GRU, seed 1 − seed 2: -0.0009 [-0.0053, +0.0030]

## Tiers

| tier | model | R single (seeds) | − CNN | | − the model above | | − the tier's first model |
|---|---|---|---|---|---|---|---|
| 1 | M5: triplet embedding + prototypes | 0.947 (1) | +0.015 [+0.006, +0.023] | differs | – | – | – |
| 1 | M7-GRU: bidirectional GRU | 0.940 (3) | +0.008 [-0.003, +0.019] | same | -0.007 [-0.015, +0.002] | same | -0.007 [-0.015, +0.002] |
| 2 | M7-LSTM, no stem | 0.939 (1) | +0.007 [-0.001, +0.014] | same | -0.001 [-0.009, +0.005] | same | starts tier 2: -0.008 [-0.013, -0.002] from tier 1's first |
| 2 | M7-LSTM, stride-4 stem | 0.935 (1) | +0.003 [-0.006, +0.011] | same | -0.004 [-0.008, -0.000] | same | -0.004 [-0.008, -0.000] |
| 2 | M1: 1D CNN | 0.932 (3) | – | – | -0.003 [-0.011, +0.006] | same | -0.007 [-0.014, +0.001] |
| 3 | M4: pretrained CNN, fine-tuned | 0.915 (1) | -0.017 [-0.033, -0.003] | differs | -0.017 [-0.033, -0.003] | differs | starts tier 3: -0.024 [-0.037, -0.012] from tier 2's first |
| 3 | M1b: InceptionTime-lite | 0.915 (1) | -0.018 [-0.032, -0.006] | differs | -0.001 [-0.018, +0.018] | same | -0.001 [-0.018, +0.018] |
| 3 | M2: patch Transformer, every lap | 0.912 (1) | -0.020 [-0.030, -0.011] | differs | -0.003 [-0.012, +0.007] | same | -0.003 [-0.018, +0.011] |
| 4 | M2: patch Transformer, <= 25 laps per driver-session | 0.899 (1) | -0.033 [-0.042, -0.025] | differs | -0.013 [-0.018, -0.008] | differs | starts tier 4: -0.016 [-0.030, -0.004] from tier 3's first |
| 5 | C1-LR + zone features | 0.884 (1) | -0.048 [-0.059, -0.037] | differs | -0.015 [-0.022, -0.007] | differs | starts tier 5: -0.015 [-0.022, -0.007] from tier 4's first |
| 6 | C1-LDA | 0.874 (1) | -0.058 [-0.068, -0.049] | differs | -0.011 [-0.015, -0.006] | differs | starts tier 6: -0.011 [-0.015, -0.006] from tier 5's first |
| 6 | C1-LR | 0.872 (1) | -0.061 [-0.070, -0.051] | differs | -0.002 [-0.004, -0.000] | same | -0.002 [-0.004, -0.000] |
| 7 | C1-SVM (RBF) | 0.862 (1) | -0.070 [-0.080, -0.060] | differs | -0.010 [-0.013, -0.006] | differs | starts tier 7: -0.012 [-0.016, -0.007] from tier 6's first |
| 8 | C1-RF | 0.855 (1) | -0.078 [-0.087, -0.068] | differs | -0.007 [-0.012, -0.003] | differs | starts tier 8: -0.007 [-0.012, -0.003] from tier 7's first |
| 8 | C2 + zone features | 0.854 (1) | -0.078 [-0.088, -0.068] | differs | -0.000 [-0.006, +0.006] | same | -0.000 [-0.006, +0.006] |
| 9 | C2: global masked LR | 0.836 (1) | -0.097 [-0.107, -0.086] | differs | -0.019 [-0.024, -0.015] | differs | starts tier 9: -0.019 [-0.023, -0.015] from tier 8's first |
| 10 | M4: pretrained CNN, linear probe | 0.690 (1) | -0.242 [-0.259, -0.224] | differs | -0.146 [-0.161, -0.130] | differs | starts tier 10: -0.146 [-0.161, -0.130] from tier 9's first |
| 11 | C3: eigen-braking-zones | 0.663 (1) | -0.269 [-0.282, -0.255] | differs | -0.027 [-0.042, -0.011] | differs | starts tier 11: -0.027 [-0.042, -0.011] from tier 10's first |
| 12 | C0: lap time only | 0.520 (1) | -0.412 [-0.423, -0.400] | differs | -0.143 [-0.155, -0.131] | differs | starts tier 12: -0.143 [-0.155, -0.131] from tier 11's first |

Provisional for the models with one seed (M5: triplet embedding + prototypes, M7-LSTM, no stem, M7-LSTM, stride-4 stem, M4: pretrained CNN, fine-tuned, M1b: InceptionTime-lite, M2: patch Transformer, every lap, M2: patch Transformer, <= 25 laps per driver-session, M4: pretrained CNN, linear probe): against a one-seed model the rule can only use that seed. The GRU's seeds 1 and 2 are on machine B's list (NEEL_TASKS B1); rerun this script when they land.

## The CNN with another input (not ranked: these are inputs, not models)

| input | R single (seeds) | − CNN | |
|---|---|---|---|
| M1, team-centred input | 0.943 (1) | +0.011 [+0.001, +0.019] | differs |
| M1 + zone features | 0.939 (1) | +0.007 [-0.001, +0.015] | same |
| M1 + pace | 0.937 (1) | +0.004 [-0.004, +0.012] | same |

Every paired difference behind this file, one row per pair of seeds, with macro-F1 and same-lap pairs: `tiers.csv`.
