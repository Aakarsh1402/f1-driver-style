"""P8.2 (TODO T12): Q3, does a driver's style follow them into a new pairing?

E17 (main, T3). For each season s of splits/t3.json, C2 and M1 are trained on every clean R+S lap of the seasons
    before s, and score the season's predictable first-time pairings with s = (W_A - W_B)·z. §3.8's Q3 recipe:
    no validation circuits; M1 runs for E epochs (the median best epoch of E03's folds at seed 0); two input
    variants, full (all 5 channels / the 12 STYLE aggregates) and car-agnostic (speed, throttle, brake / the 9
    PEDAL aggregates), because gear and RPM depend on the car, which is what changes in Q3.
E18 (first attempt, kept on purpose). Pair-classifier transfer, as the pilot's q3_probe.py: a same-lap difference
    classifier for d vs their teammate in s-1, applied to d vs the teammate in s. The pilot showed why it fails
    (RUS vs ANT 0.10): it learns what tells d from one teammate, which needn't tell d from the next one.
E19 (control). Stayers, the same pair in y and y + k: C1-LR on their clean R laps in y, tested in y + k, next to
    the pair's own T1 accuracy in y + k. P11.3 reuses it for k = 2, 3 (--gap).

E25 (P8.3, TODO T13). The 2026 regulation reset: C2 and M1 trained with E17's recipe on every clean R+S lap of
    2018-25, scoring 2026's clean R and Q laps (data/processed/2026/) of the pairs whose drivers each have >= 200
    clean laps in 2018-25 and are linked in that teammate graph. Groups: continuing (teammates in 2025), first-time
    (never teammates before), earlier (teammates before 2025, not in it). Every car is new in 2026, so a pair that
    is still told apart carries style, not car.

Per-pairing accuracies come from evaluate.pair_table, as for E28 (70_questions.py). None of the four scores T1's
scored set, so they write tables, not summary.csv rows.

    python scripts/40_q3.py --exp E17 E18 E19 --quick --threads 2   (first season, 3 sessions, 1 epoch; discarded)
    python scripts/40_q3.py --exp E17 E18 E19 --subset pilot        (no predictable pairings, PLAN G4; E18 RUS-ANT)
    python scripts/40_q3.py --exp E17 E18 E19                       (full data)
    python scripts/40_q3.py --exp E17 --seed 1                      (T25)
    python scripts/40_q3.py --exp E17 E18 E19 --rescore             (E17 from its saved prediction files, no training)
    python scripts/40_q3.py --exp E25 [--quick | --subset pilot]    (T13: after 02_build_dataset.py --season 2026)
    python scripts/40_q3.py --exp E25 --rescore                     (E25 from its saved prediction files)
"""
import argparse
import itertools
import sys
import tempfile
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, lineups, plots, splits         # noqa: E402
from f1style.classical import c2_scores, centre, fit_c2, teammate_mask        # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.features import PEDAL, STYLE                                     # noqa: E402
from f1style.models import CNN                                                # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import pair_scores, train_supervised                       # noqa: E402

LR, WIDTH = 2e-3, 32         # M1's B13 recipe (decisions 2026-10-22)
LAM = 0.0                    # C2's λ: Q3 has no validation circuits, so T1's fold-0 choice stays (0 for STYLE and PEDAL)
VARIANTS = {"full": dict(channels=(0, 1, 2, 3, 4), feats=STYLE),            # channels: speed, throttle, brake,
            "car_agnostic": dict(channels=(0, 1, 2), feats=PEDAL),          # gear, rpm (§3.4)
            # T33: every channel, each lap minus its team-session's mean lap (what the two cars share). M1 only: the
            # 12 lap features have no team-centred version. E17 only, and only when --variant asks for it.
            "team_centred": dict(channels=(0, 1, 2, 3, 4), feats=None, centring="team")}

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E17", "E18", "E19", "E25"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="E17: first season, 3 training sessions, 1 epoch; output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--gap", type=int, default=1, help="E19: seasons between training and test (P11.3 uses 2 and 3)")
ap.add_argument("--threads", type=int, default=8, help="torch threads (2 while another run uses the CPU)")
ap.add_argument("--variant", nargs="+", choices=list(VARIANTS), default=["full", "car_agnostic"],
                help="E17: the variants to train; the others are scored again from their saved prediction files, so "
                     "a run of one variant leaves the others' files alone and E17.md keeps every variant (T33)")
ap.add_argument("--rescore", action="store_true",
                help="E17, E25: score their saved prediction files again instead of training (T02 added macro-F1)")
args = ap.parse_args()
torch.set_num_threads(args.threads)
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
draws = 50 if args.quick else 1000
rng = np.random.default_rng(args.seed)
sfx = "" if args.seed == 0 else f"_s{args.seed}"     # T25's extra seeds get their own tables

t0 = time.time()
laps = lp.load_laps(proc(args.subset)); ses_of = laps.set_index("lap_uid").ses
drivers = sorted(laps.driver.unique()); D = {d: i for i, d in enumerate(drivers)}
rs = (laps.clean & laps.ses.isin(["R", "S"])).to_numpy()
c = laps[laps.clean].copy()
c[STYLE] = centre(c, STYLE).to_numpy()                # centred by the session's clean laps, as in E01 (PEDAL ⊂ STYLE)
print(f"{len(laps)} laps, {rs.sum()} clean R+S, {len(drivers)} drivers ({time.time() - t0:.0f} s)")


def log(exp, *a):
    line = " ".join(str(x) for x in a); print(line, flush=True)
    d = out / "runs" / exp if args.quick else RUNS / (exp + ("_pilot" if args.subset else ""))
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "log.txt", "a") as f:
        f.write(line + "\n")


def t1_tables(exp, model, variant):
    """Per pair-season accuracy on T1 (seed 0), R and Q, from an experiment's prediction files; None if absent.
    A pair-season with under 20 laps for either driver gets NaN, so it never enters a mean."""
    files = sorted((results(args.subset) / "preds").glob(f"{exp}__{model}__{variant}__f*__s0.csv.gz"))
    if not files:
        return None
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    tabs = {sp: ev.pair_table(e[e.ses == sp]).set_index("pair_season") for sp in ["R", "Q"]}
    for t in tabs.values():                          # under 20 laps per driver is no bound, as for every score (17 Nov)
        t.loc[~t.eligible, ["single", "pairs", "f1"]] = np.nan
    return tabs


def sign_flip_p(x):
    """Two-sided sign-flip test of mean(x) = 0: exact over all 2^n sign patterns when n <= 20."""
    x = np.asarray(x, float)
    S = np.array(list(itertools.product([1, -1], repeat=len(x)))) if len(x) <= 20 else rng.choice([1, -1], (100_000, len(x)))
    return float(np.mean(np.abs(S @ x) >= abs(x.sum()) - 1e-12))


def boot_ci(x):
    """95% CI of the mean from resampling the pairings."""
    x = np.asarray(x, float)
    return tuple(np.percentile(x[rng.integers(0, len(x), (draws, len(x)))].mean(1), [2.5, 97.5]))


def md_table(df, floats=3):
    fmt = lambda v: f"{v:.{floats}f}" if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("–" if isinstance(v, float) else str(v))
    return ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)] + \
           ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]


def write(name, lines):
    path = out / "tables" / f"{name}{sfx}.md"; path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


# ---------------------------------------------------------------- E17: predict first-time pairings

def q3_list():
    """T3's pairings, with lineage, movers and graph distance from lineups.q3_pairings. On the full data they must
    match the frozen splits/t3.json (AGENTS rule 1); the pilot has no earlier seasons, so it has none (G4)."""
    q = lineups.q3_pairings(laps)
    q = q[q.predictable].reset_index(drop=True) if len(q) else q
    if not args.subset:
        frozen = {(int(s), a, b) for s, prs in splits.load_split("t3.json").items() for a, b in prs}
        found = set(zip(q.season.astype(int), q.A, q.B))
        if frozen != found:
            raise SystemExit(f"q3_pairings and splits/t3.json disagree on {sorted(frozen ^ found)}: the split is "
                             "frozen, so stop and write it up in decisions.md")
    return q


def e03_epochs():
    """§3.8: E = the median best epoch of E03's 5 folds at seed 0 (best_epoch counts from 1)."""
    t = pd.read_csv(results() / "tables" / "E03_folds.csv")
    return int(np.median(t[(t.model == "M1") & (t.variant == "all") & (t.seed == 0)].best_epoch))


def train_rows(s):
    """Clean R+S laps of every season before s; --quick keeps 3 sessions."""
    tr = np.flatnonzero(rs & (laps.year < s).to_numpy())
    if args.quick:
        tr = tr[np.isin(laps.session_id.to_numpy()[tr], laps.session_id.iloc[tr].unique()[:3])]
    return tr


def m1_preds(s, variant, te, epochs):
    tr = train_rows(s)
    data = LapData(laps, X, tr, drivers, seed=args.seed, channels=VARIANTS[variant]["channels"],
                   centring=VARIANTS[variant].get("centring", "session"))
    torch.manual_seed(args.seed)
    model = CNN(c_in=data.batch(tr[:1])[0].shape[1], n_drivers=len(drivers), width=WIDTH)
    tk = time.time()
    model, hist = train_supervised(model, data, tr, np.array([], int), LR, seed=args.seed, fixed_epochs=epochs,
                                   log=lambda h: log("E17", f"M1 {variant} {s} epoch {h['epoch'] + 1} loss "
                                                            f"{h['loss']:.4f} {h['sec']:.0f} s"))
    runs = out / "runs" / "E17" if args.quick else RUNS / ("E17" + ("_pilot" if args.subset else ""))
    hist.to_csv(runs / f"hist_M1_{variant}_{s}_s{args.seed}.csv", index=False)
    torch.save(model.state_dict(), runs / f"model_M1_{variant}_{s}_s{args.seed}.pt")
    log("E17", f"M1 {variant} {s}: {len(tr)} training laps, {epochs} epochs, {(time.time() - tk) / 60:.1f} min")
    return pair_scores(model, data, te, laps, drivers)


def c2_preds(s, variant, te):
    feats = VARIANTS[variant]["feats"]
    tr = c[c.ses.isin(["R", "S"]) & (c.year < s)]
    if args.quick:
        tr = tr[tr.session_id.isin(tr.session_id.unique()[:3])]
    t = c[c.lap_uid.isin(laps.lap_uid.to_numpy()[te])]
    ss = StandardScaler().fit(tr[feats])
    W = fit_c2(ss.transform(tr[feats]), tr.driver.map(D).to_numpy(), teammate_mask(tr, drivers), LAM)
    ab = t.pair_season.str.split("_")
    return pd.DataFrame({"lap_uid": t.lap_uid.to_numpy(),
                         "s": c2_scores(ss.transform(t[feats]), W, ab.str[2].map(D).to_numpy(), ab.str[3].map(D).to_numpy())})


def saved_preds(model, variant, s):
    """--rescore: the prediction file an earlier E17 run wrote for this model, variant and season."""
    return pd.read_csv(out / "preds" / f"E17__{model}__{variant}__f{s}__s{args.seed}.csv.gz")[["lap_uid", "s"]]


def e17():
    q = q3_list()
    if len(q) == 0:
        log("E17", "E17: no predictable first-time pairings" + (" (as PLAN G4 expects on the pilot)" if args.subset else ""))
        return
    epochs = 1 if args.quick else e03_epochs()
    seasons = sorted(q.season.unique())[:1] if args.quick else sorted(q.season.unique())
    log("E17", f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}\nE17: {len(q)} pairings in seasons "
               f"{seasons}; M1 runs {epochs} epochs; C2 λ = {LAM}" + (" (rescored from the saved prediction files)" if args.rescore else ""))
    q["pair_season"] = q.season.astype(str) + "_" + q.lineage + "_" + q.A + "_" + q.B
    upper = t1_tables("E03", "M1", "all")
    rows = []
    for s in seasons:
        qs = q[q.season == s]
        te = np.flatnonzero((laps.clean & laps.ses.isin(["R", "Q"]) & laps.pair_season.isin(qs.pair_season)).to_numpy())
        for variant in VARIANTS:
            for model, make in [("C2", lambda: c2_preds(s, variant, te)), ("M1", lambda: m1_preds(s, variant, te, epochs))]:
                if model == "C2" and VARIANTS[variant]["feats"] is None:
                    continue                           # team_centred is an input of the CNN only
                saved = args.rescore or variant not in args.variant
                if saved and not (out / "preds" / f"E17__{model}__{variant}__f{s}__s{args.seed}.csv.gz").exists():
                    continue                           # a variant this seed never ran: left out of the tables
                P = (saved_preds(model, variant, s) if saved else make()).assign(split=lambda p: p.lap_uid.map(ses_of))
                if not saved:
                    ev.write_preds(P, "E17", model, variant, s, args.seed, out=out)
                e = ev.join_laps(P[["lap_uid", "s"]], laps)
                for sp in ["R", "Q"]:
                    t = ev.pair_table(e[e.ses == sp]).set_index("pair_season")
                    for r in qs.itertuples():
                        if r.pair_season not in t.index:
                            continue
                        u = upper[sp].single.get(r.pair_season, np.nan) if upper else np.nan
                        rows.append(dict(season=s, pairing=f"{r.A}/{r.B}", lineage=r.lineage, model=model, variant=variant,
                                         split=sp, single=t.single[r.pair_season], pairs=t.pairs[r.pair_season], f1=t.f1[r.pair_season],
                                         nA=int(t.nA[r.pair_season]), nB=int(t.nB[r.pair_season]),
                                         eligible=bool(t.eligible[r.pair_season]), movers=r.movers if isinstance(r.movers, str) else "",
                                         graph_distance=int(r.graph_distance), t1_e03=u))
                log("E17", f"{s} {model} {variant} {'scored again from its file' if saved else 'done'} ({time.time() - t0:.0f} s)")
    R = pd.DataFrame(rows)
    R.to_csv(out / "tables" / f"E17{sfx}.csv", index=False)
    summary = []
    for (model, variant, sp), g in R[R.eligible].groupby(["model", "variant", "split"]):
        lo, hi = boot_ci(g.single)
        mv = g.movers.ne("")
        summary.append(dict(model=model, variant=variant, split=sp, pairings=len(g), single=g.single.mean(), ci_lo=lo,
                            ci_hi=hi, sign_flip_p=sign_flip_p(g.single - 0.5), pairs=g.pairs.mean(), f1=g.f1.mean(),
                            movers=g.single[mv].mean() if mv.any() else np.nan,
                            non_movers=g.single[~mv].mean() if (~mv).any() else np.nan, t1_e03=g.t1_e03.mean()))
    S = pd.DataFrame(summary)
    lines = ["# E17: predicting first-time pairings (Q3, T3)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}, seed {args.seed}. "
             f"For each season s in `splits/t3.json`, the models train on every clean R+S lap of the seasons before s "
             f"and score the season's predictable first-time pairings (clean R and Q laps). M1: {epochs} epochs "
             f"(§3.8: the median best epoch of E03's folds at seed 0), lr {LR:g}, width {WIDTH}. C2: λ = {LAM:g} "
             "(T1's fold-0 choice; Q3 has no validation circuits). Variants: full = 5 channels / 12 STYLE; "
             "car_agnostic = speed, throttle, brake / the 9 PEDAL aggregates; team_centred (M1 only, T33) = 5 channels, each "
             "lap minus its team-session's mean lap, where the other two subtract the session's.",
             "", "Means over eligible pairings (>= 20 laps per driver), 95% CI from resampling pairings, two-sided "
             "exact sign-flip test of (accuracy - 0.5); `f1` = macro-F1, the mean of the per-pairing values. `t1_e03` = the same pair-seasons' T1 accuracy in E03 (M1, "
             "unseen circuits but seen drivers and pairing): the upper bound.", "", "## Summary", ""]
    lines += md_table(S) + ["", "## Per pairing (R, single-lap)", ""]
    W = R[R.split == "R"].pivot_table(index=["season", "pairing", "lineage", "movers", "graph_distance"],
                                      columns=["model", "variant"], values="single").reset_index()
    W.columns = [" ".join(map(str, col)).strip() for col in W.columns]
    W = W.merge(R[R.split == "R"].drop_duplicates(["season", "pairing"])[["season", "pairing", "t1_e03"]],
                on=["season", "pairing"])
    lines += md_table(W) + ["", "Per-pairing Q rows, lap counts and same-lap pair accuracy: `E17.csv`."]
    log("E17", "\n".join(md_table(S)))
    log("E17", f"wrote {write('E17', lines)}")
    if not args.quick:
        log("E17", f"F10: {plot_f10(R)}")


def plot_f10(R):
    """F10: one row per pairing, R single-lap accuracy for both variants, C2 and M1 side by side; the T1 bound."""
    st = plots.use_style("slide")
    r = R[R.split == "R"].copy(); r["label"] = r.season.astype(str) + " " + r.pairing + " (" + r.lineage + ")"
    labels = sorted(r.label.unique())[::-1]; y = {l: i for i, l in enumerate(labels)}
    fig, axes = plt.subplots(1, 2, figsize=st["fig"], sharey=True, constrained_layout=True)
    for ax, model in zip(axes, ["C2", "M1"]):
        g = r[r.model == model]
        ax.axvline(0.5, color=plots.AXIS, lw=1, zorder=0)
        for variant, hollow in [("full", False), ("car_agnostic", True)]:
            for v in g[g.variant == variant].itertuples():
                plots.dot_ci(ax, y[v.label], v.single, None, None, plots.CLASSICAL if model == "C2" else plots.MODERN,
                             hollow=hollow)
        for v in g[g.variant == "full"].itertuples():
            if np.isfinite(v.t1_e03):
                ax.plot([v.t1_e03], [y[v.label]], "|", ms=14, mew=2, color=plots.INK3)
        ax.set_yticks(range(len(labels)), labels); ax.set_xlim(0, 1); ax.set_xlabel("single-lap accuracy, R")
        ax.set_title(f"{model}: filled = full input, hollow = car-agnostic, | = T1 (E03)", fontsize=st["label"])
    return plots.save(fig, f"F10{sfx}", subset=args.subset)


# ---------------------------------------------------------------- E18: pair-classifier transfer

def main_pair(year):
    """Each driver's pair-season in a year: the one with the most clean R laps (a mid-season swap gives two)."""
    r = c[(c.year == year) & (c.ses == "R") & c.pair_season.notna()]
    n = r.groupby(["driver", "pair_season"]).size().reset_index(name="n").sort_values("n").groupby("driver").tail(1)
    return dict(zip(n.driver, n.pair_season))


def same_lap_diffs(ps, d):
    """d's centred STYLE minus the teammate's, one row per same-lap pair of the pair-season's clean R laps."""
    r = c[(c.pair_season == ps) & (c.ses == "R")].set_index(["team_session", "lap"])
    j = r[r.driver == d][STYLE].join(r[r.driver != d][STYLE], how="inner", rsuffix="_o")
    return j[STYLE].to_numpy() - j[[f + "_o" for f in STYLE]].to_numpy()


def e18():
    mate = lambda ps, d: next(x for x in ps.split("_")[2:] if x != d)
    rows = []
    for s in sorted(c.year.unique())[1:]:
        prev, cur = main_pair(s - 1), main_pair(s)
        for d in sorted(set(prev) & set(cur)):
            Xtr, Xte = same_lap_diffs(prev[d], d), same_lap_diffs(cur[d], d)
            if len(Xtr) < 20 or len(Xte) < 20:
                continue
            flip = rng.random(len(Xtr)) < 0.5              # random orientation, so the classifier can't learn a bias
            Xf = np.where(flip[:, None], -Xtr, Xtr)
            ss = StandardScaler().fit(Xf); clf = LogisticRegression(C=0.3, max_iter=2000).fit(ss.transform(Xf), ~flip)
            f = lambda Z: clf.decision_function(ss.transform(Z))
            acc = float(ev.hit(0.5 * (f(Xte) - f(-Xte))).mean())   # both orientations of each test pair
            old, new = mate(prev[d], d), mate(cur[d], d)
            same_team = prev[d].split("_")[1] == cur[d].split("_")[1]
            rows.append(dict(season=s, driver=d, old_mate=old, new_mate=new,
                             group="same teammate (control)" if new == old else
                             "new teammate, same team" if same_team else "moved team",
                             train_pairs=len(Xtr), test_pairs=len(Xte), accuracy=acc))
    R = pd.DataFrame(rows)
    if R.empty:
        print("E18: no driver has same-lap pairs in two consecutive seasons"); return
    R.to_csv(out / "tables" / f"E18{sfx}.csv", index=False)
    G = R.groupby("group").accuracy.agg(["size", "mean", "median"]).reset_index()
    G = G.rename(columns={"size": "drivers", "mean": "mean accuracy", "median": "median"})
    check = R[(R.driver == "RUS") & (R.new_mate == "ANT")]
    lines = ["# E18: pair-classifier transfer (Q3's first attempt, kept on purpose)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}, seed {args.seed}. For each driver d with a teammate in "
             "s-1 and in s: logistic regression (C = 0.3, standardised) on d-minus-teammate centred STYLE differences of "
             "same-lap pairs in s-1 (clean R laps, random sign flips), applied to d vs the teammate in s, averaging "
             "both orientations. Accuracy = the share of s's same-lap pairs where d is picked as d.", "",
             "It is confounded by who the new teammate is: the classifier learns what separates d from one person.", "",
             "## By group", ""] + md_table(G) + ["", "## Per driver", ""] + md_table(R)
    if len(check):
        lines += ["", f"Pilot regression check: RUS vs ANT {check.accuracy.iloc[0]:.3f} (PLAN: 0.10)."]
    print("\n".join(md_table(G)))
    if len(check):
        print(f"E18 RUS vs ANT ({check.season.iloc[0]}): {check.accuracy.iloc[0]:.3f} (PLAN pilot: 0.10)")
    print(f"wrote {write('E18', lines)}")


# ---------------------------------------------------------------- E19: stayers

def e19(k):
    """Pairs (lineage, A, B) present in y and y + k: C1-LR trained on their clean R laps in y, tested in y + k."""
    key = {(int(p.split("_")[0]), *p.split("_")[1:]): p for p in c.pair_season.dropna().unique()}
    preds, pairs = [], []
    for (y, lin, A, B), p0 in sorted(key.items()):
        p1 = key.get((y + k, lin, A, B))
        if p1 is None:
            continue
        tr = c[(c.pair_season == p0) & (c.ses == "R")]; te = c[(c.pair_season == p1) & (c.ses == "R")]
        yA = (tr.driver == A).to_numpy()
        if len(tr) < 100 or len(te) == 0 or yA.all() or not yA.any():
            continue
        ss = StandardScaler().fit(tr[STYLE]); m = LogisticRegression(C=0.3, max_iter=2000).fit(ss.transform(tr[STYLE]), yA)
        preds.append(pd.DataFrame({"lap_uid": te.lap_uid.to_numpy(), "s": m.decision_function(ss.transform(te[STYLE]))}))
        pairs.append(dict(train=p0, test=p1, year=y, lineage=lin, pair=f"{A}/{B}"))
    if not pairs:
        print(f"E19: no pair is kept for {k} season(s)"); return
    t = ev.pair_table(ev.join_laps(pd.concat(preds), laps)).set_index("pair_season")
    t1 = t1_tables("E01", "C1-LR", "style")
    R = pd.DataFrame(pairs)
    R["stayer"] = R.test.map(t.single); R["pairs_acc"] = R.test.map(t.pairs); R["f1"] = R.test.map(t.f1)
    R["eligible"] = R.test.map(t.eligible)
    R["t1_same_season"] = R.test.map(t1["R"].single) if t1 else np.nan
    R["drop"] = R.t1_same_season - R.stayer
    R.to_csv(out / "tables" / f"E19_gap{k}{sfx}.csv", index=False)
    e = R[R.eligible]
    lo, hi = boot_ci(e.stayer) if len(e) else (np.nan, np.nan)
    lines = [f"# E19: stayers, trained in y and tested in y + {k} (Q3's control)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}. C1-LR (C = 0.3) on the pair's centred STYLE, clean R laps "
             f"of season y; scored on its clean R laps in y + {k} with `evaluate.pair_table`. `t1_same_season` = the "
             "pair's T1 accuracy in y + k (E01 C1-LR, unseen circuits within the season): what a model that has seen "
             "the season gets. A stayer that holds up means the style signal is stable for a pair that didn't change.", "",
             f"Eligible pairs: {len(e)}; mean stayer accuracy {e.stayer.mean():.3f} [{lo:.3f}, {hi:.3f}] (macro-F1 "
             f"{e.f1.mean():.3f}); mean T1 in the "
             f"same season {e.t1_same_season.mean():.3f}; mean drop {e['drop'].mean():.3f}.", "", "## Per pair", ""]
    lines += md_table(R.drop(columns=["train"]).rename(columns={"test": "pair_season (test)"}))
    print(lines[4])
    print(f"wrote {write(f'E19_gap{k}' if k != 1 else 'E19', lines)}")


# ---------------------------------------------------------------- E25: the 2026 regulation reset

def e25_pairs(laps26):
    """P8.3's test pairs: 2026 pair-seasons whose drivers each have >= 200 clean laps in 2018-25 and are linked in
    the 2018-25 teammate graph, with their group."""
    n = laps[laps.clean].driver.value_counts()
    old = laps.pair_season.dropna().unique()
    edges = [tuple(p.split("_")[2:4]) for p in old]
    in2025 = {tuple(p.split("_")[2:4]) for p in old if p.startswith("2025_")}
    rows = []
    for ps in sorted(laps26.pair_season.dropna().unique()):
        A, B = ps.split("_")[2:4]; g = lineups.graph_distance(edges, A, B)
        rows.append(dict(pair_season=ps, A=A, B=B, laps_A=int(n.get(A, 0)), laps_B=int(n.get(B, 0)),
                         graph_distance=g, eligible=min(n.get(A, 0), n.get(B, 0)) >= 200 and g is not None,
                         group="continuing" if (A, B) in in2025 else "first-time" if (A, B) not in set(edges) else "earlier"))
    return pd.DataFrame(rows)


def e25_m1(variant, laps26, X26, te, epochs):
    """E17's M1 recipe on every clean R+S lap of 2018-25, scoring the 2026 rows te."""
    tr = train_rows(2026)
    data = LapData(laps, X, tr, drivers, seed=args.seed, channels=VARIANTS[variant]["channels"])
    torch.manual_seed(args.seed)
    model = CNN(c_in=data.batch(tr[:1])[0].shape[1], n_drivers=len(drivers), width=WIDTH)
    tk = time.time()
    model, hist = train_supervised(model, data, tr, np.array([], int), LR, seed=args.seed, fixed_epochs=epochs,
                                   log=lambda h: log("E25", f"M1 {variant} epoch {h['epoch'] + 1} loss {h['loss']:.4f} "
                                                            f"{h['sec']:.0f} s"))
    runs = out / "runs" / "E25" if args.quick else RUNS / ("E25" + ("_pilot" if args.subset else ""))
    hist.to_csv(runs / f"hist_M1_{variant}_s{args.seed}.csv", index=False)
    torch.save(model.state_dict(), runs / f"model_M1_{variant}_s{args.seed}.pt")
    log("E25", f"M1 {variant}: {len(tr)} training laps, {epochs} epochs, {(time.time() - tk) / 60:.1f} min")
    # The 2026 inputs: centred on 2026's own session means (label-free, as m_s always is) and normalised with the
    # training laps' statistics. LapData computes both from what it is given, so the statistics it takes from te
    # are replaced by the training ones before anything is scored.
    d26 = LapData(laps26, X26, te, sorted(set(drivers) | set(laps26.driver)), seed=args.seed,
                  channels=VARIANTS[variant]["channels"])
    d26.mu, d26.sd, d26.sdr = data.mu, data.sd, data.sdr
    return pair_scores(model, d26, te, laps26, drivers)


def e25_c2(variant, c26, uids):
    feats = VARIANTS[variant]["feats"]
    tr = c[c.ses.isin(["R", "S"])]
    if args.quick:
        tr = tr[tr.session_id.isin(tr.session_id.unique()[:3])]
    t = c26[c26.lap_uid.isin(uids)]
    ss = StandardScaler().fit(tr[feats])
    W = fit_c2(ss.transform(tr[feats]), tr.driver.map(D).to_numpy(), teammate_mask(tr, drivers), LAM)
    ab = t.pair_season.str.split("_")
    return pd.DataFrame({"lap_uid": t.lap_uid.to_numpy(),
                         "s": c2_scores(ss.transform(t[feats]), W, ab.str[2].map(D).to_numpy(), ab.str[3].map(D).to_numpy())})


def e25():
    laps26 = lp.load_laps(proc("2026")); X26 = None if args.rescore else lp.load_X(proc("2026"))
    ses26 = laps26.set_index("lap_uid").ses
    c26 = laps26[laps26.clean].copy(); c26[STYLE] = centre(c26, STYLE).to_numpy()   # 2026's own session means
    T = e25_pairs(laps26); ok = T[T.eligible]
    te = np.flatnonzero((laps26.clean & laps26.ses.isin(["R", "Q"]) & laps26.pair_season.isin(ok.pair_season)).to_numpy())
    epochs = 1 if args.quick else e03_epochs()
    log("E25", f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}\nE25: {len(T)} 2026 pair-seasons, "
               f"{len(ok)} eligible ({ok.group.value_counts().to_dict()}), {len(te)} test laps; M1 {epochs} epochs; C2 λ = {LAM}")
    upper = t1_tables("E03", "M1", "all")
    rows = []
    for variant in [v for v in VARIANTS if VARIANTS[v]["feats"] is not None]:      # full and car_agnostic, as P8.3 says
        for model, make in [("C2", lambda: e25_c2(variant, c26, laps26.lap_uid.to_numpy()[te])),
                            ("M1", lambda: e25_m1(variant, laps26, X26, te, epochs))]:
            f = out / "preds" / f"E25__{model}__{variant}__f0__s{args.seed}.csv.gz"
            P = (pd.read_csv(f)[["lap_uid", "s"]] if args.rescore else make()).assign(split=lambda p: p.lap_uid.map(ses26))
            if not args.rescore:
                ev.write_preds(P, "E25", model, variant, 0, args.seed, out=out)  # one split, filed as fold 0
            e = ev.join_laps(P[["lap_uid", "s"]], laps26)
            for sp in ["R", "Q"]:
                t = ev.pair_table(e[e.ses == sp]).set_index("pair_season")
                for r in ok.itertuples():
                    if r.pair_season not in t.index:
                        continue
                    old = [p for p in (upper[sp].index if upper else []) if p.startswith("2025_") and p.endswith(f"_{r.A}_{r.B}")]
                    rows.append(dict(pair=f"{r.A}/{r.B}", lineage=r.pair_season.split("_")[1], group=r.group, model=model,
                                     variant=variant, split=sp, single=t.single[r.pair_season], pairs=t.pairs[r.pair_season],
                                     f1=t.f1[r.pair_season], nA=int(t.nA[r.pair_season]), nB=int(t.nB[r.pair_season]),
                                     eligible=bool(t.eligible[r.pair_season]),
                                     t1_2025=upper[sp].single[old[0]] if old else np.nan))
            log("E25", f"{model} {variant} done ({time.time() - t0:.0f} s)")
    R = pd.DataFrame(rows); R.to_csv(out / "tables" / f"E25{sfx}.csv", index=False)
    summary = []
    for (group, model, variant, sp), g in R[R.eligible].groupby(["group", "model", "variant", "split"]):
        lo, hi = boot_ci(g.single)
        summary.append(dict(group=group, model=model, variant=variant, split=sp, pairs_n=len(g), single=g.single.mean(),
                            ci_lo=lo, ci_hi=hi, sign_flip_p=sign_flip_p(g.single - 0.5), pairs=g.pairs.mean(),
                            f1=g.f1.mean(), t1_2025=g.t1_2025.mean()))
    S = pd.DataFrame(summary)
    lines = ["# E25: does style survive the 2026 regulation reset? (P8.3)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}, seed {args.seed}. C2 "
             f"and M1 train with E17's recipe on every clean R+S lap of 2018-25 (M1: {epochs} epochs, lr {LR:g}, width "
             f"{WIDTH}; C2: λ = {LAM:g}) and score 2026's clean R and Q laps (data/processed/2026/, its own session "
             "means; M1's inputs normalised with the training laps' statistics). Test pairs: both drivers have >= 200 "
             "clean laps in 2018-25 and are linked in that teammate graph. continuing = teammates in 2025; first-time "
             "= never teammates before; earlier = teammates before 2025 but not in it. Every car is new in 2026.", "",
             "Means over eligible pairs (>= 20 laps per driver), 95% CI from resampling pairs, two-sided exact "
             "sign-flip test of (accuracy - 0.5). `t1_2025` = the pair's 2025 T1 accuracy in E03 (M1), where the pair "
             "existed.", "", "## Pairs", ""]
    lines += md_table(T[["pair_season", "group", "laps_A", "laps_B", "graph_distance", "eligible"]])
    lines += ["", "## Summary", ""] + md_table(S) + ["", "## Per pair (R, single-lap)", ""]
    W = R[R.split == "R"].pivot_table(index=["pair", "lineage", "group"], columns=["model", "variant"], values="single").reset_index()
    W.columns = [" ".join(map(str, col)).strip() for col in W.columns]
    W = W.merge(R[R.split == "R"].drop_duplicates("pair")[["pair", "t1_2025"]], on="pair")
    lines += md_table(W) + ["", "Per-pair Q rows, lap counts and same-lap pair accuracy: `E25.csv`."]
    log("E25", "\n".join(md_table(S)))
    log("E25", f"wrote {write('E25', lines)}")
    if not args.quick:
        log("E25", f"F14: {plot_f14(R)}")


def plot_f14(R):
    """F14: one row per 2026 pair, R single-lap accuracy for each model and variant, grouped by continuing /
    first-time / earlier."""
    st = plots.use_style("slide")
    r = R[R.split == "R"].copy()
    order = {"continuing": 0, "earlier": 1, "first-time": 2}
    labels = r.drop_duplicates("pair").sort_values(["group", "pair"], key=lambda x: x.map(order) if x.name == "group" else x)
    y = {p: i for i, p in enumerate(labels.pair)}
    fig, ax = plt.subplots(figsize=st["fig"], constrained_layout=True)
    ax.axvline(0.5, color=plots.AXIS, lw=1, zorder=0)
    marks = [("C2", "full", plots.CLASSICAL, False), ("C2", "car_agnostic", plots.CLASSICAL, True),
             ("M1", "full", plots.MODERN, False), ("M1", "car_agnostic", plots.MODERN, True)]
    for j, (m, v, col, hollow) in enumerate(marks):
        g = r[(r.model == m) & (r.variant == v)]
        for row in g.itertuples():
            plots.dot_ci(ax, y[row.pair] + (j - 1.5) * 0.15, row.single, None, None, col, hollow=hollow, size=8)
        ax.plot([], [], "o", color=col, mfc="white" if hollow else col, label=f"{m} {v}")
    ax.set_yticks(range(len(y)), [f"{p} ({labels.set_index('pair').group[p]})" for p in y]); ax.invert_yaxis()
    ax.set_xlabel("2026 single-lap accuracy (R)"); ax.legend(loc="lower right"); ax.grid(axis="x")
    ax.set_title("E25: telling 2026 teammates apart with models trained on 2018-25")
    return plots.save(fig, "F14", args.subset)


X = lp.load_X(proc(args.subset)) if {"E17", "E25"} & set(args.exp) and not args.rescore else None
(out / "tables").mkdir(parents=True, exist_ok=True)
if "E17" in args.exp:
    e17()
if "E18" in args.exp:
    e18()
if "E19" in args.exp:
    e19(args.gap)
if "E25" in args.exp:
    e25()
print(f"done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
