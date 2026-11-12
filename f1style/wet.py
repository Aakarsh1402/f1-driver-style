"""Lap weather, wet-clean laps and the condition label (PLAN P11.4, TODO T08).

Nothing here changes laps.csv.gz, the zone files or §3.3. The outputs are new files next to them, written by
scripts/02_weather.py: lap_weather.csv.gz, wet_laps.csv.gz, session_weather.csv, zone_features_wet.csv.gz and
X_zone_wet.npy.

Both labels are known while the lap is driven and neither uses the driver: the compound is in the timing data,
and the weather feed is the same for every car on track.
"""
import pickle

import numpy as np
import pandas as pd

from . import zones as zn
from .clean import clean_car, lap_flags
from .paths import RAW

WET = ("INTERMEDIATE", "WET")
# The feed sends about one sample a minute, so an 80 s qualifying lap may hold none. Such a lap takes the last
# sample before it, but only if that sample is at most this old: a feed that stops early must not freeze one
# stale reading over the rest of the session.
MAX_AGE_S = 180
WX = {"track_temp": "TrackTemp", "air_temp": "AirTemp", "humidity": "Humidity", "wind": "WindSpeed"}


def tyre_class(compound):
    """'wet' for inters and full wets, else 'slick'. A missing or UNKNOWN compound counts as slick, so those
    laps are judged as §3.3 judges them (735 laps, 4 of them in sessions with wet laps; decisions 12 Nov)."""
    return pd.Series(np.where(pd.Series(compound).isin(WET).to_numpy(), "wet", "slick"), index=getattr(compound, "index", None))


def load_weather(sid):
    """The session's weather feed sorted by time (session seconds in column t), or None if it wasn't fetched."""
    p = RAW / f"{sid}_wx.pkl"
    if not p.exists():
        return None
    w = pickle.load(open(p, "rb"))["weather"]
    if w is None or len(w) == 0:
        return None
    w = w.assign(t=w.Time.dt.total_seconds()).sort_values("t")
    return w.reset_index(drop=True)


def lap_weather(laps, max_age=MAX_AGE_S):
    """One row per lap of `laps` (same order): rain (any Rainfall sample in [t_start, t_end]), the mean track and
    air temperature, humidity and wind speed over the same samples, and wx_age_s (0 if a sample falls inside the
    lap, else how long before t_start the last earlier sample came). NaN if the session has no weather, or the
    last earlier sample is older than max_age."""
    out = pd.DataFrame(np.nan, index=laps.index, columns=["rain", *WX, "wx_age_s"])
    for sid, d in laps.groupby("session_id", sort=False):
        w = load_weather(sid)
        if w is None:
            continue
        t = w.t.to_numpy(); t0 = d.t_start.to_numpy(); t1 = d.t_end.to_numpy()
        i0 = np.searchsorted(t, t0, "left"); i1 = np.searchsorted(t, t1, "right")
        inside = i1 > i0
        lo = np.where(inside, i0, i0 - 1); hi = np.where(inside, i1, i0)      # samples [lo, hi)
        age = np.where(inside, 0.0, t0 - t[np.maximum(lo, 0)])
        ok = (lo >= 0) & (age <= max_age)
        lo, hi = np.maximum(lo, 0), np.maximum(hi, 1)
        def window_mean(col):
            c = np.concatenate([[0.0], np.cumsum(w[col].to_numpy(float))])
            return np.where(ok, (c[hi] - c[lo]) / (hi - lo), np.nan)
        out.loc[d.index, "rain"] = np.where(ok, window_mean("Rainfall") > 0, np.nan)
        for k, col in WX.items():
            out.loc[d.index, k] = window_mean(col)
        out.loc[d.index, "wx_age_s"] = np.where(ok, age, np.nan)
    return out


def wet_flags(laps):
    """§3.3's lap flags re-derived from each session's raw pkl laps, plus slow_wet: the same 107% (R, S) or 103%
    (Q) rule, with `best` taken per tyre class within the session (P11.4). One row per lap of `laps`, same order.

    A drying race's best lap is on slicks, so §3.3's single `best` drops nearly every wet lap as slow. A class's
    best is never faster than the session's best, so every clean lap stays wet-clean."""
    rows = []
    for sid, d in laps.groupby("session_id", sort=False):
        meta = pickle.load(open(RAW / f"{sid}.pkl", "rb")); ses = meta["session"]
        L, f = lap_flags(meta["laps"], ses)
        keep = L.LapNumber.notna()
        L, f = L[keep], f[keep].copy()
        cls = tyre_class(L.Compound)
        good = ~f[["pit", "status", "first", "inaccurate", "deleted"]].any(axis=1)
        best = L.lap_time_s.where(good).groupby(cls).transform("min")
        f["slow_wet"] = ~(L.lap_time_s < (1.07 if ses in ("R", "S") else 1.03) * best)
        f["tyre_class"] = cls
        f["lap_uid"] = [f"{sid}_{drv}_{int(n):03d}" for drv, n in zip(L.Driver, L.LapNumber)]
        rows.append(f[f.lap_uid.isin(set(d.lap_uid))])
    f = pd.concat(rows, ignore_index=True).set_index("lap_uid")
    return f.loc[laps.lap_uid.to_numpy()].set_index(laps.index)


def wet_laps(laps, flags):
    """wet_laps.csv.gz: lap_uid, wet_clean, condition, tyre_class, push_k_wet.

    wet_clean = a relaxed lap (every row of the lap table) without the inaccurate, deleted or slow_wet flag.
    The length check (§3.3 step 5) is left as built: its median comes from the clean laps, and a wet lap is
    as long as a dry one. condition: 'wet' on inters or wets, else 'dry'. A slick lap in the rain stays 'dry'
    for routing, because the car is on dry tyres. push_k_wet: the lap's chronological rank among the driver's
    wet-clean laps in the session (the same-lap key for wet Q laps), NaN for the others."""
    out = pd.DataFrame(dict(lap_uid=laps.lap_uid,
                            wet_clean=~(flags.inaccurate | flags.deleted | flags.slow_wet),
                            condition=np.where(laps.compound.isin(WET), "wet", "dry"),
                            tyre_class=flags.tyre_class), index=laps.index)
    wc = out.wet_clean
    out["push_k_wet"] = laps[wc].groupby(["session_id", "driver"]).t_end.rank(method="first")
    return out


def session_weather(laps, lw):
    """Per session: the median track temperature over the samples inside its laps' span, and whether it rained.
    Label-free, so T10 may cut it into strata."""
    rows = []
    for sid, d in laps.groupby("session_id", sort=False):
        w = load_weather(sid)
        if w is None:
            rows.append(dict(session_id=sid)); continue
        s = w[(w.t >= d.t_start.min()) & (w.t <= d.t_end.max())]
        rows.append(dict(session_id=sid, track_temp_median=s.TrackTemp.median(), air_temp_median=s.AirTemp.median(),
                         rain_share=s.Rainfall.mean(), wx_samples=len(s), wx_end_gap_s=d.t_end.max() - w.t.max(),
                         laps_no_wx=int(lw.loc[d.index, "track_temp"].isna().sum())))
    return pd.DataFrame(rows)


def zone_features_for(laps, zones):
    """Zone windows and F-zone features (B4b) for the given laps, on each session's existing zones (zones.csv).
    The same code as zones.build_zones, without rewriting any of its files. Returns (features DataFrame with
    lap_uid and zone_idx, float16 windows (n, 100, 5)) in the same row order."""
    rows, W = [], []
    zr_of = {sid: g.sort_values("zone_idx").zone_rel.to_numpy() for sid, g in zones.groupby("session_id")}
    for sid, d in laps.groupby("session_id", sort=False):
        zr = zr_of[sid]; raw = np.load(RAW / f"{sid}.npz")
        for num, gl in d.groupby("driver_number"):
            car = clean_car(raw[f"car_{num}"]); cum = zn.session_distance(car)
            for lap in gl.itertuples():
                w = zn.zone_windows(car, cum, lap.t_start, lap.length_m, zr)
                for k in range(len(zr)):
                    f = zn.zone_features(w[k])
                    if f is not None:
                        rows.append(dict(lap_uid=lap.lap_uid, zone_idx=k, **f)); W.append(w[k])
    feats = pd.DataFrame(rows, columns=["lap_uid", "zone_idx", *zn.ZF])
    return feats, (np.stack(W).astype(np.float16) if W else np.zeros((0, len(zn.OFF), 5), np.float16))
