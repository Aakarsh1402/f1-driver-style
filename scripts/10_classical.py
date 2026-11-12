"""P4.1-P4.3: classical models on T1 (unseen circuits). E01 = pace baseline C0 and per-pair C1; E02 = global
teammate-masked logistic regression C2; E05/E06 = E01/E02 on the clean-air and Q splits (no retraining);
E07 = C1-LR and C2 trained on each feature family. P4.4: E08 = C1-LR and C2 on STYLE + the zone features;
E09 = eigen-braking-zones (C3): PCA on the zone windows, then per-pair LR on each lap's mean PC scores.
P5.5 (classical half): E10 = C2's unmasked analogue on T4, one multinomial LR over every driver, scored N-way.
TODO T03: E01 also has two stronger pace baselines, model C0 with variants pace3 (lap time, top and mean speed) and
pace_adj (lap time corrected for fuel and tyres); the original C0 keeps the variant name style.
TODO T03b: E01 C2 on the lap time alone (variant lap_time); E23 = C1-LR and C2 on the 12 lap features recomputed from
the lap's 1024-point grid and from its 200-point resample (variants grid1024, grid200), next to M1 at 200 points.
TODO T11 (P8.1): E16 = C2 on T2a, unseen circuit and future season: trained on 2018-23 at T1's training circuits,
tested on 2024-25 at its test circuits (evaluate.scored_laps(t2a=...)). Variant style_t1 is E02 on the same laps,
so the drop from seeing the season is read off one table.

    python scripts/10_classical.py --exp E01 E02 E05 E06 E07 --subset pilot   (compare with PLAN Appendix G3)
    python scripts/10_classical.py --exp E01 E02 E05 E06 E07                  (full data)
    python scripts/10_classical.py --exp E08 E09                              (needs 02_build_dataset.py --zones)
    python scripts/10_classical.py --exp E10                                  (N-way; summarised by summarise_nway)
    python scripts/10_classical.py --exp E01 E02 --subset pilot --quick   (fold 0, 50 draws, nothing kept)
    python scripts/10_classical.py --exp E01 --pace                       (T03/T03b: only the new pace baselines)
    python scripts/10_classical.py --exp E23                              (T03b: features from the grids)
    python scripts/10_classical.py --exp E16                              (T11: T2a, after E02)
    python scripts/10_classical.py --exp E15 --subset pilot --e15 speed200 stb200   (T20: G check, minutes)
    python scripts/10_classical.py --exp E15                              (T20: 1-NN and DTW windows on T2b, ~3.5 h)
"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import torch
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import dtw, evaluate as ev, laps as lp, lineups, plots, splits, zones as zn   # noqa: E402
from f1style.data_torch import resample                                       # noqa: E402
from f1style.classical import c2_scores, centre, fit_c2, fit_pair_models, teammate_mask   # noqa: E402
from f1style.features import GEAR_RPM, PACE, PEDAL, STYLE, lap_features                              # noqa: E402
from f1style.paths import RUNS, SPLITS, proc, results                         # noqa: E402

LAMBDAS = (0.0, 1e-5, 1e-4, 1e-3)                    # PLAN §3.8
# PLAN Appendix G3 (pilot subset): single-lap / same-lap pairs, for R, Q and R clean air
G3 = {"C0": [(.530, .592), (.554, .618), (.521, .604)], "C1-LR": [(.851, .926), (.770, .848), (.841, .910)],
      "C1-LDA": [(.857, .932), (.779, .841), (.846, .915)], "C1-SVM": [(.838, .913), (.777, .843), (.830, .897)],
      "C1-RF": [(.836, .910), (.761, .825), (.829, .895)], "C2": [(.834, .923), (.764, .818), (.831, .915)]}
FAMILIES = {"pedal": PEDAL, "gear_rpm": GEAR_RPM, "style": STYLE, "style_pace": STYLE + PACE,     # E07
            "style_uncentred": [f + "_u" for f in STYLE]}
ZFC = ["zf_" + f for f in zn.ZF]                     # E08: the zone features averaged over the lap's zones
PCS = [f"pc{j}" for j in range(1, 9)]                # E09: each lap's mean score on the 8 eigen-zones
PACE_VARIANTS = {"pace3": PACE, "pace_adj": ["lap_time_adj"]}                  # T03: C0's two stronger versions

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E01", "E02", "E05", "E06", "E07", "E08", "E09", "E10", "E15", "E16", "E23"],
                required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0 only, 50 bootstrap/permutation draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
ap.add_argument("--e15", nargs="+", choices=["speed200", "speed1024", "stb200"],
                default=["speed200", "speed1024", "stb200"], help="E15: which distance sets (the pilot check needs speed200)")
ap.add_argument("--pace", action="store_true", help="E01: only T03's two pace baselines; E01's other files stay as they are")
ap.add_argument("--season", type=int, help="T13: E01's pace breakdown within a later season (data/processed/<season>/), "
                "leave-one-circuit-out over its circuits; writes results/tables/E01_pace_<season>.csv")
args = ap.parse_args()
torch.set_num_threads(8)
run_folds = [0] if args.quick else (list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds
                                    else [int(k) for k in args.folds.split(",")])
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
draws = 50 if args.quick else 1000                   # bootstrap and permutation draws

t0 = time.time()
laps = lp.load_laps(proc(str(args.season)) if args.season else proc(args.subset))
folds = splits.load_split("t1_folds.json")
sc = ev.scored_laps(laps, folds)
split_of = sc.set_index("lap_uid").split
t2a = splits.load_split("t2a.json")
sc16 = ev.scored_laps(laps, folds, t2a=t2a) if "E16" in args.exp else None   # T11: a subset of sc
c = laps[laps.clean].copy()
u = c[STYLE].fillna(c.groupby("session_id")[STYLE].transform("mean"))      # E07's uncentred copy; NaN as in centre()
cols = STYLE + PACE + (ZFC if ZFC[0] in c else [])
c[cols] = centre(c, cols).to_numpy()                                        # centred by the session's clean laps
c[FAMILIES["style_uncentred"]] = u.to_numpy()


def pace_adjusted(c):
    """T03: lap time corrected for fuel and tyres. Per session, an OLS of lap_time_s on t_end (fuel burn in R/S, track
    evolution in Q), tyre_life and compound dummies over every driver's clean laps; the residual is the feature.
    It uses no labels, so like the session centring it is transductive, not a leak."""
    adj = pd.Series(np.nan, index=c.index)
    for _, g in c.groupby("session_id"):
        life = g.tyre_life.fillna(g.tyre_life.median()).fillna(0.0)
        comp = pd.get_dummies(g.compound.fillna("UNKNOWN"), drop_first=True, dtype=float).to_numpy()
        A = np.column_stack([np.ones(len(g)), g.t_end.to_numpy(), life.to_numpy(), comp])
        y = g.lap_time_s.to_numpy()
        adj[g.index] = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
    return adj


c["lap_time_adj"] = pace_adjusted(c)
GRIDS = {"grid1024": 1024, "grid200": 200}            # E23 (T03b)


def grid_features(N):
    """T03b: the 12 lap features from a lap's N-point grid instead of its raw ~4 Hz samples. Each grid point becomes a
    pseudo sample at s_i = (i + 0.5)/N x length_m, with time from dt_i = ds / v_i, and the unchanged
    features.lap_features reads it (DRS as zeros). Cached in data/processed, since it takes minutes."""
    f = proc(args.subset) / f"grid{N}_features.csv.gz"
    if f.exists():
        return pd.read_csv(f, index_col="lap_uid")
    X = lp.load_X(proc(args.subset)); rows = c.index.to_numpy(); out = []
    for i in range(0, len(rows), 5000):
        x = X[rows[i:i + 5000]].astype(np.float32)   # (n, 1024, 5): speed, throttle, brake, gear, rpm
        x = resample(x, N) if N != x.shape[1] else x
        for j, L in enumerate(c.length_m.to_numpy()[i:i + 5000]):
            v, thr, brk, gear, rpm = x[j].T
            t = np.cumsum(L / N / (np.maximum(v, 1.0) / 3.6))             # time at each point; v >= 1 km/h
            out.append(lap_features(np.column_stack([t, v, rpm, gear, thr, brk, np.zeros(N)])))
    F = pd.DataFrame(out, index=c.lap_uid.to_numpy())[STYLE].rename_axis("lap_uid")
    F.to_csv(f)
    return F


if "E23" in args.exp:
    for v, N in GRIDS.items():
        g = grid_features(N).reindex(c.lap_uid).set_axis(c.index)
        gcols = [f"{v}_{s}" for s in STYLE]
        c[gcols] = g.to_numpy()
        c[gcols] = centre(c, gcols).to_numpy()       # centred by the session's clean laps, as in E01
    print(f"E23: lap features from the 1024- and 200-point grids ({time.time() - t0:.0f} s)")
drivers = sorted(laps.driver.unique()); D = {d: i for i, d in enumerate(drivers)}
mask = teammate_mask(c, drivers); c["row"] = np.arange(len(c))


def pace_within_season(season):
    """T13: E01's C0 (lap time, pace3, pace_adj) and C1-LR within one later season, leave-one-circuit-out over its
    circuits: each circuit's clean R and Q laps are scored by models trained on the season's other circuits (clean
    R+S laps; fit_pair_models skips a pair with < 100 of them). This is not T1's split: the models have seen the
    same cars and drivers that season, so it is the within-season bound, kept apart from T1's numbers. Per
    pair-season R accuracies come from evaluate.pair_table."""
    P = []
    for g in sorted(c.fold_group.unique()):
        tr, te = c[c.ses.isin(["R", "S"]) & (c.fold_group != g)], c[(c.fold_group == g) & c.ses.isin(["R", "Q"])]
        P.append(fit_pair_models(tr, te, STYLE, seed=args.seed, models=["C0", "C1-LR"]).assign(variant="style"))
        for variant, pcols in PACE_VARIANTS.items():
            P.append(fit_pair_models(tr, te, STYLE, seed=args.seed, models=["C0"], c0_cols=pcols).assign(variant=variant))
    P = pd.concat(P, ignore_index=True)
    runs = RUNS / f"E01_{season}"; runs.mkdir(parents=True, exist_ok=True)
    P.to_csv(runs / f"scores_s{args.seed}.csv.gz", index=False)
    T = lineups.pace_gaps(laps)
    for (model, variant), g in P.groupby(["model", "variant"]):
        name = {"C1-LR": "C1-LR", "style": "C0 lap time"}.get(model if model == "C1-LR" else variant, f"C0 {variant}")
        e = ev.join_laps(g[["lap_uid", "s"]], laps)
        t = ev.pair_table(e[e.ses == "R"]).set_index("pair_season")
        T = T.join(t[["single", "pairs", "f1", "nA", "nB", "eligible"]].add_prefix(f"{name}|"), how="outer")
    path = results() / "tables" / f"E01_pace_{season}.csv"
    T.rename_axis("pair_season").reset_index().to_csv(path, index=False)
    ok = T[T["C0 lap time|eligible"].eq(True)]
    print(f"{season}: {len(P)} scores over {c.fold_group.nunique()} circuits; {len(ok)} eligible pair-seasons; wrote {path}")
    print(ok[["gap"] + [col for col in ok.columns if col.endswith("|single")]].round(3).to_string())


if args.season:
    pace_within_season(args.season)
    sys.exit()
print(f"{len(c)} clean laps, {len(drivers)} drivers, scored set {len(sc)} laps ({time.time() - t0:.0f} s)")


def train_val_test(k, future=False):
    """Fold k of T1; future (E16, T2a): training and validation laps of the train seasons only, test laps of sc16."""
    f = folds[str(k)]
    yr = c.year.isin(t2a["train_seasons"]) if future else True
    tr = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["train"]) & yr]
    va = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["val"]) & yr]
    s = sc16 if future else sc
    te = c[c.lap_uid.isin(s[s.fold == k].lap_uid)]
    return tr, va, te


def pick_lambda(name, cols, future=False):
    """λ for C2 from fold 0's validation circuits only (masked accuracy), then fixed for every fold."""
    tr, va, _ = train_val_test(0, future)
    ss = StandardScaler().fit(tr[cols]); acc = {}
    for lam in LAMBDAS:
        W = fit_c2(ss.transform(tr[cols]), tr.driver.map(D).to_numpy(), mask[tr.row], lam)
        L = ss.transform(va[cols]) @ W; L[~mask[va.row]] = -np.inf
        acc[lam] = float((L.argmax(1) == va.driver.map(D).to_numpy()).mean())
    print(f"C2 lambda ({name}{', T2a' if future else ''}) on fold-0 validation:", {k: round(v, 4) for k, v in acc.items()}, "->",
          max(acc, key=acc.get))
    return max(acc, key=acc.get)


def c2_preds(tr, te, cols, lam):
    ss = StandardScaler().fit(tr[cols])
    W = fit_c2(ss.transform(tr[cols]), tr.driver.map(D).to_numpy(), mask[tr.row], lam)
    a = te.pair_season.str.split("_").str[2].map(D).to_numpy(); b = te.pair_season.str.split("_").str[3].map(D).to_numpy()
    s = c2_scores(ss.transform(te[cols]), W, a, b)
    return pd.DataFrame({"lap_uid": te.lap_uid.to_numpy(), "s": s, "split": te.ses.to_numpy()})


if "E09" in args.exp:
    # the speed, throttle and brake channels of every zone window, minus the mean window of its (session, zone):
    # label-free, like the session centring of the lap features
    zi = pd.read_csv(proc(args.subset) / "zone_index.csv.gz")
    Xz = zn.load_X_zone(proc(args.subset))[:, :, :3].astype(np.float32)
    for rows in zi.groupby([zi.lap_uid.str[:9], zi.zone_idx]).indices.values():
        Xz[rows] -= Xz[rows].mean(0)
    print(f"E09: {len(Xz)} zone windows centred ({time.time() - t0:.0f} s)")


def nway_preds(tr, te):
    """E10 (T4): multinomial LR (C = 0.3, PLAN P5.5) over every driver of the training laps, on standardised centred
    STYLE, with no teammate mask. One logit_<DRV> column per driver of the data; a driver absent from this fold's
    training stays NaN and can't be predicted. s = logit_A - logit_B, the score C2 would use; summarise_nway ignores it."""
    ss = StandardScaler().fit(tr[STYLE])
    lr = LogisticRegression(C=0.3, max_iter=2000).fit(ss.transform(tr[STYLE]), tr.driver)
    L = pd.DataFrame(lr.decision_function(ss.transform(te[STYLE])), columns=lr.classes_, index=te.index)
    L = L.reindex(columns=drivers).round(4)           # 4 decimals: ~50 columns at full precision is 10 MB a fold
    a, b = te.pair_season.str.split("_").str[2], te.pair_season.str.split("_").str[3]
    s = L.to_numpy()[np.arange(len(te)), a.map(D)] - L.to_numpy()[np.arange(len(te)), b.map(D)]
    print(f"E10: {len(lr.classes_)} drivers, {lr.n_iter_[0]} iterations")
    return pd.concat([te[["lap_uid"]].assign(s=s, split=te.ses), L.add_prefix("logit_")], axis=1)


def eigen_zones(tr):
    """E09 (C3): PCA(8) on <= 50k of the training laps' windows, standardised per channel with their statistics.
    Returns every lap's mean score over its zones, and what the figure needs."""
    t = np.flatnonzero(zi.lap_uid.isin(tr.lap_uid).to_numpy())
    s = np.sort(np.random.default_rng(args.seed).choice(t, min(50_000, len(t)), replace=False))
    mu, sd = Xz[s].mean((0, 1)), Xz[s].std((0, 1))
    pca = PCA(8, random_state=args.seed).fit(((Xz[s] - mu) / sd).reshape(len(s), -1))
    Z = np.concatenate([pca.transform(((Xz[i:i + 100_000] - mu) / sd).reshape(-1, 300))
                        for i in range(0, len(Xz), 100_000)])
    pcs = pd.DataFrame(Z, columns=PCS).groupby(zi.lap_uid.to_numpy()).mean()
    base = zn.load_X_zone(proc(args.subset))[s][:, :, :3].astype(np.float32).mean(0)   # a typical, uncentred zone
    return pcs, pca, sd, base


def plot_pcs(pca, sd, base, path):
    """F-PCA: the typical zone moved by -2 and +2 sd along each of PCs 1-4, per channel."""
    fig, axes = plt.subplots(3, 4, figsize=(14, 7.5), sharex=True, sharey="row")
    m = pca.mean_.reshape(100, 3)
    for j in range(4):
        v = pca.components_[j].reshape(100, 3) * 2 * np.sqrt(pca.explained_variance_[j])
        for ch, name in enumerate(["speed (km/h)", "throttle (%)", "brake"]):
            ax = axes[ch, j]
            ax.plot(zn.OFF, base[:, ch], color="0.6", lw=1, label="typical zone")
            ax.plot(zn.OFF, base[:, ch] + sd[ch] * (m[:, ch] - v[:, ch]), color="tab:blue", lw=1.2, label="-2 sd")
            ax.plot(zn.OFF, base[:, ch] + sd[ch] * (m[:, ch] + v[:, ch]), color="tab:red", lw=1.2, label="+2 sd")
            ax.axvline(0, color="0.85", lw=0.8, zorder=0)
            if j == 0:
                ax.set_ylabel(name)
        axes[0, j].set_title(f"PC{j + 1}: {pca.explained_variance_ratio_[j]:.1%} of the variance")
        axes[2, j].set_xlabel("m from the zone")
    axes[0, 0].legend(fontsize=8)
    fig.suptitle(f"Eigen-braking-zones (fold 0; PCs 1-4 explain {pca.explained_variance_ratio_[:4].sum():.1%}). "
                 "0 m is the zone: a speed minimum of the session's mean lap")
    fig.tight_layout(); path.parent.mkdir(parents=True, exist_ok=True); fig.savefig(path, dpi=150); plt.close(fig)


def pc_table(pcs, path, n_boot=1000):
    """E09 step 6: per-driver mean of PCs 1-4 over the clean R laps of 3 pairs (the 2023-25 pair-seasons with
    the most laps, one per team), with a 95% CI from a bootstrap over races."""
    r = c[(c.ses == "R") & c.pair_season.notna()].join(pcs, on="lap_uid")
    top, teams = [], set()
    for ps in r[r.year >= 2023].pair_season.value_counts().index:
        if ps.split("_")[1] not in teams:
            top.append(ps); teams.add(ps.split("_")[1])
        if len(top) == 3:
            break
    rng = np.random.default_rng(args.seed)
    lines = ["# E09: per-driver mean eigen-zone scores", "",
             "Fold 0's PCA, every clean race lap of the pair-season (training and test circuits). A lap's score is",
             "the mean over its zones; each zone window was centred by its (session, zone) mean first, so 0 is the",
             "field's average at that corner. 95% CI from 1000 bootstrap draws of races.", "",
             "| pair-season | driver | " + " | ".join(f"PC{j}" for j in range(1, 5)) + " | laps | races |",
             "|---|---|" + "---|" * 6]
    for ps in top:
        for drv, g in r[r.pair_season == ps].groupby("driver"):
            S = g.groupby("session_id")[PCS[:4]].sum().to_numpy(); n = g.groupby("session_id").size().to_numpy()
            i = rng.integers(0, len(n), (n_boot, len(n)))
            b = S[i].sum(1) / n[i].sum(1)[:, None]; lo, hi = np.percentile(b, [2.5, 97.5], axis=0)
            mean = S.sum(0) / n.sum()
            cells = [f"{mean[j]:+.2f} [{lo[j]:+.2f}, {hi[j]:+.2f}]" for j in range(4)]
            lines.append(f"| {ps} | {drv} | " + " | ".join(cells) + f" | {n.sum()} | {len(n)} |")
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text("\n".join(lines) + "\n")


c2_variants = (({"style": STYLE} if {"E02", "E23"} & set(args.exp) else {}) | (FAMILIES if "E07" in args.exp else {})
               | ({"style_zf": STYLE + ZFC} if "E08" in args.exp else {}))
lam = {v: pick_lambda(v, cols) for v, cols in c2_variants.items()}
lam16 = pick_lambda("style", STYLE, future=True) if "E16" in args.exp else None   # 2018-23 laps of fold 0's val circuits
for k in run_folds:
    tk = time.time(); tr, va, te = train_val_test(k)
    if "E01" in args.exp:
        if not args.pace:
            P = fit_pair_models(tr, te, STYLE, seed=args.seed)
            for model, g in P.groupby("model"):
                ev.write_preds(g.assign(split=g.lap_uid.map(split_of)), "E01", model, "style", k, args.seed, out=out)
        for variant, pcols in PACE_VARIANTS.items():  # T03: the same per-pair LR as C0, on other pace columns
            P = fit_pair_models(tr, te, STYLE, seed=args.seed, models=["C0"], c0_cols=pcols)
            ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E01", "C0", variant, k, args.seed, out=out)
        # T03b: C2 on the lap time alone, one pace weight per driver; λ = 0, as for every family on fold 0
        ev.write_preds(c2_preds(tr, te, ["lap_time_s"], 0.0), "E01", "C2", "lap_time", k, args.seed, out=out)
    if "E02" in args.exp:
        ev.write_preds(c2_preds(tr, te, STYLE, lam["style"]), "E02", "C2", "style", k, args.seed, out=out)
    if "E07" in args.exp:
        for v, cols in FAMILIES.items():
            P = fit_pair_models(tr, te, cols, seed=args.seed, models=["C1-LR"])
            ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E07", "C1-LR", v, k, args.seed, out=out)
            ev.write_preds(c2_preds(tr, te, cols, lam[v]), "E07", "C2", v, k, args.seed, out=out)
    if "E08" in args.exp:
        P = fit_pair_models(tr, te, STYLE + ZFC, seed=args.seed, models=["C1-LR"])
        ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E08", "C1-LR", "style_zf", k, args.seed, out=out)
        ev.write_preds(c2_preds(tr, te, STYLE + ZFC, lam["style_zf"]), "E08", "C2", "style_zf", k, args.seed, out=out)
    if "E10" in args.exp:
        ev.write_preds(nway_preds(tr, te[te.ses == "R"]), "E10", "C2", "style", k, args.seed, out=out)
    if "E16" in args.exp:                            # T11: T2a, and E02's T1 scores of the same laps (style_t1)
        tr16, _, te16 = train_val_test(k, future=True)
        ev.write_preds(c2_preds(tr16, te16, STYLE, lam16), "E16", "C2", "style", k, args.seed, out=out)
        src = results(args.subset) / "preds" / f"E02__C2__style__f{k}__s{args.seed}.csv.gz"
        t1 = pd.read_csv(src)                         # E02 has to have run: its files are the T1 side of the drop
        ev.write_preds(t1[t1.lap_uid.isin(te16.lap_uid)], "E16", "C2", "style_t1", k, args.seed, out=out)
        print(f"E16 fold {k}: {len(tr16)} training laps (2018-23), {len(te16)} test laps (2024-25)")
    if "E23" in args.exp:                            # T03b: λ as E02's (chosen for STYLE on fold 0)
        for v in GRIDS:
            gcols = [f"{v}_{s}" for s in STYLE]
            P = fit_pair_models(tr, te, gcols, seed=args.seed, models=["C1-LR"])
            ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E23", "C1-LR", v, k, args.seed, out=out)
            ev.write_preds(c2_preds(tr, te, gcols, lam["style"]), "E23", "C2", v, k, args.seed, out=out)
    if "E09" in args.exp:
        pcs, pca, sd, base = eigen_zones(tr)
        P = fit_pair_models(tr.join(pcs, on="lap_uid").fillna({p: 0.0 for p in PCS}),
                            te.join(pcs, on="lap_uid").fillna({p: 0.0 for p in PCS}), PCS, seed=args.seed,
                            models=["C1-LR"])
        ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E09", "C3", "pca8", k, args.seed, out=out)
        print(f"E09 fold {k}: explained variance of PCs 1-8", pca.explained_variance_ratio_.round(3).tolist())
        if k == 0:
            plot_pcs(pca, sd, base, out / "figures" / "F-PCA.png")
            pc_table(pcs, out / "tables" / "E09_pcs.md", n_boot=draws)
            # V5 (docs/VISUALS.md) redraws these without refitting: every lap's scores and the PCA itself
            pcs.rename_axis("lap_uid").reset_index().to_csv(
                (out if args.quick else proc(args.subset)) / "e09_lap_pcs_f0.csv.gz", index=False)
            np.savez(out / "tables" / "E09_pca_f0.npz", components=pca.components_, mean=pca.mean_,
                     explained_variance=pca.explained_variance_, ratio=pca.explained_variance_ratio_, sd=sd, base=base)
    print(f"fold {k}: {len(tr)} training laps, {len(te)} test laps, {time.time() - tk:.0f} s")

rows = []
for exp in [e for e in args.exp if e in ("E01", "E02", "E07", "E08", "E09", "E16", "E23")]:
    scored = sc16 if exp == "E16" else sc
    scored = scored[scored.fold.isin(run_folds)] if args.quick else scored
    have = {int(f.name.split("__f")[1].split("__")[0]) for f in (out / "preds").glob(f"{exp}__*.csv.gz")}
    if not set(scored.fold) <= have:
        print(f"{exp}: folds {sorted(set(scored.fold) - have)} have no predictions yet; summary skipped"); continue
    rows.append(ev.summarise_exp(exp, laps, scored, out=out, n_boot=draws, n_perm=draws))
if "E10" in args.exp:
    scored = sc[sc.fold.isin(run_folds)] if args.quick else sc
    have = {int(f.name.split("__f")[1].split("__")[0]) for f in (out / "preds").glob("E10__*.csv.gz")}
    if set(scored.fold) <= have:
        n = ev.summarise_nway("E10", laps, scored, out=out, n_boot=draws).set_index("metric")
        print("E10 C2 (N-way, R): " + ", ".join(f"{m} {r.value:.3f} [{r.ci_lo:.3f}, {r.ci_hi:.3f}]" for m, r in n.iterrows())
              + f"; {int(n.n_laps.iloc[0])} laps")
for exp, split in [("E05", "R_clean_air"), ("E06", "Q")]:                  # rescored, not retrained
    if exp in args.exp:
        rows.append(ev.copy_split(exp, ["E01", "E02"], split, out=out))
print(f"\n{' '.join(args.exp)} done in {time.time() - t0:.0f} s{' (quick: output discarded)' if args.quick else ''}\n")
if rows:
    T = pd.concat(rows).pivot_table(index=["exp_id", "model", "variant", "split"], columns="metric",
                                     values=["value", "ci_lo", "ci_hi", "perm_p", "n_laps"], aggfunc="first")
    worst = None                                      # only E01/E02 'style' rows have a G3 value
    for (exp, model, variant, split), r in T.iterrows():
        line = (f"{exp} {model:7s} {variant:15s} {split:12s} single {r[('value', 'single')]:.3f} [{r[('ci_lo', 'single')]:.3f}, "
                f"{r[('ci_hi', 'single')]:.3f}] pairs {r[('value', 'pairs')]:.3f} p {r[('perm_p', 'single')]:.3f} "
                f"n {int(r[('n_laps', 'single')])}")
        if args.subset == "pilot" and not args.quick and variant == "style" and exp != "E16":
            g = G3[model][["R", "Q", "R_clean_air"].index(split)]
            d = max(abs(r[("value", "single")] - g[0]), abs(r[("value", "pairs")] - g[1])); worst = max(worst or 0, d)
            line += f" | G3 {g[0]:.3f}/{g[1]:.3f} diff {d:.3f}"
        print(line)
    if worst is not None:
        print(f"\nlargest difference from Appendix G3: {worst:.4f} (must be <= 0.01)")


# ---------------------------------------------------------------- E15: 1-NN and the DTW window sweep on T2b (P4.5, T20)
E15_SETS = {"speed200": (200, [0, 1, 2, 5, 10], (0,)), "speed1024": (1024, [0, 5, 10, 25, 50], (0,)),
            "stb200": (200, [0, 10], (0, 1, 2))}     # variant -> (grid points, windows, channels: speed, throttle, brake)
E15_PILOT = "PLAN pilot (speed, 200 points, 2023→2024, 157 pair-circuits): 0.572 at w = 0, falling to 0.549 at ±250 m"


def e15_side(r, ps, circuit, A, B):
    """Up to 60 clean R laps per driver of one pair-season at one circuit (seed), as row positions in laps."""
    g = r[(r.pair_season == ps) & (r.circuit == circuit)]; rng = np.random.default_rng(args.seed); out_ = []
    for d in (A, B):
        i = g.index[g.driver == d].to_numpy()
        if len(i) == 0:
            return None
        out_.append(i if len(i) <= 60 else np.sort(rng.choice(i, 60, replace=False)))
    return np.concatenate(out_)


def e15_traces(X, idx, n, ch):
    """(laps, n, channels): the grid resampled to n points, each session centred on the mean of its drawn laps of
    both drivers (label-free)."""
    x = X[idx].astype(np.float32)[:, :, list(ch)]
    x = resample(x, n) if n != x.shape[1] else x
    ses = laps.session_id.to_numpy()[idx]
    for s in np.unique(ses):
        x[ses == s] -= x[ses == s].mean(0)
    return x


def e15():
    X = lp.load_X(proc(args.subset)); T = pd.read_csv(SPLITS / "t2b_pairs.csv")
    r = laps[laps.clean & (laps.ses == "R")]; rows = []
    T = T.head(3) if args.quick else T
    for t in T.itertuples():
        p0, p1 = f"{t.year}_{t.lineage}_{t.A}_{t.B}", f"{t.year + 1}_{t.lineage}_{t.A}_{t.B}"
        tr, te = e15_side(r, p0, t.circuit, t.A, t.B), e15_side(r, p1, t.circuit, t.A, t.B)
        if tr is None or te is None:
            continue                                  # e.g. the pilot lacks one of the two seasons
        length = laps.length_m.to_numpy()[np.concatenate([tr, te])].mean(); ytr = laps.driver.to_numpy()[tr]
        for variant, (n, windows, ch) in ((v, E15_SETS[v]) for v in args.e15):
            B_, A_ = e15_traces(X, tr, n, ch), e15_traces(X, te, n, ch)
            if len(ch) > 1:                           # standardise each channel on the training side
                sd = B_.reshape(-1, len(ch)).std(0) + 1e-6; A_, B_ = A_ / sd, B_ / sd
            for w in windows:
                Dm = dtw.dtw_all(A_[..., 0], B_[..., 0], w) if len(ch) == 1 else dtw.dtw_all_multi(A_, B_, w)
                pred = ytr[Dm.argmin(1)]
                P = pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[te], "s": np.where(pred == t.A, 1.0, -1.0)})
                pt = ev.pair_table(ev.join_laps(P, laps)).set_index("pair_season")
                if p1 in pt.index and pt.eligible[p1]:
                    rows.append(dict(circuit=t.circuit, year=t.year, pair_season=p1, variant=variant, grid=n, w=w,
                                     window_m=w * length / n, acc=pt.single[p1], pairs=pt.pairs[p1]))
        print(f"E15 {t.circuit} {p0} -> {t.year + 1}: done ({time.time() - t0:.0f} s)", flush=True)
    R = pd.DataFrame(rows); (out / "tables").mkdir(parents=True, exist_ok=True)
    R.to_csv(out / "tables" / "E15_rows.csv", index=False)
    circs = R.circuit.unique(); boot_rng = np.random.default_rng(args.seed); S = []
    draws_c = [boot_rng.choice(circs, len(circs)) for _ in range(draws)]      # the same circuit draws for every cell
    for (variant, w), g in R.groupby(["variant", "w"], sort=False):
        by = g.groupby("circuit").acc.agg(["sum", "size"])
        b = [by.reindex(d)["sum"].sum() / by.reindex(d)["size"].sum() for d in draws_c]
        S.append(dict(variant=variant, grid=g.grid.iloc[0], w=w, window_m=g.window_m.mean(), rows=len(g),
                      circuits=g.circuit.nunique(), acc=g.acc.mean(), lo=np.nanpercentile(b, 2.5),
                      hi=np.nanpercentile(b, 97.5), pairs=g.pairs.mean()))
    S = pd.DataFrame(S)
    lines = ["# E15: 1-NN with Euclidean distance and DTW windows (T2b: same circuit, next season)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}, seed {args.seed}. Per "
             "T2b row (pair, circuit, y → y + 1): up to 60 clean R laps per driver per side, each session centred on "
             "its own mean lap (label-free), 1-NN from the y laps; w = 0 is squared Euclidean. Balanced accuracy per "
             "row (`evaluate.pair_table`, >= 20 test laps per driver), the mean over rows with a 95% bootstrap CI over "
             f"circuits. `stb` = speed, throttle and brake, standardised, one warping path (dependent DTW).", "",
             f"- {E15_PILOT}.", "",
             "| variant | grid | w (points) | window (m) | rows | circuits | single [95% CI] | same-lap pairs |",
             "|---|---|---|---|---|---|---|---|"]
    for s in S.itertuples():
        lines.append(f"| {s.variant} | {s.grid} | {s.w} | ±{s.window_m:.0f} | {s.rows} | {s.circuits} | "
                     f"{s.acc:.3f} [{s.lo:.3f}, {s.hi:.3f}] | {s.pairs:.3f} |")
    (out / "tables" / "E15.md").write_text("\n".join(lines) + "\n"); print("\n".join(lines[6:]))
    st = plots.use_style("slide"); fig, ax = plt.subplots()
    for variant, col, lab in [("speed200", plots.CLASSICAL, "speed, 200 points"),
                              ("speed1024", plots.INK3, "speed, 1024 points"),
                              ("stb200", plots.MODERN, "speed + throttle + brake, 200 points")]:
        g = S[S.variant == variant]
        if len(g):
            ax.plot(g.window_m, g.acc, "-o", color=col, label=lab)
            for x, lo, hi in zip(g.window_m, g.lo, g.hi):
                ax.plot([x, x], [lo, hi], color=col, lw=1.2)
    ax.axhline(0.5, color=plots.BASE, lw=0.8); ax.set_xlabel("DTW window (± metres along the lap; 0 = Euclidean)")
    ax.set_ylabel("balanced accuracy, next season"); ax.legend(fontsize=st["tick"]); ax.grid(axis="y")
    ax.set_title("Warping the laps to line them up doesn't help: the signal is where things happen", loc="left")
    path = plots.save(fig, "F13", args.subset) if not args.quick else out / "F13.png"
    if args.quick:
        fig.savefig(path, dpi=72)
    plt.close(fig); print(f"F13: {path}")


if "E15" in args.exp:
    e15()
