# 07 · Numbers to know

Single-lap accuracy on race laps at circuits the model never saw, unless it says otherwise. 50% = coin flip.
**Bold** = learn by heart.

## Data
| | |
|---|---|
| sessions | **370** (2018–25; races, qualifying, sprints) |
| clean laps | **151,100** |
| teammate pairs × season | **95** (86 scored on race laps) |
| test laps | **126,343** race laps |
| lap shape | **5 traces × 1024 points** (~5 m apart) |
| telemetry | ~4 samples a second; brake on/off only |
| folds | **5**, of whole circuits (31 circuit groups) |

## The headline
| | |
|---|---|
| lap time only | **52.0%** (F1 **50.1%**); corrected for fuel and tyres 53.8% |
| logistic regression, 12 numbers | **87.2%** (same-lap pairs 94.4%); + corner features 88.4% |
| CNN | **93.2%** (3 seeds: 93.0, 93.3, 93.3); same-lap pairs **98.7%**; qualifying 86.3% |
| GRU | **94.0%** (3 seeds) |
| best model (triplet embedding) | **94.7%** (one run) |
| Transformer | 91.2% (89.9% capped) |
| GRU − CNN | +0.8 points [−0.3, +1.9]: **level** |

## The trap
| | |
|---|---|
| CNN naming the driver among all | **87.4%**; **46.4%** of errors are the teammate vs **4.9%** by chance |
| CNN naming the team | **94.6%** vs 10% chance |

## Lap time
| | |
|---|---|
| lap-time spread within a race | **0.89 s** |
| half of teammate gaps | **0.06–0.28 s** per lap |
| pairs where lap time reaches 60% | 3 of 86 |
| TSU–VER 2025 (1.0 s gap) | **66%** single, **92%** same-lap pairs |
| VER–HAD 2026 (0.83 s gap) | 65% |
| lap-time accuracy vs pace gap | ρ = +0.71 (CNN: −0.21) |

## Laps pooled (one race, in a row)
| | 1 | 3 | 10 |
|---|---|---|---|
| GRU | 94.3% | **96.1%** | 97.0% |
| CNN | 93.0% | **94.6%** | 95.4% |
| lap time | 52.0% | 52.1% | 52.1% |

Independent votes would give 99.98% at 10 laps; shuffled across races 99.6%.

## Since the mid-eval, one number each (for the new slide)
| | |
|---|---|
| RNN | GRU 94.0%, level with the CNN |
| F1 | lap time 50.1%; telemetry models unchanged |
| weather routing | +0.5 points [−0.4, +1.3]: nothing; wet vs dry −1.0 points |
| Transformer on every lap | 91.2% |
