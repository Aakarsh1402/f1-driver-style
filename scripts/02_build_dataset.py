"""P2.1: build the lap table, the 1024-point lap arrays and the session means from data/raw.

    python scripts/02_build_dataset.py --subset pilot     -> data/processed/pilot/  (compare with PLAN Appendix G1)
    python scripts/02_build_dataset.py                    -> data/processed/        (every ok session)
    python scripts/02_build_dataset.py --quick            -> data/processed/quick/  (3 sessions, smoke test)
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp, manifest as mf                                # noqa: E402
from f1style.paths import proc                                                # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"], help="only the 77 pilot sessions")
ap.add_argument("--quick", action="store_true", help="3 pilot sessions, under a minute")
args = ap.parse_args()

m = mf.load_manifest()
subset = "quick" if args.quick else args.subset
if subset in ("pilot", "quick"):
    m = m[m.in_pilot]
if args.quick:
    m = m.head(3)
out = proc(subset)
laps, info = lp.build_all(m, out, subset or "full")

X = lp.load_X(out)
nan = sum(int(np.isnan(X[i:i + 5000].astype(np.float32)).sum()) for i in range(0, len(X), 5000))
per = laps.groupby(["ses", "session_id"]).agg(relaxed=("clean", "size"), clean=("clean", "sum"))
print(f"\nbuilt {info['sessions']} sessions into {out} in {info['seconds']:.0f} s")
print(f"relaxed {info['relaxed']}, clean {info['clean']}; by session type and clean:",
      laps.groupby(["ses", "clean"]).size().to_dict())
print("per session (mean):", per.groupby("ses").mean().round(1).to_dict("index"))
print(f"NaN in X_lap: {nan} | lap_uid unique: {laps.lap_uid.is_unique} | X rows = lap rows: {len(X) == len(laps)}")
print(f"team-sessions {info['team_sessions']}, pair-seasons {info['pair_seasons']}, "
      f"lineages {sorted(laps.lineage.unique())}")
