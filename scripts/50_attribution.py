"""P9.1 (TODO T16): E20 = integrated gradients (M6) of each fold's E03 seed-0 CNN on its scored R test laps.
- B9 with baseline = the lap's session-mean lap, normalised the same way, 32 steps, for s = logit_A - logit_B.
- Completeness on 20 laps of the first fold: |sum IG - (f(x) - f(base))| <= 5% of |f(x) - f(base)|.
- Per lap, |IG| summed over channels, then over each zone window (apex -300 m to +195 m); the rest is "straights".
  data/processed/ig_zone_mass.csv.gz: the mean per (pair-season, circuit, zone). data/processed/ig_profiles.npz: each
  (pair-season, session)'s mean |IG| along the lap, which F11 draws on the track (3 pairs x 2 circuits).
- T36: per lap, the windows' share of three maps by one rule, every grid point counted once (attribution.zone_share):
  a uniform map (the coverage), the input deviation |x - base| (the null: no model involved) and |IG|. The old share,
  each window summed on its own, is kept beside them. data/processed/ig_lap_share.csv.gz: the per-lap shares.
The checkpoints are E03's (runs/E03/model_M1_all_f<k>_s0.pt). --retrain is T16's fallback when they're gone: E03 is
trained again at seed 0 into runs/E20/, and each fold's best validation accuracy is checked against E03's (0.005).

    python scripts/50_attribution.py --exp E20 --quick --threads 2   (fold 0, a 1-epoch model, 200 laps; discarded)
    python scripts/50_attribution.py --exp E20 --subset pilot
    python scripts/50_attribution.py --exp E20 [--retrain]

P9.2 (TODO T17): E21 = single-zone accuracy (C1-LR per pair-season on the 10 F-zone features of one (lap, zone)
sample, each test zone scored on its own) and the readable per-pair differences at single corners. No model
checkpoints needed.

    python scripts/50_attribution.py --exp E21 [--subset pilot | --quick]

P9.3 (TODO T17): E22 = agreement between E20's zone mass and E21's single-zone accuracy: a Spearman correlation across
the zones of each (pair-season, circuit) with >= 5 zones, with E21's exclusions (misaligned driver-sessions, merged
braking runs); E22.md, E22.csv and F12. F3 = case studies: for F11's three pairs, both teammates' mean braking windows
(speed, throttle, brake, ± 95% CI) at the two zones with the most E20 mass. Needs E20 and E21 first.

    python scripts/50_attribution.py --exp E22 [--subset pilot | --quick]
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import torch
from scipy.stats import binomtest, spearmanr, ttest_ind

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import attribution as at, evaluate as ev, laps as lp, plots, splits, zones as zn   # noqa: E402
from f1style.classical import fit_pair_models                                 # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.models import CNN                                                # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import train_supervised                                    # noqa: E402

LR, WIDTH = 2e-3, 32                                  # E03's recipe (B13)
F11_PAIRS = ["2023_FER_LEC_SAI", "2024_MCL_NOR_PIA", "2025_FER_HAM_LEC"]

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E20", "E21", "E22"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0, a 1-epoch model on 3 sessions, 200 laps; output discarded")
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
ap.add_argument("--steps", type=int, default=32)
ap.add_argument("--retrain", action="store_true", help="train E03 again at seed 0 instead of loading its checkpoints")
ap.add_argument("--pairs", nargs=3, default=F11_PAIRS, help="F11's three pair-seasons")
ap.add_argument("--threads", type=int, default=8, help="torch threads (2 while another run uses the CPU)")
args = ap.parse_args()
torch.set_num_threads(args.threads)
run_folds = [0] if args.quick else (list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds
                                    else [int(k) for k in args.folds.split(",")])
tmp = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else None
out, data_out = (tmp, tmp) if args.quick else (results(args.subset), proc(args.subset))
name = next(e for e in ["E20", "E21", "E22"] if e in args.exp)
runs = out / "runs" / name if args.quick else RUNS / (name + ("_pilot" if args.subset else ""))
runs.mkdir(parents=True, exist_ok=True)
logf = open(runs / "log.txt", "a")


def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True); logf.write(line + "\n"); logf.flush()


t0 = time.time()
laps = lp.load_laps(proc(args.subset)); X = lp.load_X(proc(args.subset))
folds = splits.load_split("t1_folds.json"); sc = ev.scored_laps(laps, folds)
row = pd.Series(np.arange(len(laps)), index=laps.lap_uid)
drivers = sorted(laps.driver.unique()); D = {d: i for i, d in enumerate(drivers)}
rs = (laps.clean & laps.ses.isin(["R", "S"])).to_numpy()
zones = pd.read_csv(proc(args.subset) / "zones.csv").sort_values(["session_id", "zone_idx"])
zone_rel = {s: g.zone_rel.to_numpy() for s, g in zones.groupby("session_id")}
log(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}")
json.dump(dict(vars(args), git_commit=ev.git_commit()), open(runs / "config.json", "w"), indent=1)


def train_val(k):
    """Clean R+S laps of fold k's training and validation circuits, as E03 (20_supervised.train_val)."""
    f = folds[str(k)]
    tr, va = np.flatnonzero(rs & laps.fold_group.isin(f["train"])), np.flatnonzero(rs & laps.fold_group.isin(f["val"]))
    if args.quick:
        first3 = lambda i: i[np.isin(laps.session_id.to_numpy()[i], laps.session_id.iloc[i].unique()[:3])]
        tr, va = first3(tr), first3(va)
    return tr, va


def get_model(k, data, tr, va):
    model = CNN(c_in=10, n_drivers=len(drivers), width=WIDTH)
    src = RUNS / ("E03" + ("_pilot" if args.subset else "")) / f"model_M1_all_f{k}_s0.pt"
    if not (args.quick or args.retrain):
        if not src.exists():
            raise SystemExit(f"{src} is missing: copy E03's seed-0 checkpoints from machine B, or use --retrain (T16)")
        model.load_state_dict(torch.load(src)); log(f"fold {k}: E03's checkpoint {src.name}")
        return model
    torch.manual_seed(0)                              # as 20_supervised.fit
    model, h = train_supervised(model, data, tr, va, LR, seed=0, max_epochs=1 if args.quick else 15,
                                log=lambda r: log(f"fold {k} retrain epoch {r['epoch'] + 1} val {r['val_acc']:.4f}"))
    if args.retrain:
        torch.save(model.state_dict(), runs / f"model_M1_all_f{k}_s0.pt")
        e03 = pd.read_csv(out / "tables" / "E03_folds.csv").query("fold == @k and seed == 0 and variant == 'all'")
        d = abs(h.val_acc.max() - e03.best_val_acc.iloc[0])
        log(f"fold {k}: retrained best val {h.val_acc.max():.4f} against E03's {e03.best_val_acc.iloc[0]:.4f} "
            f"(diff {d:.4f}, {'within' if d <= 0.005 else 'NOT within'} 0.005)")
    return model


def plot_f11(profiles):
    """3 pairs x 2 circuits: the session's fastest clean lap with position data, coloured by the pair's mean |IG|."""
    st = plots.use_style("slide"); fig, axes = plt.subplots(2, 3)
    for j, ps in enumerate(args.pairs):
        keys = sorted((k for k in profiles if k.startswith(ps + "|")), key=lambda k: -profiles[k][1])[:2]
        for r in range(2):
            ax = axes[r, j]; ax.axis("off")
            if r >= len(keys):
                continue
            sid = keys[r].split("|")[1]; prof = profiles[keys[r]][0] / profiles[keys[r]][1]
            c = laps[(laps.session_id == sid) & laps.clean].sort_values("lap_time_s")
            for lap in c.itertuples():
                try:
                    x, y = plots.track_xy(sid, lap); break
                except (KeyError, ValueError):
                    continue                          # no position feed for this car: try the next fastest lap
            else:
                continue
            ax.scatter(x, y, c=prof, cmap=plots.seq_cmap, s=7, lw=0)
            ax.set_aspect("equal")
            ax.set_title(f"{'–'.join(ps.split('_')[2:4])} {ps[:4]}, {c.circuit.iloc[0]}", fontsize=st["label"])
    fig.suptitle("Where the CNN looks: mean |integrated gradient| along the lap (darker = more)",
                 fontsize=st["title"], color=plots.INK)
    path = plots.save(fig, "F11", None if not args.subset else args.subset) if not args.quick else tmp / "F11.png"
    if args.quick:
        fig.savefig(path, dpi=72)
    plt.close(fig)
    return path


def summed_share(a, z, length_m):
    """The windows' share of map a as E20 had it until 17 Nov: each window summed on its own (zone_mass), so a point in
    two overlapping windows counts twice, in the zones' total and in the lap's."""
    m = at.zone_mass(a[None], z, length_m)
    return float(m[:-1].sum() / m.sum())


def e20():
    """E20 (P9.1): IG per scored R test lap, completeness, zone mass, the zone shares (T36), the tables and F11."""
    masses, profiles, checks, shares = [], {}, [], []
    for k in run_folds:
        tk = time.time(); tr, va = train_val(k)
        data = LapData(laps, X, tr, drivers, seed=0)
        model = get_model(k, data, tr, va).eval()        # eval: batch-norm statistics as in prediction
        for p in model.parameters():
            p.requires_grad_(False)                       # only the input path needs gradients
        te = np.sort(row[sc[(sc.fold == k) & (sc.split == "R")].lap_uid].to_numpy())
        te = te[:200] if args.quick else te
        for n, i in enumerate(te):
            lap = laps.iloc[i]; a, b = (D[d] for d in lap.pair_season.split("_")[2:4])
            x = data.batch([i])[0]; base = at.session_base(data, i)
            ig = at.integrated_gradients(model, x, base, a, b, args.steps)[0].numpy()
            if k == run_folds[0] and n < 20:              # completeness (P9.1 step 2)
                with torch.no_grad():
                    L = model(torch.cat([x, base]))
                df = float((L[0, a] - L[0, b]) - (L[1, a] - L[1, b]))
                checks.append(dict(lap_uid=lap.lap_uid, delta=df, ig_sum=float(ig.sum()),
                                   rel_err=abs(ig.sum() - df) / max(abs(df), 1e-9)))
            z = zone_rel.get(lap.session_id, np.array([]))
            m = at.zone_mass(ig, z, lap.length_m)
            # T36's null: where the lap differs from its session-mean lap, in the model's units, over every channel of
            # both input halves. It puts mass in the windows before any model looks, so |IG| is compared with it.
            dev = (x - base)[0].abs().sum(0).numpy()
            maps = dict(cover=np.ones_like(dev), dev=dev, ig=np.abs(ig).sum(0))
            shares.append(dict(lap_uid=lap.lap_uid, circuit=lap.circuit, n_zones=len(z),
                               **{f"{s}_one": at.zone_share(v, z, lap.length_m) for s, v in maps.items()},
                               **{f"{s}_summed": summed_share(v, z, lap.length_m) for s, v in maps.items()}))
            masses.append(pd.DataFrame(dict(lap_uid=lap.lap_uid, fold=k, pair_season=lap.pair_season, circuit=lap.circuit,
                                            session_id=lap.session_id, zone_idx=np.append(np.arange(len(m) - 1), -1),
                                            mass=m, share=m / m.sum())))
            key = f"{lap.pair_season}|{lap.session_id}"
            s, c = profiles.get(key, (0.0, 0)); profiles[key] = (s + np.abs(ig).sum(0), c + 1)
            if n and n % 5000 == 0:
                log(f"fold {k}: {n}/{len(te)} laps, {(time.time() - tk) / n * 1000:.0f} ms per lap")
        log(f"fold {k}: {len(te)} laps in {(time.time() - tk) / 60:.1f} min")

    C = pd.DataFrame(checks)
    ok = (C.rel_err <= 0.05).sum()
    log(f"completeness on {len(C)} laps: {ok} within 5% (median relative error {C.rel_err.median():.4f}, "
        f"largest {C.rel_err.max():.4f})")
    Mz = pd.concat(masses, ignore_index=True)
    T = (Mz.groupby(["pair_season", "circuit", "session_id", "zone_idx"])
           .agg(mass=("mass", "mean"), share=("share", "mean"), n_laps=("lap_uid", "nunique")).reset_index())
    T.to_csv(data_out / "ig_zone_mass.csv.gz", index=False)
    np.savez_compressed(data_out / "ig_profiles.npz", **{key: s / c for key, (s, c) in profiles.items()})
    S = pd.DataFrame(shares)
    S.to_csv(data_out / "ig_lap_share.csv.gz", index=False)
    log(f"{(S.n_zones == 0).sum()} scored laps have no zone window; the shares leave them out, as E20 always has")
    S = S[S.n_zones > 0]
    one, summed = S.filter(like="_one").mean(), S.filter(like="_summed").mean()
    lines = ["# E20: integrated gradients of the CNN (Q4)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}. E03's seed-0 CNN per fold"
             f"{' (retrained, --retrain)' if args.retrain else ''}, B9 with the session-mean lap as baseline, {args.steps} "
             f"steps, s = logit_A - logit_B, on {len(S):,} scored R test laps.", "",
             f"- **Completeness** (20 laps of fold {run_folds[0]}): {ok} of {len(C)} within 5% of f(x) - f(base); median "
             f"relative error {C.rel_err.median():.4f}, largest {C.rel_err.max():.4f}.",
             f"- **Where the attribution goes, every grid point counted once** (`attribution.zone_share`): the braking-zone "
             f"windows (apex -300 m to +195 m) cover {one.cover_one:.1%} of the lap; the input deviation |x - base| (the "
             f"lap's difference from its session-mean lap, in the model's units, summed over the channels of both input "
             f"halves) has {one.dev_one:.1%} of its mass in them; |IG| has {one.ig_one:.1%}. Means over laps; median lap "
             f"{S.cover_one.median():.1%}, {S.dev_one.median():.1%} and {S.ig_one.median():.1%}.",
             f"- **|IG| against the input deviation: {100 * (one.ig_one - one.dev_one):+.1f} points**, and |IG|'s share is "
             f"the higher of the two on {(S.ig_one > S.dev_one).mean():.1%} of laps. The input deviation is the null, not "
             f"the coverage: it is the share the windows hold before any model looks.",
             f"- **Windows summed one by one** (`zone_mass`; E20's figure until 17 Nov set this rule's |IG| share against "
             f"the coverage counted once): a point in two overlapping windows counts twice, so every share is higher: "
             f"coverage {summed.cover_summed:.1%}, input deviation {summed.dev_summed:.1%}, |IG| {summed.ig_summed:.1%} "
             f"(median lap {S.ig_summed.median():.1%}).",
             "- Per (pair-season, circuit, zone) means: `data/processed/ig_zone_mass.csv.gz`; zone_idx -1 = the rest of "
             "the lap. Per-lap shares: `data/processed/ig_lap_share.csv.gz`.", "",
             "## The windows' share of each map, by circuit (mean over laps, every grid point counted once)", "",
             "| circuit | laps | coverage | input deviation | \\|IG\\| | \\|IG\\|, windows summed one by one |",
             "|---|---|---|---|---|---|"]
    for circ, g in S.groupby("circuit"):
        lines.append(f"| {circ} | {len(g):,} | {g.cover_one.mean():.1%} | {g.dev_one.mean():.1%} | {g.ig_one.mean():.1%} "
                     f"| {g.ig_summed.mean():.1%} |")
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "tables" / "E20.md").write_text("\n".join(lines) + "\n")
    log("\n".join(lines[3:8]))
    log(f"F11: {plot_f11(profiles)}")


# ---------------------------------------------------------------- E21: single-zone accuracy (P9.2, T17)
MERGED_M = 200       # a median onset beyond this: the braking run reaches back into the previous corner (chicanes)
READ = {"brake_onset_m": ("starts braking", "m", "earlier", "later", "into"),       # larger = earlier braking
        "v_apex": ("carries", "km/h", "more apex speed", "less apex speed", "through"),
        "thr_on_m": ("is back on the throttle", "m", "later", "earlier", "out of")}   # larger = later on the throttle


def misaligned(zf):
    """(session, driver) whose zone windows sit at the wrong corners: > 25% of their clean (lap, zone) samples have
    an apex speed > 25% off the field's median for that zone. 12 Nov: RUS at 2023_13_R and 15 drivers at 2020_01_R
    (decisions); E21 leaves them out."""
    q = zf[["lap_uid", "zone_idx", "v_apex"]].merge(laps.loc[laps.clean, ["lap_uid", "session_id", "driver"]], on="lap_uid")
    field = q.groupby(["session_id", "zone_idx"]).v_apex.transform("median")
    off = ((q.v_apex - field).abs() / field > 0.25).groupby([q.session_id, q.driver]).mean()
    return set(off.index[off > 0.25])


def zone_table():
    """One row per clean (lap, zone): the 10 F-zone features centred by (session, zone) over its clean laps; NaN ->
    0 (the session-zone mean), as classical.centre does for lap features."""
    zf = zn.load_zone_features(proc(args.subset)); bad = misaligned(zf)
    meta = laps[["lap_uid", "session_id", "ses", "circuit", "fold_group", "driver", "pair_season", "clean"]]
    z = zf.merge(meta[meta.clean], on="lap_uid")
    z = z[[(s_, d) not in bad for s_, d in zip(z.session_id, z.driver)]]
    z[zn.ZF] = (z[zn.ZF] - z.groupby(["session_id", "zone_idx"])[zn.ZF].transform("mean")).fillna(0.0)
    return z


def zone_accuracy(z):
    """C1-LR per pair-season on every (lap, zone) sample of the fold's training circuits (clean R+S), scored on each
    test zone of its R test laps separately; balanced accuracy per (pair-season, circuit, zone) with >= 10 laps a
    driver (evaluate.pair_table)."""
    rows = []
    for k in run_folds:
        f = folds[str(k)]
        tr = z[z.ses.isin(["R", "S"]) & z.fold_group.isin(f["train"])]
        te = z[z.lap_uid.isin(sc[(sc.fold == k) & (sc.split == "R")].lap_uid)]
        te = te.assign(lap_uid=te.lap_uid + "|" + te.zone_idx.astype(str))       # one score per (lap, zone)
        P = fit_pair_models(tr, te, zn.ZF, seed=0, models=["C1-LR"])
        P[["lap_uid", "zone_idx"]] = P.lap_uid.str.split("|", expand=True); P["zone_idx"] = P.zone_idx.astype(int)
        e = ev.join_laps(P[["lap_uid", "s", "zone_idx"]], laps)
        for (ps, circ, zi), g in e.groupby(["pair_season", e.lap_uid.map(laps.set_index("lap_uid").circuit), "zone_idx"]):
            if g.driver.nunique() < 2:
                continue                              # one driver only: nothing to score
            t = ev.pair_table(g, min_laps=10)
            if t.eligible.iloc[0]:
                rows.append(dict(fold=k, pair_season=ps, circuit=circ, zone_idx=zi, single=t.single.iloc[0],
                                 laps_A=int(t.nA.iloc[0]), laps_B=int(t.nB.iloc[0])))
        log(f"E21 fold {k}: {len(rows)} (pair-season, circuit, zone) cells so far ({time.time() - t0:.0f} s)")
    return pd.DataFrame(rows)


def differences(z):
    """Per (pair-season, R session, zone), A - B mean difference of three readable features with Welch's t, on the
    raw (uncentred) values of clean R laps, >= 10 laps a driver."""
    zf = zn.load_zone_features(proc(args.subset))
    meta = laps[laps.clean & (laps.ses == "R")][["lap_uid", "session_id", "circuit", "driver", "pair_season"]]
    raw = zf.merge(meta.dropna(subset=["pair_season"]), on="lap_uid"); bad = misaligned(zf)
    raw = raw[[(s_, d) not in bad for s_, d in zip(raw.session_id, raw.driver)]]
    corner = pd.read_csv(proc(args.subset) / "zones.csv").set_index(["session_id", "zone_idx"]).corner_number
    rows = []
    for (ps, sid, zi), g in raw.groupby(["pair_season", "session_id", "zone_idx"]):
        A, B = ps.split("_")[2:4]
        for feat in READ:
            a, b = g.loc[g.driver == A, feat].dropna(), g.loc[g.driver == B, feat].dropna()
            if min(len(a), len(b)) < 10:
                continue
            se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
            t = ttest_ind(a, b, equal_var=False).statistic
            if np.isfinite(t):
                merged = feat == "brake_onset_m" and max(a.median(), b.median()) > MERGED_M
                rows.append(dict(pair_season=ps, session_id=sid, circuit=g.circuit.iloc[0], zone_idx=zi,
                                 corner=corner.get((sid, zi), np.nan), feature=feat, A=A, B=B, diff=a.mean() - b.mean(),
                                 se=se, t=t, n=len(a) + len(b), merged_run=merged))
    return pd.DataFrame(rows)


def sentence(r):
    verb, unit, pos, neg, prep = READ[r.feature]
    where = f"{r.circuit} T{int(r.corner)}" if pd.notna(r.corner) else f"{r.circuit} zone {r.zone_idx}"
    return (f"{r.A} {verb} {abs(r['diff']):.1f} ± {r.se:.1f} {unit} {pos if r['diff'] > 0 else neg} than {r.B} {prep} "
            f"{where} ({r.session_id[:4]}, n = {r.n} laps, t = {r.t:.1f})")


def e21():
    z = zone_table(); log(f"E21: {len(z)} clean (lap, zone) rows ({time.time() - t0:.0f} s)")
    A = zone_accuracy(z); D = differences(z)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    A.to_csv(out / "tables" / "E21.csv", index=False); D.to_csv(out / "tables" / "E21_differences.csv", index=False)
    q = A.single.quantile([0.25, 0.5, 0.75]); best = A.groupby(["pair_season", "circuit"]).single.max()
    lines = ["# E21: single-zone accuracy (Q4, classical)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}. C1-LR per pair-season "
             "on one sample per (lap, braking zone) at the training circuits: the 10 F-zone features, centred by "
             "(session, zone). Each zone of the R test laps is scored on its own (balanced accuracy, `evaluate."
             "pair_table`, >= 10 laps a driver).", "",
             f"- **{len(A):,} (pair-season, circuit, zone) cells** from {A.pair_season.nunique()} pair-seasons: median "
             f"single-zone accuracy {q[0.5]:.3f} (IQR {q[0.25]:.3f}–{q[0.75]:.3f}); {(A.single >= 0.6).mean():.0%} of "
             f"zones reach 0.60, {(A.single >= 0.7).mean():.0%} reach 0.70.",
             f"- The best zone of each (pair-season, circuit) has median accuracy {best.median():.3f}, against 0.884 for "
             "C1-LR on the whole lap's lap-mean zone features (E08). That best zone is picked on the test laps, out "
             f"of ~{A.groupby(['pair_season', 'circuit']).size().median():.0f}, so it's biased upward; the median "
             "zone is the fair single-corner number.",
             "- Per cell: `E21.csv`. Readable differences: `E21_differences.md`.",
             f"- Left out, zone windows at the wrong corners (apex speed > 25% off the field in > 25% of samples): "
             + ", ".join(f"{d} {s_}" for s_, d in sorted(misaligned(zn.load_zone_features(proc(args.subset))))) + ".", "",
             "## By circuit (median over its zones and pair-seasons)", "", "| circuit | cells | median | best zone |",
             "|---|---|---|---|"]
    for circ, g in A.groupby("circuit"):
        lines.append(f"| {circ} | {len(g)} | {g.single.median():.3f} | {g.single.max():.3f} |")
    (out / "tables" / "E21.md").write_text("\n".join(lines) + "\n")
    dl = ["# E21: readable per-pair differences at single corners", "",
          f"{'Pilot subset' if args.subset else 'Full data'}. Per (pair-season, race, zone): the A − B difference of the "
          "mean over clean R laps, ± its standard error, with Welch's t; >= 10 laps a driver. Corner numbers from the "
          "circuit metadata where FastF1 has them. Top 10 by |t| per feature; every row is in `E21_differences.csv`.",
          "", f"Braking: a zone where either driver's median onset is beyond {MERGED_M} m is left out of the ranking "
          f"({int(D.merged_run.sum())} cells, `merged_run` in the CSV). There the last braking run reaches back into the "
          "previous corner (chicanes, close pairs of corners), so the onset measures whether a driver releases the brake "
          "between the two, not where braking starts; typical onsets are ~125 m (Appendix G4). The onset is the start of "
          "the last continuous braking run before the apex, and FastF1's brake channel is on/off, so a light early touch "
          "that runs into the main braking counts as the start.",
          "", f"{len(D):,} (pair-season, race, zone, feature) cells; |t| > 3 in {(D.t.abs() > 3).mean():.0%}.", ""]
    for feat in READ:
        dl += [f"## {feat}", ""] + [f"{i + 1}. {sentence(r)}" for i, (_, r) in
                                    enumerate(D[(D.feature == feat) & ~D.merged_run].reindex(D[(D.feature == feat) & ~D.merged_run].t.abs()
                                                                           .sort_values(ascending=False).index).head(10).iterrows())] + [""]
    (out / "tables" / "E21_differences.md").write_text("\n".join(dl) + "\n")
    log("\n".join(lines[5:8])); log("\n".join(dl[6:20]))


# ---------------------------------------------------------------- E22 and F3: learned against hand-built (P9.3, T17)
UNITS = {"brake_onset_m": "m", "v_apex": "km/h", "thr_on_m": "m"}


def e22_cells():
    """E20's zone mass next to E21's single-zone accuracy, one row per (pair-season, circuit, zone). E21's exclusions:
    a (pair-season, race) where either driver is a misaligned driver-session is dropped from E20's side (its mass is a
    mean over both drivers' laps), and a zone flagged merged_run in E21_differences is dropped. A circuit with two races
    in a season is averaged over them, weighted by laps, as E21 pools them."""
    M = pd.read_csv(proc(args.subset) / "ig_zone_mass.csv.gz"); M = M[M.zone_idx >= 0]
    bad = misaligned(zn.load_zone_features(proc(args.subset)))
    mis = np.array([any((s_, d) in bad for d in ps.split("_")[2:4]) for ps, s_ in zip(M.pair_season, M.session_id)])
    M = M[~mis].assign(w=lambda m: m.mass * m.n_laps)
    M = M.groupby(["pair_season", "circuit", "zone_idx"]).agg(w=("w", "sum"), n_laps=("n_laps", "sum")).reset_index()
    M["mass"] = M.w / M.n_laps
    A = pd.read_csv(results(args.subset) / "tables" / "E21.csv")
    D = pd.read_csv(results(args.subset) / "tables" / "E21_differences.csv")
    merged = set(zip(*D.loc[D.merged_run, ["pair_season", "circuit", "zone_idx"]].to_numpy().T))
    J = A.merge(M[["pair_season", "circuit", "zone_idx", "mass", "n_laps"]], on=["pair_season", "circuit", "zone_idx"])
    keep = np.array([k not in merged for k in zip(J.pair_season, J.circuit, J.zone_idx)])
    return J[keep], dict(e21=len(A), joined=len(J), merged=int((~keep).sum()), mis_rows=int(mis.sum()))


def plot_f12(R, q, pos, p):
    st = plots.use_style("slide"); fig, ax = plt.subplots()
    ax.hist(R.rho, bins=np.linspace(-1, 1, 21), color=plots.MODERN, edgecolor="white")
    ax.axvline(0, color=plots.INK3, lw=1, ls=":")
    ax.axvline(q[0.5], color=plots.INK, lw=2)
    ax.text(q[0.5], ax.get_ylim()[1] * 0.95, f"  median ρ {q[0.5]:+.2f}", color=plots.INK, va="top", fontsize=st["label"])
    ax.set_xlabel("Spearman ρ across a circuit's zones: E20 zone mass (CNN) against E21 single-zone accuracy (C1-LR)")
    ax.set_ylabel("(pair-season, circuit) cells")
    ax.set_title(f"Does the CNN look at the corners that tell teammates apart?\nρ > 0 in {pos} of {len(R)} "
                 f"(pair-season, circuit) cells, sign test p = {p:.2g}")
    fig.tight_layout()
    path = plots.save(fig, "F12", args.subset) if not args.quick else out / "F12.png"
    if args.quick:
        fig.savefig(path, dpi=72)
    plt.close(fig)
    return path


def plot_f3(J):
    """F3: for each of F11's pairs, at its race with the most scored laps, the two zones E22 keeps with the most E20
    mass: both teammates' mean speed, throttle and brake windows over their clean R laps there, ± 95% CI (1.96 SE).
    The zones are picked by mass alone; their E21 accuracy and readable difference are only printed."""
    st = plots.use_style("slide"); src = proc(args.subset)
    M = pd.read_csv(src / "ig_zone_mass.csv.gz"); M = M[M.zone_idx >= 0]
    idx = pd.read_csv(src / "zone_index.csv.gz"); Xz = zn.load_X_zone(src)
    corner = pd.read_csv(src / "zones.csv").set_index(["session_id", "zone_idx"]).corner_number
    D = pd.read_csv(results(args.subset) / "tables" / "E21_differences.csv"); D = D[~D.merged_run]
    fig = plt.figure(figsize=(st["fig"][0], 10)); outer = fig.add_gridspec(len(args.pairs), 2, hspace=0.5, wspace=0.15)
    picked = []
    for i, ps in enumerate(args.pairs):
        m = M[M.pair_season == ps]
        if m.empty:
            continue
        sid = m.groupby("session_id").n_laps.max().idxmax(); circ = m.circuit[m.session_id == sid].iloc[0]
        ok = J[(J.pair_season == ps) & (J.circuit == circ)].set_index("zone_idx")
        top = m[(m.session_id == sid) & m.zone_idx.isin(ok.index)].nlargest(2, "mass")
        A, B = ps.split("_")[2:4]
        L = laps[(laps.session_id == sid) & laps.clean & laps.driver.isin([A, B])]
        for j, z in enumerate(top.itertuples()):
            axs = [fig.add_subplot(g) for g in outer[i, j].subgridspec(3, 1, height_ratios=[2, 1, 1], hspace=0.1)]
            for drv, col in [(A, plots.DRIVER_A), (B, plots.DRIVER_B)]:
                rows = np.sort(idx.index[(idx.zone_idx == z.zone_idx) & idx.lap_uid.isin(L.lap_uid[L.driver == drv])])
                W = Xz[rows].astype(float)
                for ax, c in zip(axs, (0, 1, 2)):
                    mu = np.nanmean(W[:, :, c], 0)
                    se = np.nanstd(W[:, :, c], 0, ddof=1) / np.sqrt(np.isfinite(W[:, :, c]).sum(0))
                    ax.plot(zn.OFF, mu, color=col, lw=1.4, label=f"{drv} ({len(rows)} laps)")
                    ax.fill_between(zn.OFF, mu - 1.96 * se, mu + 1.96 * se, color=col, alpha=0.25, lw=0)
            cn = corner.get((sid, z.zone_idx), np.nan); where = f"T{int(cn)}" if pd.notna(cn) else f"zone {z.zone_idx}"
            d = D[(D.pair_season == ps) & (D.session_id == sid) & (D.zone_idx == z.zone_idx)]
            d = d.loc[d.t.abs().idxmax()] if len(d) else None
            diff = "" if d is None else (f"\n{d.A} − {d.B}: {d.feature} {d['diff']:+.1f} ± {d.se:.1f} {UNITS[d.feature]} "
                                         f"(t = {d.t:.1f})")
            axs[0].set_title(f"{A}–{B} {ps[:4]}, {circ} {where}: {z.share:.0%} of |IG|, zone alone "
                             f"{ok.single[z.zone_idx]:.2f}" + diff, fontsize=st["tick"])
            axs[0].legend(fontsize=st["tick"] - 2, loc="lower left")
            for ax, lab in zip(axs, ["km/h", "thr %", "brake"]):
                ax.set_ylabel(lab, fontsize=st["tick"]); ax.tick_params(labelsize=st["tick"] - 2)
            for ax in axs[:2]:
                ax.tick_params(labelbottom=False)
            axs[0].yaxis.set_major_locator(plt.MaxNLocator(3, prune="lower"))   # its lowest label sat on the throttle's
            fig.align_ylabels(axs)
            if i == len(args.pairs) - 1:
                axs[2].set_xlabel("metres from the zone's apex (session mean)")
            picked.append(dict(pair_season=ps, session_id=sid, circuit=circ, zone_idx=z.zone_idx, corner=where,
                               ig_share=z.share, single=ok.single[z.zone_idx],
                               diff="" if d is None else sentence(d)))
    fig.suptitle("Case studies: the two corners where the CNN looks most, per pair (F11's pairs)",
                 fontsize=st["label"], color=plots.INK, y=0.995)
    path = plots.save(fig, "F3", args.subset) if not args.quick else out / "F3.png"
    if args.quick:
        fig.savefig(path, dpi=72)
    plt.close(fig)
    return path, pd.DataFrame(picked)


def e22():
    J, n = e22_cells(); rows = []
    for (ps, circ), g in J.groupby(["pair_season", "circuit"]):
        if len(g) >= 5:
            top = g.loc[g.mass.idxmax()]
            rows.append(dict(pair_season=ps, circuit=circ, zones=len(g), rho=spearmanr(g.mass, g.single).statistic,
                             top_zone=int(top.zone_idx), top_single=top.single, median_single=g.single.median()))
    R = pd.DataFrame(rows); n_nan = int(R.rho.isna().sum()); R = R.dropna(subset=["rho"])
    q = R.rho.quantile([0.25, 0.5, 0.75]); pos = int((R.rho > 0).sum()); n_sign = int((R.rho != 0).sum())
    p = binomtest(pos, n_sign).pvalue
    above = (R.top_single >= R.median_single).mean()
    (out / "tables").mkdir(parents=True, exist_ok=True)
    R.to_csv(out / "tables" / "E22.csv", index=False)
    f12 = plot_f12(R, q, pos, p); f3, picked = plot_f3(J)
    lines = ["# E22: do the CNN's attributions agree with the hand-built corner features? (Q4)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}. Within each (pair-season, "
             "circuit), the Spearman correlation across its braking zones between E20's zone mass (mean |IG| of E03's "
             "CNN in the zone window, over the pair's scored R test laps) and E21's single-zone accuracy (C1-LR on that "
             "zone's 10 features alone). Cells with >= 5 zones.", "",
             f"- **{len(R)} (pair-season, circuit) cells** from {R.pair_season.nunique()} pair-seasons, median "
             f"{R.zones.median():.0f} zones each ({n_nan} more had a constant side, so no ρ).",
             f"- **Spearman ρ: median {q[0.5]:+.3f} (IQR {q[0.25]:+.3f} to {q[0.75]:+.3f}), mean {R.rho.mean():+.3f}; "
             f"ρ > 0 in {pos} of {len(R)} cells ({pos / len(R):.0%}), sign test p = {p:.2g}.**",
             f"- The zone with the most mass is at or above its cell's median single-zone accuracy in {above:.0%} of cells.",
             f"- Exclusions, as E21: {n['mis_rows']} E20 (pair-season, race, zone) rows dropped because a driver's zone "
             f"windows are misaligned (E21's 16 driver-sessions); {n['merged']} of the {n['joined']:,} joined zones dropped "
             "as merged braking runs (E21_differences, `merged_run`). "
             f"{n['e21'] - n['joined']:,} of E21's {n['e21']:,} cells had no E20 mass to join.",
             "- Per cell: `E22.csv`. Figure F12 is the distribution.", "",
             "## By circuit (median ρ over its pair-seasons)", "", "| circuit | cells | median ρ | share ρ > 0 |",
             "|---|---|---|---|"]
    for circ, g in R.groupby("circuit"):
        lines.append(f"| {circ} | {len(g)} | {g.rho.median():+.2f} | {(g.rho > 0).mean():.0%} |")
    lines += ["", "## F3: how the case-study zones were picked", "",
              f"F11's three pairs ({', '.join(args.pairs)}). For each, the race with the most scored R test laps in E20, "
              "and its two zones with the most E20 mass among the zones E22 keeps. The zones were chosen by mass alone, "
              "before their E21 accuracy or differences were looked at; those are printed, not used. The windows are "
              "each driver's mean over their clean laps of that race at that zone (speed, throttle, brake share), "
              "± 1.96 standard errors.", "", "| pair-season | race | corner | share of \\|IG\\| | zone alone (E21) | "
              "largest readable difference (E21) |", "|---|---|---|---|---|---|"]
    lines += [f"| {r.pair_season} | {r.session_id} | {r.corner} | {r.ig_share:.1%} | {r.single:.3f} | {r['diff'] or '–'} |"
              for _, r in picked.iterrows()]
    (out / "tables" / "E22.md").write_text("\n".join(lines) + "\n")
    log("\n".join(lines[4:8])); log(f"F12: {f12}"); log(f"F3: {f3}")


if "E20" in args.exp:
    e20()
if "E21" in args.exp:
    e21()
if "E22" in args.exp:
    e22()
log(f"done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
