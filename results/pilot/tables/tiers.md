# The T1 models in tiers (T21 step 0)

Pilot subset, race laps, single-lap accuracy, 34 pair-seasons. Every difference is `evaluate.paired_diff`: a circuit bootstrap that draws the same circuits for both models, so the interval is for the difference (1000 draws).

**The rule** (written in decisions.md before the first number). A model's value is the mean over its seeds. Two models differ when the 95% interval excludes 0 on the same side for every pair of their seeds and the mean difference is outside the seed noise floor; otherwise they are in one tier. Walking down the ranking, a model joins the current tier unless it differs from the tier's first model. With several seeds, the difference shown is the mean over the seed pairs and the interval runs from the lowest lower bound to the highest upper bound.

**Seed noise floor: 0.0000**, the largest difference between two seeds of one model:

- no model has two seeds here

## Tiers

| tier | model | R single (seeds) | − CNN | | − the model above | | − the tier's first model |
|---|---|---|---|---|---|---|---|
| 1 | M7-GRU: bidirectional GRU | 0.941 (1) | – | – | – | – | – |
| 2 | M7-LSTM, stride-4 stem | 0.928 (1) | – | – | -0.013 [-0.020, -0.005] | differs | starts tier 2: -0.013 [-0.020, -0.005] from tier 1's first |
| 2 | M4: pretrained CNN, fine-tuned | 0.927 (1) | – | – | -0.001 [-0.011, +0.009] | same | -0.001 [-0.011, +0.009] |
| 3 | C1-LR + zone features | 0.863 (1) | – | – | -0.064 [-0.080, -0.049] | differs | starts tier 3: -0.065 [-0.078, -0.054] from tier 2's first |
| 3 | C1-LDA | 0.857 (1) | – | – | -0.006 [-0.017, +0.005] | same | -0.006 [-0.017, +0.005] |
| 4 | C1-LR | 0.851 (1) | – | – | -0.005 [-0.011, +0.000] | same | starts tier 4: -0.012 [-0.021, -0.003] from tier 3's first |
| 4 | C2 + zone features | 0.848 (1) | – | – | -0.004 [-0.013, +0.010] | same | -0.004 [-0.013, +0.010] |
| 5 | C1-SVM (RBF) | 0.838 (1) | – | – | -0.009 [-0.029, +0.001] | same | starts tier 5: -0.013 [-0.023, -0.006] from tier 4's first |
| 5 | C1-RF | 0.836 (1) | – | – | -0.003 [-0.011, +0.009] | same | -0.003 [-0.011, +0.009] |
| 5 | C2: global masked LR | 0.834 (1) | – | – | -0.001 [-0.009, +0.009] | same | -0.004 [-0.013, +0.013] |
| 6 | M4: pretrained CNN, linear probe | 0.747 (1) | – | – | -0.087 [-0.113, -0.065] | differs | starts tier 6: -0.091 [-0.111, -0.070] from tier 5's first |
| 7 | C3: eigen-braking-zones | 0.664 (1) | – | – | -0.083 [-0.113, -0.047] | differs | starts tier 7: -0.083 [-0.113, -0.047] from tier 6's first |
| 8 | C0: lap time only | 0.530 (1) | – | – | -0.134 [-0.153, -0.116] | differs | starts tier 8: -0.134 [-0.153, -0.116] from tier 7's first |

Provisional for the models with one seed (M7-GRU: bidirectional GRU, M7-LSTM, stride-4 stem, M4: pretrained CNN, fine-tuned, M4: pretrained CNN, linear probe): against a one-seed model the rule can only use that seed. The GRU's seeds 1 and 2 are on machine B's list (NEEL_TASKS B1); rerun this script when they land.

## The CNN with another input (not ranked: these are inputs, not models)

| input | R single (seeds) | − CNN | |
|---|---|---|---|

Every paired difference behind this file, one row per pair of seeds, with macro-F1 and same-lap pairs: `tiers.csv`.
