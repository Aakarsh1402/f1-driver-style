"""P2.2: summary of the 12 style + 3 pace features on clean laps, and a check of the session centring.

    python scripts/02_feature_report.py --subset pilot   -> results/pilot/tables/features.md (+ the Appendix G2 check)
    python scripts/02_feature_report.py                  -> results/tables/features.md
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp                                                # noqa: E402
from f1style.classical import centre                                          # noqa: E402
from f1style.features import PACE, STYLE                                      # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

# PLAN Appendix G2: medians over the pilot's clean R laps
G2 = dict(full_thr=0.626, partial_thr=0.180, coast=0.043, brake_frac=0.164, brake_events_km=1.664, thr_mean=73.28,
          thr_jerk=5.368, upshift_rpm=10924, downshift_rpm=9974, decel_mean=14.75, brake_to_thr_s=1.18,
          min_gear_mean=3.667, v_max=311.0, v_mean=229.7)


def as_printed(x, ref):
    """Round x to the decimals G2 prints for ref (G2 rounds to decimals, e.g. coast 0.04339 -> 0.043)."""
    s = repr(float(ref))
    return round(float(x), 0 if s.endswith(".0") else len(s.split(".")[1]))


ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
args = ap.parse_args()

laps = lp.load_laps(proc(args.subset))
cols = STYLE + PACE
c = laps[laps.clean]
d = c[cols].describe().T
d["nan_share"] = c[cols].isna().mean()
d["median_R"] = c.loc[c.ses == "R", cols].median()

lines = [f"# Lap features on clean laps ({args.subset or 'full data'})", "",
         f"{len(c):,} clean laps of {c.session_id.nunique()} sessions. `median_R` is over clean R laps only "
         "(the Appendix G2 column).", "",
         "| feature | n | mean | sd | min | 25% | median | 75% | max | NaN share | median_R |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
for f, r in d.iterrows():
    lines.append(f"| {f} | {int(r['count']):,} | " + " | ".join(f"{r[k]:.4g}" for k in
                 ["mean", "std", "min", "25%", "50%", "75%", "max"]) + f" | {r.nan_share:.4f} | {r.median_R:.4g} |")
out = results(args.subset) / "tables" / "features.md"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(lines) + "\n")
print(f"wrote {out}")

print(f"largest NaN share on clean laps: {d.nan_share.max():.4f} ({d.nan_share.idxmax()}); must be < 0.02")
z = centre(laps, cols)
m = z[laps.clean.to_numpy()].groupby(laps.session_id[laps.clean].to_numpy()).mean()
print(f"after centre(): largest |session mean over clean laps| = {np.abs(m.to_numpy()).max():.2e} (should be ~0)")
if args.subset == "pilot":
    bad = {f: (d.median_R[f], v) for f, v in G2.items() if as_printed(d.median_R[f], v) != v}
    print("Appendix G2 medians, at the precision G2 prints them:", "all match" if not bad else f"MISMATCH {bad}")
