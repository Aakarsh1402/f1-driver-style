"""T08 (PLAN P11.4): lap weather, wet-clean laps, the condition label and the temperature strata.

    python scripts/02_weather.py --quick            -> data/processed/quick/   (3 sessions, smoke test)
    python scripts/02_weather.py --subset pilot     -> data/processed/pilot/
    python scripts/02_weather.py                    -> data/processed/

It reads laps.csv.gz, zones.csv, the raw pkl laps and the _wx.pkl weather (T01), and writes only new files:
lap_weather.csv.gz, wet_laps.csv.gz, session_weather.csv, zone_features_wet.csv.gz + X_zone_wet.npy (the zone
windows of the wet-clean laps that aren't clean) and WEATHER_INFO.json (the checks below).
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp, wet, zones as zn                            # noqa: E402
from f1style.paths import proc                                              # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"], default=None)
ap.add_argument("--quick", action="store_true", help="the 3-session quick build in data/processed/quick/")
args = ap.parse_args()
out = proc("quick" if args.quick else args.subset)
t_start = time.time()
print(f"{time.strftime('%F %T')} start, {out}", flush=True)
laps = lp.load_laps(out)
zones = zn.load_zones(out)

# 1. lap weather
lw = wet.lap_weather(laps)
sw = wet.session_weather(laps, lw)
no_wx = sw.track_temp_median.isna()
print(f"sessions {len(sw)}, without weather {int(no_wx.sum())}: {sorted(sw.session_id[no_wx])[:10]}")
age = lw.wx_age_s
print(f"laps with a sample inside {np.mean(age == 0):.3f}, from an earlier sample {np.mean(age > 0):.3f} "
      f"(age median {age[age > 0].median():.0f} s, max {age.max():.0f} s), NaN {age.isna().mean():.4f}")
print(f"feed ends before the last lap in {int((sw.wx_end_gap_s > 0).sum())} sessions "
      f"(worst {sw.wx_end_gap_s.max():.0f} s)")

# 2. wet-clean laps, gated on reproducing §3.3's clean flag from the raw laps
flags = wet.wet_flags(laps)
clean_again = ~(flags.inaccurate | flags.deleted | flags.slow)
mism = int((clean_again != laps.clean).sum())
assert mism == 0, f"re-derived flags miss the lap table's clean on {mism} laps"
wl = wet.wet_laps(laps, flags)
assert not (laps.clean & ~wl.wet_clean).any(), "a clean lap lost wet_clean"
single = laps.groupby("session_id").compound.transform(lambda c: wet.tyre_class(c).nunique() == 1)
assert (wl.wet_clean[single] == laps.clean[single]).all(), "wet_clean != clean in a one-class session"
pk, pkw = laps.push_k[single & laps.clean], wl.push_k_wet[single & laps.clean]
assert np.allclose(pk, pkw), "push_k_wet != push_k in a one-class session"

is_wet = wl.condition == "wet"
cnt = dict(wet_relaxed=int(is_wet.sum()), wet_relaxed_by_ses=laps[is_wet].groupby("ses").size().to_dict(),
           wet_clean_before=int((is_wet & laps.clean).sum()), wet_wet_clean=int((is_wet & wl.wet_clean).sum()),
           slick_wet_clean_not_clean=int((~is_wet & wl.wet_clean & ~laps.clean).sum()),
           unknown_compound=int((~laps.compound.isin(["SOFT", "MEDIUM", "HARD", "SUPERSOFT", "ULTRASOFT",
                                                      "HYPERSOFT", *wet.WET])).sum()))
print("wet relaxed", cnt["wet_relaxed"], cnt["wet_relaxed_by_ses"], "| wet & clean (§3.3)", cnt["wet_clean_before"],
      "| wet & wet-clean", cnt["wet_wet_clean"], "| slick laps wet-clean but not clean", cnt["slick_wet_clean_not_clean"])
case = {}
for sid in ("2019_11_R", "2024_09_R", "2025_12_R", "2024_21_R", "2020_14_R"):
    m = laps.session_id == sid
    if m.any():
        case[sid] = dict(clean_wet=int((m & is_wet & laps.clean).sum()), wet_clean_wet=int((m & is_wet & wl.wet_clean).sum()))
print("case sessions (clean wet -> wet-clean wet):", case)

# 3. the condition label against the rain flag (also a check that the weather and lap clocks line up)
has = lw.rain.notna()
rain_share = dict(wet_laps=float(lw.rain[has & is_wet].mean()), slick_laps=float(lw.rain[has & ~is_wet].mean()),
                  slick_laps_in_rain=int((has & ~is_wet & (lw.rain == 1)).sum()))
print(f"rain = True on {rain_share['wet_laps']:.3f} of inter/wet laps and {rain_share['slick_laps']:.4f} of slick laps "
      f"({rain_share['slick_laps_in_rain']} slick laps in the rain stay 'dry')")

# 4. temperature strata for T10: tertile edges of the session median track temperature, label-free
edges = np.quantile(sw.track_temp_median.dropna(), [1 / 3, 2 / 3])
sw["temp_stratum"] = np.where(sw.track_temp_median.isna(), None,
                              np.select([sw.track_temp_median < edges[0], sw.track_temp_median < edges[1]],
                                        ["cool", "mid"], "hot"))
print(f"track-temperature tertile edges {edges.round(1).tolist()} °C over {int(sw.track_temp_median.notna().sum())} sessions")

# 5. zone windows and features for the wet-clean laps that aren't clean, after a regression check on clean laps
zf = zn.load_zone_features(out)
probe = laps[laps.clean].groupby("session_id").head(3).head(30)
f_probe, _ = wet.zone_features_for(probe, zones)
ref = zf[zf.lap_uid.isin(set(probe.lap_uid))].reset_index(drop=True)
pd.testing.assert_frame_equal(f_probe.reset_index(drop=True), ref[f_probe.columns], check_exact=True,
                              check_dtype=False)
extra = laps[wl.wet_clean & ~laps.clean]
f_wet, X_wet = wet.zone_features_for(extra, zones)
print(f"zone check on {len(probe)} clean laps: identical; {len(extra)} extra wet-clean laps -> {len(f_wet)} windows")

lw.insert(0, "lap_uid", laps.lap_uid)
lw.to_csv(out / "lap_weather.csv.gz", index=False)
wl.to_csv(out / "wet_laps.csv.gz", index=False)
sw.to_csv(out / "session_weather.csv", index=False)
f_wet.to_csv(out / "zone_features_wet.csv.gz", index=False)
np.save(out / "X_zone_wet.npy", X_wet)
info = dict(date=time.strftime("%F %T"), seconds=round(time.time() - t_start, 1), laps=len(laps),
            sessions=len(sw), sessions_no_weather=int(no_wx.sum()), max_age_s=wet.MAX_AGE_S,
            laps_no_weather=int(lw.track_temp.isna().sum()), share_sample_inside=float(np.mean(age == 0)),
            age_median_s=float(age[age > 0].median()), feed_ends_early=int((sw.wx_end_gap_s > 0).sum()),
            rain=rain_share, temp_edges=edges.round(2).tolist(), cases=case, extra_laps=len(extra),
            extra_windows=len(f_wet), **cnt)
(out / "WEATHER_INFO.json").write_text(json.dumps(info, indent=1) + "\n")
print(f"{time.strftime('%F %T')} done in {time.time() - t_start:.0f} s")
