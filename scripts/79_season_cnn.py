"""T37 step 4 (E34): the CNN within one season, for 2025 and for 2026.

76_season.py found C1-LR's within-season accuracy lower in 2026 than in any earlier season. C1-LR sees 12 lap
features, so the drop could be a feature problem (features built for the old cars). Here the CNN reads the whole
trace under the same budget: clean race laps, only the rounds 2026 has had, each driver cut to 2026's median lap
count. 5 folds over the season's circuits; in each fold one of the four other folds is the validation fold for early
stopping. The recipe is E03's M1 (width 32, lr 2e-3, at most 15 checks, patience 2). A season is about a tenth of
E03's training set, so a check comes every 380 batches of 256, which is one E03 epoch (the equal-updates rule of E12,
decisions 12 Nov). C1-LR is refitted on the same folds (the pair's laps in the other four folds) so the two models
are scored on the same laps.

    python scripts/79_season_cnn.py --quick           (2026, fold 0, 5 batches, output discarded)
    python scripts/79_season_cnn.py --subset pilot    (the pilot's last season and 2026, folds 0 and 1)
    python scripts/79_season_cnn.py                   -> results/tables/E34_cnn.md, E34_cnn.csv, preds E34__*
    python scripts/79_season_cnn.py --seasons 2018 2019 --seed 1     (more seasons or seeds: E34_cnn.csv keeps the
                                                                      rows of earlier runs, the table is rebuilt)
"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp                                # noqa: E402
from f1style.classical import centre                                          # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.features import STYLE                                            # noqa: E402
from f1style.models import CNN                                                # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402
from f1style.train import pair_scores, train_supervised                       # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true")
ap.add_argument("--seed", type=int, default=0, help="the CNN's seed; the lap draw and the folds stay those of seed 0")
ap.add_argument("--seasons", type=int, nargs="+", help="default: the last season before 2026, and 2026")
ap.add_argument("--threads", type=int, default=8)
args = ap.parse_args()
torch.set_num_threads(args.threads)
root = results(args.subset)
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else root
LR, WIDTH, SPE, NF = 2e-3, 32, 380, 5       # E03's M1; 380 batches of 256 = one E03 epoch (~97k training laps)

old, new = lp.load_laps(proc(args.subset)), lp.load_laps(proc("2026"))
Xold, Xnew = lp.load_X(proc(args.subset)), lp.load_X(proc("2026"))
r26 = new[new.clean & (new.ses == "R") & new.pair_season.notna()]
rounds, cap = int(r26.rnd.max()), int(r26.groupby(["pair_season", "driver"]).size().median())
seasons = [2026] if args.quick else args.seasons or [int(old.year.max()), 2026]
folds = [0] if args.quick else [0, 1] if args.subset else list(range(NF))


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def season(y):
    """The season's lap table and traces, its budget-matched race laps and their fold (by circuit)."""
    f, X = (new, Xnew) if y == 2026 else (old, Xold)
    keep = np.flatnonzero((f.year == y).to_numpy())
    f = f.iloc[keep].reset_index(drop=True); X = np.asarray(X[keep])
    f[STYLE] = centre(f, STYLE)
    ok = np.flatnonzero((f.clean & (f.ses == "R") & f.pair_season.notna() & (f.rnd <= rounds)).to_numpy())
    rng = np.random.default_rng(0)                      # one draw and one set of folds for every seed
    grp = f.iloc[ok].groupby(["pair_season", "driver"]).indices
    use = np.sort(np.concatenate([ok[rng.choice(i, min(len(i), cap), replace=False)] for i in grp.values()]))
    circ = np.sort(f.fold_group.iloc[use].unique())
    fold = pd.Series(np.arange(len(circ)) % NF, index=rng.permutation(circ))
    return f, X, use, fold.reindex(f.fold_group.iloc[use]).to_numpy()


def cnn(y, f, X, use, fold, k):
    te, va = use[fold == k], use[fold == (k + 1) % NF]
    tr = use[(fold != k) & (fold != (k + 1) % NF)]
    drivers = sorted(f.driver.unique())
    data = LapData(f, X, tr, drivers, seed=args.seed)
    torch.manual_seed(args.seed)
    model = CNN(c_in=data.batch(tr[:1])[0].shape[1], n_drivers=len(drivers), width=WIDTH)
    model, h = train_supervised(model, data, tr, va, LR, seed=args.seed, max_epochs=1 if args.quick else 15,
                                steps_per_epoch=5 if args.quick else SPE, log=lambda r: None)
    say(f"{y} fold {k}: {len(tr)} train, {len(va)} val, {len(te)} test laps; best check {int(h.val_acc.idxmax()) + 1} "
        f"of {len(h)}, val acc {h.val_acc.max():.3f}, {h.sec.sum() / 60:.1f} min")
    p = pair_scores(model, data, te, f, drivers).assign(split="T1")
    ev.write_preds(p, "E34", "M1", f"within{y}", k, args.seed, out=out)
    return p


def c1(f, use, fold, k):
    """C1-LR per pair-season on the same fold: the pair's laps in the other four folds."""
    rows = []
    g = f.iloc[use].assign(fold=fold)
    for ps, q in g.groupby("pair_season"):
        is_a = (q.driver == ps.split("_")[2]).to_numpy(); tr = (q.fold != k).to_numpy()
        if tr.all() or is_a[tr].all() or not is_a[tr].any():
            continue
        ss = StandardScaler().fit(q[STYLE].to_numpy()[tr])
        lr = LogisticRegression(C=0.3, max_iter=2000).fit(ss.transform(q[STYLE].to_numpy()[tr]), is_a[tr])
        rows.append(pd.DataFrame({"lap_uid": q.lap_uid.to_numpy()[~tr], "s": lr.decision_function(ss.transform(q[STYLE].to_numpy()[~tr]))}))
    return pd.concat(rows)


T = []
for y in seasons:
    f, X, use, fold = season(y)
    say(f"{y}: {len(use)} race laps, {f.fold_group.iloc[use].nunique()} circuits, rounds <= {rounds}, <= {cap} laps per driver")
    P = {"M1": pd.concat([cnn(y, f, X, use, fold, k) for k in folds]), "C1-LR": pd.concat([c1(f, use, fold, k) for k in folds])}
    P["C1-LR"] = P["C1-LR"][P["C1-LR"].lap_uid.isin(P["M1"].lap_uid)]
    for name, p in P.items():
        t = ev.pair_table(ev.join_laps(p, f))
        T.append(t[t.eligible].reset_index()[["pair_season", "single", "nA", "nB"]].assign(year=y, model=name))
T = pd.concat(T, ignore_index=True)
COLS = ["year", "pair_season", "seed", "C1-LR", "M1"]
W = T.pivot(index=["year", "pair_season"], columns="model", values="single").dropna().reset_index().assign(seed=args.seed)[COLS]
csv = out / "tables" / "E34_cnn.csv"
if csv.exists():                                        # the seasons and seeds of earlier runs stay
    prev = pd.read_csv(csv)
    prev = prev.assign(seed=0) if "seed" not in prev else prev
    W = pd.concat([prev[~((prev.seed == args.seed) & prev.year.isin(seasons))][COLS], W])
W = W.sort_values(["year", "pair_season", "seed"]).reset_index(drop=True)
M = W.groupby(["year", "pair_season"])[["C1-LR", "M1"]].mean().reset_index()      # the CNN: mean over its seeds
M["diff"] = M["M1"] - M["C1-LR"]


def ms(x):
    return x.mean(), x.std(ddof=1) / np.sqrt(len(x))


L = ["# E34, step 4: the CNN within one season (T37)", "",
     f"Clean race laps, rounds <= {rounds}, at most {cap} laps per driver (one draw), {len(folds)} of {NF} folds over the "
     "season's circuits. M1: E03's recipe, one model per fold for the whole season, early stopping on one of the other "
     f"folds, a check every {SPE} batches; where a season has several seeds, a pair's accuracy is the mean over them. "
     "C1-LR: one model per pair, the other four folds. Mean over the pair-seasons both models score ± the standard "
     "error over pairs.", "",
     "| season | pair-seasons | CNN seeds | C1-LR | M1 (CNN) | M1 − C1-LR |", "|---|---|---|---|---|---|"]
S = {}
for y, w in M.groupby("year"):
    S[y] = {c: ms(w[c]) for c in ["C1-LR", "M1", "diff"]}
    L.append(f"| {y} | {len(w)} | {W[W.year == y].seed.nunique()} | "
             + " | ".join(f"{S[y][c][0]:{'+' if c == 'diff' else ''}.3f} ± {S[y][c][1]:.3f}" for c in S[y]) + " |")
if 2026 in S and len(S) > 1:                            # the same wording rule as 76_season.py, for each model
    L.append("")
    for c in ["C1-LR", "M1"]:
        low = min((y for y in S if y != 2026), key=lambda y: S[y][c][0])
        gap, se = S[low][c][0] - S[2026][c][0], np.hypot(S[low][c][1], S[2026][c][1])
        L.append(f"- {c}: 2026 is {S[2026][c][0]:.3f}; the lowest other season is {low} at {S[low][c][0]:.3f}. Gap {gap:+.3f}, "
                 f"{gap / se:.1f} standard errors of the difference ({se:.3f}): "
                 + ("**lower than every other season**." if gap > 2 * se else "**no clear change yet**."))
(out / "tables").mkdir(parents=True, exist_ok=True)
W.to_csv(csv, index=False)
(out / "tables" / "E34_cnn.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
