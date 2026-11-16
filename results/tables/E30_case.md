# E30 case study: Turkish Grand Prix 2021, PER and VER (T23)

The race was picked by a rule fixed before any model was looked at: the race where a teammate pair has the most wet-clean laps (the smaller of the two drivers' counts, ties by the pair's total). The first five:

| race | pair | wet-clean laps (smaller count) | both drivers |
|---|---|---|---|
| Turkish Grand Prix 2021 | PER / VER | 50 | 101 |
| Turkish Grand Prix 2021 | LEC / SAI | 50 | 100 |
| Turkish Grand Prix 2021 | BOT / HAM | 49 | 101 |
| Turkish Grand Prix 2021 | STR / VET | 45 | 94 |
| Turkish Grand Prix 2021 | GAS / TSU | 43 | 93 |

## 1. Position and 2. pace

| driver | first lap | last lap | wet-clean laps |
|---|---|---|---|
| PER | P4 | P3 | 50 |
| VER | P2 | P2 | 51 |

On the 49 laps both drove wet-clean, VER was faster on 67% of them; median gap 0.343 s a lap, mean 0.194 s.

## 3. Where the time came from

Time at each of the 1024 grid points from the speed trace (dt = ds / v), averaged over the same 49 laps for both. It adds up to 0.220 s a lap for VER (the lap times say 0.194 s). The braking-zone windows cover 63% of the lap and hold +0.228 s of it; the rest of the lap holds -0.008 s.

| corner | apex speed (km/h) | VER's gain (s a lap) |
|---|---|---|
| T14 | 84 | +0.151 |
| T7 | 117 | +0.092 |
| T4 | 96 | -0.081 |
| T8 | 230 | -0.080 |
| T9 | 112 | +0.078 |

## 4. Risk parts (E29)

| driver | laps | commitment C | corrections K | risk index |
|---|---|---|---|---|
| PER | 50 | 0.490 | 0.000 | -0.166 |
| VER | 51 | 0.525 | 0.000 | +0.057 |

## 5. E30's models on these laps

Single-lap balanced accuracy on this pair's wet-clean laps in this race (seed 0). The arms are E30's: `dry` never saw a wet lap in training, `pooled` saw both, `wet` saw wet laps only, `wet_ft` is `dry` fine-tuned on wet laps.

| model | arm | accuracy | laps scored |
|---|---|---|---|
| C1-LR | dry | 0.930 | 101 |
| C2 | dry | 0.790 | 101 |
| C2 | wet_ft | 0.801 | 101 |
| M1 | dry | 0.950 | 101 |
| M1 | pooled | 0.970 | 101 |
| M1 | wet | 0.459 | 101 |
| M1 | wet_ft | 0.665 | 101 |
