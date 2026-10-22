"""P5.2: supervised deep models on T1 (unseen circuits). E03 = the 1D-CNN (M1): encoder -> 64-d embedding -> one
weight row per driver, trained with cross-entropy over the drivers of the lap's team-session only (B5, B11, B13).

    python scripts/20_supervised.py --model cnn --exp E03 --subset pilot --quick    (fold 0, 3 sessions, 1 epoch)
    python scripts/20_supervised.py --model cnn --exp E03 --subset pilot            (compare with PLAN Appendix G3)
    python scripts/20_supervised.py --model cnn --exp E03 --tune                    (§3.8 grid on fold 0 validation)
    nohup python scripts/20_supervised.py --model cnn --exp E03 --folds 0-4 --seed 0 --resume > /dev/null 2>&1 &

Each fold writes its prediction file (R and Q scored laps), runs/<exp>/hist_f<k>_s<seed>.csv and the model
weights; results/tables/<exp>_folds.csv keeps the best epoch and the cost per fold (E17 and E24 need them).
--resume skips folds whose prediction file exists, so a restarted laptop loses at most one fold.
"""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.models import CNN                                                # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import pair_scores, train_supervised                       # noqa: E402

LR, WIDTH = 2e-3, 32                                  # the B13 recipe; §3.8 tuning may replace them (decisions.md)
GRID = [(1e-3, 32), (1e-3, 64), (2e-3, 32), (2e-3, 64)]                  # §3.8: lr x width, fold 0 validation
# PLAN Appendix G3 (pilot subset): single-lap / same-lap pairs, for R, Q and R clean air
G3 = {"M1": [(.924, .990), (.841, .909), (.918, .990)]}

ap = argparse.ArgumentParser()
ap.add_argument("--model", choices=["cnn"], required=True)
ap.add_argument("--exp", choices=["E03"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0, 3 training sessions, 1 epoch, 50 draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
ap.add_argument("--lr", type=float, default=LR)
ap.add_argument("--width", type=int, default=WIDTH)
ap.add_argument("--tune", action="store_true", help="the §3.8 grid on fold 0's validation circuits; no test predictions")
ap.add_argument("--resume", action="store_true", help="skip folds that already have a prediction file")
args = ap.parse_args()
torch.set_num_threads(8)
run_folds = [0] if args.quick or args.tune else (
    list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds else [int(k) for k in args.folds.split(",")])
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
runs = out / "runs" if args.quick else RUNS / (args.exp + ("_pilot" if args.subset else ""))
runs.mkdir(parents=True, exist_ok=True)
draws = 50 if args.quick else 1000
model_name, variant = {"cnn": "M1"}[args.model], "all"
logf = open(runs / ("tune.txt" if args.tune else "log.txt"), "a")


def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True); logf.write(line + "\n"); logf.flush()


t0 = time.time()
laps = lp.load_laps(proc(args.subset)); X = lp.load_X(proc(args.subset))
folds = splits.load_split("t1_folds.json")
sc = ev.scored_laps(laps, folds)
row = pd.Series(np.arange(len(laps)), index=laps.lap_uid)
drivers = sorted(laps.driver.unique())
rs = (laps.clean & laps.ses.isin(["R", "S"])).to_numpy()
log(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}")
log(f"{len(laps)} laps, {rs.sum()} clean R+S, {len(drivers)} drivers, scored set {len(sc)} ({time.time() - t0:.0f} s)")
json.dump(dict(vars(args), drivers=drivers, git_commit=ev.git_commit()), open(runs / "config.json", "w"), indent=1)


def train_val(k):
    """Clean R+S laps of fold k's training circuits and of its 3 validation circuits (§3.6)."""
    f = folds[str(k)]
    tr, va = np.flatnonzero(rs & laps.fold_group.isin(f["train"])), np.flatnonzero(rs & laps.fold_group.isin(f["val"]))
    assert not set(laps.fold_group.iloc[tr]) & set(f["test"] + f["val"])     # leakage guard (§8)
    if args.quick:                                    # 3 sessions each, so the whole run takes < 2 min
        first3 = lambda i: i[np.isin(laps.session_id.to_numpy()[i], laps.session_id.iloc[i].unique()[:3])]
        tr, va = first3(tr), first3(va)
    return tr, va


def fit(k, lr, width, tag):
    """One model on fold k: returns (model, data, history, cost)."""
    tr, va = train_val(k)
    data = LapData(laps, X, tr, drivers, seed=args.seed)
    torch.manual_seed(args.seed)                      # the same initial weights for every fold and config
    model = CNN(c_in=10, n_drivers=len(drivers), width=width)
    t1 = time.time()
    model, hist = train_supervised(model, data, tr, va, lr, seed=args.seed, max_epochs=1 if args.quick else 15,
                                   log=lambda h: log(f"{tag} epoch {h['epoch'] + 1} loss {h['loss']:.4f} "
                                                     f"val {h['val_acc']:.4f} {h['sec']:.0f} s"))
    best = int(hist.val_acc.idxmax())
    cost = dict(fold=k, seed=args.seed, model=model_name, variant=variant, lr=lr, width=width, n_train=len(tr),
                n_val=len(va), best_epoch=best + 1, best_val_acc=round(hist.val_acc[best], 4), epochs=len(hist),
                sec_per_epoch=round(hist.sec.mean(), 1), train_s=round(time.time() - t1),
                params=sum(p.numel() for p in model.parameters()), ms_per_lap=round(ms_per_lap(model, data, tr), 3))
    return model, data, hist, cost


def ms_per_lap(model, data, idx):
    """Inference cost (§3.7): forward pass only, batches of 256 on the CPU with 8 threads."""
    x = data.batch(idx[:256])[0]; model.eval()
    with torch.no_grad():
        model(x); t = time.perf_counter()
        for _ in range(5):
            model(x)
    model.train()
    return 1000 * (time.perf_counter() - t) / (5 * len(x))


if args.tune:
    res = []
    for lr, width in GRID:
        _, _, hist, cost = fit(0, lr, width, f"tune lr {lr:g} width {width}")
        res.append(cost); log(f"tune lr {lr:g} width {width}: best val {cost['best_val_acc']} at epoch "
                              f"{cost['best_epoch']}, {cost['sec_per_epoch']} s/epoch, {cost['params']} params")
    res = pd.DataFrame(res); res.to_csv(runs / "tune.csv", index=False)
    b = res.loc[res.best_val_acc.idxmax()]
    log(f"chosen on fold-0 validation: lr {b.lr:g}, width {b.width} ({b.best_val_acc}); record it in docs/decisions.md")
    sys.exit()

split_of = sc.set_index("lap_uid").split
for k in run_folds:
    f = out / "preds" / f"{args.exp}__{model_name}__{variant}__f{k}__s{args.seed}.csv.gz"
    if args.resume and f.exists():
        log(f"fold {k}: {f.name} exists, skipped"); continue
    tk = time.time()
    model, data, hist, cost = fit(k, args.lr, args.width, f"fold {k}")
    te = np.sort(row[sc[sc.fold == k].lap_uid].to_numpy())
    P = pair_scores(model, data, te, laps, drivers)
    ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), args.exp, model_name, variant, k, args.seed, out=out)
    hist.to_csv(runs / f"hist_f{k}_s{args.seed}.csv", index=False)
    torch.save(model.state_dict(), runs / f"model_f{k}_s{args.seed}.pt")
    if not args.quick:
        t = out / "tables" / f"{args.exp}_folds.csv"; t.parent.mkdir(parents=True, exist_ok=True)
        new = pd.DataFrame([cost])
        if t.exists():                                # a rerun replaces its own row, nothing else
            old = pd.read_csv(t)
            old = old[~((old.fold == k) & (old.seed == args.seed) & (old.model == model_name) & (old.variant == variant))]
            new = pd.concat([old, new], ignore_index=True)
        new.sort_values(["model", "variant", "seed", "fold"]).to_csv(t, index=False)
    log(f"fold {k}: best epoch {cost['best_epoch']} (val {cost['best_val_acc']}), {cost['sec_per_epoch']} s/epoch, "
        f"{len(te)} test laps, {(time.time() - tk) / 60:.1f} min")

scored = sc[sc.fold.isin(run_folds)] if args.quick else sc
have = {int(p.name.split("__f")[1].split("__")[0]) for p in (out / "preds").glob(f"{args.exp}__*__s{args.seed}.csv.gz")}
if not set(scored.fold) <= have:
    log(f"{args.exp}: folds {sorted(set(scored.fold) - have)} have no predictions yet; summary skipped"); sys.exit()
S = ev.summarise_exp(args.exp, laps, scored, out=out, n_boot=draws, n_perm=draws)
log(f"\n{args.exp} done in {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
worst = None
for split in ["R", "Q", "R_clean_air"]:
    r = S[(S.split == split) & (S.model == model_name) & (S.seed == args.seed)].set_index("metric")
    line = (f"{args.exp} {model_name} {split:12s} single {r.value.single:.3f} [{r.ci_lo.single:.3f}, {r.ci_hi.single:.3f}] "
            f"pairs {r.value.pairs:.3f} p {r.perm_p.single:.3f} n {int(r.n_laps.single)}")
    if args.subset == "pilot" and not args.quick:
        g = G3[model_name][["R", "Q", "R_clean_air"].index(split)]
        d = max(abs(r.value.single - g[0]), abs(r.value.pairs - g[1])); worst = max(worst or 0, d)
        line += f" | G3 {g[0]:.3f}/{g[1]:.3f} diff {d:.3f}"
    log(line)
if worst is not None:
    log(f"largest difference from Appendix G3: {worst:.4f} (must be <= 0.03)")
