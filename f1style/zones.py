"""Braking zones, zone windows from continuous telemetry and per-zone features (PLAN P2.3, B4, B4b)."""
import json
import pickle
import time

import numpy as np
import pandas as pd
from scipy.signal import find_peaks

from .clean import N, clean_car
from .laps import load_laps, load_session_means
from .paths import RAW

OFF = np.arange(-300, 200, 5.0)                       # 100 points, 5 m apart, around the zone position
APEX = slice(50, 71)                                  # -50 m to +50 m: where this zone's apex can be
ZF =["brake_onset_m", "brake_len_s", "decel_mean", "decel_peak", "v_apex", "thr_on_m", "thr_full_m",
      "coast_m", "downshift_rpm", "gear_min"]


def braking_zones(mean_speed):                       # (1024,) speed channel of the session mean trace
    v3 = np.concatenate([mean_speed] * 3)            # periodic lap: a minimum near the line must still be found
    pk, _ = find_peaks(-v3, prominence=15, distance=15)
    return np.sort(pk[(pk >= N) & (pk < 2 * N)] - N)  # grid indices; zone_rel = (idx + 0.5) / N


def session_distance(car):
    """Cumulative distance (m) over a driver's whole session, so a window may cross the start/finish line."""
    t, v = car[:, 0], car[:, 1]
    return np.concatenate([[0], np.cumsum(0.5 * (v[1:] + v[:-1]) / 3.6 * np.diff(t))])


def zone_windows(car, cum, t_start, length_m, zone_rel):
    """(n_zones, 100, 5) windows [speed, throttle, brake, gear, rpm] of one lap; NaN if outside the data."""
    d0 = np.interp(t_start, car[:, 0], cum)
    out = np.full((len(zone_rel), len(OFF), 5), np.nan)
    for k, zr in enumerate(zone_rel):
        d = d0 + zr * length_m + OFF
        if d[0] >= cum[0] and d[-1] <= cum[-1]:
            out[k] = np.column_stack([np.interp(d, cum, car[:, j]) for j in (1, 4, 5, 3, 2)])
    return out


def zone_features(w):
    """F-zone (Appendix C2) from one (100, 5) window, relative to the lap's own apex (speed minimum).

    The apex is searched within +-50 m of the zone, not the whole window: B4b's whole-window search found the
    next, slower corner when two zones are < ~200 m apart (26% of the full data's windows; decisions.md 26 Oct)."""
    v, thr, brk, gear, rpm = w.T
    if np.isnan(v).any():
        return None
    ia = APEX.start + int(np.argmin(v[APEX])); on = brk > 0.5; ms = v / 3.6
    acc = ms * np.gradient(ms, 5.0)                   # a = v dv/ds, m/s^2
    b = np.flatnonzero(on[:ia + 1])                   # braking points up to the apex
    if len(b):
        s0 = b[-1]
        while s0 > 0 and on[s0 - 1]:
            s0 -= 1                                   # back to the start of the last braking run
        onset = (ia - s0) * 5.0
    else:
        onset = np.nan                                # lift-only corner
    after = np.arange(len(v)) > ia
    def dist_after_apex(cond):
        k = np.flatnonzero(cond & after)
        return (k[0] - ia) * 5.0 if len(k) else np.nan
    g = np.round(gear); dn = np.flatnonzero(np.diff(g) < 0) + 1
    return dict(brake_onset_m=onset, brake_len_s=np.sum(5.0 / np.maximum(ms[on], 1.0)),
                decel_mean=-acc[on].mean() if on.any() else np.nan,
                decel_peak=-acc[on].min() if on.any() else np.nan, v_apex=v[ia],
                thr_on_m=dist_after_apex(thr >= 20), thr_full_m=dist_after_apex(thr >= 95),
                coast_m=5.0 * np.sum((thr[:ia] <= 10) & ~on[:ia]),
                downshift_rpm=rpm[dn].mean() if len(dn) else np.nan, gear_min=g.min())


def nearest_corner(corners, pos_m, length_m):
    """Number of the circuit-metadata corner nearest to each zone position (m from the line); NaN without metadata."""
    if corners is None or len(corners) == 0:
        return np.full(len(pos_m), np.nan)
    d = np.abs(pos_m[:, None] - corners.Distance.to_numpy()[None])
    d = np.minimum(d, length_m - d)                   # the lap is a loop
    return corners.Number.to_numpy()[d.argmin(1)].astype(float)


def build_zones(out, log=print):
    """Zones per session and windows + features per clean lap, from the lap table in `out` (P2.3).

    Writes zones.csv, X_zone.npy (float16 (n_windows, 100, 5)), zone_index.csv.gz (window row -> lap_uid,
    zone_idx), zone_features.csv.gz (the same rows + the 10 F-zone features), adds the zf_* columns (NaN-mean
    over the lap's zones) to laps.csv.gz and a "zones" entry to BUILD_INFO.json."""
    t0 = time.time()
    laps = load_laps(out)
    laps = laps[[c for c in laps.columns if not c.startswith("zf_")]]     # a rebuild replaces them
    means = load_session_means(out)
    zones, feats, Ws, cross = [], [], [], 0
    clean = laps[laps.clean]
    for n, (sid, d) in enumerate(clean.groupby("session_id", sort=False), 1):
        z = braking_zones(means[sid][:, 0]); zr = (z + 0.5) / N
        meta = pickle.load(open(RAW / f"{sid}.pkl", "rb")); raw = np.load(RAW / f"{sid}.npz")
        med = d.length_m.median()
        zones.append(pd.DataFrame(dict(session_id=sid, zone_idx=np.arange(len(z)), zone_rel=zr,
                                       apex_speed_kmh=means[sid][z, 0],
                                       corner_number=nearest_corner(meta.get("corners"), zr * med, med))))
        rows, W = [], []
        for num, gl in d.groupby("driver_number"):
            car = clean_car(raw[f"car_{num}"]); cum = session_distance(car)
            for lap in gl.itertuples():
                w = zone_windows(car, cum, lap.t_start, lap.length_m, zr)
                for k in range(len(zr)):
                    f = zone_features(w[k])
                    if f is None:
                        continue
                    rows.append(dict(lap_uid=lap.lap_uid, zone_idx=k, **f)); W.append(w[k])
                    cross += zr[k] * lap.length_m + OFF[0] < 0 or zr[k] * lap.length_m + OFF[-1] > lap.length_m
        if rows:
            feats.append(pd.DataFrame(rows)); Ws.append(np.stack(W).astype(np.float16))
        if n % 25 == 0:
            log(f"{n}/{clean.session_id.nunique()} sessions, {sum(map(len, Ws))} windows, {time.time() - t0:.0f} s")
    zones = pd.concat(zones, ignore_index=True); feats = pd.concat(feats, ignore_index=True)
    X = np.lib.format.open_memmap(out / "X_zone.npy", mode="w+", dtype=np.float16, shape=(len(feats), len(OFF), 5))
    i = 0
    while Ws:
        x = Ws.pop(0); X[i:i + len(x)] = x; i += len(x)
    X.flush(); del X
    zones.to_csv(out / "zones.csv", index=False)
    feats[["lap_uid", "zone_idx"]].to_csv(out / "zone_index.csv.gz", index=False)
    feats.to_csv(out / "zone_features.csv.gz", index=False)
    agg = feats.groupby("lap_uid")[ZF].mean().add_prefix("zf_")      # pandas' mean skips NaN
    laps = laps.join(agg, on="lap_uid")
    laps.to_csv(out / "laps.csv.gz", index=False)
    info = dict(sessions=len(zones.session_id.unique()), zones=len(zones), windows=len(feats),
                cross_share=round(cross / len(feats), 4), laps_with_zf=int(laps.zf_v_apex.notna().sum()),
                date=time.strftime("%Y-%m-%d %H:%M:%S"), seconds=round(time.time() - t0, 1))
    bi = json.loads((out / "BUILD_INFO.json").read_text()); bi["zones"] = info
    (out / "BUILD_INFO.json").write_text(json.dumps(bi, indent=1) + "\n")
    return zones, feats, info


def load_zones(out):
    return pd.read_csv(out / "zones.csv")


def load_zone_features(out):
    return pd.read_csv(out / "zone_features.csv.gz", float_precision="round_trip")


def load_X_zone(out, mmap=True):
    return np.load(out / "X_zone.npy", mmap_mode="r" if mmap else None)
