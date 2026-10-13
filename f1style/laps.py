"""Builds the lap table and the R-lap array from the raw files (PLAN P2.1, B3b)."""
import json
import pickle
import subprocess
import time

import numpy as np
import pandas as pd

from .clean import N, clean_car, lap_channels, lap_flags
from .features import STYLE, lap_features
from .ids import session_id
from .lineups import add_lineups
from .paths import RAW, ROOT

# laps.csv.gz column order (PLAN Appendix D2)
COLS = ["lap_uid", "session_id", "year", "rnd", "ses", "event", "circuit", "fold_group", "driver", "driver_number",
        "team", "lineage", "team_session", "pair_season", "lap",
        "t_start", "t_end", "lap_time_s", "compound", "tyre_life", "gap_start", "gap_end",
        "clean", "clean_air", "push_k", "length_m"] + STYLE + ["v_max", "v_mean"]


def build_session(stem):
    meta = pickle.load(open(stem + ".pkl", "rb")); raw = np.load(stem + ".npz"); ses = meta["session"]
    L, f = lap_flags(meta["laps"], ses)
    relaxed = ~(f["pit"] | f["status"] | f["first"])
    is_clean = ~(f["inaccurate"] | f["deleted"] | f["slow"])
    cars, got = {}, []
    for i, lap in L[relaxed].iterrows():
        key = f"car_{lap.DriverNumber}"
        if key not in raw.files:
            continue
        if key not in cars:
            cars[key] = clean_car(raw[key])
        r = lap_channels(cars[key], lap.t_start, lap.t_end)
        if r is not None:
            got.append((i, *r))
    lengths = [length for i, _, length, _ in got if is_clean[i]]
    if not lengths:
        return pd.DataFrame(), np.zeros((0, N, 5), np.float16)
    med = np.median(lengths)
    sid = f"{meta['year']}_{meta['round']:02d}_{ses}"
    rows, X = [], []
    for i, grid, length, inner in got:
        if abs(length / med - 1) > 0.03:
            continue
        lap = L.loc[i]
        rows.append(dict(lap_uid=f"{sid}_{lap.Driver}_{int(lap.LapNumber):03d}", session_id=sid, year=meta["year"],
                         rnd=meta["round"], ses=ses, event=meta["event"], driver=lap.Driver,
                         driver_number=str(lap.DriverNumber), team=lap.Team, lap=int(lap.LapNumber),
                         t_start=lap.t_start, t_end=lap.t_end, lap_time_s=lap.lap_time_s, compound=lap.Compound,
                         tyre_life=lap.TyreLife, gap_start=lap.gap_start, gap_end=lap.gap_end, length_m=length,
                         clean=bool(is_clean[i]), **lap_features(inner)))
        X.append(grid.astype(np.float16))
    return pd.DataFrame(rows), np.stack(X)


def build_all(man, out, subset="full", log=print):
    """Build every `ok` session of the manifest rows `man` into the folder `out` (B3b, then §3.3's last columns).

    Writes laps.csv.gz (D2), X_lap.npy (float16 (n, 1024, 5), row i = lap-table row i), session_means.npz
    (m_s per session_id over its clean laps, float32 (1024, 5)) and BUILD_INFO.json."""
    t0 = time.time(); out.mkdir(parents=True, exist_ok=True)
    rows, Xs, means = [], [], {}
    man = man[man.status == "ok"]
    for n, r in enumerate(man.itertuples(), 1):
        sid = session_id(r.year, r.rnd, r.ses)
        d, X = build_session(str(RAW / sid))
        if len(d) == 0:
            log(f"{sid}: no laps survived the filters"); continue
        d["circuit"], d["fold_group"] = r.circuit, r.fold_group
        clean = d.clean.to_numpy()
        means[sid] = X[clean if clean.any() else slice(None)].astype(np.float32).mean(0)   # as B13's group_means
        rows.append(d); Xs.append(X)
        if n % 25 == 0:
            log(f"{n}/{len(man)} sessions, {sum(map(len, rows))} laps, {time.time() - t0:.0f} s")
    laps = add_lineups(pd.concat(rows, ignore_index=True))
    laps["push_k"] = laps[laps.clean].groupby(["session_id", "driver"]).t_end.rank(method="first")
    laps["clean_air"] = (laps.gap_start >= 2) & (laps.gap_end >= 2)
    laps = laps[COLS]
    # fill the memmap session by session, so the full array is never held twice in RAM
    X = np.lib.format.open_memmap(out / "X_lap.npy", mode="w+", dtype=np.float16, shape=(len(laps), N, 5))
    i = 0
    while Xs:
        x = Xs.pop(0); X[i:i + len(x)] = x; i += len(x)
    X.flush(); del X
    laps.to_csv(out / "laps.csv.gz", index=False)
    np.savez(out / "session_means.npz", **means)
    info = dict(git_commit=subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                                          text=True).stdout.strip(),
                date=time.strftime("%Y-%m-%d %H:%M:%S"), subset=subset, sessions=len(means),
                relaxed=len(laps), clean=int(laps.clean.sum()),
                by_ses={s: dict(relaxed=int(len(g)), clean=int(g.clean.sum())) for s, g in laps.groupby("ses")},
                team_sessions=int(laps.team_session.nunique()), pair_seasons=int(laps.pair_season.nunique()),
                seconds=round(time.time() - t0, 1))
    (out / "BUILD_INFO.json").write_text(json.dumps(info, indent=1) + "\n")
    return laps, info


def load_laps(out):
    # round_trip: the default parser can be off in the last digit, and the numbers must match the build exactly
    return pd.read_csv(out / "laps.csv.gz", dtype={"driver_number": str, "pair_season": str},
                       float_precision="round_trip")


def load_X(out, mmap=True):
    return np.load(out / "X_lap.npy", mmap_mode="r" if mmap else None)


def load_session_means(out):
    z = np.load(out / "session_means.npz")
    return {k: z[k] for k in z.files}
