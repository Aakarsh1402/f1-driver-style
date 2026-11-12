"""P1.1: build data/manifest.csv (370 sessions, 2018-25) and the frozen T1/T2a split files.

P1.5: `--season 2026` instead writes data/manifest_2026.csv, the 2026 R/Q/S sessions that started before today
(UTC), in the same D1 schema (in_pilot False, machine A). It writes no split files: 2026 is never mixed into
T1-T4. Then fetch it with `01_download.py --manifest data/manifest_2026.csv`.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import manifest as mf, splits                                    # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--force", action="store_true", help="rebuild even if the manifest exists (loses statuses)")
ap.add_argument("--season", type=int, help="P1.5: one later season into data/manifest_<season>.csv")
args = ap.parse_args()

if args.season is not None:
    if args.season <= 2025:
        raise SystemExit("--season is for seasons after 2025; 2018-25 live in data/manifest.csv")
    path = mf.DATA / f"manifest_{args.season}.csv"
    if path.exists() and not args.force:
        m = mf.load_manifest(path)
        print(f"{path} already exists ({len(m)} rows); not touching download statuses. Use --force to rebuild.")
    else:
        today = pd.Timestamp.now(tz="UTC").normalize().tz_localize(None)       # schedule dates are naive UTC
        m = mf.build_manifest([args.season], before=today)
        mf.save_manifest(m, path)
        print(f"wrote {path}: sessions before {today.date()}")
    print(f"rounds {m.rnd.nunique()} (last: {m.event.iloc[-1]}), sessions {m.ses.value_counts().to_dict()}")
    print("circuits:", sorted(m.circuit.unique()))
    raise SystemExit(0)

if mf.PATH.exists() and not args.force:
    m = mf.load_manifest()
    print(f"{mf.PATH} already exists ({len(m)} rows); not touching download statuses. Use --force to rebuild.")
else:
    mf.PATH.parent.mkdir(parents=True, exist_ok=True)
    m = mf.add_pilot_files(mf.build_manifest())
    mf.save_manifest(m)

print("sessions per year:", m.groupby("year").size().to_dict())
print(f"circuits {m.circuit.nunique()}, fold groups {m.fold_group.nunique()}, in pilot {int(m.in_pilot.sum())}")
print("to fetch by machine:", m[m.status == "todo"].groupby("machine").size().to_dict())
splits.write_split("t1_folds.json", splits.t1_folds(m))
splits.write_split("t2a.json", splits.t2a())
for k, f in splits.load_split("t1_folds.json").items():
    print(f"fold {k}: test {f['test']} | val {f['val']}")
