"""Paced, resumable FastF1 downloader (PLAN P1.2, B1).

The parent walks the manifest and runs one child process per session. Each child gets a fresh
FastF1 cache, deleted afterwards (otherwise the HTTP cache grows ~18 MB per session), and counts
its own API calls. FastF1's 500 calls/hour limiter is per process and every child resets it, so
the parent keeps its own ledger of calls and waits whenever the last hour plus a worst-case session
(22 calls, when FastF1 falls back to its mirror) would go over the budget.

Child:  python -m f1style.download one 2019 10 Q
"""
import json
import os
import pickle
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import manifest as mf
from .paths import DATA, RAW, ROOT

LAPCOLS = ["Time", "Driver", "DriverNumber", "LapTime", "LapNumber", "Stint", "PitOutTime", "PitInTime",
           "Sector1Time", "Sector2Time", "Sector3Time", "SpeedI1", "SpeedI2", "SpeedFL", "SpeedST",
           "IsPersonalBest", "Compound", "TyreLife", "FreshTyre", "Team", "LapStartTime", "TrackStatus",
           "Position", "Deleted", "IsAccurate"]
LEDGER = DATA / "ledger.csv"
LOCK = DATA / "download.lock"
MAX_BUDGET = 350                                     # calls per hour; never raise it (PLAN Appendix A)


def fetch_one(year, rnd, ses, raw_dir):
    """Fetch one session into raw_dir as {stem}.npz + {stem}.pkl and print one JSON status line."""
    import fastf1
    import fastf1.req as req
    import urllib3.util.connection
    urllib3.util.connection.HAS_IPV6 = False             # IPv4 only: on a phone hotspot IPv6 connects hang forever
    cache = tempfile.mkdtemp(prefix="ff1_")             # fresh cache per session, deleted below
    fastf1.Cache.enable_cache(cache); fastf1.set_log_level("ERROR")
    calls = [0]; orig = req._SessionWithRateLimiting.send
    def send(self, r, **kw):
        calls[0] += 1
        return orig(self, r, **kw)
    req._SessionWithRateLimiting.send = send
    stem = f"{raw_dir}/{year}_{rnd:02d}_{ses}"
    try:
        s = fastf1.get_session(year, rnd, ses); s.load(weather=False, messages=False)
        laps = pd.DataFrame(s.laps[[c for c in LAPCOLS if c in s.laps.columns]])  # raises if load failed silently
        if laps.empty:
            raise RuntimeError("no laps")
        arrs = {}
        for d in s.drivers:
            if d in s.car_data:
                c = s.car_data[d]
                arrs[f"car_{d}"] = np.column_stack([c.SessionTime.dt.total_seconds(), c.Speed, c.RPM, c.nGear,
                                                    c.Throttle, c.Brake.astype(float), c.DRS]).astype(np.float32)
            if d in s.pos_data:                          # absent e.g. for 2018 Australia R
                p = s.pos_data[d]
                arrs[f"pos_{d}"] = np.column_stack([p.SessionTime.dt.total_seconds(), p.X, p.Y, p.Z]).astype(np.float32)
        try:
            corners = s.get_circuit_info().corners[["Number", "Letter", "Distance", "X", "Y"]]
        except Exception:
            corners = None                               # e.g. 2020 Sakhir outer loop
        with open(stem + ".pkl.tmp", "wb") as f:
            pickle.dump(dict(laps=laps, corners=corners, event=s.event.EventName, year=year, round=rnd, session=ses), f)
        with open(stem + ".npz.tmp", "wb") as f:
            np.savez_compressed(f, **arrs)
        os.replace(stem + ".pkl.tmp", stem + ".pkl"); os.replace(stem + ".npz.tmp", stem + ".npz")
        out = dict(status="ok", laps=len(laps), drivers=sum(k.startswith("car_") for k in arrs),
                   has_pos=any(k.startswith("pos_") for k in arrs), has_corners=corners is not None)
    except Exception as e:
        out = dict(status=f"failed:{type(e).__name__}", error=str(e)[:200])
    shutil.rmtree(cache, ignore_errors=True)
    print(json.dumps(dict(out, calls=calls[0])))


def fetch_extra(year, rnd, ses, raw_dir):
    """T01: fetch one session's weather and race-control messages into raw_dir as {stem}_wx.pkl and print one
    JSON status line. P1.2 loaded with weather=False, messages=False, so these are new. The session results (grid,
    finishing position, status, Q1-Q3 times) are saved too: load() fetches them anyway, so they cost no extra calls,
    and P1.2 didn't keep them. Same set-up as fetch_one: a fresh cache, its own call counter, IPv4 only."""
    import fastf1
    import fastf1.req as req
    import urllib3.util.connection
    urllib3.util.connection.HAS_IPV6 = False
    cache = tempfile.mkdtemp(prefix="ff1_")
    fastf1.Cache.enable_cache(cache); fastf1.set_log_level("ERROR")
    calls = [0]; orig = req._SessionWithRateLimiting.send
    def send(self, r, **kw):
        calls[0] += 1
        return orig(self, r, **kw)
    req._SessionWithRateLimiting.send = send
    stem = f"{raw_dir}/{year}_{rnd:02d}_{ses}_wx"
    try:
        s = fastf1.get_session(year, rnd, ses); s.load(laps=False, telemetry=False, weather=True, messages=True)
        got = {}
        for k, attr in (("weather", "weather_data"), ("messages", "race_control_messages"), ("results", "results")):
            try:
                got[k] = pd.DataFrame(getattr(s, attr))  # a plain DataFrame, so reading it back needs no fastf1
            except Exception:                            # DataNotLoadedError when the API has none
                got[k] = None
        n_w, n_m = [0 if got[k] is None else len(got[k]) for k in ("weather", "messages")]
        if n_w == 0 and n_m == 0:
            raise RuntimeError("no weather and no messages")
        with open(stem + ".pkl.tmp", "wb") as f:
            pickle.dump(dict(got, year=year, round=rnd, session=ses), f)
        os.replace(stem + ".pkl.tmp", stem + ".pkl")
        w = got["weather"]
        out = dict(status="ok", n_weather=n_w, n_messages=n_m, n_results=0 if got["results"] is None else len(got["results"]),
                   has_rain_col=bool(w is not None and "Rainfall" in w), has_track_temp=bool(w is not None and "TrackTemp" in w),
                   rained=bool(w is not None and "Rainfall" in w and w.Rainfall.astype(bool).any()))
    except Exception as e:
        out = dict(status=f"failed:{type(e).__name__}", error=str(e)[:200])
    shutil.rmtree(cache, ignore_errors=True)
    print(json.dumps(dict(out, calls=calls[0])))


def wait_for_budget(ledger, budget=350, worst_case=22):
    while True:
        led = pd.read_csv(ledger) if os.path.exists(ledger) else pd.DataFrame(columns=["t", "calls"])
        used = led.loc[led.t > time.time() - 3600, "calls"].sum()
        if used + worst_case <= budget:
            return
        time.sleep(60)


def online(host="livetiming.formula1.com"):
    try:
        with socket.socket(socket.AF_INET) as s:          # IPv4, like the fetch itself
            s.settimeout(10); s.connect((host, 443))
        return True
    except OSError:
        return False


def wait_for_network():
    """After a suspend or a wifi switch the network is gone for a minute; every session tried in that
    minute fails in ~1 s (7 did on 9 Oct) and burns one of its 3 attempts. Wait instead."""
    if not online():
        print(f"{time.strftime('%H:%M')} network down, waiting", flush=True)
        while not online():
            time.sleep(30)
        print(f"{time.strftime('%H:%M')} network back", flush=True)


def _take_lock():
    """Refuse to start if another downloader is alive: two would share one hourly budget."""
    if LOCK.exists():
        pid = int(LOCK.read_text())
        try:
            os.kill(pid, 0)
            raise SystemExit(f"another downloader is running (pid {pid}); never run two at once")
        except ProcessLookupError:
            pass                                         # stale lock from a killed run
    LOCK.write_text(str(os.getpid()))


def run(machines=("A",), budget=350, quick=False, manifest=mf.PATH):
    """P1.2: fetch the manifest's `todo` sessions (and failed ones with < 3 attempts), writing each outcome back
    into it. manifest: P1.5 passes data/manifest_2026.csv, so the 2018-25 manifest is never touched."""
    if budget > MAX_BUDGET:
        raise ValueError(f"budget must stay at or below {MAX_BUDGET} calls/hour")
    _take_lock()
    try:
        for tmp in RAW.glob("*.tmp"):                    # leftovers of a child killed mid-write
            tmp.unlink()
        m = mf.load_manifest(manifest)
        todo = m[m.machine.isin(machines) & ((m.status == "todo") | (m.status.str.startswith("failed") & (m.attempts < 3)))]
        todo = todo.sort_values(["year", "rnd", "ses"], ascending=[False, True, True])   # newest seasons first
        if quick:
            todo = todo.head(2)
        print(f"{len(todo)} sessions to fetch, budget {budget} calls/hour", flush=True)
        t_start = time.time()
        for n, i in enumerate(todo.index, 1):
            y, rnd, ses = int(m.at[i, "year"]), int(m.at[i, "rnd"]), m.at[i, "ses"]
            while True:
                wait_for_network()
                wait_for_budget(LEDGER, budget)
                t0 = time.time()
                try:
                    p = subprocess.run([sys.executable, "-m", "f1style.download", "one", str(y), str(rnd), ses],
                                       cwd=ROOT, timeout=900, capture_output=True, text=True)
                    lines = p.stdout.strip().splitlines()
                    out = json.loads(lines[-1]) if lines else dict(status="failed:child_crash", calls=22, error=p.stderr[-200:])
                except subprocess.TimeoutExpired:        # one hung connection once stalled the pilot for 5 min
                    out = dict(status="failed:timeout", calls=22)
                led = pd.DataFrame({"t": [time.time()], "calls": [out.get("calls", 22)]})
                led.to_csv(LEDGER, mode="a", header=not LEDGER.exists(), index=False)
                if out["status"] == "ok" or online():
                    break                                # a real failure; if the network dropped, try again
            m.at[i, "status"] = out["status"]
            m.at[i, "attempts"] = int(m.at[i, "attempts"]) + 1
            for k in ("laps", "drivers", "has_pos", "has_corners", "calls"):
                m.at[i, k] = out.get(k)
            m.at[i, "fetched_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            mf.save_manifest(m, manifest)
            print(f"[{n}/{len(todo)}] {y} R{rnd:02d} {ses} {out['status']} laps={out.get('laps')} "
                  f"pos={out.get('has_pos')} calls={out.get('calls')} {time.time() - t0:.0f}s | "
                  f"elapsed {(time.time() - t_start) / 60:.0f} min {out.get('error', '')[:80]}", flush=True)
    finally:
        LOCK.unlink(missing_ok=True)


WX_MANIFEST = DATA / "wx_manifest.csv"
WX_COLUMNS = ["stem", "status", "calls", "n_weather", "n_messages", "n_results", "has_rain_col", "has_track_temp",
              "rained", "fetched_at", "error"]
QUICK_EXTRA = ["2018_01_R", "2021_10_S", "2025_01_Q"]   # T01's measuring set: an old race, a sprint, a recent Q


def run_extra(budget=350, quick=False, manifest=mf.PATH):
    """T01: weather and race-control messages for every `ok` session of data/manifest.csv, one child per session,
    paced on the same ledger and budget as run(). A stem that already has its _wx.pkl is skipped, so a rerun
    resumes. Outcomes go to data/wx_manifest.csv; data/manifest.csv is never touched (D1 is part of the contract).
    manifest: P1.5 passes data/manifest_2026.csv, and the outcomes then go to data/wx_manifest_2026.csv."""
    wx_path = WX_MANIFEST if Path(manifest) == mf.PATH else Path(manifest).with_name("wx_" + Path(manifest).name)
    if budget > MAX_BUDGET:
        raise ValueError(f"budget must stay at or below {MAX_BUDGET} calls/hour")
    _take_lock()
    try:
        for tmp in RAW.glob("*.tmp"):
            tmp.unlink()
        m = mf.load_manifest(manifest)
        m = m[m.status == "ok"]
        todo = [(int(y), int(r), s) for y, r, s in zip(m.year, m.rnd, m.ses)]
        if quick:
            todo = [t for t in todo if f"{t[0]}_{t[1]:02d}_{t[2]}" in QUICK_EXTRA] or todo[:2]
        todo = [t for t in todo if not (RAW / f"{t[0]}_{t[1]:02d}_{t[2]}_wx.pkl").exists()]
        wx = pd.read_csv(wx_path, dtype=str) if wx_path.exists() else pd.DataFrame(columns=WX_COLUMNS)
        print(f"{len(todo)} sessions to fetch (weather + messages), budget {budget} calls/hour", flush=True)
        t_start = time.time()
        for n, (y, rnd, ses) in enumerate(todo, 1):
            while True:
                wait_for_network()
                wait_for_budget(LEDGER, budget)
                t0 = time.time()
                try:
                    p = subprocess.run([sys.executable, "-m", "f1style.download", "extra", str(y), str(rnd), ses],
                                       cwd=ROOT, timeout=900, capture_output=True, text=True)
                    lines = p.stdout.strip().splitlines()
                    out = json.loads(lines[-1]) if lines else dict(status="failed:child_crash", calls=22, error=p.stderr[-200:])
                except subprocess.TimeoutExpired:
                    out = dict(status="failed:timeout", calls=22)
                led = pd.DataFrame({"t": [time.time()], "calls": [out.get("calls", 22)]})
                led.to_csv(LEDGER, mode="a", header=not LEDGER.exists(), index=False)
                if out["status"] == "ok" or online():
                    break                                # a real failure; if the network dropped, try again
            stem = f"{y}_{rnd:02d}_{ses}"
            row = {c: out.get(c) for c in WX_COLUMNS} | dict(stem=stem, fetched_at=time.strftime("%Y-%m-%d %H:%M:%S"))
            wx = pd.concat([wx[wx.stem != stem], pd.DataFrame([row])], ignore_index=True)[WX_COLUMNS]
            mf.save_manifest(wx, wx_path)
            print(f"[{n}/{len(todo)}] {stem} {out['status']} weather={out.get('n_weather')} "
                  f"messages={out.get('n_messages')} rained={out.get('rained')} calls={out.get('calls')} "
                  f"{time.time() - t0:.0f}s | elapsed {(time.time() - t_start) / 60:.0f} min {out.get('error', '')[:80]}",
                  flush=True)
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__" and len(sys.argv) == 5 and sys.argv[1] in ("one", "extra"):
    RAW.mkdir(parents=True, exist_ok=True)
    (fetch_one if sys.argv[1] == "one" else fetch_extra)(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], str(RAW))
