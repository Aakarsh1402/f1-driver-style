# E30 case study: São Paulo Grand Prix 2024, LAW and TSU (T23)

The race was picked by a rule fixed before any model was looked at: the race where a teammate pair has the most wet-clean laps (the smaller of the two drivers' counts, ties by the pair's total). The first five:

| race | pair | wet-clean laps (smaller count) | both drivers |
|---|---|---|---|
| São Paulo Grand Prix 2024 | LAW / TSU | 41 | 83 |
| São Paulo Grand Prix 2024 | PER / VER | 41 | 83 |
| São Paulo Grand Prix 2024 | HAM / RUS | 40 | 85 |
| São Paulo Grand Prix 2024 | NOR / PIA | 40 | 83 |
| São Paulo Grand Prix 2024 | GAS / OCO | 40 | 81 |

## 1. Position and 2. pace

| driver | first lap | last lap | wet-clean laps |
|---|---|---|---|
| LAW | P6 | P9 | 41 |
| TSU | P3 | P8 | 42 |

On the 41 laps both drove wet-clean, TSU was faster on 80% of them; median gap 0.222 s a lap, mean 0.222 s.

## 3. Where the time came from

Time at each of the 1024 grid points from the speed trace (dt = ds / v), averaged over the same 41 laps for both. It adds up to 0.354 s a lap for TSU (the lap times say 0.222 s). The braking-zone windows cover 62% of the lap and hold +0.367 s of it; the rest of the lap holds -0.013 s.

| corner | apex speed (km/h) | TSU's gain (s a lap) |
|---|---|---|
| T1 | 89 | +0.257 |
| T9 | 88 | +0.046 |
| T8 | 73 | +0.036 |
| T4 | 120 | +0.034 |
| T7 | 162 | -0.027 |

## 4. Risk parts (E29)

| driver | laps | commitment C | corrections K | risk index |
|---|---|---|---|---|
| LAW | 41 | 0.549 | 0.122 | +0.494 |
| TSU | 42 | 0.550 | 0.000 | +0.177 |

## 5. E30's models on these laps

Single-lap balanced accuracy on this pair's wet-clean laps in this race (seed 0). The arms are E30's: `dry` never saw a wet lap in training, `pooled` saw both, `wet` saw wet laps only, `wet_ft` is `dry` fine-tuned on wet laps.

| model | arm | accuracy | laps scored |
|---|---|---|---|
| C1-LR | dry | 0.786 | 83 |
| C2 | dry | 0.774 | 83 |
| C2 | wet_ft | 0.774 | 83 |
| M1 | dry | 0.773 | 83 |
| M1 | pooled | 0.951 | 83 |
| M1 | wet | 0.793 | 83 |
| M1 | wet_ft | 0.707 | 83 |
