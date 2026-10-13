"""The 12 circuit-agnostic lap aggregates and 3 pace features (PLAN Appendix C1, B3c)."""
import numpy as np

STYLE = ["full_thr", "partial_thr", "coast", "brake_frac", "brake_events_km", "thr_mean",
         "thr_jerk", "upshift_rpm", "downshift_rpm", "decel_mean", "brake_to_thr_s", "min_gear_mean"]
PEDAL = ["full_thr", "partial_thr", "coast", "brake_frac", "brake_events_km", "thr_mean", "thr_jerk",
         "brake_to_thr_s", "decel_mean"]
GEAR_RPM = ["upshift_rpm", "downshift_rpm", "min_gear_mean"]
PACE = ["lap_time_s", "v_max", "v_mean"]


def lap_features(car):                                # native samples strictly inside the lap
    t, v, rpm, gear, thr, brk, drs = car.T
    thr = np.clip(thr, 0, 100)
    dt = np.diff(t, append=t[-1]); ds = v / 3.6 * dt; dist = np.cumsum(ds); L = dist[-1]
    w = ds / max(L, 1); on = brk > 0.5
    starts = np.flatnonzero(on[1:] & ~on[:-1]) + 1
    up = np.flatnonzero(np.diff(gear) > 0); dn = np.flatnonzero(np.diff(gear) < 0)
    acc = np.gradient(v / 3.6, t)
    b2t = []                                          # time from brake release to throttle >= 50 %
    for r in np.flatnonzero(~on[1:] & on[:-1]) + 1:
        k = np.flatnonzero(thr[r:] >= 50)
        if len(k):
            b2t.append(t[r + k[0]] - t[r])
    mins = [gear[i:j].min() for i, j in zip(starts, list(starts[1:]) + [len(gear)]) if j > i]
    return dict(
        full_thr=np.sum(w * (thr >= 98)), partial_thr=np.sum(w * ((thr > 10) & (thr < 98))),
        coast=np.sum(w * ((thr <= 10) & ~on)), brake_frac=np.sum(w * on),
        brake_events_km=len(starts) / (L / 1000), thr_mean=np.sum(w * thr),
        thr_jerk=np.mean(np.abs(np.diff(thr))),
        upshift_rpm=rpm[up].mean() if len(up) else np.nan,
        downshift_rpm=rpm[dn].mean() if len(dn) else np.nan,
        decel_mean=-acc[on].mean() if on.any() else np.nan,
        brake_to_thr_s=np.median(b2t) if b2t else np.nan,
        min_gear_mean=np.mean(mins) if mins else np.nan,
        v_max=v.max(), v_mean=np.sum(w * v))
