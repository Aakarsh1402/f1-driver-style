"""Lap-level flags, channel cleaning and the line-aligned 1024-point grid (PLAN §3.3, B2, B3)."""
import numpy as np
import pandas as pd

N = 1024
GRID = (np.arange(N) + 0.5) / N                       # bin centres on relative distance


def gap_to_car_ahead(laps):
    """Seconds since the previous car (any car) crossed the line. A cheap traffic proxy."""
    t = laps["Time"].dt.total_seconds().to_numpy(); order = np.argsort(t)
    gap = np.full(len(t), np.nan); gap[order[1:]] = np.diff(t[order]); return gap


def lap_flags(laps, ses):
    """Lap-level columns plus one boolean column per check (True = fails it). Use f["first"], not f.first."""
    L = laps.copy()
    L["t_end"] = L["Time"].dt.total_seconds(); L["t_start"] = L["LapStartTime"].dt.total_seconds()
    L["lap_time_s"] = L["LapTime"].dt.total_seconds(); L["gap_end"] = gap_to_car_ahead(L)
    L = L.sort_values(["Driver", "LapNumber"]); L["gap_start"] = L.groupby("Driver")["gap_end"].shift(1)
    f = pd.DataFrame(index=L.index)
    f["pit"] = L["PitInTime"].notna() | L["PitOutTime"].notna()
    f["status"] = L["TrackStatus"].astype(str) != "1"
    f["first"] = (L["LapNumber"] <= 1) | L["lap_time_s"].isna()
    f["inaccurate"] = ~L["IsAccurate"].eq(True)
    f["deleted"] = L["Deleted"].eq(True) if "Deleted" in L else False
    best = L.loc[~f[["pit", "status", "first", "inaccurate", "deleted"]].any(axis=1), "lap_time_s"].min()
    f["slow"] = ~(L["lap_time_s"] < (1.07 if ses in ("R", "S") else 1.03) * best)
    return L, f


def clean_car(car):
    """Fix the feed's error codes once per driver: throttle 104 -> interpolated, gear outside 0..8 -> held."""
    c = car.astype(np.float64)
    thr = np.where(c[:, 4] > 100, np.nan, c[:, 4])
    c[:, 4] = pd.Series(thr).interpolate(limit_direction="both").to_numpy()
    gear = np.where((c[:, 3] < 0) | (c[:, 3] > 8), np.nan, c[:, 3])
    c[:, 3] = pd.Series(gear).ffill().bfill().to_numpy()
    return c


def lap_channels(car, t0, t1):
    """car: one driver's cleaned (n, 7) array; t0, t1: the lap's line crossings (session seconds).
    Returns (grid (1024, 5) = speed, throttle, brake, gear, rpm; length_m; inner rows) or None."""
    i0 = np.searchsorted(car[:, 0], t0) - 1; i1 = np.searchsorted(car[:, 0], t1, side="right") + 1
    if i0 < 0 or i1 > len(car):
        return None                                   # no sample before the start or after the end
    c = car[i0:i1]; inner = c[(c[:, 0] > t0) & (c[:, 0] < t1)]
    if len(inner) < 50 or np.diff(c[:, 0]).max() > 2:
        return None
    tt = np.concatenate([[t0], inner[:, 0], [t1]])    # add samples at exactly the two line crossings
    ch = [np.interp(tt, c[:, 0], c[:, j]) for j in (1, 4, 5, 3, 2)]
    ch[3] = np.round(ch[3])                           # gear stays an integer at the crossings
    dist = np.concatenate([[0], np.cumsum(0.5 * (ch[0][1:] + ch[0][:-1]) / 3.6 * np.diff(tt))])  # trapezoid, m
    rel = dist / dist[-1]
    return np.column_stack([np.interp(GRID, rel, x) for x in ch]), dist[-1], inner
