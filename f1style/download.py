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


def run(machines=("A",), budget=350, quick=False):
    if budget > MAX_BUDGET:
        raise ValueError(f"budget must stay at or below {MAX_BUDGET} calls/hour")
    _take_lock()
    try:
        for tmp in RAW.glob("*.tmp"):                    # leftovers of a child killed mid-write
            tmp.unlink()
        m = mf.load_manifest()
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
            mf.save_manifest(m)
            print(f"[{n}/{len(todo)}] {y} R{rnd:02d} {ses} {out['status']} laps={out.get('laps')} "
                  f"pos={out.get('has_pos')} calls={out.get('calls')} {time.time() - t0:.0f}s | "
                  f"elapsed {(time.time() - t_start) / 60:.0f} min {out.get('error', '')[:80]}", flush=True)
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__" and len(sys.argv) == 5 and sys.argv[1] == "one":
    RAW.mkdir(parents=True, exist_ok=True)
    fetch_one(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], str(RAW))
