"""Data QA (E21's open item, decisions 12 Nov): are some drivers' 1024-point grids shifted along the lap?

For every clean lap, the circular shift (in grid points) that best lines its speed trace up with the median
trace of its session, by cross-correlation. Per driver-session it reports the shift of the driver's mean trace,
the spread of the per-lap shifts (a clock that drifts during the race shows up there), and the correlation
before and after the shift. Nothing is changed; this only measures.

    python scripts/02_grid_check.py [--subset pilot]  -> results/[pilot/]tables/grid_shift.csv, grid_shift.md
    python scripts/02_grid_check.py --quick           -> runs/quick/ (the 3-session build, smoke test)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp                                               # noqa: E402
from f1style.paths import RUNS, proc, results                                # noqa: E402

LAG_PTS, R_MIN, SD_PTS = 8, 0.95, 8          # flag: |shift| > 8 points (~35 m), r < 0.95, or per-lap spread > 8


def best_shift(v, ref):
    """Circular shift of each row of v (n, 1024) that best matches ref (1024,), in [-512, 511] points."""
    a = v - v.mean(1, keepdims=True); b = ref - ref.mean()
    cc = np.real(np.fft.ifft(np.fft.fft(a, axis=1) * np.conj(np.fft.fft(b))[None], axis=1))
    lag = cc.argmax(1)
    return np.where(lag > 511, lag - 1024, lag)


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1])


ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"], default=None)
ap.add_argument("--quick", action="store_true")
args = ap.parse_args()
sub = "quick" if args.quick else args.subset
L = lp.load_laps(proc(sub)); X = lp.load_X(proc(sub))
rows = []
for sid, d in L[L.clean].groupby("session_id", sort=False):
    idx = d.index.to_numpy()
    v = np.asarray(X[idx.min():idx.max() + 1, :, 0])[idx - idx.min()].astype(np.float32)   # speed channel
    med = np.median(v, 0); per_lap = best_shift(v, med); m_per = d.length_m.median() / 1024
    for drv, ii in d.groupby("driver").indices.items():
        m = v[ii].mean(0); lag = int(best_shift(m[None], med)[0])
        rows.append(dict(session_id=sid, driver=drv, laps=len(ii), shift_pts=lag, shift_m=round(lag * m_per, 1),
                         lap_shift_sd=round(float(per_lap[ii].std()), 1), r_raw=round(corr(m, med), 4),
                         r_shifted=round(corr(np.roll(m, -lag), med), 4)))
r = pd.DataFrame(rows)
r["flag"] = (r.shift_pts.abs() > LAG_PTS) | (r.r_shifted < R_MIN) | (r.lap_shift_sd > SD_PTS)
out = RUNS / "quick" if args.quick else results(sub) / "tables"           # --quick output is thrown away
out.mkdir(parents=True, exist_ok=True)
r.to_csv(out / "grid_shift.csv", index=False)
bad = r[r.flag]
by = bad.groupby("session_id").agg(drivers=("driver", "size"), names=("driver", " ".join),
                                   median_shift_pts=("shift_pts", "median"), max_lap_sd=("lap_shift_sd", "max"),
                                   median_r_shifted=("r_shifted", "median"), clean_laps=("laps", "sum"))
by = by.join(L[L.clean].groupby("session_id").size().rename("session_clean_laps")).sort_values("drivers", ascending=False)
lines = ["# Grid alignment check", "",
         f"{len(r)} driver-sessions. Flagged when the driver's mean speed trace is shifted by more than {LAG_PTS} grid "
         f"points against the session median, its correlation after the shift is below {R_MIN}, or the per-lap "
         f"shifts spread by more than {SD_PTS} points (sd). {len(bad)} driver-sessions in {len(by)} sessions, "
         f"{int(bad.laps.sum())} clean laps ({bad.laps.sum() / L.clean.sum():.2%}).", "",
         "| session | drivers | who | median shift (pts) | max per-lap sd | median r after shift | their clean laps | session clean laps |",
         "|---|---|---|---|---|---|---|---|"]
lines += [f"| {s} | {g.drivers} | {g.names} | {g.median_shift_pts:.0f} | {g.max_lap_sd:.1f} | {g.median_r_shifted:.3f} | "
          f"{g.clean_laps} | {g.session_clean_laps} |" for s, g in by.iterrows()]
(out / "grid_shift.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
print("\nr after shift over all driver-sessions:", r.r_shifted.describe().round(4).to_dict())
