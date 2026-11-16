# The portability ladder (T33)

Pilot subset, race laps, single-lap accuracy, seed 0. Each rung asks a model for something it wasn't trained on. **Share kept** = (score − 0.5) / (bound − 0.5): how much of the above-chance signal survives, where the bound is what the normal T1 model gets for the same pairs. Score and bound are means over the rung's pairs. The first interval resamples pairs, the same ones for score and bound (1000 draws); it is the one to quote, because the pairs are the small sample. Where both sides are prediction files on the same laps, the second interval is `evaluate.paired_diff`'s bootstrap: circuits drawn once for both sides, pairs held fixed. Nothing here is trained or scored afresh.

| rung | model | input | pairs | score | bound | share kept [95% CI, pairs] | [95% CI, circuits] | source |
|---|---|---|---|---|---|---|---|---|
| next season, same pair | C1-LR | 12 lap features | 13 | 0.785 | 0.811 | **92%** [85%, 97%] | – | E19 |
| later seasons (2024-25 from 2018-23) | M1 | full | – | – | – | not run | – | E16 |
| later seasons (2024-25 from 2018-23) | M1 | team-centred | – | – | – | not run yet (machine B, NEEL_TASKS B3) | – | E16 |
| later seasons (2024-25 from 2018-23) | M7-GRU | full | – | – | – | not run | – | E16 |
| later seasons (2024-25 from 2018-23) | C2 | 12 lap features | 12 | 0.745 | 0.797 | **82%** [70%, 91%] | [78%, 86%] | E16 |
| first-time pairing | M1 | full | – | – | – | not run | – | E17 |
| first-time pairing | M1 | team-centred | – | – | – | not run | – | E17 |
| first-time pairing | M1 | speed, throttle, brake | – | – | – | not run | – | E17 |
| new regulations (2026 from 2018-25) | M1 | full | – | – | – | not run | – | E25 |
| new regulations (2026 from 2018-25) | M1 | speed, throttle, brake | – | – | – | not run | – | E25 |
| new regulations (2026 from 2018-25) | M1 | team-centred | – | – | – | not run (E25 has two inputs, P8.3) | – | E25 |

**How to read the bounds.**
- Next season: the bound is the T1 classifier's accuracy for the same pair in the test season (E19's own table; it kept no prediction files, so there is no circuit interval).
- Later seasons and first-time pairing: score and bound are on exactly the same laps. The bound is the plain CNN with the full input for every row, so the inputs of one rung are on one scale.
- 2026: the bound is E03's accuracy for the same two drivers in 2025, on other laps. There is no T1 model on 2026 laps (TODO T37), so this rung mixes the change of car with a change of season.
- The rungs don't share pairs or seasons. A difference between two rungs is a difference between experiments, not a paired test, and the intervals say how sure each rung is on its own.

## A new car, or a new teammate? (E18)

E18 carries one driver's pair classifier (C1-LR on same-lap differences) to his next season. It is the one experiment where a new car and a new teammate can be told apart. A row is one driver in one season:

| the driver's next season | rows | drivers | mean accuracy |
|---|---|---|---|
| moved to another team (new car, new teammate) | 6 | 6 | 0.826 |
| stayed, with a new teammate (same car line) | 7 | 7 | 0.629 |
| stayed, same teammate (control) | 24 | 20 | 0.844 |

Moved team − new teammate in the same team: +0.197 [-0.074, +0.451] (bootstrap over the 12 drivers in the two groups, each drawn with all his rows).

Per-rung numbers: `portability.csv`. Figure: F26.
