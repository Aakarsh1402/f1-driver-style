"""Checks for f1style/wet.py (T08): the weather window of a lap, its fallback to an earlier sample, the age
cutoff, the tyre class and push_k_wet, on synthetic data.

    python tests/test_wet.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import wet                                                        # noqa: E402

# one sample a minute from t = 0 to 600 s; rain only at t = 120; track temperature = t / 10
t = np.arange(0, 601, 60.0)
feed = pd.DataFrame(dict(t=t, TrackTemp=t / 10, AirTemp=20.0, Humidity=50.0, WindSpeed=1.0, Rainfall=t == 120))
wet.load_weather = lambda sid: feed if sid == "S1" else None
laps = pd.DataFrame(dict(session_id=["S1", "S1", "S1", "S1", "S2"],
                         t_start=[100, 130, 900, -50, 100], t_end=[190, 170, 990, -10, 190]))
lw = wet.lap_weather(laps)
# lap 0 holds the samples at 120 and 180
assert lw.rain[0] == 1 and lw.track_temp[0] == 15 and lw.wx_age_s[0] == 0
# lap 1 holds none, so it takes the sample at 120, 10 s before it starts
assert lw.rain[1] == 1 and lw.track_temp[1] == 12 and lw.wx_age_s[1] == 10
# lap 2's last earlier sample (600) is 300 s old, beyond MAX_AGE_S; lap 3 has none; S2 has no weather
assert wet.MAX_AGE_S < 300 and lw.iloc[2:].isna().all().all()
print("weather window, earlier-sample fallback and age cutoff behave as documented")

c = wet.tyre_class(pd.Series(["SOFT", "INTERMEDIATE", "WET", None, "UNKNOWN", "HYPERSOFT"]))
assert c.tolist() == ["slick", "wet", "wet", "slick", "slick", "slick"]
L = pd.DataFrame(dict(lap_uid=list("abcde"), session_id="S1", driver=["X", "X", "X", "Y", "X"],
                      t_end=[30.0, 10.0, 20.0, 5.0, 40.0], compound=["WET", "WET", "SOFT", "WET", "WET"]))
F = pd.DataFrame(dict(inaccurate=False, deleted=[False, False, False, False, True], slow_wet=[False, False, True, False, False],
                      tyre_class=wet.tyre_class(L.compound)))
wl = wet.wet_laps(L, F)
assert wl.wet_clean.tolist() == [True, True, False, True, False]
assert wl.condition.tolist() == ["wet", "wet", "dry", "wet", "wet"]
assert wl.push_k_wet.tolist()[:2] == [2.0, 1.0] and wl.push_k_wet[3] == 1.0 and wl.push_k_wet[[2, 4]].isna().all()
print("tyre class, condition and push_k_wet behave as documented")
print("all wet checks passed")
