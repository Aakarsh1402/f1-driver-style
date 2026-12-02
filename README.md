# Telling F1 Teammates Apart from One Lap of Telemetry

SMAI (Monsoon 2026) course project · Aakarsh Mishra · Neel Rajesh

Two teammates drive the same car, for the same team, at the same circuits, on the same day. If a model
can still tell from one lap of telemetry which of the two drove it, the difference has to come from the
driver, not the car. We test this on FastF1 telemetry from 2018 to 2026 (367 sessions, 151,100 clean
laps, 86 scored teammate pair-seasons). Classical models on hand-made features and deep models on the
raw traces share the same splits and one evaluator, and every model is scored on **circuits it never saw
in training**.

## Main results

| Model (single lap, unseen circuits) | Accuracy | Notes |
|---|---|---|
| Lap time only | 52.0% | about chance: pace doesn't separate teammates |
| Logistic regression, 12 style features | 87.2% | |
| Patch Transformer | 91.2% | 634k weights, 3.8 h to train |
| **1D CNN** | **93.2%** | 3 seeds; 140k weights, 48 min for 5 folds, 0.19 ms per lap |
| Bidirectional GRU | 94.0% | 3 seeds; level with the CNN (+0.8 [−0.3, +1.9]) |
| Triplet embedding + prototypes | 94.7% | best single number (one seed) |

Balanced accuracy, with 95% intervals from a bootstrap over circuits and a permutation test within
team-sessions (every model p ≤ 0.001). On same-lap pairs the CNN reaches 98.7%.

**Is it really the driver?**
- An all-driver model mostly learns the car: 46% of its mistakes go to the teammate, where chance is 5%.
  That's why every main test is teammate against teammate.
- **Seat placebo:** a new driver in the same seat is told apart 82.5% of the time, but the same driver
  before and after only 58.5% (6 of 6 team-years, p = 0.031).
- **Sensor quirks:** five features that describe only how each car's sensors read reach 60.1%.
- **Where style lives:** braking zones cover 65% of the lap but get 94% of the CNN's attribution.

**How far it carries** (share of the advantage over chance that is kept): 87% in the next season, 82% in
later seasons, 62% with a new teammate, 58% in the 2026 cars.

**Negative results we report:** routing laps to wet or dry models (+0.5 [−0.4, +1.3]), self-supervised
pretraining, DTW nearest neighbour, a per-lap risk index, and teammate convergence all failed to help or
to show an effect.

## Repository layout

| Path | What it holds |
|---|---|
| `f1style/` | The library: download, cleaning, the 1024-point distance grid, features, braking zones, splits, models, training, the evaluator, attribution |
| `scripts/` | Numbered pipeline scripts, one per stage or experiment |
| `splits/` | The frozen circuit folds and transfer splits |
| `results/` | `summary.csv` (every reported number), result tables, figures and per-lap predictions |
| `report/slides/` | The final presentation: open `deck.html` in a browser, or see `final.pdf` |
| `notebooks/` | Data-quality checks and the final figures |
| `tests/` | Checks run before every push |

## How to reproduce

```bash
pip install -r requirements.txt
export F1STYLE_DATA=$PWD/data

python scripts/00_manifest.py                 # session list and circuit folds
python scripts/01_download.py --machine A B   # FastF1 download, rate-limited to 350 calls/hour
python scripts/02_build_dataset.py && python scripts/02_build_dataset.py --zones
python scripts/03_make_splits.py
python scripts/10_classical.py --exp E01 E02 E05 E06 E07
python scripts/20_supervised.py --model cnn --exp E03 --folds 0-4 --seed 0
python scripts/60_tables.py                   # result tables from results/summary.csv
```

The other experiments follow the same pattern (`30_ssl.py`, `31_metric.py`, `40_q3.py`,
`50_attribution.py`, `70_questions.py`, `72_wet.py` to `81_tyres.py`). Every script accepts `--quick`
(a smoke test under two minutes). The full download took about 13 hours and everything ran on two
laptop CPUs.

**Data access:** since October 2026 FastF1 (3.9+) needs an F1TV Access account to download timing data.
Run `python -m fastf1 auth f1tv --authenticate` once before downloading. No data, credentials or model
checkpoints are stored in this repository.

## AI tool usage

We used Claude Code (an AI coding assistant) for implementation support, under fixed rules: frozen
splits and metrics, every number from one evaluator, pilot runs before full runs, no tuning on test
circuits, and faithful reporting of negative results. The research questions, design decisions and
interpretation are ours, and we can explain every part of the code.
