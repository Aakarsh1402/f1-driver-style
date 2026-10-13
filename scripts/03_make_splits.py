"""P2.5: write the T2b and T3 split files from the full lap table. They are committed and never regenerated.

    python scripts/02_lineups.py        (first: data/processed/q3_pairings.csv)
    python scripts/03_make_splits.py    -> splits/t2b_pairs.csv, splits/t3.json
    python scripts/03_make_splits.py --subset pilot     (prints the pilot's splits, writes nothing)
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp, splits                                        # noqa: E402
from f1style.paths import proc                                                # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
args = ap.parse_args()

laps = lp.load_laps(proc(args.subset))
pairs, skipped = splits.t2b_pairs(laps)
t3 = splits.t3_seasons(pd.read_csv(proc(args.subset) / "q3_pairings.csv"))
if not args.subset:                                   # the frozen files come from the full data only
    splits.write_split("t2b_pairs.csv", pairs)
    splits.write_split("t3.json", t3)

print(f"T2b: {len(pairs)} (circuit, season) pair tests over {pairs.circuit.nunique()} circuits; by season pair:",
      pairs.groupby("year").size().rename(lambda y: f"{y}->{y + 1}").to_dict())
print("skipped as layout changes (median clean R lap length, y -> y+1):")
for r in skipped.itertuples():
    print(f"  {r.circuit} {r.year}->{r.year + 1}: {100 * r.change:+.2f}%")
print("T3:", {s: len(v) for s, v in t3.items()}, "pairings")
