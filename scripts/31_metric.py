"""P7.3 (TODO T22): E13 = the triplet style embedding (M5). Each fold's E03 seed-0 CNN is trained on with a triplet
loss on its L2-normalised 64-d embedding (f1style.metric): positive = a training lap of the same driver from another
session; negative = with probability 0.7 the teammate's lap in the same session (when there is one), else a lap of a
random driver of another team. TripletMarginLoss(margin=0.2), lr 5e-4, 5 epochs, batches of 256 anchors.
- Prototype scores: prototype = the normalised mean training embedding per driver-season; s = cos(z, p_A) - cos(z, p_B)
  on the scored R and Q test laps, summarised by evaluate.summarise_exp (model M5, variant all).
- Retrieval (§3.7, evaluate.retrieval_metrics, cosine): 10-NN accuracy with the fold's training laps as gallery, and mAP
  of 1,000 test queries per fold (5,000 in all, seed 0) against the fold's test laps of other sessions. Per split (R, Q),
  pooled over the folds (weighted by laps and queries), into summary.csv as metrics knn10 and map.
- F9: a 2-D PCA of fold 0's prototypes, teammates joined by lines. runs/E13/prototypes.csv holds every fold's
  prototypes (P11.3 (c)); results/tables/E13_prototypes.csv is a committed copy. results/tables/E13_embedding.md
  has the numbers (60_tables.py writes E13.md from summary.csv).

    python scripts/31_metric.py --exp E13 --quick --threads 2   (fold 0, 3 sessions, 1 epoch, 50 draws; discarded)
    python scripts/31_metric.py --exp E13 --subset pilot
    python scripts/31_metric.py --exp E13 --resume              (--resume skips folds whose files exist)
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

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, metric as mt, plots, splits   # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.models import CNN                                                # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402

WIDTH, N_QUERY = 32, 1000                             # E03's CNN; mAP queries per fold (5 folds = §3.7's 5,000)

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E13"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0, 3 training sessions, 1 epoch, 50 draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
ap.add_argument("--lr", type=float, default=5e-4)
ap.add_argument("--epochs", type=int, default=5)
ap.add_argument("--resume", action="store_true", help="skip folds whose prediction, retrieval and prototype files exist")
ap.add_argument("--threads", type=int, default=8, help="torch threads (2 while another run uses the CPU)")
args = ap.parse_args()
torch.set_num_threads(args.threads)
run_folds = [0] if args.quick else (list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds
                                    else [int(k) for k in args.folds.split(",")])
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
runs = out / "runs" / "E13" if args.quick else RUNS / ("E13" + ("_pilot" if args.subset else ""))
runs.mkdir(parents=True, exist_ok=True)
e03 = RUNS / ("E03" + ("_pilot" if args.subset else ""))            # E03's checkpoints, read even by --quick
draws = 50 if args.quick else 1000
logf = open(runs / "log.txt", "a")


def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True); logf.write(line + "\n"); logf.flush()


t0 = time.time()
laps = lp.load_laps(proc(args.subset)); X = lp.load_X(proc(args.subset))
folds = splits.load_split("t1_folds.json"); sc = ev.scored_laps(laps, folds)
row = pd.Series(np.arange(len(laps)), index=laps.lap_uid)
drivers = sorted(laps.driver.unique())
rs = (laps.clean & laps.ses.isin(["R", "S"])).to_numpy()
driver, year, session = laps.driver.to_numpy(), laps.year.to_numpy(), laps.session_id.to_numpy()
pair_season, uid = laps.pair_season.to_numpy(), laps.lap_uid.to_numpy()
log(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}")
json.dump(dict(vars(args), git_commit=ev.git_commit()), open(runs / "config.json", "w"), indent=1)


def train_val(k):
    """Clean R+S laps of fold k's training and validation circuits, as E03 (20_supervised.train_val)."""
    f = folds[str(k)]
    tr, va = np.flatnonzero(rs & laps.fold_group.isin(f["train"])), np.flatnonzero(rs & laps.fold_group.isin(f["val"]))
    if args.quick:
        first3 = lambda i: i[np.isin(session[i], pd.unique(session[i])[:3])]
        tr, va = first3(tr), first3(va)
    return tr, va


def val_acc(model, data, tr, va):
    """A log-only check, never used to choose anything: the share of validation laps whose prototype score points to
    their own driver, with prototypes from the training laps."""
    Z, tr = mt.embed(model, data, tr); P = mt.prototypes(Z, driver[tr], year[tr])
    va = va[pd.notna(pair_season[va])]; Zv, va = mt.embed(model, data, va)
    s, _ = mt.prototype_scores(Zv, pair_season[va], P)
    A = np.array([p.split("_")[2] for p in pair_season[va]])
    return float(np.mean(np.where(s == 0, 0.5, (s > 0) == (driver[va] == A))))


def files(k):
    """The fold's prediction file (named as evaluate.write_preds names it), retrieval rows and prototypes."""
    sfx = f"f{k}_s{args.seed}"
    return (out / "preds" / f"E13__M5__all__f{k}__s{args.seed}.csv.gz", runs / f"retrieval_{sfx}.csv",
            runs / f"prototypes_{sfx}.csv")


def fold(k):
    """Train fold k's embedding from E03's model, then its prediction file, retrieval rows and prototypes."""
    pf, rf, prf = files(k)
    if args.resume and pf.exists() and rf.exists() and prf.exists():
        log(f"fold {k}: files exist, skipped"); return
    tk = time.time(); tr, va = train_val(k)
    data = LapData(laps, X, tr, drivers, seed=args.seed)               # E03's statistics: the same training laps
    model = CNN(c_in=10, n_drivers=len(drivers), width=WIDTH)
    src = e03 / f"model_M1_all_f{k}_s{args.seed}.pt"
    model.load_state_dict(torch.load(src)); log(f"fold {k}: E03's checkpoint {src.name}")
    log(f"fold {k}: validation prototype accuracy {val_acc(model, data, tr, va):.4f} before triplet training (log only)")
    T = mt.triplet_tables(laps, tr)
    model, hist = mt.train_triplet(model, data, T, tr, lr=args.lr, epochs=1 if args.quick else args.epochs,
                                   seed=args.seed, log=lambda h: log(
                                       f"fold {k} epoch {h['epoch'] + 1} loss {h['loss']:.4f} active {h['active']:.3f} "
                                       f"({h['triplets']} triplets) {h['sec']:.0f} s"))
    hist.to_csv(runs / f"hist_f{k}_s{args.seed}.csv", index=False)
    torch.save(model.state_dict(), runs / f"model_M5_f{k}_s{args.seed}.pt")
    log(f"fold {k}: validation prototype accuracy {val_acc(model, data, tr, va):.4f} after (log only)")

    Ztr, tr = mt.embed(model, data, tr); P = mt.prototypes(Ztr, driver[tr], year[tr])
    te = np.sort(row[sc[sc.fold == k].lap_uid].to_numpy()); Zte, te = mt.embed(model, data, te)
    s, n_fb = mt.prototype_scores(Zte, pair_season[te], P)
    split = sc.set_index("lap_uid").split.reindex(uid[te]).to_numpy()
    ev.write_preds(pd.DataFrame(dict(lap_uid=uid[te], s=s, split=split)), "E13", "M5", "all", k, args.seed, out=out)
    log(f"fold {k}: {len(te)} test laps scored; {n_fb} needed a fallback prototype (no training laps that season)")

    rows = []
    for sp in ["R", "Q"]:
        m = split == sp
        r = ev.retrieval_metrics(Ztr, driver[tr], Zte[m], driver[te][m], session[te][m], n_query=N_QUERY)
        rows.append(dict(fold=k, split=sp, **r, n_pair_seasons=pd.Series(pair_season[te][m]).nunique()))
        log(f"fold {k} {sp}: knn10 {r['knn10']:.4f}, map {r['map']:.4f} ({r['n_test']} laps, {r['n_query']} queries)")
    pd.DataFrame(rows).to_csv(rf, index=False)
    n = pd.DataFrame(dict(driver=driver[tr], year=year[tr])).value_counts()
    P.round(5).rename(columns=lambda c: f"z{c}").assign(n_laps=n.reindex(P.index).to_numpy(), fold=k).reset_index() \
        .to_csv(prf, index=False)
    log(f"fold {k}: done in {(time.time() - tk) / 60:.1f} min")


def retrieval_rows():
    """knn10 and map per split, pooled over the folds, as summary.csv rows (no CI: retrieval_metrics gives none)."""
    R = pd.concat([pd.read_csv(files(k)[1]) for k in run_folds]); rows = []
    commit, date = ev.git_commit(), time.strftime("%Y-%m-%d %H:%M:%S")
    for sp, g in R.groupby("split"):
        n_ps = sc[sc.fold.isin(run_folds) & (sc.split == sp)].merge(laps[["lap_uid", "pair_season"]], on="lap_uid").pair_season.nunique()
        for metric, w in [("knn10", "n_test"), ("map", "n_query")]:
            rows.append(dict(exp_id="E13", model="M5", variant="all", seed=args.seed, split=sp, metric=metric,
                             value=float((g[metric] * g[w]).sum() / g[w].sum()), ci_lo=np.nan, ci_hi=np.nan,
                             perm_p=np.nan, n_pair_seasons=n_ps, n_laps=int(g.n_test.sum()), n_pairs=0,
                             git_commit=commit, date=date))
    return pd.DataFrame(rows), R


def plot_f9(P):
    """F9: fold 0's driver-season prototypes on their first two principal components; teammates joined by lines."""
    st = plots.use_style("slide"); Z = P.filter(regex=r"^z\d+$").to_numpy()
    Zc = Z - Z.mean(0); _, sv, Vt = np.linalg.svd(Zc, full_matrices=False); xy = Zc @ Vt[:2].T
    ev_ = sv[:2] ** 2 / (sv ** 2).sum()
    at = {(d, y): p for d, y, p in zip(P.driver, P.year, xy)}
    fig, ax = plt.subplots()
    for ps in pd.unique(laps.pair_season.dropna()):
        y, (A, B) = int(ps[:4]), ps.split("_")[2:4]
        if (A, y) in at and (B, y) in at:
            ax.plot(*np.array([at[(A, y)], at[(B, y)]]).T, color=plots.BASE, lw=0.7, zorder=1)
    years = sorted(P.year.unique()); cm = plt.get_cmap("viridis", len(years))
    for i, yr in enumerate(years):
        q = P.year == yr
        ax.scatter(xy[q, 0], xy[q, 1], s=22, color=cm(i), label=str(yr), zorder=2)
    for (d, y), p in at.items():
        ax.annotate(f"{d}{str(y)[2:]}", p, fontsize=7, color=plots.INK2, xytext=(3, 2), textcoords="offset points")
    ax.set_xlabel(f"PC1 ({ev_[0]:.0%} of the variance)"); ax.set_ylabel(f"PC2 ({ev_[1]:.0%})")
    ax.legend(ncol=len(years), loc="upper center", bbox_to_anchor=(0.5, -0.1), fontsize=st["tick"])
    ax.set_title("Driver-season prototypes of the triplet embedding (fold 0); teammates joined")
    fig.tight_layout()
    path = plots.save(fig, "F9", args.subset) if not args.quick else out / "F9.png"
    if args.quick:
        fig.savefig(path, dpi=72)
    plt.close(fig)
    return path


def report(S, R, P):
    """results/tables/E13_embedding.md: prototype scores next to E03 on the same laps, and the retrieval numbers."""
    get = lambda e, m, v, sp, met: ev.summary_row(S, e, m, v, sp, met, seed=args.seed)
    lines = ["# E13: triplet style embedding (M5)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}, seed {args.seed}. Each "
             f"fold's E03 CNN trained on for {1 if args.quick else args.epochs} epochs with TripletMarginLoss(0.2) on its "
             f"unit-length embedding (lr {args.lr:g}; teammate negatives with p = 0.7). Prototype score s = cos(z, p_A) "
             "− cos(z, p_B), with driver-season prototypes from the fold's training laps.", "",
             "| split | M5 prototypes: single [95% CI] / pairs | M5 macro-F1 | E03 M1 (same seed): single / pairs |",
             "|---|---|---|---|"]
    for sp in ["R", "Q", "R_clean_air"]:
        a, b, f = get("E13", "M5", "all", sp, "single"), get("E13", "M5", "all", sp, "pairs"), get("E13", "M5", "all", sp, "f1")
        c, d = get("E03", "M1", "all", sp, "single"), get("E03", "M1", "all", sp, "pairs")
        if a is None:
            continue
        cmp = "–" if c is None else f"{c.value:.3f} / {d.value:.3f}"
        lines.append(f"| {sp} | {a.value:.3f} [{a.ci_lo:.3f}, {a.ci_hi:.3f}] / {b.value:.3f} | "
                     f"{'–' if f is None else f'{f.value:.3f}'} | {cmp} |")
    lines += ["", "## Retrieval (§3.7, cosine)", "",
              "10-NN accuracy: each test lap gets the majority driver of its 10 nearest training laps (all drivers, not "
              f"just the pair). mAP: {N_QUERY:,} test queries per fold (seed 0) against that fold's test laps from other "
              "sessions; a lap of the same driver is a positive. Pooled over the folds; no CI.", "",
              "| split | knn10 | mAP | test laps | queries |", "|---|---|---|---|---|"]
    for sp, g in R.groupby("split"):
        k_ = get("E13", "M5", "all", sp, "knn10"); m_ = get("E13", "M5", "all", sp, "map")
        lines.append(f"| {sp} | {k_.value:.3f} | {m_.value:.3f} | {int(g.n_test.sum()):,} | {int(g.n_query.sum()):,} |")
    lines += ["", "Per fold:", "", "| fold | split | knn10 | mAP |", "|---|---|---|---|"]
    lines += [f"| {r.fold} | {r.split} | {r.knn10:.3f} | {r.map:.3f} |" for r in R.itertuples()]
    lines += ["", f"Prototypes: {len(P):,} driver-seasons over {P.fold.nunique()} folds, `E13_prototypes.csv` "
              "(fold, driver, year, n_laps, z0–z63). They're comparable within a fold only: each fold has its own model."]
    path = out / "tables" / "E13_embedding.md"; path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return lines


for k in run_folds:
    fold(k)
if not args.quick and any(not files(k)[0].exists() for k in range(5)):
    log("not every fold has its files yet: summary.csv, F9 and the tables wait for all 5")
    sys.exit()
scored = sc[sc.fold.isin(run_folds)] if args.quick else sc
ev.summarise_exp("E13", laps, scored, out=out, n_boot=draws, n_perm=draws)
rows, R = retrieval_rows()
ev._save_rows(out / "summary.csv", rows)
P = pd.concat([pd.read_csv(files(k)[2]) for k in run_folds], ignore_index=True)
P.to_csv(runs / "prototypes.csv", index=False)
if not args.quick:
    (out / "tables").mkdir(parents=True, exist_ok=True)
    P.to_csv(out / "tables" / "E13_prototypes.csv", index=False)
S = pd.read_csv(out / "summary.csv")
log("\n".join(report(S, R, P)[6:]))
log(f"F9: {plot_f9(P[P.fold == run_folds[0]])}")
log(f"done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
