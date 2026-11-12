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

P7.2 (TODO T15): E12 = learning curves. At most k clean training laps per (driver, season), k in {10, 25, 50, 100,
200, all}, drawn once with default_rng(0) so every model sees the same subset; validation stays complete. Models: C2 on
STYLE (variant k<k>), C2 on STYLE + zone features (zf_k<k>), M1 from scratch, the M4 probe and M4 fine-tuned (E11's
checkpoints). k = all is E02, E08, E03 and E11 themselves (same laps, settings and seed), so those are copied.
Equal updates (decisions 12 Nov: the first pilot cut the small-k CNNs short): M1 and M4-ft check validation every S
steps of 256, S = one k = all epoch of the fold (ceil(n_train(all) / 256)), with B13's cap of 15 checks and patience 2.
At k = all that is B13 itself.

    python scripts/30_ssl.py --exp E12 --quick --threads 2      (fold 0, k = 10 and all, 1 epoch; output discarded)
    python scripts/30_ssl.py --exp E12 --subset pilot
    python scripts/30_ssl.py --exp E12 --resume                 (after E11; E12_curves.md, F7, the crossing points)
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
import matplotlib                                                             # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402
from f1style import evaluate as ev, laps as lp, plots, splits, ssl, zones as zn   # noqa: E402
from f1style.classical import c2_scores, centre, fit_c2, teammate_mask        # noqa: E402
from f1style.features import STYLE                                            # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.models import CNN, Decoder                                       # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import pair_scores, train_supervised                       # noqa: E402

LR_PRE, EPOCHS, LR_FT, WIDTH = 1e-3, 20, 5e-4, 32     # P7.1; the trunk is M1's at width 32 (B13 recipe)
LR_M1 = 2e-3                                         # E03's recipe, for E12's M1 from scratch
LAMBDAS = (0.0, 1e-5, 1e-4, 1e-3)                    # C2's grid (§3.8)

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E11", "E12"], required=True)
ap.add_argument("--k", default="10,25,50,100,200,all", help="E12: laps per (driver, season)")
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
name = "E11" if "E11" in args.exp else "E12"
runs = out / "runs" / name if args.quick else RUNS / (name + ("_pilot" if args.subset else ""))
ck_dir = out / "runs" / "E11" if args.quick else RUNS / ("E11" + ("_pilot" if args.subset else ""))   # E11's checkpoints
ck_dir.mkdir(parents=True, exist_ok=True)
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


def pred_file(model, k, exp="E11", variant="all"):
    return out / "preds" / f"{exp}__{model}__{variant}__f{k}__s{args.seed}.csv.gz"


def save_cost(cost, exp="E11"):
    t = out / "tables" / f"{exp}_folds.csv"; t.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame([cost])
    if t.exists():                                    # a rerun replaces its own row, nothing else
        old = pd.read_csv(t)
        old = old[~((old.fold == cost["fold"]) & (old.seed == cost["seed"]) & (old.model == cost["model"])
                    & (old.get("variant", "all") == cost.get("variant", "all")))]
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
    ck, hf = ck_dir / f"f{k}{sfx}.pt", ck_dir / f"pretrain_f{k}{sfx}.csv"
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


# ---------------------------------------------------------------- E12: learning curves (P7.2, TODO T15)
ZFC = ["zf_" + f for f in zn.ZF]
FEATS = {"": STYLE, "zf_": STYLE + ZFC}               # C2's variant prefix -> its features (E02, E08)
KALL = {("C2", ""): ("E02", "style"), ("C2", "zf_"): ("E08", "style_zf"), ("M1", ""): ("E03", "all"),
        ("M4-probe", ""): ("E11", "all"), ("M4-ft", ""): ("E11", "all")}    # k = all is these runs exactly
SERIES = [("C2, 12 lap features", "C2", ""), ("C2 + zone features", "C2", "zf_"), ("M1, CNN from scratch", "M1", ""),
          ("M4 probe (pretrained, frozen)", "M4-probe", ""), ("M4 fine-tuned", "M4-ft", "")]


def keep_k(tr, k):
    """At most k clean training laps per (driver, season), drawn with default_rng(0): the same subset for every model."""
    if k is None:
        return tr
    rng = np.random.default_rng(0)
    g = laps.iloc[tr].groupby(["driver", "year"]).indices
    return np.sort(np.concatenate([tr[r] if len(r) <= k else rng.choice(tr[r], k, replace=False)
                                   for _, r in sorted(g.items())]))


def pair_ab(te):
    D = {d: i for i, d in enumerate(drivers)}; ps = laps.pair_season.to_numpy()[te]
    return np.array([D[p.split("_")[2]] for p in ps]), np.array([D[p.split("_")[3]] for p in ps])


def e12():
    KS = [None if x == "all" else int(x) for x in args.k.split(",")]
    KS = [10, None] if args.quick else KS
    c = laps[laps.clean].copy(); cols = STYLE + ZFC
    c[cols] = centre(c, cols).to_numpy()              # as E01, E02 and E08: centred by the session's clean laps
    F = np.zeros((len(laps), len(cols)), np.float32); F[c.index.to_numpy()] = c[cols].to_numpy()
    y = laps.driver.map({d: i for i, d in enumerate(drivers)}).to_numpy(); mask = teammate_mask(laps, drivers)
    lam = {}

    def c2(tr, te, feats, l):
        j = [cols.index(f) for f in feats]; ss = StandardScaler().fit(F[tr][:, j])
        W = fit_c2(ss.transform(F[tr][:, j]), y[tr], mask[tr], l)
        return W, ss, j

    def pick_lam(pre, kk):
        """C2's λ for this feature set and k, on fold 0's validation laps (as E02), then fixed for every fold."""
        if (pre, kk) not in lam:
            _, tr0, va0 = laps_of(0); tr0 = keep_k(tr0, kk); acc = {}
            for l in LAMBDAS:
                W, ss, j = c2(tr0, va0, FEATS[pre], l)
                L = ss.transform(F[va0][:, j]) @ W; L[~mask[va0]] = -np.inf
                acc[l] = float((L.argmax(1) == y[va0]).mean())
            lam[(pre, kk)] = max(acc, key=acc.get)
            log(f"E12 C2 {pre or 'style'} k {kk or 'all'}: λ on fold-0 validation {lam[(pre, kk)]}")
        return lam[(pre, kk)]

    for k in run_folds:
        pre_idx, tr, va = laps_of(k); te = np.sort(row[sc[sc.fold == k].lap_uid].to_numpy()); a, b = pair_ab(te)
        ck = ck_dir / f"f{k}{sfx}.pt"
        torch.manual_seed(args.seed); trunk = CNN(c_in=10, n_drivers=len(drivers), width=WIDTH).f
        if ck.exists():
            trunk.load_state_dict(torch.load(ck)["trunk"])
        elif not args.quick:
            raise SystemExit(f"{ck} is missing: E12's M4 curves need E11's checkpoint for fold {k}")
        data_pre = LapData(laps, X, pre_idx, drivers, seed=args.seed)
        for kk in KS:
            v = "kall" if kk is None else f"k{kk}"; trk = keep_k(tr, kk)
            for model, pre in [("C2", ""), ("C2", "zf_"), ("M1", ""), ("M4-probe", ""), ("M4-ft", "")]:
                f = pred_file(model, k, "E12", pre + v)
                if args.resume and f.exists():
                    continue
                src = KALL.get((model, pre))
                src = pred_file(model, k, src[0], src[1]) if src else None
                src = results(args.subset) / "preds" / src.name if src else None
                tk = time.time()
                if kk is None and not args.quick and src is not None and src.exists():
                    P = pd.read_csv(src)[["lap_uid", "s", "split"]]     # k = all: that run itself
                    ev.write_preds(P, "E12", model, pre + v, k, args.seed, out=out)
                    log(f"E12 fold {k} {model} {pre + v}: copied from {src.name}"); continue
                cost = dict(fold=k, seed=args.seed, model=model, variant=pre + v, k=kk or "all", n_train=len(trk))
                if model == "C2":
                    W, ss, j = c2(trk, te, FEATS[pre], pick_lam(pre, kk))
                    P = pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[te],
                                      "s": c2_scores(ss.transform(F[te][:, j]), W, a, b)})
                elif model == "M4-probe":
                    P, l, acc = probe(trunk, data_pre, trk, va, te, k)
                    cost.update(lam=l, best_val_acc=round(acc, 4))
                else:                                 # M1 from scratch, or M4 fine-tuned from the checkpoint
                    data = LapData(laps, X, trk, drivers, seed=args.seed)
                    torch.manual_seed(args.seed); m = CNN(c_in=10, n_drivers=len(drivers), width=WIDTH)
                    if model == "M4-ft":
                        m.f.load_state_dict(trunk.state_dict())
                    S = -(-len(tr) // 256)              # equal updates: one k = all epoch of this fold, in steps
                    m, h = train_supervised(m, data, trk, va, LR_FT if model == "M4-ft" else LR_M1, seed=args.seed,
                                            max_epochs=1 if args.quick else 15, log=lambda r: None,
                                            steps_per_epoch=None if kk is None else S)
                    P = pair_scores(m, data, te, laps, drivers); best = int(h.val_acc.idxmax())
                    cost.update(best_epoch=best + 1, best_val_acc=round(h.val_acc[best], 4), epochs=len(h),
                                steps_per_check=S if kk is not None else -(-len(trk) // 256),
                                steps=len(h) * (S if kk is not None else -(-len(trk) // 256)))
                ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E12", model, pre + v, k, args.seed, out=out)
                cost["train_s"] = round(time.time() - tk)
                if not args.quick:
                    save_cost(cost, "E12")
                log(f"E12 fold {k} {model} {pre + v}: {len(trk)} training laps, {time.time() - tk:.0f} s"
                    + (f", best val {cost['best_val_acc']}" if "best_val_acc" in cost else ""))
    missing = [(m, p + v, k) for m, p in [("C2", ""), ("C2", "zf_"), ("M1", ""), ("M4-probe", ""), ("M4-ft", "")]
               for v in ["kall" if kk is None else f"k{kk}" for kk in KS] for k in sorted(set(scored.fold))
               if not pred_file(m, k, "E12", p + v).exists()]
    if missing:
        log(f"E12: {len(missing)} prediction files missing, e.g. {missing[:3]}; summary skipped"); return
    S = ev.summarise_exp("E12", laps, scored, out=out, n_boot=draws, n_perm=draws)
    e12_report(S, KS, np.median(laps.iloc[laps_of(0)[1]].groupby(["driver", "year"]).size()))


def e12_report(S, KS, med_all):
    """results/tables/E12_curves.md (single-lap accuracy per model and k, and where the curves cross) and F7. Not
    E12.md: 60_tables.py writes that one, the generic table of every summary row."""
    R = S[(S.split == "R") & (S.metric == "single") & (S.seed == args.seed)].set_index(["model", "variant"])
    vs = ["kall" if kk is None else f"k{kk}" for kk in KS]
    xs = [kk or 400 for kk in KS]                     # "all" drawn at 400, right of k = 200
    get = lambda model, pre, v: R.loc[(model, pre + v)] if (model, pre + v) in R.index else None
    lines = ["# E12: learning curves (Q5, data efficiency)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}, seed {args.seed}, T1 "
             f"(5 folds). At most k clean training laps per (driver, season), the same subset for every model "
             f"(default_rng(0)); validation complete. 'all' = every training lap (median {med_all:.0f} per "
             "driver-season in fold 0). R single-lap accuracy [95% circuit-bootstrap CI]. M1 and M4-ft get equal updates at "
             "every k: validation every one k = all epoch of steps, at most 15 checks, patience 2 (decisions 12 Nov).", "",
             "| model | " + " | ".join(v[1:] for v in vs) + " |", "|---|" + "---|" * len(vs)]
    for lab, model, pre in SERIES:
        cells = [(f"{r.value:.3f} [{r.ci_lo:.3f}, {r.ci_hi:.3f}]" if (r := get(model, pre, v)) is not None else "–")
                 for v in vs]
        lines.append(f"| {lab} | " + " | ".join(cells) + " |")
    lines += ["", "## Where the curves cross", ""]
    for (la, ma, pa), (lb, mb, pb) in [(SERIES[2], SERIES[0]), (SERIES[4], SERIES[2]), (SERIES[3], SERIES[0]),
                                       (SERIES[4], SERIES[0])]:
        d = [(v, get(ma, pa, v).value - get(mb, pb, v).value) for v in vs
             if get(ma, pa, v) is not None and get(mb, pb, v) is not None]
        above = [v for v, x in d if x > 0]
        if len(above) == len(d):
            txt = f"{la} is above {lb} at every k ({', '.join(f'{x:+.3f}' for _, x in d)})."
        elif not above:
            txt = f"{la} is below {lb} at every k ({', '.join(f'{x:+.3f}' for _, x in d)})."
        else:
            first = next(i for i in range(len(d)) if all(x > 0 for _, x in d[i:])) if d[-1][1] > 0 else None
            txt = (f"{la} against {lb}: " + ", ".join(f"{v[1:]} {x:+.3f}" for v, x in d) + "." +
                   (f" It stays above from k = {d[first][0][1:]} on." if first is not None else ""))
        lines.append(f"- {txt}")
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "tables" / "E12_curves.md").write_text("\n".join(lines) + "\n")
    log("\n".join(lines[4:]))
    st = plots.use_style("slide"); fig, ax = plt.subplots()
    style = {"C2": (plots.CLASSICAL, "-"), "C2zf_": (plots.CLASSICAL, "--"), "M1": (plots.MODERN, "-"),
             "M4-ft": (plots.MODERN, "--"), "M4-probe": (plots.INK3, ":")}
    for lab, model, pre in SERIES:
        col, ls = style[model + pre if model == "C2" and pre else model]
        pts = [(x, r) for x, v in zip(xs, vs) if (r := get(model, pre, v)) is not None]
        ax.plot([x for x, _ in pts], [r.value for _, r in pts], ls, color=col, marker="o", label=lab)
        for x, r in pts:
            ax.plot([x, x], [r.ci_lo, r.ci_hi], color=col, lw=1.2)
    ax.set_xscale("log"); ax.set_xticks(xs, [str(kk) if kk else "all" for kk in KS]); ax.minorticks_off()
    ax.axhline(0.5, color=plots.BASE, lw=0.8); ax.set_ylim(0.45, 1.0); ax.grid(axis="y")
    ax.set_xlabel("labelled training laps per driver and season (log scale)"); ax.set_ylabel("single-lap accuracy, R")
    ax.legend(loc="lower right", fontsize=st["tick"])
    ax.set_title("How many labelled laps does each model need?", loc="left")
    path = plots.save(fig, "F7", args.subset) if not args.quick else out / "F7.png"
    if args.quick:
        fig.savefig(path, dpi=72)
    plt.close(fig); log(f"F7: {path}")


log(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}")
json.dump(dict(vars(args), drivers=drivers, git_commit=ev.git_commit()), open(runs / "config.json", "w"), indent=1)
print(f"{len(laps)} laps, {rs.sum()} clean R+S, {len(drivers)} drivers, scored set {len(sc)} ({time.time() - t0:.0f} s)")
scored = sc[sc.fold.isin(run_folds)] if args.quick else sc
if "E11" in args.exp:
    for k in run_folds:
        fold(k)
    missing = [(m, k) for m in ("M4-probe", "M4-ft") for k in sorted(set(scored.fold)) if not pred_file(m, k).exists()]
    if missing:
        log(f"E11: no predictions yet for {missing}; summary skipped")
    else:
        S = ev.summarise_exp("E11", laps, scored, out=out, n_boot=draws, n_perm=draws)
        for (model, split), r in S[S.seed == args.seed].groupby(["model", "split"]):
            r = r.set_index("metric")
            log(f"E11 {model:8s} {split:12s} single {r.value.single:.3f} [{r.ci_lo.single:.3f}, {r.ci_hi.single:.3f}] "
                f"pairs {r.value.pairs:.3f} F1 {r.value.f1:.3f} n {int(r.n_laps.single)}")
if "E12" in args.exp:
    e12()
log(f"done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
