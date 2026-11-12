"""P2.1: build the lap table, the 1024-point lap arrays and the session means from data/raw.
P2.3 (--zones): add the braking zones, zone windows and zone features to an already built lap table.

    python scripts/02_build_dataset.py --subset pilot     -> data/processed/pilot/  (compare with PLAN Appendix G1)
    python scripts/02_build_dataset.py                    -> data/processed/        (every ok session)
    python scripts/02_build_dataset.py --quick            -> data/processed/quick/  (3 sessions, smoke test)
    python scripts/02_build_dataset.py --zones [--subset pilot | --quick]           (after the lap build; G4)
    python scripts/02_build_dataset.py --season 2026      -> data/processed/2026/   (P1.5 step 3, from manifest_2026.csv)

P1.5 keeps 2026 in its own folder, never mixed into the 2018-25 files, so T1-T4 and every earlier result stay frozen.
Its files have the usual names (laps.csv.gz, X_lap.npy, session_means.npz, BUILD_INFO.json), so every loader takes
proc("2026") as it takes proc("pilot").
"""
import argparse
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp, manifest as mf, plots, zones as zn           # noqa: E402
from f1style.clean import clean_car                                           # noqa: E402
from f1style.paths import RAW, proc, results                                  # noqa: E402

MAP = {"2023_06_R": "Monaco", "2023_10_R": "Silverstone", "2023_14_R": "Monza"}


def zone_map(laps, zones, zf, path):
    """P2.3's check: the zones on the X/Y map of each race's fastest clean lap, with that lap's braking in red
    and the median brake onset of each zone (over all clean laps) as a triangle."""
    fig, axes = plt.subplots(1, len(MAP), figsize=(5 * len(MAP), 4.6))
    for ax, (sid, name) in zip(axes, MAP.items()):
        lap = laps[(laps.session_id == sid) & laps.clean].nsmallest(1, "lap_time_s").iloc[0]
        raw = np.load(RAW / f"{sid}.npz")
        car = clean_car(raw[f"car_{lap.driver_number}"]); pos = raw[f"pos_{lap.driver_number}"].astype(np.float64)
        cum = zn.session_distance(car); d0 = np.interp(lap.t_start, car[:, 0], cum)
        p = pos[(pos[:, 0] >= lap.t_start) & (pos[:, 0] <= lap.t_end)]
        plots.track_map(ax, p[:, 1], p[:, 2], on=np.interp(p[:, 0], car[:, 0], car[:, 5]) > 0.5)
        z = zones[zones.session_id == sid]
        onset = zf[zf.lap_uid.str.startswith(sid)].groupby("zone_idx").brake_onset_m.median()
        def xy(d):                                    # distance along the session (m) -> map position
            t = np.interp(d, cum, car[:, 0])
            return np.interp(t, p[:, 0], p[:, 1]), np.interp(t, p[:, 0], p[:, 2])
        for r in z.itertuples():
            d = d0 + r.zone_rel * lap.length_m
            ax.scatter(*xy(d), s=90, facecolor="white", edgecolor="black", zorder=3)
            ax.annotate(str(r.zone_idx), xy(d), ha="center", va="center", fontsize=7, zorder=4)
            if np.isfinite(onset.get(r.zone_idx, np.nan)):
                ax.scatter(*xy(d - onset[r.zone_idx]), marker="^", s=40, color="tab:blue", zorder=3)
        ax.set_title(f"2023 {name}: {len(z)} zones ({lap.driver}, lap {lap.lap}, {lap.lap_time_s:.1f} s)", fontsize=10)
    h = [plt.Line2D([], [], color="tab:red", lw=2.5, label="brake on (this lap)"),
         plt.Line2D([], [], marker="o", ls="", mfc="white", mec="black", ms=9, label="zone (speed minimum)"),
         plt.Line2D([], [], marker="^", ls="", color="tab:blue", label="median brake onset")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150); plt.close(fig)


ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"], help="only the 77 pilot sessions")
ap.add_argument("--quick", action="store_true", help="3 pilot sessions, under a minute")
ap.add_argument("--zones", action="store_true", help="P2.3 on the lap table already built for this subset")
ap.add_argument("--season", type=int, help="P1.5: a later season from data/manifest_<season>.csv, into data/processed/<season>/")
args = ap.parse_args()

subset = "quick" if args.quick else str(args.season) if args.season else args.subset
out = proc(subset)

if args.zones:
    zones, zf, info = zn.build_zones(out)
    laps = lp.load_laps(out)
    zr = zones[zones.session_id.str.endswith("_R")].groupby("session_id").size()
    zf["sid"] = zf.lap_uid.str[:9]
    zf = zf.merge(laps[["lap_uid", "driver"]], on="lap_uid")
    sd = zf[zf.sid.str.endswith("_R")].groupby(["sid", "zone_idx", "driver"]).brake_onset_m.std()
    print(f"\nzones for {info['sessions']} sessions in {info['seconds']:.0f} s: {info['windows']} windows, "
          f"{info['cross_share']:.3f} cross the line; {info['laps_with_zf']} laps have zf_*")
    print(f"zones per race: min {zr.min()} max {zr.max()} mean {zr.mean():.2f} ({len(zr)} races)")
    print(f"brake onset median {zf.brake_onset_m.median():.0f} m; within-driver sd (R) median {sd.median():.1f} m, "
          f"IQR {sd.quantile(.25):.1f}-{sd.quantile(.75):.1f}")
    print("NaN share per feature:", zf[zn.ZF].isna().mean().round(3).to_dict())
    print(f"corner numbers found for {zones.corner_number.notna().mean():.3f} of the zones")
    if set(MAP) <= set(zones.session_id):
        zone_map(laps, zones, zf, results(subset) / "figures" / "zones_map.png")
    sys.exit()

m = mf.load_manifest(mf.DATA / f"manifest_{args.season}.csv") if args.season else mf.load_manifest()
if subset in ("pilot", "quick"):
    m = m[m.in_pilot]
if args.quick:
    m = m.head(3)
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
