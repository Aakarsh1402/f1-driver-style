"""P7.1 (TODO T14): E11 = masked-reconstruction pretraining of the M1 trunk (M4, B12), read two ways on T1:
- M4-probe: C2 (fit_c2, λ chosen on the fold's validation circuits) on the frozen, standardised 128-d pooled trunk
  output; the trunk never sees a label.
- M4-ft: the CNN of E03 whose trunk starts from the checkpoint, trained with B13's recipe at lr 5e-4.
Pretraining uses the relaxed R, Q and S laps of the fold's training circuits only, so the validation and test
circuits are never seen, not even unlabelled. AdamW lr 1e-3, batch 256, 20 epochs; runs/E11/f<k>.pt per fold.

    python scripts/30_ssl.py --exp E11 --quick --threads 2      (fold 0, 3 sessions, 1 epoch each; output discarded)
    python scripts/30_ssl.py --exp E11 --subset pilot
    python scripts/30_ssl.py --exp E11 --folds 0 --resume       (T14: fold 0 first; check that the loss falls)
    python scripts/30_ssl.py --exp E11 --folds 0-4 --resume     (--resume reuses a fold's checkpoint and files)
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
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits, ssl                   # noqa: E402
from f1style.classical import c2_scores, fit_c2                               # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.models import CNN, Decoder                                       # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import pair_scores, train_supervised                       # noqa: E402

LR_PRE, EPOCHS, LR_FT, WIDTH = 1e-3, 20, 5e-4, 32     # P7.1; the trunk is M1's at width 32 (B13 recipe)
LAMBDAS = (0.0, 1e-5, 1e-4, 1e-3)                    # C2's grid (§3.8)

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E11"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0, 3 sessions, 1 epoch each, 50 draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
ap.add_argument("--resume", action="store_true", help="reuse a fold's checkpoint and skip its existing prediction files")
ap.add_argument("--threads", type=int, default=8, help="torch threads (2 while another run uses the CPU)")
args = ap.parse_args()
torch.set_num_threads(args.threads)
run_folds = [0] if args.quick else (list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds
                                    else [int(k) for k in args.folds.split(",")])
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
runs = out / "runs" / "E11" if args.quick else RUNS / ("E11" + ("_pilot" if args.subset else ""))
runs.mkdir(parents=True, exist_ok=True)
draws = 50 if args.quick else 1000
sfx = "" if args.seed == 0 else f"_s{args.seed}"     # runs/E11/f<k>.pt for seed 0 (P7.1), f<k>_s<seed>.pt otherwise

t0 = time.time()
laps = lp.load_laps(proc(args.subset)); X = lp.load_X(proc(args.subset))
folds = splits.load_split("t1_folds.json")
sc = ev.scored_laps(laps, folds); split_of = sc.set_index("lap_uid").split
row = pd.Series(np.arange(len(laps)), index=laps.lap_uid)
drivers = sorted(laps.driver.unique())
rs = (laps.clean & laps.ses.isin(["R", "S"])).to_numpy()
logf = open(runs / "log.txt", "a")


def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True); logf.write(line + "\n"); logf.flush()


def first3(i):                                        # --quick: 3 sessions, so the whole run takes < 2 min
    return i[np.isin(laps.session_id.to_numpy()[i], laps.session_id.iloc[i].unique()[:3])] if args.quick else i


def laps_of(k):
    """Pretraining laps (relaxed R/Q/S at the training circuits), then clean R+S training and validation laps."""
    f = folds[str(k)]; g = laps.fold_group
    pre = np.flatnonzero(laps.ses.isin(["R", "Q", "S"]).to_numpy() & g.isin(f["train"]).to_numpy())
    tr, va = np.flatnonzero(rs & g.isin(f["train"])), np.flatnonzero(rs & g.isin(f["val"]))
    assert not set(g.iloc[pre]) & set(f["test"] + f["val"])                  # leakage guard (§8)
    return first3(pre), first3(tr), first3(va)


def pred_file(model, k):
    return out / "preds" / f"E11__{model}__all__f{k}__s{args.seed}.csv.gz"


def save_cost(cost):
    t = out / "tables" / "E11_folds.csv"; t.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame([cost])
    if t.exists():                                    # a rerun replaces its own row, nothing else
        old = pd.read_csv(t)
        old = old[~((old.fold == cost["fold"]) & (old.seed == cost["seed"]) & (old.model == cost["model"]))]
        new = pd.concat([old, new], ignore_index=True)
    new.sort_values(["model", "seed", "fold"]).to_csv(t, index=False)


def probe(trunk, data, tr, va, te, k):
    """C2 on the frozen trunk's pooled output, standardised with the training laps; λ by validation masked accuracy."""
    (Ztr, _), (Zva, _), (Zte, _) = (ssl.pooled(trunk, data, i) for i in (tr, va, te))
    ss = StandardScaler().fit(Ztr); Ztr, Zva, Zte = ss.transform(Ztr), ss.transform(Zva), ss.transform(Zte)
    acc, Ws = {}, {}
    for lam in LAMBDAS:
        Ws[lam] = fit_c2(Ztr, data.y[tr], data.mask[tr], lam)
        L = Zva @ Ws[lam]; L[~data.mask[va]] = -np.inf
        acc[lam] = float((L.argmax(1) == data.y[va]).mean())
    lam = max(acc, key=acc.get)
    log(f"fold {k} probe: λ on validation {({l: round(a, 4) for l, a in acc.items()})} -> {lam}")
    D = {d: i for i, d in enumerate(drivers)}; ps = laps.pair_season.to_numpy()[te]
    a = np.array([D[p.split("_")[2]] for p in ps]); b = np.array([D[p.split("_")[3]] for p in ps])
    P = pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[te], "s": c2_scores(Zte, Ws[lam], a, b)})
    return P, lam, acc[lam]


def fold(k):
    pre, tr, va = laps_of(k); te = np.sort(row[sc[sc.fold == k].lap_uid].to_numpy())
    data_pre = LapData(laps, X, pre, drivers, seed=args.seed)       # μ, σ from the pretraining laps
    torch.manual_seed(args.seed)
    cnn, dec = CNN(c_in=10, n_drivers=len(drivers), width=WIDTH), Decoder(c_out=10, width=WIDTH)
    ck, hf = runs / f"f{k}{sfx}.pt", runs / f"pretrain_f{k}{sfx}.csv"
    tk = time.time()
    if args.resume and ck.exists() and hf.exists():
        state = torch.load(ck); cnn.f.load_state_dict(state["trunk"]); dec.load_state_dict(state["decoder"])
        hist = pd.read_csv(hf); log(f"fold {k}: pretrained trunk loaded from {ck.name}")
    else:
        log(f"fold {k}: pretraining on {len(pre)} relaxed R/Q/S laps of the training circuits")
        hist = ssl.pretrain(cnn.f, dec, data_pre, pre, epochs=1 if args.quick else EPOCHS, lr=LR_PRE, seed=args.seed,
                            log=lambda m: log(f"fold {k} pretrain {m}"))
        torch.save({"trunk": cnn.f.state_dict(), "decoder": dec.state_dict()}, ck); hist.to_csv(hf, index=False)
    pre_s = round(time.time() - tk)
    falls = hist.loss.iloc[-1] < hist.loss.iloc[0]
    log(f"fold {k}: reconstruction loss {hist.loss.iloc[0]:.4f} -> {hist.loss.iloc[-1]:.4f} over {len(hist)} epochs"
        + ("" if falls or len(hist) == 1 else "  ** DID NOT FALL **"))
    base = dict(fold=k, seed=args.seed, n_pretrain=len(pre), pre_epochs=len(hist), pre_loss_first=round(hist.loss.iloc[0], 4),
                pre_loss_last=round(hist.loss.iloc[-1], 4), pre_sec_per_epoch=round(hist.sec.mean(), 1),
                n_train=len(tr), n_val=len(va))
    if not (args.resume and pred_file("M4-probe", k).exists()):
        P, lam, va_acc = probe(cnn.f, data_pre, tr, va, te, k)
        ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E11", "M4-probe", "all", k, args.seed, out=out)
        if not args.quick:
            save_cost(dict(base, model="M4-probe", lr=np.nan, lam=lam, best_val_acc=round(va_acc, 4)))
    if not (args.resume and pred_file("M4-ft", k).exists()):
        data = LapData(laps, X, tr, drivers, seed=args.seed)        # B13: statistics from the clean training laps
        torch.manual_seed(args.seed)
        model = CNN(c_in=10, n_drivers=len(drivers), width=WIDTH); model.f.load_state_dict(cnn.f.state_dict())
        t1 = time.time()
        model, h = train_supervised(model, data, tr, va, LR_FT, seed=args.seed, max_epochs=1 if args.quick else 15,
                                    log=lambda r: log(f"fold {k} fine-tune epoch {r['epoch'] + 1} loss {r['loss']:.4f} "
                                                      f"val {r['val_acc']:.4f} {r['sec']:.0f} s"))
        P = pair_scores(model, data, te, laps, drivers)
        ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E11", "M4-ft", "all", k, args.seed, out=out)
        torch.save(model.state_dict(), runs / f"model_M4-ft_f{k}{sfx}.pt")
        h.to_csv(runs / f"hist_M4-ft_f{k}{sfx}.csv", index=False)
        best = int(h.val_acc.idxmax())
        if not args.quick:
            save_cost(dict(base, model="M4-ft", lr=LR_FT, best_epoch=best + 1, best_val_acc=round(h.val_acc[best], 4),
                           epochs=len(h), sec_per_epoch=round(h.sec.mean(), 1), train_s=round(time.time() - t1),
                           pre_s=pre_s, params=sum(p.numel() for p in model.parameters())))
    log(f"fold {k} done after {(time.time() - tk) / 60:.1f} min")


log(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}")
json.dump(dict(vars(args), drivers=drivers, git_commit=ev.git_commit()), open(runs / "config.json", "w"), indent=1)
print(f"{len(laps)} laps, {rs.sum()} clean R+S, {len(drivers)} drivers, scored set {len(sc)} ({time.time() - t0:.0f} s)")
for k in run_folds:
    fold(k)
scored = sc[sc.fold.isin(run_folds)] if args.quick else sc
missing = [(m, k) for m in ("M4-probe", "M4-ft") for k in sorted(set(scored.fold)) if not pred_file(m, k).exists()]
if missing:
    log(f"E11: no predictions yet for {missing}; summary skipped")
else:
    S = ev.summarise_exp("E11", laps, scored, out=out, n_boot=draws, n_perm=draws)
    for (model, split), r in S[S.seed == args.seed].groupby(["model", "split"]):
        r = r.set_index("metric")
        log(f"E11 {model:8s} {split:12s} single {r.value.single:.3f} [{r.ci_lo.single:.3f}, {r.ci_hi.single:.3f}] "
            f"pairs {r.value.pairs:.3f} F1 {r.value.f1:.3f} n {int(r.n_laps.single)}")
log(f"done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
