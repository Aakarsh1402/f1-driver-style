"""Download progress: sessions fetched, failures, what the downloader is doing and when it should finish.

    python scripts/download_status.py              one snapshot
    python scripts/download_status.py --watch 30   refresh every 30 s (Ctrl-C to stop; the download keeps going)
    python scripts/download_status.py --summary    one line, used for the "finished" notification
"""
import argparse
import os
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import manifest as mf                                             # noqa: E402
from f1style.download import LEDGER, LOCK, MAX_BUDGET, online                  # noqa: E402
from f1style.paths import RUNS                                                 # noqa: E402

LOG = RUNS / "download_AB.log"


def bar(frac, width=30):
    full = int(round(frac * width))
    return "█" * full + "░" * (width - full)


def running():
    if not LOCK.exists():
        return False
    try:
        os.kill(int(LOCK.read_text()), 0)
        return True
    except (ProcessLookupError, ValueError):
        return False


def state():
    m = mf.load_manifest()
    ok, failed = int((m.status == "ok").sum()), int(m.status.str.startswith("failed").sum())
    todo = int((m.status == "todo").sum())
    led = pd.read_csv(LEDGER) if LEDGER.exists() else pd.DataFrame(columns=["t", "calls"])
    now = time.time()
    used = int(led.loc[led.t > now - 3600, "calls"].sum())
    per_session = led.calls.tail(20).mean() if len(led) else 12.0     # older seasons need more calls per session
    # the budget caps us at 350 calls/h; slow servers can make it slower than that, so take the slower rate
    rate = MAX_BUDGET / per_session                                   # sessions per hour allowed
    # measure only this run: counting from before a pause made the estimate read 98 h on 9 Oct
    since = now - LOCK.stat().st_mtime if LOCK.exists() else 0
    window = min(3600, since)
    recent = led[led.t > now - window]
    if since > 1800 and len(recent) > 0:
        rate = min(rate, len(recent) / (window / 3600))
    hours = todo / rate if rate > 0 else float("nan")
    return m, ok, failed, todo, used, hours


def summary():
    m, ok, failed, todo, used, hours = state()
    if running():
        return f"Running: {ok}/{len(m)} sessions ok, {failed} failed, {todo} to go (~{hours:.1f} h left)"
    if todo == 0:
        return f"Finished: {ok}/{len(m)} sessions ok, {failed} failed"
    return f"Stopped: {ok}/{len(m)} ok, {failed} failed, {todo} still to fetch. Resume: bash runs/start_download.sh"


def show():
    m, ok, failed, todo, used, hours = state()
    now = time.time()
    lines = [f"F1 telemetry download · {time.strftime('%a %H:%M')}", ""]
    lines.append(f"[{bar(ok / len(m))}] {100 * ok / len(m):3.0f}%  {ok}/{len(m)} sessions ok · {failed} failed · {todo} to go")
    last = LOG.read_text().strip().splitlines()[-1] if LOG.exists() and LOG.stat().st_size else ""
    age = (now - LOG.stat().st_mtime) / 60 if LOG.exists() else float("nan")
    if running():
        doing = ("waiting for the network" if not online() else
                 "waiting for the hourly call budget" if used + 22 > MAX_BUDGET else "fetching the next session")
        lines.append(f"Now: {doing} · calls in the last hour {used}/{MAX_BUDGET}")
        lines.append(f"Last finished ({age:.0f} min ago): {last[:110]}")
        finish = time.strftime("%a %H:%M", time.localtime(now + hours * 3600))
        lines.append(f"Estimated finish: ~{hours:.1f} h, around {finish}")
    else:
        lines.append("Now: " + summary())
    lines.append("")
    for y, g in m.groupby("year"):
        k = int((g.status == "ok").sum()); f = int(g.status.str.startswith("failed").sum())
        lines.append(f"  {y}  [{bar(k / len(g), 20)}] {k:2d}/{len(g)}" + (f"  ({f} failed)" if f else ""))
    bad = m[m.status.str.startswith("failed")]
    if len(bad):
        lines.append("")
        lines.append("Failed: " + ", ".join(f"{r.year} R{r.rnd:02d} {r.ses} ({r.status[7:]})" for r in bad.itertuples()))
    return "\n".join(lines)


ap = argparse.ArgumentParser()
ap.add_argument("--watch", type=int, default=0, help="refresh every N seconds")
ap.add_argument("--summary", action="store_true", help="print one line and exit")
args = ap.parse_args()
if args.summary:
    print(summary())
elif args.watch:
    try:
        while True:
            try:
                print("\033[2J\033[H" + show(), flush=True)              # clear the screen, then redraw
            except Exception as e:                       # e.g. the ledger read mid-append; keep the window alive
                print(f"{time.strftime('%H:%M:%S')} could not read the status ({e}); retrying", flush=True)
            time.sleep(args.watch)
    except KeyboardInterrupt:
        pass
else:
    print(show())
