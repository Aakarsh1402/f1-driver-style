"""The session manifest: one row per R/Q/S session and its download status (PLAN P1.1, Appendix D1).

The downloader reads it as its to-do list and writes each session's outcome back into it, so an
interrupted download resumes where it stopped.
"""
import os
import pickle

import numpy as np
import pandas as pd

from .ids import SESSION_CODES, circuit_key, fold_group, session_id
from .paths import DATA, PILOT, RAW

PATH = DATA / "manifest.csv"
COLUMNS = ["year", "rnd", "event", "location", "circuit", "fold_group", "ses", "in_pilot", "machine", "status",
           "attempts", "laps", "drivers", "has_pos", "has_corners", "calls", "fetched_at", "sha1"]


def build_manifest(years=range(2018, 2026), before=None):
    """List every Race, Qualifying and Sprint session from FastF1's schedules (one API call per season).
    before: a UTC timestamp; P1.5 keeps only the sessions that started before it (the fetch day)."""
    import fastf1                                     # imported here so reading the manifest stays cheap
    cache = DATA / "ff1_cache_schedule"
    cache.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache)); fastf1.set_log_level("ERROR")
    rows = []
    for y in years:
        for _, ev in fastf1.get_event_schedule(y, include_testing=False).iterrows():
            for k in range(1, 6):
                ses = SESSION_CODES.get(ev[f"Session{k}"])
                if ses is None:
                    continue                          # practice, sprint shootout, or an empty slot
                if before is not None and not (pd.Timestamp(ev[f"Session{k}DateUtc"]) < before):
                    continue                          # not held yet (a missing date counts as not held)
                c = circuit_key(ev.Location, ev.EventName)
                rows.append(dict(year=y, rnd=int(ev.RoundNumber), event=ev.EventName, location=ev.Location,
                                 circuit=c, fold_group=fold_group(c), ses=ses))
    m = pd.DataFrame(rows)
    m["in_pilot"] = [(PILOT / f"{session_id(y, r, s)}.npz").exists() for y, r, s in zip(m.year, m.rnd, m.ses)]
    m["machine"] = np.where(m.year >= 2022, "A", "B")
    m["status"] = "todo"
    m["attempts"] = 0
    for c in COLUMNS[COLUMNS.index("laps"):]:
        m[c] = pd.Series([None] * len(m), dtype=object)
    return m[COLUMNS]


def add_pilot_files(m):
    """Hard-link the 77 pilot sessions into data/raw (no extra disk) and mark them ok."""
    RAW.mkdir(parents=True, exist_ok=True)
    for i in m.index[m.in_pilot]:
        stem = session_id(m.at[i, "year"], m.at[i, "rnd"], m.at[i, "ses"])
        for ext in (".npz", ".pkl"):
            src, dst = PILOT / (stem + ext), RAW / (stem + ext)
            if not dst.exists():
                try:
                    os.link(src, dst)
                except OSError:                       # different filesystem: fall back to a copy
                    dst.write_bytes(src.read_bytes())
        meta = pickle.load(open(RAW / (stem + ".pkl"), "rb"))
        keys = np.load(RAW / (stem + ".npz")).files
        m.loc[i, ["status", "laps", "drivers", "has_pos", "has_corners", "fetched_at"]] = [
            "ok", len(meta["laps"]), sum(k.startswith("car_") for k in keys), any(k.startswith("pos_") for k in keys),
            meta["corners"] is not None, "pilot"]
    return m


def load_manifest(path=PATH):
    return pd.read_csv(path, dtype={"status": str, "machine": str, "fetched_at": str, "sha1": str})


def save_manifest(m, path=PATH):
    tmp = str(path) + ".tmp"                          # write then rename: a crash never leaves half a file
    m.to_csv(tmp, index=False)
    os.replace(tmp, path)
