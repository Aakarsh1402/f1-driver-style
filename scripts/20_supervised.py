"""P5.2-P5.3: supervised deep models on T1 (unseen circuits). E03 = the 1D-CNN (M1): encoder -> 64-d embedding ->
one weight row per driver, trained with cross-entropy over the drivers of the lap's team-session only (B5, B11, B13).
E07 = M1 retrained on channel subsets and other centrings; E23 = M1 on the 200-point grid; E05/E06 = E03 rescored
on the clean-air and Q splits (no retraining). P5.5: E10 = M1 with the softmax over every driver of the lap's season
instead of its team-session (T4), scored N-way by evaluate.summarise_nway. P5.4: E04 = the patch Transformer (M2,
--model transformer) and InceptionTime-lite (M1b, --model inception) with the same head, trainer and folds. TODO T04-T06:
the bidirectional LSTM and GRU (M7-LSTM, M7-GRU, --model lstm|gru) in E04, and M2 without its lap cap (all_uncapped).
TODO T03b: the CNN with lap-level features fused into its head (models.Fused): E07 all_pace (the 3 pace features) and
E08 all_zf (the 10 lap-mean zone features).
TODO T11 (P8.1): E16 = M1 on T2a, unseen circuit and future season: trained and stopped early on 2018-23 laps of T1's
training and validation circuits, tested on 2024-25 at its test circuits; all_t1 is E03 on the same laps.
TODO T33: E16 team_centred (when named), whose other side is team_centred_t1, E07's team-centred T1 model.
TODO T38: E07 all_thrclip (when named), every input with each throttle reading >= 95 set to 100, before the session
means are taken: some cars read 99 at full throttle, a calibration that follows the team.

    python scripts/20_supervised.py --model cnn --exp E03 --subset pilot --quick    (fold 0, 3 sessions, 1 epoch)
    python scripts/20_supervised.py --model cnn --exp E03 --subset pilot            (compare with PLAN Appendix G3)
    python scripts/20_supervised.py --model cnn --exp E03 --tune                    (§3.8 grid on fold 0 validation)
    nohup python scripts/20_supervised.py --model cnn --exp E03 --folds 0-4 --seed 0 --resume > /dev/null 2>&1 &
    python scripts/20_supervised.py --model cnn --exp E07 E23 E05 E06 --resume      (P5.3; E07 all = E03's files)
    python scripts/20_supervised.py --model cnn --exp E03 --seed 1 --resume
    python scripts/20_supervised.py --model cnn --exp E10 --subset pilot            (P5.5; pilot: 26% of errors to the mate)
    python scripts/20_supervised.py --model cnn --exp E10b --subset pilot           (T24, P5.5 step 2: the team-ID CNN)
    python scripts/20_supervised.py --model transformer --exp E04 --tune            (P5.4: lr grid on fold 0 validation)
    python scripts/20_supervised.py --model lstm --exp E04 --tune                   (T05: lr x hidden on fold 0 validation)
    python scripts/20_supervised.py --model lstm --exp E04 --tune --lr 1e-3 --hidden 64 --pool last   (one check)
    python scripts/20_supervised.py --model transformer --exp E04 --variant all_uncapped --resume      (T06)
    python scripts/20_supervised.py --model cnn --exp E16 --resume                  (T11: T2a, after E03)
    python scripts/20_supervised.py --model cnn --exp E16 --variant team_centred --resume   (T33: after E07)
    python scripts/20_supervised.py --model cnn --exp E07 --variant gear speed_gear --resume   (T35)
    python scripts/20_supervised.py --model cnn --exp E07 --variant all_thrclip --resume      (T38)

Each fold writes its prediction file (R and Q scored laps), runs/<exp>/hist_<variant>_f<k>_s<seed>.csv and the
model weights; results/tables/<exp>_folds.csv keeps the best epoch and the cost per fold (E17 and E24 need them).
--resume skips folds whose prediction file exists, so a restarted laptop loses at most one fold.
"""
import argparse
import functools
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
from f1style import evaluate as ev, laps as lp, plots, splits, zones as zn   # noqa: E402
from f1style.data_torch import LapData, cap_laps                              # noqa: E402
from f1style.features import PACE                                             # noqa: E402
from f1style.models import CNN, RNN, Fused, InceptionLite, PatchTransformer   # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import pair_scores, predict, train_supervised              # noqa: E402

LR, WIDTH = 2e-3, 32                                  # the B13 recipe, kept after §3.8 tuning (decisions.md 2026-10-22)
# per model: default lr, the fold-0 tuning grid of (lr, width), warm-up over epoch 1, and the cap on training laps
# per driver-session (§3.8, P5.4; M2 is capped at 25 to fit the compute budget, §7.2)
MODELS = {"cnn": dict(name="M1", lr=LR, grid=[(1e-3, 32), (1e-3, 64), (2e-3, 32), (2e-3, 64)], warmup=False, cap=None),
          "transformer": dict(name="M2", lr=5e-4, grid=[(2.5e-4, None), (5e-4, None)], warmup=True, cap=25),
          "inception": dict(name="M1b", lr=2e-3, grid=[(1e-3, None), (2e-3, None)], warmup=False, cap=None),
          # TODO T04/T05: (lr, hidden) grid; gradient clipping at 1.0 for the RNNs only
          "lstm": dict(name="M7-LSTM", lr=2e-3, grid=[(1e-3, 64), (1e-3, 128), (2e-3, 64), (2e-3, 128)], warmup=False,
                       cap=None, clip=1.0),
          "gru": dict(name="M7-GRU", lr=2e-3, grid=[(1e-3, 64), (1e-3, 128), (2e-3, 64), (2e-3, 128)], warmup=False,
                      cap=None, clip=1.0)}
RNNS = ("lstm", "gru")
# LapData options per variant; channels are [speed, throttle, brake, gear, rpm] (§3.4)
VARIANTS = {"all": {}, "speed": dict(channels=(0,)), "stb": dict(channels=(0, 1, 2)), "gear_rpm": dict(channels=(3, 4)),
            "all_uncentred": dict(centring="none"), "team_centred": dict(centring="team"), "grid200": dict(grid=200),
            "all_uncapped": {},                       # T06: M2 on every training lap (no 25-lap cap)
            "all_stem1": {},                          # T06 extra (decisions 12 Nov): an RNN with no stem, all 1024 steps
            "all_pace": dict(extra=PACE), "all_zf": dict(extra=["zf_" + f for f in zn.ZF]),     # T03b (models.Fused)
            "gear": dict(channels=(3,)), "speed_gear": dict(channels=(0, 3)),                  # T35
            "all_thrclip": {}}                        # T38: all channels, LapData given thr_clipped() for X
DEFAULT = {"E03": ["all"], "E07": ["speed", "stb", "gear_rpm", "all", "all_uncentred", "team_centred", "all_pace"],
           "E23": ["grid200"], "E10": ["all"], "E10b": ["all"], "E04": ["all", "all_uncapped", "all_stem1"], "E08": ["all_zf"],
           "E16": ["all"]}
# Variants an experiment runs only when --variant names them, so a plain run never trains them again by accident
WHEN_NAMED = {"E07": ["gear", "speed_gear", "all_thrclip"], "E16": ["team_centred"]}             # T35, T38, T33
# PLAN Appendix G3 (pilot subset): single-lap / same-lap pairs, for R, Q and R clean air; P5.3: stb near v1's 0.79
G3 = {("E03", "all"): [(.924, .990), (.841, .909), (.918, .990)]}
PILOT_STB = 0.79

ap = argparse.ArgumentParser()
ap.add_argument("--model", choices=list(MODELS), required=True)
ap.add_argument("--exp", nargs="+", choices=["E03", "E04", "E05", "E06", "E07", "E08", "E10", "E10b", "E16", "E23"],
                required=True)
ap.add_argument("--variant", nargs="+", choices=list(VARIANTS), help="default: every variant of the experiment")
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0, 3 training sessions, 1 epoch, 50 draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
ap.add_argument("--lr", type=float, help="default: the model's chosen lr (MODELS)")
ap.add_argument("--width", type=int, default=WIDTH)
ap.add_argument("--hidden", type=int, default=64, help="RNN units per direction")
ap.add_argument("--stem", type=int, default=4, help="RNN: stride of the convolution before it (1 = no stem)")
ap.add_argument("--pool", choices=["meanmax", "last"], default="meanmax", help="RNN: how the lap's outputs are pooled")
ap.add_argument("--tune", action="store_true", help="the §3.8 grid on fold 0's validation circuits; no test predictions")
ap.add_argument("--resume", action="store_true", help="skip folds that already have a prediction file")
ap.add_argument("--threads", type=int, default=8, help="torch threads (2 for a check while another run uses the CPU)")
args = ap.parse_args()
torch.set_num_threads(args.threads)
run_folds = [0] if args.quick or args.tune else (
    list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds else [int(k) for k in args.folds.split(",")])
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
draws = 50 if args.quick else 1000
M = MODELS[args.model]; model_name = M["name"]; lr_given = args.lr; args.lr = args.lr or M["lr"]
if args.model in RNNS:
    args.width = args.hidden                          # for the RNN, "width" in fit() and the fold table is the hidden size
    # Gradients that shrink through 256 steps reach denormal floats, which the CPU handles ~10x slower (measured
    # 9 Nov: --pool last took 3.0 s a batch, 0.24 s with this). RNNs only, so M1/M2/M1b stay bit-for-bit as run.
    torch.set_flush_denormal(True)
logf = None


def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True); logf.write(line + "\n"); logf.flush()


def open_log(exp, name="log.txt"):
    global logf, runs
    runs = out / "runs" / exp if args.quick else RUNS / (exp + ("_pilot" if args.subset else ""))
    runs.mkdir(parents=True, exist_ok=True)
    logf = open(runs / name, "a")
    log(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])}")


t0 = time.time()
laps = lp.load_laps(proc(args.subset)); X = lp.load_X(proc(args.subset))
folds = splits.load_split("t1_folds.json")
sc = ev.scored_laps(laps, folds)
t2a = splits.load_split("t2a.json")
sc16 = ev.scored_laps(laps, folds, t2a=t2a) if "E16" in args.exp else None   # T11: a subset of sc
row = pd.Series(np.arange(len(laps)), index=laps.lap_uid)
drivers = sorted(laps.driver.unique())
LINEAGES = sorted(laps.lineage.unique()); LIN = {t: i for i, t in enumerate(LINEAGES)}   # E10b's classes
rs = (laps.clean & laps.ses.isin(["R", "S"])).to_numpy()
split_of = sc.set_index("lap_uid").split
print(f"{len(laps)} laps, {rs.sum()} clean R+S, {len(drivers)} drivers, scored set {len(sc)} ({time.time() - t0:.0f} s)")


def train_val(k, future=False):
    """Clean R+S laps of fold k's training circuits and of its 3 validation circuits (§3.6); future (E16, T2a): of
    the train seasons only."""
    f = folds[str(k)]
    ok = rs & (laps.year.isin(t2a["train_seasons"]).to_numpy() if future else True)
    tr, va = np.flatnonzero(ok & laps.fold_group.isin(f["train"])), np.flatnonzero(ok & laps.fold_group.isin(f["val"]))
    assert not set(laps.fold_group.iloc[tr]) & set(f["test"] + f["val"])     # leakage guard (§8)
    if args.quick:                                    # 3 sessions each, so the whole run takes < 2 min
        first3 = lambda i: i[np.isin(laps.session_id.to_numpy()[i], laps.session_id.iloc[i].unique()[:3])]
        tr, va = first3(tr), first3(va)
    return tr, va


def season_mask():
    """E10 (P5.5 step 1): every driver with laps in the lap's season, in place of the lap's team-session."""
    D = {d: i for i, d in enumerate(drivers)}; mask = np.zeros((len(laps), len(drivers)), bool)
    for y, rows in laps.groupby("year").indices.items():
        mask[np.ix_(rows, sorted({D[d] for d in laps.driver.to_numpy()[rows]}))] = True
    return mask


def season_team_mask():
    """E10b (P5.5 step 2): every lineage with laps in the lap's season."""
    mask = np.zeros((len(laps), len(LINEAGES)), bool)
    for y, rows in laps.groupby("year").indices.items():
        mask[np.ix_(rows, sorted({LIN[t] for t in laps.lineage.to_numpy()[rows]}))] = True
    return mask


@functools.cache
def thr_clipped():
    """T38: a copy of X (in memory) with every throttle reading >= 95 set to 100. LapData takes its session means from
    the array it is given, so the mean lap is clipped the same way as the lap."""
    x = np.array(X); thr = x[:, :, 1]                 # a view, so the assignment below changes x
    thr[thr >= 95] = 100
    return x


def fit(k, variant, lr, width, tag, nway=False, future=False, team=False):
    """One model on fold k: returns (model, data, history, cost). nway: train and stop early on the season mask.
    team (E10b): the classes are the lineages, among those of the lap's season."""
    tr, va = train_val(k, future)
    if M["cap"] and variant != "all_uncapped":        # statistics then come from the capped training laps too
        tr = cap_laps(laps, tr, M["cap"], seed=args.seed)
    data = LapData(laps, thr_clipped() if variant == "all_thrclip" else X, tr, drivers, seed=args.seed, **VARIANTS[variant])
    if nway:
        data.mask = season_mask()                     # the loss and the validation accuracy both use data.mask
    if team:                                          # the same inputs and trainer; only the target changes
        data.y = laps.lineage.map(LIN).to_numpy(); data.mask = season_team_mask()
    torch.manual_seed(args.seed)                      # the same initial weights for every fold and config
    x = data.batch(tr[:1])[0]; n = len(LINEAGES) if team else len(drivers)
    n_extra = len(VARIANTS[variant].get("extra") or [])
    stem = 1 if variant == "all_stem1" else args.stem
    if n_extra:                                       # T03b: the CNN on the lap's channels, the extras into its head
        assert args.model == "cnn", "lap-level fusion is defined for the CNN only (T03b)"
        log(f"{tag}: {n_extra} fused features; {data.n_nan} laps have a missing one, set to the training mean")
        x = x[:, :-n_extra]
    model = {"cnn": lambda: CNN(c_in=x.shape[1], n_drivers=n, width=width),
             "transformer": lambda: PatchTransformer(c_in=x.shape[1], n_drivers=n, T=x.shape[2]),
             "inception": lambda: InceptionLite(c_in=x.shape[1], n_drivers=n),
             "lstm": lambda: RNN("lstm", c_in=x.shape[1], n_drivers=n, hidden=width, stem=stem, pool=args.pool),
             "gru": lambda: RNN("gru", c_in=x.shape[1], n_drivers=n, hidden=width, stem=stem, pool=args.pool)}[args.model]()
    if n_extra:
        model = Fused(model, n_extra, n)
    t1 = time.time()
    model, hist = train_supervised(model, data, tr, va, lr, seed=args.seed, max_epochs=1 if args.quick else 15, warmup=M["warmup"],
                                   clip=M.get("clip"),
                                   log=lambda h: log(f"{tag} epoch {h['epoch'] + 1} loss {h['loss']:.4f} "
                                                     f"val {h['val_acc']:.4f} {h['sec']:.0f} s"))
    best = int(hist.val_acc.idxmax())
    cost = dict(fold=k, seed=args.seed, model=model_name, variant=variant, lr=lr,
                width=width if args.model in ("cnn",) + RNNS else np.nan, n_train=len(tr),
                n_val=len(va), best_epoch=best + 1, best_val_acc=round(hist.val_acc[best], 4), epochs=len(hist),
                sec_per_epoch=round(hist.sec.mean(), 1), train_s=round(time.time() - t1),
                params=sum(p.numel() for p in model.parameters()), ms_per_lap=round(ms_per_lap(model, data, tr), 3))
    if args.model in RNNS:
        cost.update(stem=stem, pool=args.pool)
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


def save_cost(exp, cost):
    t = out / "tables" / f"{exp}_folds.csv"; t.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame([cost])
    if t.exists():                                    # a rerun replaces its own row, nothing else
        old = pd.read_csv(t)
        old = old[~((old.fold == cost["fold"]) & (old.seed == cost["seed"]) & (old.model == cost["model"])
                    & (old.variant == cost["variant"]))]
        new = pd.concat([old, new], ignore_index=True)
    new.sort_values(["model", "variant", "seed", "fold"]).to_csv(t, index=False)


if args.tune:
    # the model's grid; or, with --lr given, one extra point (T05's checks: --pool last, --stem 1) in its own file
    grid = [(lr_given, args.width if args.model in ("cnn",) + RNNS else None)] if lr_given else M["grid"]
    name = f"tune_{args.model}" + ("" if not lr_given else f"_lr{lr_given:g}_w{args.width}" + (
        f"_{args.pool}_stem{args.stem}" if args.model in RNNS else ""))
    open_log("E03" if args.model == "cnn" else "E04", f"{name}.txt"); res = []
    for lr, width in grid:
        tag = f"tune {model_name} lr {lr:g}" + (f" width {width}" if width else "") + (
            f" pool {args.pool} stem {args.stem}" if args.model in RNNS else "")
        _, _, hist, cost = fit(0, "all", lr, width or WIDTH, tag)
        res.append(cost); log(f"{tag}: best val {cost['best_val_acc']} at epoch "
                              f"{cost['best_epoch']}, {cost['sec_per_epoch']} s/epoch, {cost['params']} params")
    res = pd.DataFrame(res); res.to_csv(runs / f"{name}.csv", index=False)
    b = res.loc[res.best_val_acc.idxmax()]
    log(f"chosen on fold-0 validation: lr {b.lr:g}" + (f", width {b.width:g}" if args.model in ("cnn",) + RNNS else "") + f" ({b.best_val_acc}); record it in docs/decisions.md")
    sys.exit()


def nway_scores(model, data, idx, k):
    """E10's prediction file, as 10_classical.py writes C2's: one logit_<DRV> column per driver, 4 decimals (a fold
    is ~50 MB at full precision), NaN for a driver with no training laps in fold k; s = logit_A - logit_B."""
    L, idx = predict(model, data, idx); L = L.round(4)
    L[:, ~np.isin(drivers, laps.driver.iloc[train_val(k)[0]].unique())] = np.nan
    D = {d: i for i, d in enumerate(drivers)}; ps = laps.pair_season.to_numpy()[idx]; n = np.arange(len(idx))
    s = L[n, [D[p.split("_")[2]] for p in ps]] - L[n, [D[p.split("_")[3]] for p in ps]]
    return pd.concat([pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[idx], "s": s, "split": "R"}),
                      pd.DataFrame(L, columns=[f"logit_{d}" for d in drivers])], axis=1)


def plot_f8(S):
    """F8 (P5.5): whose laps each driver's are taken for, C2 and M1 side by side, on E10's scored R laps of the
    pair-seasons summarise_nway uses. Rows sum to 1; drivers are grouped by the team they raced for most, so a
    teammate confusion lands inside a block on the diagonal. The numbers in the titles come from summary.csv."""
    s = plots.use_style("slide")
    team = laps.groupby("driver").lineage.agg(lambda x: x.value_counts().index[0])
    R = sc[sc.split == "R"].merge(laps[["lap_uid", "driver", "pair_season"]], on="lap_uid")
    n = pd.crosstab(R.pair_season, R.driver == R.pair_season.str.split("_").str[2])
    keep = set(R.lap_uid[R.pair_season.isin(n.index[(n[True] >= 20) & (n[False] >= 20)])])
    fig, axes = plt.subplots(1, 2, figsize=s["fig"], constrained_layout=True)
    for ax, model in zip(axes, ["C2", "M1"]):
        p = pd.concat([pd.read_csv(f) for f in sorted((out / "preds").glob(f"E10__{model}__*__s{args.seed}.csv.gz"))])
        C = ev.nway_metrics(p[p.lap_uid.isin(keep)], laps)[1]
        order = sorted(set(C.index) | set(C.columns), key=lambda d: (team[d], d))
        C = C.reindex(index=order, columns=order, fill_value=0)
        im = ax.imshow(C.div(C.sum(1).replace(0, 1), axis=0).to_numpy(), cmap=plots.seq_cmap, vmin=0, vmax=1)
        t = team[order].to_numpy()
        for e in np.flatnonzero(t[1:] != t[:-1]) + 0.5:   # team boundaries
            ax.axhline(e, color="white", lw=0.8); ax.axvline(e, color="white", lw=0.8)
        ax.set_xticks(range(len(order)), order, rotation=90, fontsize=6); ax.set_yticks(range(len(order)), order, fontsize=6)
        r = S[(S.model == model) & (S.seed == args.seed)].set_index("metric").value
        ax.set_title(f"{model}: top-1 {r.top1:.0%}\n{r.teammate_share:.0%} of errors name the teammate "
                     f"(chance {r.chance_share:.0%})", fontsize=s["label"])
        ax.set_xlabel("predicted driver"); ax.set_ylabel("true driver")
    fig.colorbar(im, ax=axes, shrink=0.6, label="share of the driver's laps")
    return plots.save(fig, "F8", subset=args.subset)


def pred_file(exp, variant, k):
    return out / "preds" / f"{exp}__{model_name}__{variant}__f{k}__s{args.seed}.csv.gz"


def run_exp(exp):
    open_log(exp)
    json.dump(dict(vars(args), drivers=drivers, git_commit=ev.git_commit()), open(runs / "config.json", "w"), indent=1)
    # E04's all_uncapped exists for M2 only (the other models were never capped), so it runs only when named
    default = [v for v in DEFAULT[exp] if not (v == "all_uncapped" and (args.model != "transformer" or not args.variant))
               and not (v == "all_stem1" and (args.model not in RNNS or not args.variant))]   # all_stem1: RNNs, when named
    variants = [v for v in default + WHEN_NAMED.get(exp, []) if v in (args.variant or default)]
    for variant in variants:
        for k in run_folds:
            f = pred_file(exp, variant, k)
            if args.resume and f.exists():
                log(f"{variant} fold {k}: {f.name} exists, skipped"); continue
            src = pred_file("E03", "all", k)
            if exp == "E07" and variant == "all" and src.exists() and args.model == "cnn" and args.lr == LR \
                    and args.width == WIDTH:
                # E07's "all" row is E03 itself (same settings and seed; training is deterministic on the CPU)
                ev.write_preds(pd.read_csv(src)[["lap_uid", "s", "split"]], exp, model_name, variant, k, args.seed, out=out)
                log(f"{variant} fold {k}: copied from {src.name}"); continue
            tk = time.time()
            model, data, hist, cost = fit(k, variant, args.lr, args.width, f"{variant} fold {k}", nway=exp in ev.NWAY,
                                          future=exp == "E16", team=exp in ev.TEAM)
            if exp in ev.NWAY:                        # N-way is scored on the R laps only (summarise_nway)
                te = np.sort(row[sc[(sc.fold == k) & (sc.split == "R")].lap_uid].to_numpy())
                P = nway_scores(model, data, te, k)
            elif exp in ev.TEAM:                      # so is the team-ID model (summarise_team)
                te = np.sort(row[sc[(sc.fold == k) & (sc.split == "R")].lap_uid].to_numpy())
                L, te = predict(model, data, te)
                P = pd.concat([pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[te], "s": 0.0, "split": "R"}),
                               pd.DataFrame(L.round(4), columns=[f"logit_{t}" for t in LINEAGES])], axis=1)
            else:
                s = sc16 if exp == "E16" else sc
                te = np.sort(row[s[s.fold == k].lap_uid].to_numpy())
                P = pair_scores(model, data, te, laps, drivers).pipe(lambda p: p.assign(split=p.lap_uid.map(split_of)))
            ev.write_preds(P, exp, model_name, variant, k, args.seed, out=out)
            hist.to_csv(runs / f"hist_{model_name}_{variant}_f{k}_s{args.seed}.csv", index=False)
            torch.save(model.state_dict(), runs / f"model_{model_name}_{variant}_f{k}_s{args.seed}.pt")
            if not args.quick:
                save_cost(exp, cost)
            log(f"{variant} fold {k}: best epoch {cost['best_epoch']} (val {cost['best_val_acc']}), "
                f"{cost['sec_per_epoch']} s/epoch, {len(te)} test laps, {(time.time() - tk) / 60:.1f} min")
    scored = sc16 if exp == "E16" else sc
    scored = scored[scored.fold.isin(run_folds)] if args.quick else scored
    if exp == "E16":                                  # T11: the T1 scores of the same laps, the other side of the drop
        for v in variants:                            # all: E03's (the RNNs: E04's); team_centred: E07's (T33)
            t1_exp = "E07" if v == "team_centred" else "E03" if args.model == "cnn" else "E04"
            for k in sorted(set(scored.fold)):
                src = results(args.subset) / "preds" / f"{t1_exp}__{model_name}__{v}__f{k}__s{args.seed}.csv.gz"
                if not src.exists():
                    log(f"E16: no {src.name} on this laptop, so no {v}_t1 row for fold {k}"); continue
                t1 = pd.read_csv(src)
                ev.write_preds(t1[t1.lap_uid.isin(scored.lap_uid)], exp, model_name, f"{v}_t1", k, args.seed, out=out)
    missing = [(v, k) for v in variants for k in sorted(set(scored.fold)) if not pred_file(exp, v, k).exists()]
    if missing:
        log(f"{exp}: no predictions yet for {missing}; summary skipped"); return None
    if exp in ev.TEAM:
        S = ev.summarise_team(exp, laps, scored, out=out, n_boot=draws)
        r = S[(S.model == model_name) & (S.seed == args.seed)].set_index("metric")
        log(f"\n{exp} {model_name} team-ID R: top-1 {r.value.top1:.3f} [{r.ci_lo.top1:.3f}, {r.ci_hi.top1:.3f}], top-3 "
            f"{r.value.top3:.3f}, chance {r.value.chance_top1:.3f}, n {int(r.n_laps.top1)}"
            f"{' (quick: output discarded)' if args.quick else ''}")
        return S
    if exp in ev.NWAY:
        S = ev.summarise_nway(exp, laps, scored, out=out, n_boot=draws)
        log(f"\n{exp} done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
        for model, g in S[S.seed == args.seed].groupby("model"):  # C2's rows too, for the comparison
            r = g.set_index("metric")
            log(f"{exp} {model:3s} N-way R: top-1 {r.value.top1:.3f} [{r.ci_lo.top1:.3f}, {r.ci_hi.top1:.3f}], top-3 "
                f"{r.value.top3:.3f}, errors to the teammate {r.value.teammate_share:.1%} against {r.value.chance_share:.1%}"
                f" by chance, n {int(r.n_laps.top1)}" + (" | PLAN pilot: 26% vs 7%" if args.subset == "pilot" else ""))
        if not args.quick and {"C2", "M1"} <= set(S.model):
            log(f"F8: {plot_f8(S)}")
        return S
    S = ev.summarise_exp(exp, laps, scored, out=out, n_boot=draws, n_perm=draws)
    log(f"\n{exp} done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
    shown = variants + [f"{v}_t1" for v in variants if exp == "E16" and (S.variant == f"{v}_t1").any()]
    for variant in shown:
        for i, split in enumerate(["R", "Q", "R_clean_air"]):
            # S also holds the experiment's classical rows (E07 has C1-LR and C2 variants of the same names)
            r = S[(S.model == model_name) & (S.split == split) & (S.variant == variant) & (S.seed == args.seed)].set_index("metric")
            line = (f"{exp} {model_name} {variant:14s} {split:12s} single {r.value.single:.3f} [{r.ci_lo.single:.3f}, "
                    f"{r.ci_hi.single:.3f}] pairs {r.value.pairs:.3f} p {r.perm_p.single:.3f} n {int(r.n_laps.single)}")
            if args.subset == "pilot" and not args.quick and args.seed == 0 and (exp, variant) in G3:
                g = G3[(exp, variant)][i]
                line += f" | G3 {g[0]:.3f}/{g[1]:.3f} diff {max(abs(r.value.single - g[0]), abs(r.value.pairs - g[1])):.3f} (<= 0.03)"
            if args.subset == "pilot" and not args.quick and variant == "stb" and split == "R":
                line += f" | v1 {PILOT_STB} diff {abs(r.value.single - PILOT_STB):.3f} (<= 0.05)"
            log(line)
    return S


for exp in [e for e in args.exp if e in DEFAULT]:
    run_exp(exp)
for exp, split in [("E05", "R_clean_air"), ("E06", "Q")]:                  # rescored, not retrained
    if exp in args.exp and not args.quick:
        ev.copy_split(exp, ["E03", "E04"], split, out=out)                  # M1, and M1b / M2 / M7 once run
        print(f"{exp}: E03's and E04's {split} rows filed under {exp}")
