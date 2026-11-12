"""Consistency, commitment, corrections and a per-lap risk index (PLAN P11.2, TODO T18: E29).

Everything here is label-free: it describes each lap or driver-session against the field on the same day.
"""
import pickle
import re

import numpy as np
import pandas as pd

from .clean import clean_car
from .paths import RAW
from .zones import session_distance

CORNER = ["brake_onset_m", "v_apex", "thr_on_m"]
SIGN = {"brake_onset_m": -1.0, "v_apex": 1.0, "thr_on_m": -1.0}   # + = more committed: later braking, more apex
                                                                     # speed, earlier throttle
LIFT_HI, LIFT_LO, LIFT_LEN_M = 80, 50, 100      # a lift: >= 80% -> <= 50% -> >= 80% within 100 m, brake off
NEAR_M, TYPICAL = 25, 0.2                       # atypical: < 20% of the session's clean laps lift within 25 m
BIN_M = 5.0                                     # the session map of where lifts happen, in 5 m bins
TRACK_LIMITS = re.compile(r"CAR \d+ \((\w{3})\) TIME (?:(\d+):)?(\d+\.\d+) DELETED - TRACK LIMITS")


def stints(laps):
    """Stint number per lap within (session, driver), counting from 1: a new stint starts when the compound
    changes or tyre_life goes down."""
    L = laps.sort_values(["session_id", "driver", "lap"])
    g = L.groupby(["session_id", "driver"])
    new = (L.compound != g.compound.shift()) | (L.tyre_life < g.tyre_life.shift())
    return new.groupby([L.session_id, L.driver]).cumsum().reindex(laps.index)


def _mad_sd(r):
    return 1.4826 * float(np.median(np.abs(r - np.median(r))))


def lap_consistency(laps, min_laps=8):
    """sd_lap per (session_id, driver), R and S, on clean-air clean laps (>= min_laps): the robust SD (1.4826 x MAD)
    of the lap-time residuals after a linear fit on tyre_life within each stint, which removes fuel burn and tyre
    wear together. A stint too short for a slope (< 3 laps, or one tyre age) is centred on its mean."""
    L = laps[laps.clean & laps.clean_air & laps.ses.isin(["R", "S"])].copy()
    L["stint"] = stints(L)
    res = pd.Series(np.nan, index=L.index)
    for _, i in L.groupby(["session_id", "driver", "stint"]).indices.items():
        x, y = L.tyre_life.to_numpy(float)[i], L.lap_time_s.to_numpy(float)[i]
        if len(i) >= 3 and np.isfinite(x).all() and np.ptp(x) > 0:
            res.iloc[i] = y - np.polyval(np.polyfit(x, y, 1), x)
        else:
            res.iloc[i] = y - y.mean()
    out = res.groupby([L.session_id, L.driver]).agg(sd_lap=_mad_sd, n="size")
    return out[out.n >= min_laps]


def corner_consistency(laps, zf, min_laps=8):
    """sd_corner per (session_id, driver), R and S, on clean-air clean laps (>= min_laps): for each zone and each of
    brake onset, apex speed and throttle-on, the driver's SD across laps divided by that (session, zone)'s SD over
    every clean lap of the session; then the mean over the three and over the zones. Below 1 = steadier than the
    field's spread."""
    z = zf.join(laps.set_index("lap_uid")[["session_id", "driver", "ses", "clean_air"]], on="lap_uid")
    field = z.groupby(["session_id", "zone_idx"])[CORNER].std()
    z = z[z.ses.isin(["R", "S"]) & z.clean_air.astype(bool)]
    own = z.groupby(["session_id", "driver", "zone_idx"])[CORNER].std()
    ratio = own / field.reindex(own.index.droplevel("driver")).to_numpy()
    out = ratio.mean(axis=1).groupby(level=["session_id", "driver"]).mean().rename("sd_corner").to_frame()
    out["n"] = z.groupby(["session_id", "driver"]).lap_uid.nunique()
    return out[out.n >= min_laps]


def commitment(zf_score, zf_ref, laps):
    """C per lap of zf_score: for each of its zones, the percentile of late braking, apex speed and early throttle
    among the reference laps (the session's clean laps) of that session and zone, ties counting half; the mean over
    the three, then over the zones. 0.5 = the field's median lap."""
    sid = laps.set_index("lap_uid").session_id
    q = zf_score.assign(session_id=zf_score.lap_uid.map(sid)).reset_index(drop=True)
    ref = zf_ref.assign(session_id=zf_ref.lap_uid.map(sid))
    groups = ref.groupby(["session_id", "zone_idx"]).indices
    P = np.full((len(q), len(CORNER)), np.nan)
    for key, gi in q.groupby(["session_id", "zone_idx"]).indices.items():
        ri = groups.get(key)
        if ri is None:
            continue
        for j, f in enumerate(CORNER):
            v = np.sort(SIGN[f] * ref[f].to_numpy(float)[ri]); v = v[np.isfinite(v)]
            x = SIGN[f] * q[f].to_numpy(float)[gi]
            if len(v):
                p = (np.searchsorted(v, x, "left") + np.searchsorted(v, x, "right")) / (2 * len(v))
                P[gi, j] = np.where(np.isfinite(x), p, np.nan)
    with np.errstate(all="ignore"):
        per_zone = np.nanmean(P, axis=1)
    return pd.Series(per_zone).groupby(q.lap_uid).mean().rename("C")


def lifts(x, length_m):
    """Where one lap lifts, as fractions of the lap, from its 1024-point grid x (speed, throttle, brake, ...): the
    throttle falls from >= 80% to <= 50% and is back at >= 80% within 100 m, with the brake off all the way. That
    catches a snap or a moment, not lift-and-coast, which never comes back on the throttle before the braking."""
    thr, brk = x[:, 1], x[:, 2]
    hi = np.flatnonzero(thr >= LIFT_HI)
    if len(hi) < 2:
        return np.empty(0)
    a, b = hi[:-1], hi[1:]
    keep = (b - a > 1) & ((b - a) * length_m / len(x) <= LIFT_LEN_M)
    return np.array([(i + j) / 2 / len(x) for i, j in zip(a[keep], b[keep])
                     if thr[i + 1:j].min() <= LIFT_LO and brk[i:j + 1].max() < 0.5])


def corrections(laps, X, score_rows):
    """K for the rows score_rows of laps: the number of the lap's lifts that fewer than 20% of the session's clean
    laps make within 25 m of the same place, so the corners where everyone lifts don't count."""
    rows = np.union1d(np.asarray(score_rows), np.flatnonzero(laps.clean.to_numpy()))
    length = laps.length_m.to_numpy(); pos = {}
    for i in range(0, len(rows), 5000):
        r = rows[i:i + 5000]; x = X[r].astype(np.float32)
        for j, k in enumerate(r):
            pos[k] = lifts(x[j], length[k])
    K = pd.Series(np.nan, index=np.asarray(score_rows)); want = set(np.asarray(score_rows).tolist())
    clean = laps.clean.to_numpy(); w = int(NEAR_M / BIN_M)
    for _, r in laps.groupby("session_id").indices.items():
        nb = int(np.ceil(np.median(length[r]) / BIN_M)); cover = np.zeros(nb)
        cr = r[clean[r]]
        for k in cr:
            mark = np.zeros(nb, bool)
            for p in pos[k]:
                mark[np.arange(int(p * nb) - w, int(p * nb) + w + 1) % nb] = True
            cover += mark
        share = cover / max(len(cr), 1)
        for k in r:
            if k in want:
                K[k] = float(sum(share[int(p * nb) % nb] < TYPICAL for p in pos[k]))
    return K


def risk_index(df, ref):
    """risk = 1/2 (z(C) + z(K)), the z-scores within the session, with the mean and SD of its clean laps (ref: a
    boolean column of df). df: session_id, C, K."""
    out = df.copy()
    for col in ["C", "K"]:
        g = df[ref].groupby("session_id")[col].agg(["mean", "std"])
        m, s = g["mean"].reindex(df.session_id).to_numpy(), g["std"].reindex(df.session_id).to_numpy()
        with np.errstate(all="ignore"):
            out[f"z{col}"] = np.where(s > 0, (df[col].to_numpy() - m) / s, 0.0)
    out["risk"] = 0.5 * (out.zC + out.zK)
    return out


def q_segments(laps):
    """Q1/Q2/Q3 for each lap of a Q session: the session's laps split at the two longest gaps between lap end
    times."""
    seg = pd.Series(np.nan, index=laps.index)
    q = laps[laps.ses == "Q"]
    for _, g in q.groupby("session_id"):
        t = np.sort(g.t_end.to_numpy())
        if len(t) < 3:
            continue
        cut = np.sort(t[1:][np.argsort(np.diff(t))[-2:]])          # the end times that open Q2 and Q3
        seg[g.index] = 1 + (g.t_end.to_numpy()[:, None] >= cut[None]).sum(1)
    return seg


def track_limit_laps(laps):
    """Laps deleted for track limits, from T01's race-control messages: "CAR 23 (ALB) TIME 1:23.723 DELETED - TRACK
    LIMITS ...". A message names the driver and the lap time (not always the lap), so it is matched to the driver's
    lap with that time in the raw session. Returns (lap_uids found, messages, messages matched)."""
    found, n_msg, n_hit = [], 0, 0
    for sid in sorted(laps.session_id.unique()):
        p = RAW / f"{sid}_wx.pkl"
        if not p.exists():
            continue
        msg = pickle.load(open(p, "rb"))["messages"]
        hits = [m for m in msg.Message.dropna() if TRACK_LIMITS.search(m)]
        if not hits:
            continue
        raw = pickle.load(open(RAW / f"{sid}.pkl", "rb"))["laps"]
        lt = raw.LapTime.dt.total_seconds().to_numpy()
        for m in hits:
            g = TRACK_LIMITS.search(m); n_msg += 1
            t = (int(g.group(2)) * 60 if g.group(2) else 0) + float(g.group(3))
            k = np.flatnonzero((raw.Driver.to_numpy() == g.group(1)) & (np.abs(lt - t) < 5e-4))
            if len(k):
                n_hit += 1
                found += [f"{sid}_{g.group(1)}_{int(raw.LapNumber.iloc[i]):03d}" for i in k]
    return sorted(set(found)), n_msg, n_hit


def line_scatter(sid, driver, laps, mean_speed):
    """P11.2's check for the line margin: the lateral scatter (SD, m) of one driver's clean laps along the
    session's longest straight, from the position data. The straight is the longest run of the session-mean
    speed above 97% of its top; the line is a straight fit (PCA) through all the driver's samples on it."""
    fast = mean_speed > 0.97 * mean_speed.max()
    runs = np.split(np.arange(len(fast)), np.flatnonzero(np.diff(fast.astype(int))) + 1)
    run = max((r for r in runs if fast[r[0]]), key=len)
    r0, r1 = (run[0] + 0.5) / len(fast), (run[-1] + 0.5) / len(fast)
    raw = np.load(RAW / f"{sid}.npz")
    d = laps[(laps.session_id == sid) & (laps.driver == driver) & laps.clean]
    num = d.driver_number.iloc[0]
    car = clean_car(raw[f"car_{num}"]); pos = raw[f"pos_{num}"].astype(np.float64); cum = session_distance(car)
    pts = []
    for lap in d.itertuples():
        m = (pos[:, 0] >= lap.t_start) & (pos[:, 0] <= lap.t_end)
        rel = (np.interp(pos[m, 0], car[:, 0], cum) - np.interp(lap.t_start, car[:, 0], cum)) / lap.length_m
        pts.append(pos[m][(rel >= r0) & (rel <= r1), 1:3] / 10.0)          # X, Y are in 1/10 m
    P = np.concatenate(pts); P = P - P.mean(0)
    _, _, Vt = np.linalg.svd(P, full_matrices=False)
    return float((P @ Vt[1]).std()), len(d), len(P), (r1 - r0) * d.length_m.median()
