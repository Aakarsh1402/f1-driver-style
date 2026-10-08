"""P1.1: build data/manifest.csv (370 sessions, 2018-25) and the frozen T1/T2a split files."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import manifest as mf, splits                                    # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--force", action="store_true", help="rebuild even if data/manifest.csv exists (loses statuses)")
args = ap.parse_args()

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
