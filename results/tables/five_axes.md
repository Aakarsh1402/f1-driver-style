# Classical or modern? The five axes (T21 step 2, Q5)

Full data. Each line gives the classical branch, the modern branch, and which one wins on that axis. Sources are in the last column; nothing here is computed afresh.

| axis | classical | modern | who wins, and by how much | source |
|---|---|---|---|---|
| Accuracy (T1, unseen circuits, R single / macro-F1) | C1-LR 0.872 / 0.872; with zone features 0.884 / 0.884; C2 0.836 / 0.835 | CNN 0.932 ± 0.002 (3 seeds) / 0.932; GRU 0.943; triplet 0.947 | **Modern.** The CNN is 0.048 above the best classical model (paired: -0.048 [-0.059, -0.037] for classical − CNN) and 0.097 above C2 | E01, E02, E03, E04, E08, E13; tiers.md |
| Data efficiency (E12, k laps per driver-season) | C2 at k = 10 / 50 / all: 0.781 / 0.819 / 0.836; with zone features 0.788 / 0.829 / 0.854 | CNN 0.844 / 0.920 / 0.930 | **Modern, at every k.** The curves don't cross: the CNN is +0.063 to +0.101 above C2, and +0.056 to +0.091 above C2 with zone features (+0.056 at 10 laps) | E12_curves.md |
| Transfer: later seasons (E16, R single; in brackets the same laps with the seasons seen) | C2 0.751 (0.826) | CNN 0.871 (0.953) | **Modern**, by +0.121; both lose about the same (-0.075 and -0.081) | E16.md |
| Transfer: first-time pairings (E17, 11 pairings, R single) | C2 0.694 full, 0.664 car-agnostic | CNN 0.750 full, 0.658 car-agnostic | **Modern with the full input, a tie without gear and RPM.** Both are far below what the CNN gets on the same pairs once the pairing is seen (0.908) | E17.md |
| Transfer: the 2026 cars (E25, 9 continuing pairs, R single) | C2 0.667 full, 0.621 car-agnostic | CNN 0.746 full, 0.683 car-agnostic | **Modern**, and both are well below the CNN's accuracy on the same pairs in 2025 (0.912) | E25.md |
| Interpretability (E20-E22) | The features are the explanation: one braking zone alone separates teammates with median accuracy 0.716, and E21_differences.md reads as sentences (who brakes later, by how many metres) | Needs integrated gradients: the zone windows are 64.8% of the lap and get 95.3% of the attribution (the baseline for that share is being corrected, TODO T36) | **Classical.** The two views agree, but weakly: Spearman ρ median +0.184, positive in 64% of 1,396 cells | E20.md, E21.md, E22.md |
| Weather (E30, race laps, one pooled model; 59 pair-seasons have enough wet laps, 86 enough dry) | C2 0.792 wet, 0.837 dry | CNN 0.918 wet, 0.932 dry | **Modern on the level** (wet laps: +0.126). Neither clearly loses accuracy in the rain: with the dry-only model on the pair-seasons that have both, wet − dry is -0.010 [-0.033, +0.009] for the CNN and -0.041 [-0.055, +0.000] for C2. A classifier per condition helps neither (routed − pooled: +0.005 [-0.004, +0.013] and +0.000 [-0.001, +0.001]) | E30.md |
| Cost (E24) | C2: about 15 s for five folds | CNN: 48 min for five folds, 140,064 parameters, 0.19 ms a lap | **Classical**, by about 200 times in training time. The CNN is still under an hour on a laptop CPU | E24.md |

**In one line:** the modern branch wins accuracy, data efficiency, transfer and weather; the classical branch wins interpretability and cost. For a result to explain to someone, the classical model is the one to show; for the best single number, the CNN (or the GRU and the triplet model, which are above it: tiers.md).

## The negatives, one line each

- **Self-supervised pretraining doesn't help.** Fine-tuned from masked reconstruction, the CNN gets 0.915 against 0.932 from scratch (-0.017 [-0.033, -0.003]), and it is below from scratch at every k (-0.068 at 10 laps, -0.015 with all). One seed; seeds 1-2 were cut on 16 Nov. E11.md, E12_curves.md.
- **Dynamic time warping doesn't help.** 1-NN on the speed trace, same circuit one season later: 0.612 with no warping, falling to 0.561 when the path may shift by ±250 m. Where things happen is the signal. E15.md.
- **The Transformer is below the CNN.** 0.912 with every lap (-0.020 [-0.030, -0.011]), for 4.8 times the training time and 4.5 times the parameters. InceptionTime-lite: 0.915 (-0.018 [-0.032, -0.006]). E04.md, E24.md, tiers.md.
