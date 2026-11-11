"""P9.1 (TODO T16): E20 = integrated gradients (M6) of each fold's E03 seed-0 CNN on its scored R test laps.
- B9 with baseline = the lap's session-mean lap, normalised the same way, 32 steps, for s = logit_A - logit_B.
- Completeness on 20 laps of the first fold: |sum IG - (f(x) - f(base))| <= 5% of |f(x) - f(base)|.
- Per lap, |IG| summed over channels, then over each zone window (apex -300 m to +195 m); the rest is "straights".
  data/processed/ig_zone_mass.csv.gz: the mean per (pair-season, circuit, zone). data/processed/ig_profiles.npz: each
  (pair-season, session)'s mean |IG| along the lap, which F11 draws on the track (3 pairs x 2 circuits).
The checkpoints are E03's (runs/E03/model_M1_all_f<k>_s0.pt). --retrain is T16's fallback when they're gone: E03 is
trained again at seed 0 into runs/E20/, and each fold's best validation accuracy is checked against E03's (0.005).

    python scripts/50_attribution.py --exp E20 --quick --threads 2   (fold 0, a 1-epoch model, 200 laps; discarded)
    python scripts/50_attribution.py --exp E20 --subset pilot
    python scripts/50_attribution.py --exp E20 [--retrain]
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
from f1style import attribution as at, evaluate as ev, laps as lp, plots, splits   # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.models import CNN                                                # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import train_supervised                                    # noqa: E402

LR, WIDTH = 2e-3, 32                                  # E03's recipe (B13)
F11_PAIRS = ["2023_FER_LEC_SAI", "2024_MCL_NOR_PIA", "2025_FER_HAM_LEC"]

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E20"], required=True)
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
runs = out / "runs" / "E20" if args.quick else RUNS / ("E20" + ("_pilot" if args.subset else ""))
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


masses, profiles, checks, cover = [], {}, [], {}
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
        cover[lap.lap_uid] = at.zone_mask(z, lap.length_m).any(0).mean()     # share of the lap inside a window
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
lap_share = Mz[Mz.zone_idx >= 0].groupby("lap_uid").share.sum()
win = pd.Series(cover).reindex(lap_share.index)
lines = ["# E20: integrated gradients of the CNN (Q4)", "",
         f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}. E03's seed-0 CNN per fold"
         f"{' (retrained, --retrain)' if args.retrain else ''}, B9 with the session-mean lap as baseline, {args.steps} "
         f"steps, s = logit_A - logit_B, on {len(lap_share):,} scored R test laps.", "",
         f"- **Completeness** (20 laps of fold {run_folds[0]}): {ok} of {len(C)} within 5% of f(x) - f(base); median "
         f"relative error {C.rel_err.median():.4f}, largest {C.rel_err.max():.4f}.",
         f"- **Where the attribution goes:** the braking-zone windows (apex -300 m to +195 m) cover "
         f"{win.mean():.1%} of the lap on average and get {lap_share.mean():.1%} of each lap's |IG| "
         f"(median lap {lap_share.median():.1%}).",
         "- Per (pair-season, circuit, zone) means: `data/processed/ig_zone_mass.csv.gz`; zone_idx -1 = the rest of "
         "the lap.", "", "## Zone share against window length, by circuit (mean over laps)", "",
         "| circuit | laps | windows' share of the lap | zones' share of \\|IG\\| |", "|---|---|---|---|"]
for circ, g in pd.DataFrame(dict(share=lap_share, win=win, circuit=laps.set_index("lap_uid").circuit.reindex(
        lap_share.index))).groupby("circuit"):
    lines.append(f"| {circ} | {len(g):,} | {g.win.mean():.1%} | {g.share.mean():.1%} |")
(out / "tables").mkdir(parents=True, exist_ok=True)
(out / "tables" / "E20.md").write_text("\n".join(lines) + "\n")
log("\n".join(lines[3:6]))


def plot_f11():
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


log(f"F11: {plot_f11()}")
log(f"done after {(time.time() - t0) / 60:.1f} min{' (quick: output discarded)' if args.quick else ''}")
