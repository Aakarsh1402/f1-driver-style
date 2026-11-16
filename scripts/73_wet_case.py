"""T23 (PLAN P11.5, cut to one race on 16 Nov): a wet-race case study for the rain slide.

The race is picked by a rule, before any model is looked at: the race session where a teammate pair has the most
wet-clean laps (the smaller of the two drivers' counts; ties by the pair's total). Then, for that pair:
  1. position by lap (the raw Position column);
  2. pace: lap-time difference on the laps both drove wet-clean;
  3. where the time came from: time per grid point from the speed trace (dt = ds / v), summed over the braking-zone
     windows (-300 m to +200 m around each zone, as zones.py cuts them) and over the rest of the lap;
  4. the risk parts of E29 on these laps, where they exist;
  5. how E30's models do on exactly these laps.
A separate file from 72_wet.py (the plan said `72_wet.py --cases`): it trains nothing and 72_wet.py is long enough.

    python scripts/73_wet_case.py [--quick | --subset pilot]   -> results/tables/E30_case.md, figure F21
"""
import argparse
import pickle
import sys
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, plots, zones as zn            # noqa: E402
from f1style.paths import RAW, proc, results                                  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="same run (it takes seconds), output discarded")
args = ap.parse_args()
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
ARMS = [("C1-LR", "dry"), ("C2", "dry"), ("C2", "wet_ft"), ("M1", "dry"), ("M1", "pooled"), ("M1", "wet"), ("M1", "wet_ft")]

laps = lp.load_laps(proc(args.subset)); X = lp.load_X(proc(args.subset))
laps["row"] = np.arange(len(laps))
laps = laps.merge(pd.read_csv(proc(args.subset) / "wet_laps.csv.gz"), on="lap_uid", how="left")
W = laps[laps.wet_clean.eq(True) & (laps.condition == "wet") & (laps.ses == "R") & laps.pair_season.notna()]

# ---------------------------------------------------------------- the race, by the rule
c = W.groupby(["session_id", "event", "pair_season", "driver"]).size().rename("n").reset_index()
g = c.groupby(["session_id", "event", "pair_season"]).n.agg(["min", "sum", "size"]).reset_index()
g = g[g["size"] == 2].sort_values(["min", "sum"], ascending=False).reset_index(drop=True)
sid, event, ps = g.loc[0, ["session_id", "event", "pair_season"]]
A, B = ps.split("_")[2:4]
q = W[(W.session_id == sid) & (W.pair_season == ps)]
both = np.intersect1d(q[q.driver == A].lap, q[q.driver == B].lap)
qa, qb = (q[(q.driver == d) & q.lap.isin(both)].sort_values("lap") for d in (A, B))
L = [f"# E30 case study: {event} {sid[:4]}, {A} and {B} (T23)", "",
     "The race was picked by a rule fixed before any model was looked at: the race where a teammate pair has the most "
     "wet-clean laps (the smaller of the two drivers' counts, ties by the pair's total). The first five:", "",
     "| race | pair | wet-clean laps (smaller count) | both drivers |", "|---|---|---|---|"]
L += [f"| {r.event} {r.session_id[:4]} | {r.pair_season.split('_', 2)[2].replace('_', ' / ')} | {r['min']} | {r['sum']} |" for _, r in g.head(5).iterrows()]

# ---------------------------------------------------------------- 1. position, 2. pace
raw = pickle.load(open(RAW / f"{sid}.pkl", "rb"))["laps"]
pos = {d: raw[raw.Driver == d].sort_values("LapNumber")[["LapNumber", "Position"]].dropna() for d in (A, B)}
d = qa.lap_time_s.to_numpy() - qb.lap_time_s.to_numpy()
fast, slow = (A, B) if np.median(d) < 0 else (B, A)
L += ["", "## 1. Position and 2. pace", "",
      "| driver | first lap | last lap | wet-clean laps |", "|---|---|---|---|"]
L += [f"| {k} | P{int(pos[k].Position.iloc[0])} | P{int(pos[k].Position.iloc[-1])} | {(q.driver == k).sum()} |" for k in (A, B)]
L += ["", f"On the {len(both)} laps both drove wet-clean, {fast} was faster on {(np.sign(d) == np.sign(np.median(d))).mean():.0%} "
          f"of them; median gap {abs(np.median(d)):.3f} s a lap, mean {abs(d.mean()):.3f} s."]

# ---------------------------------------------------------------- 3. where the time came from
length = float(q.length_m.median()); ds = length / X.shape[1]


def lap_seconds(rows):                                  # mean time spent at each grid point, s
    v = np.clip(np.asarray(X[rows.row.to_numpy()][:, :, 0], np.float64), 10, None)
    return (ds / (v / 3.6)).mean(0)


qf, qs = (qa, qb) if fast == A else (qb, qa)
gain = lap_seconds(qs) - lap_seconds(qf)                # > 0 where the faster driver gains
Z = zn.load_zones(proc(args.subset)); Z = Z[Z.session_id == sid].reset_index(drop=True)
at = (np.arange(X.shape[1]) + 0.5) * ds
off = (at[:, None] - Z.zone_rel.to_numpy()[None] * length + length / 2) % length - length / 2    # m from each zone
inwin = (off >= -300) & (off < 200)
near = np.where(inwin.any(1), np.abs(np.where(inwin, off, np.inf)).argmin(1), -1)
Z["gain_s"] = [gain[near == k].sum() for k in range(len(Z))]
top = Z.reindex(Z.gain_s.abs().sort_values(ascending=False).index).head(5)
L += ["", "## 3. Where the time came from", "",
      f"Time at each of the 1024 grid points from the speed trace (dt = ds / v), averaged over the same {len(both)} laps "
      f"for both. It adds up to {gain.sum():.3f} s a lap for {fast} (the lap times say {abs(d.mean()):.3f} s). "
      f"The braking-zone windows cover {inwin.any(1).mean():.0%} of the lap and hold {gain[near >= 0].sum():+.3f} s of it; "
      f"the rest of the lap holds {gain[near < 0].sum():+.3f} s.", "",
      f"| corner | apex speed (km/h) | {fast}'s gain (s a lap) |", "|---|---|---|"]
L += [f"| T{int(r.corner_number) if pd.notna(r.corner_number) else '?'} | {r.apex_speed_kmh:.0f} | {r.gain_s:+.3f} |" for _, r in top.iterrows()]

# ---------------------------------------------------------------- 4. the risk parts (E29)
f = proc(args.subset) / "lap_risk.csv.gz"
R = q.merge(pd.read_csv(f), on="lap_uid") if f.exists() else q.iloc[:0].assign(C=[], K=[], risk=[])
L += ["", "## 4. Risk parts (E29)", ""]
if R.groupby("driver").size().reindex([A, B]).fillna(0).min() >= 10:
    L += ["| driver | laps | commitment C | corrections K | risk index |", "|---|---|---|---|---|"]
    L += [f"| {k} | {len(r)} | {r.C.mean():.3f} | {r.K.mean():.3f} | {r.risk.mean():+.3f} |" for k, r in R.groupby("driver")]
else:
    L += ["Not available: the risk table covers the §3.3 clean laps only, and laps on intermediates are wet-clean, "
          f"not clean ({len(R)} of these {len(q)} laps are in it)."]

# ---------------------------------------------------------------- 5. the models on these laps
L += ["", "## 5. E30's models on these laps", "",
      f"Single-lap balanced accuracy on this pair's wet-clean laps in this race (seed 0). The arms are E30's: `dry` "
      "never saw a wet lap in training, `pooled` saw both, `wet` saw wet laps only, `wet_ft` is `dry` fine-tuned on wet laps.", "",
      "| model | arm | accuracy | laps scored |", "|---|---|---|---|"]
for model, arm in ARMS:
    files = sorted((results(args.subset) / "preds").glob(f"E30__{model}__{arm}__f*__s0.csv.gz"))
    p = pd.concat([pd.read_csv(x) for x in files]) if files else pd.DataFrame({"lap_uid": [], "s": []})
    p = p[p.lap_uid.isin(q.lap_uid)].drop_duplicates("lap_uid")
    if len(p):
        t = ev.pair_table(ev.join_laps(p[["lap_uid", "s"]], laps), min_laps=10).iloc[0]
        L.append(f"| {model} | {arm} | {t.single:.3f} | {int(t.nA + t.nB)} |")
    else:
        L.append(f"| {model} | {arm} | – | 0 |")

# ---------------------------------------------------------------- F21
plots.use_style()
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.33, 6))
for k, col in ((A, plots.DRIVER_A), (B, plots.DRIVER_B)):
    a1.plot(pos[k].LapNumber, pos[k].Position, color=col, lw=2.5, label=k)
a1.invert_yaxis(); a1.yaxis.set_major_locator(plt.MaxNLocator(integer=True)); a1.set_xlabel("lap"); a1.set_ylabel("position"); a1.legend(frameon=False)
a1.set_title(f"{event} {sid[:4]}: position by lap")
x, y = plots.track_xy(sid, qf.nsmallest(1, "lap_time_s").iloc[0])
ms = 1000 * uniform_filter1d(gain, 21, mode="wrap")     # smoothed over ~100 m
m = np.abs(ms).max()
sc = a2.scatter(x, y, c=ms, cmap="coolwarm_r", vmin=-m, vmax=m, s=14)
for _, r in top.head(3).iterrows():
    i = int(r.zone_rel * X.shape[1]) % X.shape[1]
    a2.annotate(f"T{int(r.corner_number) if pd.notna(r.corner_number) else '?'} {r.gain_s:+.2f} s", (x[i], y[i]), fontsize=12,
                xytext=(8, 8), textcoords="offset points")
a2.set_aspect("equal"); a2.axis("off")
fig.colorbar(sc, ax=a2, shrink=0.7, label=f"{fast}'s gain on {slow} per grid point (ms; blue = {fast} faster)")
a2.set_title(f"Where {fast} found {gain.sum():.2f} s a lap")
fig.tight_layout()
if args.quick:
    fig.savefig(out / "F21.png", dpi=100)
else:
    plots.save(fig, "F21", args.subset)
(out / "tables").mkdir(parents=True, exist_ok=True)
(out / "tables" / "E30_case.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
