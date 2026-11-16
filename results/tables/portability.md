# The portability ladder (T33)

Full data, race laps, single-lap accuracy, seed 0. Each rung asks a model for something it wasn't trained on. **Share kept** = (score − 0.5) / (bound − 0.5): how much of the above-chance signal survives, where the bound is what the normal T1 model gets for the same pairs. Score and bound are means over the rung's pairs. The first interval resamples pairs, the same ones for score and bound (1000 draws); it is the one to quote, because the pairs are the small sample. Where both sides are prediction files on the same laps, the second interval is `evaluate.paired_diff`'s bootstrap: circuits drawn once for both sides, pairs held fixed. Nothing here is trained or scored afresh.

| rung | model | input | pairs | score | bound | share kept [95% CI, pairs] | [95% CI, circuits] | source |
|---|---|---|---|---|---|---|---|---|
| next season, same pair | C1-LR | 12 lap features | 36 | 0.806 | 0.854 | **87%** [82%, 90%] | – | E19 |
| later seasons (2024-25 from 2018-23) | M1 | full | 15 | 0.871 | 0.953 | **82%** [74%, 90%] | [79%, 85%] | E16 |
| later seasons (2024-25 from 2018-23) | M1 | team-centred | 15 | 0.874 | 0.953 | **83%** [73%, 92%] | [79%, 85%] | E16 |
| later seasons (2024-25 from 2018-23) | M7-GRU | full | 15 | 0.861 | 0.957 | **79%** [68%, 89%] | [76%, 82%] | E16 |
| later seasons (2024-25 from 2018-23) | C2 | 12 lap features | 15 | 0.751 | 0.826 | **77%** [66%, 87%] | [75%, 79%] | E16 |
| first-time pairing | M1 | full | 10 | 0.784 | 0.957 | **62%** [40%, 82%] | [58%, 66%] | E17 |
| first-time pairing | M1 | team-centred | 10 | 0.820 | 0.957 | **70%** [52%, 87%] | [66%, 74%] | E17 |
| first-time pairing | M1 | speed, throttle, brake | 10 | 0.661 | 0.957 | **35%** [17%, 56%] | [32%, 39%] | E17 |
| new regulations (2026 from 2018-25) | M1 | full | 8 | 0.776 | 0.974 | **58%** [39%, 78%] | – | E25 |
| new regulations (2026 from 2018-25) | M1 | speed, throttle, brake | 8 | 0.694 | 0.974 | **41%** [23%, 56%] | – | E25 |
| new regulations (2026 from 2018-25) | M1 | team-centred | – | – | – | not run (E25 has two inputs, P8.3) | – | E25 |

**How to read the bounds.**
- Next season: the bound is the T1 classifier's accuracy for the same pair in the test season (E19's own table; it kept no prediction files, so there is no circuit interval).
- Later seasons and first-time pairing: score and bound are on exactly the same laps. The bound is the plain CNN with the full input for every row, so the inputs of one rung are on one scale.
- first-time pairing: the pair of 2025 RBR LAW VER is left out, because it has no bound (the T1 model scored fewer than 20 of a driver's laps there).
- new regulations (2026 from 2018-25): the pair of 2025 RBR LAW VER is left out, because it has no bound (the T1 model scored fewer than 20 of a driver's laps there).
- first-time pairing, full input, mean of 3 seeds: 0.784 of 0.955, 62% kept (seeds 1 and 2 from T25; the row above is seed 0).
- first-time pairing, speed, throttle, brake input, mean of 3 seeds: 0.693 of 0.955, 42% kept (seeds 1 and 2 from T25; the row above is seed 0).
- 2026: the bound is E03's accuracy for the same two drivers in 2025, on other laps. There is no T1 model on 2026 laps (TODO T37), so this rung mixes the change of car with a change of season.
- The rungs don't share pairs or seasons. A difference between two rungs is a difference between experiments, not a paired test, and the intervals say how sure each rung is on its own.

## The team-centred input against its own T1 model

Above, the team-centred rows are divided by the plain CNN's bound. The team-centred CNN is also better on T1 (E07 `team_centred`), so here the same scores are divided by that model's accuracy on the same laps: the share of its own signal that the input keeps.

| rung | model | input | pairs | score | bound | share kept [95% CI, pairs] | [95% CI, circuits] | source |
|---|---|---|---|---|---|---|---|---|
| later seasons (2024-25 from 2018-23) | M1 | team-centred | 15 | 0.874 | 0.957 | **82%** [72%, 91%] | [79%, 84%] | E16, E07 |
| first-time pairing | M1 | team-centred | 10 | 0.820 | 0.968 | **68%** [50%, 86%] | [65%, 72%] | E17, E07 |

## A new car, or a new teammate? (E18)

E18 carries one driver's pair classifier (C1-LR on same-lap differences) to his next season. It is the one experiment where a new car and a new teammate can be told apart. A row is one driver in one season:

| the driver's next season | rows | drivers | mean accuracy |
|---|---|---|---|
| moved to another team (new car, new teammate) | 25 | 17 | 0.739 |
| stayed, with a new teammate (same car line) | 31 | 20 | 0.605 |
| stayed, same teammate (control) | 66 | 26 | 0.884 |

Moved team − new teammate in the same team: +0.134 [+0.002, +0.276] (bootstrap over the 25 drivers in the two groups, each drawn with all his rows).

Per-rung numbers: `portability.csv`. Figure: F26.
