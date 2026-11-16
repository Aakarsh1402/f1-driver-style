"""T37 (E34): 2026 against 2018-25. Are teammates harder to tell apart in the new cars, and is it the car that clips?

(1) Separability by season, one protocol for all nine. Within a season, each pair-season gets its own C1-LR (the 12
    centred lap features, C = 0.3), leave one circuit out, clean race laps only (sprints exist in some seasons and
    not in others). Matched budget: only the rounds 2026 has had, and each driver cut to 2026's median lap count
    (drawn with the seed). One accuracy per season = the mean over its pair-seasons, with the standard error over
    pairs. The wording rule was fixed before the run (TODO T37): "lowest of nine seasons" needs 2026 to be more than
    two standard errors of the difference below the next lowest season, otherwise "no clear change yet".
(2) The pairs that drove together in 2025 and in 2026, side by side.
(3) Clipping: the car slowing at full throttle with the brake off. Defined on the whole field, the threshold fixed on
    2025; then the share of full-throttle distance that is clipped, 2025 against 2026 at the circuits both raced,
    and the clipping features alone as a teammate classifier within 2026.

    python scripts/76_season.py --quick     (2025 and 2026 only, output discarded)
    python scripts/76_season.py             -> results/tables/E34.md, E34_seasons.csv, E34_clip.csv, F29
"""
import argparse
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp                                # noqa: E402
from f1style.classical import centre                                          # noqa: E402
from f1style.features import STYLE                                            # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="2025 and 2026 only, 300 laps for the threshold, output discarded")
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()
warnings.filterwarnings("ignore", category=FutureWarning)
root = results(args.subset)
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else root
SM, K, ER = 21, 8, 21                 # points of the 1024-point lap: smooth ~100 m, slope over +-8 points, edge margin
CLIP = ["clip_share", "clip_share2"]

old, new = lp.load_laps(proc(args.subset)), lp.load_laps(proc("2026"))
old["row"], new["row"] = np.arange(len(old)), np.arange(len(new))
laps = pd.concat([old, new], ignore_index=True)
if args.quick:
    laps = laps[laps.year >= 2025].reset_index(drop=True)
laps[STYLE] = centre(laps, STYLE)
X = {False: lp.load_X(proc(args.subset)), True: lp.load_X(proc("2026"))}       # keyed by "is 2026"


def loco(g, feats):
    """One pair-season, leave one circuit out; the scores as a frame evaluate.pair_table reads."""
    ps = g.pair_season.iloc[0]; is_a = (g.driver == ps.split("_")[2]).to_numpy()
    Z, grp, s = g[feats].to_numpy(), g.fold_group.to_numpy(), np.full(len(g), np.nan)
    for f in np.unique(grp):
        tr = grp != f
        if is_a[tr].all() or not is_a[tr].any():       # one driver has no other circuit: this circuit can't be scored
            continue
        ss = StandardScaler().fit(Z[tr])
        s[~tr] = LogisticRegression(C=0.3, max_iter=2000).fit(ss.transform(Z[tr]), is_a[tr]).decision_function(ss.transform(Z[~tr]))
    p = g[["lap_uid", "fold_group", "pair_season", "driver", "team_session"]].assign(s=s, key=g.lap.to_numpy())
    return p.dropna(subset=["s"])


def by_pair(r, feats):
    """Accuracy of every pair-season in r that can be scored (20 scored laps per driver)."""
    t = pd.concat([ev.pair_table(loco(g, feats)) for _, g in r.groupby("pair_season") if g.driver.nunique() == 2 and g.fold_group.nunique() > 1])
    return t[t.eligible].assign(year=lambda d: d.pair_season.str[:4].astype(int), laps=lambda d: d.nA + d.nB)


def mean_se(x):
    return dict(pairs=len(x), mean=x.mean(), se=x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan)


# ---------------------------------------------------------------- (1) separability by season
R = laps[laps.clean & (laps.ses == "R") & laps.pair_season.notna()]
r26 = R[R.year == 2026]
rounds, cap = int(r26.rnd.max()), int(r26.groupby(["pair_season", "driver"]).size().median())
rng = np.random.default_rng(args.seed)
m = R[R.rnd <= rounds]
m = m.loc[np.sort(np.concatenate([rng.choice(i, min(len(i), cap), replace=False) for i in m.groupby(["pair_season", "driver"]).groups.values()]))]
P = pd.concat([by_pair(m, STYLE).assign(budget="matched"), by_pair(R, STYLE).assign(budget="every lap")], ignore_index=True)
Y = P.groupby(["budget", "year"]).single.apply(lambda x: pd.Series(mean_se(x))).unstack()
M = Y.loc["matched"]
others = M.drop(index=2026); low = others["mean"].idxmin()
gap = others["mean"][low] - M["mean"][2026]; se_d = np.hypot(M.se[2026], M.se[low])
if M["mean"][2026] < others["mean"].min() and gap > 2 * se_d:
    verdict = f"**lowest of {len(M)} seasons**"
else:
    verdict = "**no clear change yet**"
L = ["# E34: 2026 against 2018-25 (T37)", "",
     f"{'Pilot subset for 2018-25' if args.subset else 'Full data'}, clean race laps, seed {args.seed}. Nothing here is a T1 number: "
     "every model is fitted and tested inside one season.", "",
     "## (1) Teammate separability by season", "",
     "One C1-LR per pair-season (12 centred lap features, C = 0.3), leave one circuit out, single-lap accuracy from "
     f"`evaluate.pair_table`. **Matched** = rounds 1 to {rounds} only and at most {cap} laps a driver (2026's median), so a season "
     "isn't more separable just for having more laps. Mean over pair-seasons ± its standard error.", "",
     "| season | pair-seasons | matched | every lap |", "|---|---|---|---|"]
for y in M.index:
    u = Y.loc[("every lap", y)]
    L.append(f"| {y} | {M.pairs[y]:.0f} | {M['mean'][y]:.3f} ± {M.se[y]:.3f} | {u['mean']:.3f} ± {u.se:.3f} |")
L += ["", f"2026 is {M['mean'][2026]:.3f}; the lowest earlier season is {low} at {others['mean'][low]:.3f}. The gap is {gap:+.3f}, "
      f"{gap / se_d:.1f} standard errors of the difference ({se_d:.3f}). By the rule fixed before the run: {verdict}."]

# ---------------------------------------------------------------- (2) the same two drivers in 2025 and 2026
mm = P[P.budget == "matched"].assign(pair=lambda d: d.pair_season.str.split("_").str[2:4].str.join("/"))
both = mm[mm.year == 2025].merge(mm[mm.year == 2026], on="pair", suffixes=("_25", "_26"))
L += ["", "## (2) The pairs of both 2025 and 2026", "", "The same two drivers in the old cars and the new ones, matched budget.", "",
      "| pair | 2025 | laps | 2026 | laps | change |", "|---|---|---|---|---|---|"]
L += [f"| {r.pair} | {r.single_25:.3f} | {r.laps_25:.0f} | {r.single_26:.3f} | {r.laps_26:.0f} | {r.single_26 - r.single_25:+.3f} |" for r in both.itertuples()]
if len(both) > 1:
    d = both.single_26 - both.single_25
    L += ["", f"Mean change {d.mean():+.3f} ± {d.std(ddof=1) / np.sqrt(len(d)):.3f} (standard error over the {len(d)} pairs), median "
          f"{d.median():+.3f}, lower in {(d < 0).sum()} of {len(d)}."]


# ---------------------------------------------------------------- (3) clipping
def slopes(rows, is26):
    """Per lap point: the speed's slope in km/h per 100 m (speed smoothed over ~100 m), and whether the point is
    'valid': throttle >= 98, brake off, and at least 10 points inside such a stretch."""
    x = np.asarray(X[is26][np.sort(rows.row.to_numpy())], np.float32)
    dx = rows.sort_values("row").length_m.to_numpy()[:, None] / x.shape[1]
    v = uniform_filter1d(x[:, :, 0], SM, axis=1, mode="wrap")
    slope = (np.roll(v, -K, 1) - np.roll(v, K, 1)) / (2 * K * dx) * 100
    ok = (x[:, :, 1] >= 98) & (x[:, :, 2] < 0.5)
    return slope, ok & (minimum_filter1d(ok.astype(np.uint8), ER, axis=1, mode="wrap") > 0)


C = laps[laps.clean & laps.ses.isin(["R", "Q"]) & laps.year.isin([2025, 2026])]
r25 = C[(C.year == 2025) & (C.ses == "R")]
if len(r25) and len(C[C.year == 2026]):
    s, ok = slopes(r25.sample(min(len(r25), 300 if args.quick else 3000), random_state=args.seed), False)
    t = float(np.percentile(-s[ok], 99))               # 2025 race laps: 1 valid point in 100 slows this fast
    F = []
    for is26, g in C.groupby(C.year == 2026):
        g = g.sort_values("row")
        for k in range(0, len(g), 2000):
            ch = g.iloc[k:k + 2000]; s, ok = slopes(ch, is26); n = ok.sum(1)
            with np.errstate(invalid="ignore"):
                F.append(pd.DataFrame({"lap_uid": ch.lap_uid.to_numpy(), "clip_share": ((s < -t) & ok).sum(1) / n,
                                       "clip_share2": ((s < -2 * t) & ok).sum(1) / n, "full_throttle": ok.mean(1)}))
    C = C.merge(pd.concat(F), on="lap_uid")
    G = C.groupby(["ses", "fold_group", "year"]).clip_share.mean().unstack("year").dropna()     # circuits both seasons raced
    (out / "tables").mkdir(parents=True, exist_ok=True); G.to_csv(out / "tables" / "E34_clip.csv")
    L += ["", "## (3) Is it the car that clips?", "",
          "A point of a lap is clipped if the speed (smoothed over about 100 m) is falling while the throttle is at 98% or more "
          "and the brake is off, at least 10 points (about 50 m) inside the full-throttle stretch. The threshold is the 99th "
          f"percentile of that deceleration on 2025 race laps, {t:.2f} km/h per 100 m, so in 2025 it fires on 1% of such points "
          "by construction. Share = clipped points / full-throttle points, per lap, every driver.", "",
          "| laps | circuits in both | 2025 | 2026 | ratio | circuits where 2026 is higher |", "|---|---|---|---|---|---|"]
    for ses, name in [("R", "race"), ("Q", "qualifying")]:
        if ses in G.index.get_level_values("ses"):
            g = G.loc[ses]
            L.append(f"| {name} | {len(g)} | {g[2025].mean():.2%} | {g[2026].mean():.2%} | {g[2026].mean() / g[2025].mean():.1f}× | "
                     f"{(g[2026] > g[2025]).sum()} of {len(g)} |")
    c26 = C[(C.year == 2026) & (C.ses == "R") & C.pair_season.notna()].copy()
    c26[CLIP] = centre(c26, CLIP)
    tests = {"clipping alone (2 features)": by_pair(c26, CLIP), "12 lap features": by_pair(c26, STYLE), "12 lap features + clipping": by_pair(c26, STYLE + CLIP)}
    L += ["", "**The teammate test.** C1-LR within 2026, leave one circuit out, every race lap; the clipping features are centred "
          "by session like the others.", "", "| input | pair-seasons | single-lap accuracy |", "|---|---|---|"]
    L += [f"| {k} | {len(v)} | {v.single.mean():.3f} ± {v.single.std(ddof=1) / np.sqrt(len(v)):.3f} |" for k, v in tests.items()]
else:
    L += ["", "## (3) Is it the car that clips?", "", "Not run: this subset has no 2025 race laps."]
L += ["", "Per pair-season: `E34_seasons.csv`. Clipping per circuit: `E34_clip.csv`. Figure: F29."]
(out / "tables").mkdir(parents=True, exist_ok=True)
(out / "tables" / "E34.md").write_text("\n".join(L) + "\n")
P.to_csv(out / "tables" / "E34_seasons.csv", index=False)
print("\n".join(L))

import matplotlib                                                             # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402
from f1style import plots                                                     # noqa: E402
st = plots.use_style("report")
fig, ax = plt.subplots(figsize=st["fig"], constrained_layout=True)
for y in M.index:
    col = plots.MODERN if y == 2026 else plots.CLASSICAL
    ax.plot(np.full(len(mm[mm.year == y]), y), mm[mm.year == y].single, "o", ms=3, color=plots.BASE, zorder=1)
    ax.errorbar(y, M["mean"][y], yerr=M.se[y], fmt="o", color=col, ms=8, lw=1.5, capsize=3, zorder=3)
ax.axhline(0.5, color=plots.BASE, lw=1, zorder=0); ax.set_xticks(list(M.index)); ax.grid(axis="y")
ax.set_xlabel("season (2026: the new regulations)"); ax.set_ylabel("teammate accuracy within the season\n(mean over pairs ± s.e.; grey: each pair)")
d = out / "figures"; d.mkdir(parents=True, exist_ok=True)
fig.savefig(d / "F29.png", dpi=200); fig.savefig(d / "F29.pdf", metadata={"CreationDate": None}); plt.close(fig)
print(f"F29: {d / 'F29.png'}")
