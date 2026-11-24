# 17 · Numbers to know

Everything is single-lap accuracy on race laps at unseen circuits unless it says otherwise. 0.5 = coin flip.
Learn the **bold** ones by heart; for the rest, know the rough size.

## The data
| | |
|---|---|
| sessions | 370 in 2018–25 (369 loaded, 367 with usable laps); 2026: 46 |
| laps | 181,865 relaxed; **151,100 clean** (132,403 R, 11,563 Q, 7,134 S) |
| pair-seasons | **95**; scored: **86** race (126,343 laps), 73 qualifying (10,896 laps) |
| circuits | 32 (31 fold groups), **5 folds** |
| lap representation | **5 channels × 1024 points** (~5 m apart); model input 10 channels |
| braking zones | ~8.2 per race; windows −300 m to +195 m; 1,218,274 windows |
| telemetry rate | ~4 Hz (every ~240 ms); brake on/off only |
| wet-clean laps | 5,737 |

## Part 1: can you tell teammates apart?
| | |
|---|---|
| lap time only | **0.520** (F1 0.501); pace3 0.540; fuel/tyre-corrected 0.538 |
| lap-time noise vs gap | within-race SD **0.89 s**; half of teammate gaps **0.06–0.28 s** |
| C1-LR, 12 features | **0.872** (pairs 0.944) |
| best classical (LR + corners) | **0.884** |
| CNN | **0.932 ± 0.002** (0.930/0.933/0.933); pairs **0.987**; Q 0.863 |
| GRU | **0.940** (3 seeds); LSTM 0.935 / 0.939 |
| triplet | **0.947** (1 seed) |
| Transformer | 0.899 capped / **0.912** every lap; Inception 0.915 |
| 3 laps pooled | CNN 0.946, GRU 0.961; 10 laps CNN 0.954 (shuffled 0.996) |
| all-driver CNN | 0.874 top-1; **46.4%** of errors to teammate vs **4.9%** |
| team-ID CNN | **0.946** vs 0.100 chance |

## Part 2: is it the driver? (C1-LR / CNN)
| | |
|---|---|
| clean air | 0.870 / 0.931 |
| race → qualifying | 0.787 / **0.863** |
| matched tyres | 0.871 / **0.933** |
| pedals only | 0.787 / **0.851** |
| gear + RPM only | 0.789 / **0.923** |
| no centring | 0.816 / 0.879 |
| + pace | 0.876 / 0.937 |
| CNN speed only / gear only / speed+gear | 0.709 / **0.822** / **0.888** |
| sensor artefacts only (LR) | **0.601** |
| throttle clipped at 100 | **0.935** |
| seat placebo | real **0.825** vs placebo **0.585**; gap +0.283, **6 of 6** (p = 0.031) |
| zone share (each point once) | lap **64.8%**, input deviation **79.0%**, attribution **94.4%** (+15.4) |
| single corner | median **0.716**; readable cells with \|t\| > 3: 27% |
| agreement E22 | median ρ **+0.184**, positive 900 of 1,396 |
| example sentence | LEC brakes **15.2 ± 4.3 m** later than SAI, T10 Montréal 2023 |

## Part 3: how portable?
| | |
|---|---|
| next season (E19) | 0.806 vs 0.854 → **87%** |
| later seasons (E16) | CNN **0.871** vs 0.953 → **82%**; C2 0.751 vs 0.826 |
| first-time pairing (E17) | CNN **0.750** (11 pairings), car-agnostic **0.658 (p = 0.001)**, team-centred 0.779; seen 0.957 → **62%** |
| E18 | same teammate 0.884, **moved team 0.739**, **new teammate 0.605**; gap +0.134 [+0.002, +0.276] |
| 2026 (E25) | continuing pairs **0.746** vs 0.974 → **58%**; car-agnostic 0.683 (p = 0.004) |
| within-season (E34) | CNN 2026 **0.886**, 2020 0.873, 2025 0.974; LR 2026 0.765 vs 2020 0.825 (1.1 SE) |
| clipping | races 5.1×, qualifying 9.5× more in 2026; alone **0.502** |
| drift (E27) | within season **+0.026** (63 of 81); a year later 92.5% kept |
| rain (E30) | routing **+0.005** [−0.004, +0.013]; wet − dry **−1.0** [−3.3, +0.9]; wet-only 0.787; fine-tuned 0.915 |
| temperature (E31) | +0.000 against its control |

## Part 4: which approach?
| | |
|---|---|
| GRU − CNN | +0.008 [−0.003, +0.019]: **level** |
| triplet − CNN | +0.015 [+0.006, +0.023]: above |
| Transformer − CNN | −0.020 [−0.030, −0.011]: below |
| seed noise floor | **0.005** |
| learning curve at 10 laps | CNN **0.844** vs C2 0.781 (never cross) |
| pretraining | fine-tuned **0.915**, probe **0.690** vs 0.932 |
| DTW | 0.612 → 0.561 at ±250 m |
| cost (5 folds) | CNN **48 min**, 140,064 params, 0.19 ms/lap; GRU 87 min; Transformer 230 min; C2 ~15 s |
| scorecard | **14 met, 5 not met** |
| convergence | 13/23, 15/23, 10/23 (p ≥ 0.21) |
| risk validation | AUC 0.307 (Q), 0.497 at pace: failed |
