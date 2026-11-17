"""T09 (PLAN P11.4, feedback point 3): E30, classifiers per weather condition, routed by the condition every lap
carries at test time (T08: the compound, so inters and wets are wet).

Arms (the variant), for C2 (the 12 lap features) and M1 (the CNN), on T1's folds and evaluator:
    pooled     dry and wet laps together                       scored on every lap
    dry        dry laps only                                    every lap (on wet laps: P11.4's original question)
    wet        wet laps only, from scratch                      wet laps
    wet_ft     the dry model, fine-tuned on wet laps            wet laps (C2: W starts at the dry W, λ‖W − W_dry‖²)
    dry_small  dry laps, subsampled to the wet pool's size      dry laps
    routed     dry on dry laps, the chosen wet arm on wet laps  every lap (no training; two files combined)
C1-LR `dry` (E01's per-pair model on dry laps) is scored on every lap too; there's no wet C1, since no pair has
100 wet training laps.

Laps: dry = clean laps on slicks; wet = wet-clean laps on inters or wets (T08). Centring is per (session,
condition), over those laps. Scored: T1's scored laps that are dry, plus every wet-clean wet R/Q lap at the fold's
test circuits whose pair-season T1 scores. Eligibility: >= 20 laps per driver for dry and all-lap rows, >= 10 for
wet; wet Q pairs key on push_k_wet. Splits in summary.csv: R_dry, Q_dry, R_wet, Q_wet, R_all, Q_all.
The small arms (wet, dry_small, wet_ft) get E12's equal updates (decisions 12 Nov, 19:15).

    python scripts/72_wet.py --exp E30 --quick          (fold 0, 3 sessions per pool, 1 epoch, output discarded)
    python scripts/72_wet.py --exp E30 --subset pilot   (runs, and the counts are right; the pilot has few wet laps)
    nohup python scripts/72_wet.py --exp E30 --resume > /dev/null 2>&1 &
    python scripts/72_wet.py --exp E30 --report         (E30.md's questions 1-4 and F23 again, no training)
    python scripts/72_wet.py --exp E31 [--quick | --subset pilot]   (T10: track-temperature strata; after E30)
"""
import argparse
import copy
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.classical import c2_scores, fit_c2, fit_pair_models, teammate_mask   # noqa: E402
from f1style.data_torch import LapData                                        # noqa: E402
from f1style.features import STYLE                                            # noqa: E402
from f1style.models import CNN                                                # noqa: E402
from f1style.paths import RUNS, proc, results                                 # noqa: E402
from f1style.train import pair_scores, train_supervised                       # noqa: E402

LAMBDAS = (0.0, 1e-5, 1e-4, 1e-3)                    # C2, PLAN §3.8
FT_LAMBDAS = (1e-4, 1e-3, 1e-2, 1e-1)                # C2 wet_ft: the pull towards the dry W
LR, WIDTH, FT_LR = 2e-3, 32, 5e-4                    # M1: the B13 recipe; wet_ft's lr from the card
TRAINED = ["pooled", "dry", "wet", "wet_ft", "dry_small"]
DOMAIN = {"pooled": ("dry", "wet"), "dry": ("dry", "wet"), "wet": ("wet",), "wet_ft": ("wet",),
          "dry_small": ("dry",), "routed": ("dry", "wet")}
SMALL = ("wet", "dry_small", "wet_ft")               # equal updates: a check every S steps, S from the dry pool

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E30", "E31"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0, 3 sessions per pool, 1 epoch, 50 draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--folds", default="0-4", help="e.g. 0-4 or 0,2")
ap.add_argument("--models", nargs="+", choices=["C2", "C1-LR", "M1"], default=["C2", "C1-LR", "M1"])
ap.add_argument("--resume", action="store_true", help="skip (model, arm, fold) whose prediction file exists")
ap.add_argument("--report", action="store_true", help="no training: routed, the summary rows, E30.md and F23 from "
                "the prediction files and E30_folds.csv")
ap.add_argument("--threads", type=int, default=8, help="keep 8: C2 is float32 L-BFGS, and its gate against E02 "
                "passes only at the thread count E02 was fitted with")
args = ap.parse_args()
torch.set_num_threads(args.threads)
run_folds = [0] if args.quick else (list(range(int(args.folds[0]), int(args.folds[-1]) + 1)) if "-" in args.folds
                                    else [int(k) for k in args.folds.split(",")])
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
runs = out / "runs" if args.quick else RUNS / (args.exp[0] + ("_pilot" if args.subset else ""))
runs.mkdir(parents=True, exist_ok=True)
draws = 50 if args.quick else 1000
logf = open(runs / "log.txt", "a")


def log(*a):
    line = " ".join(str(x) for x in a); print(line, flush=True); logf.write(line + "\n"); logf.flush()


log(f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(sys.argv[1:])} (git {ev.git_commit()[:12]})")
t0 = time.time()
P_ = proc(args.subset)
laps = lp.load_laps(P_); X = lp.load_X(P_)
W_ = pd.read_csv(P_ / "wet_laps.csv.gz")
assert (W_.lap_uid.to_numpy() == laps.lap_uid.to_numpy()).all(), "wet_laps.csv.gz is out of step with laps.csv.gz"
cond = W_.condition.to_numpy()
is_dry = laps.clean.to_numpy() & (cond == "dry")
is_wet = W_.wet_clean.to_numpy() & (cond == "wet")
usable = is_dry | is_wet
# P11.4: a session is wet if it has >= 40 wet relaxed laps (35 sessions in the full data)
WET_SESSIONS = set(pd.Series(laps.session_id[cond == "wet"]).value_counts().loc[lambda n: n >= 40].index)
# LapData and the feature centring see `clean` = usable and one group per (session, condition); everything that
# defines T1 (scored_laps, the pools) keeps the real clean flag
view = laps.assign(clean=usable, session_cond=laps.session_id + "_" + cond)
folds = splits.load_split("t1_folds.json")
drivers = sorted(laps.driver.unique()); D = {d: i for i, d in enumerate(drivers)}
y = laps.driver.map(D).to_numpy()
rs = laps.ses.isin(["R", "S"]).to_numpy()
cond_of = pd.Series(cond, index=laps.lap_uid)
row_of = pd.Series(np.arange(len(laps)), index=laps.lap_uid)


def check_centring():
    """A one-condition session's (session, condition) mean is its session mean: same laps, same mean."""
    one = view[view.clean].groupby("session_id").session_cond.nunique()
    sid = [s for s in one.index[one == 1] if (laps.session_id == s).any()][:3]
    for s in sid:
        r = np.flatnonzero((laps.session_id == s).to_numpy() & laps.clean.to_numpy())
        a = X[r].astype(np.float32).mean(0)
        b = X[np.flatnonzero((view.session_id == s).to_numpy() & usable)].astype(np.float32).mean(0)
        assert np.array_equal(a, b), s
    return len(sid)


def scored_e30():
    """T1's scored laps that are dry, plus the wet-clean wet R/Q laps at the test circuits of pair-seasons T1
    scores (>= 100 clean R+S training laps in the fold). Restricted to clean laps, it is T1's set exactly."""
    sc1 = ev.scored_laps(laps, folds); c = laps[laps.clean]; out = []
    for k, f in folds.items():
        n = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["train"])].pair_season.value_counts()
        ok = set(n.index[n >= 100])
        d = sc1[(sc1.fold == int(k)) & (cond_of.reindex(sc1.lap_uid).to_numpy() == "dry")]
        w = laps[is_wet & laps.fold_group.isin(f["test"]).to_numpy() & laps.ses.isin(["R", "Q"]).to_numpy()
                 & laps.pair_season.isin(ok).to_numpy()]
        out += [d.assign(cond="dry"), pd.DataFrame(dict(lap_uid=w.lap_uid.to_numpy(), fold=int(k), split=w.ses.to_numpy(),
                                                        cond="wet"))]
    s = pd.concat(out, ignore_index=True)
    clean_part = s[laps.clean.to_numpy()[row_of[s.lap_uid].to_numpy()]].sort_values("lap_uid").reset_index(drop=True)
    t1 = sc1.sort_values("lap_uid").reset_index(drop=True)
    assert clean_part[["lap_uid", "fold", "split"]].equals(t1[["lap_uid", "fold", "split"]]), "E30's clean part != T1"
    assert not s.lap_uid.duplicated().any()
    return s


def pools(k):
    """Fold k's training and validation rows per arm (R+S laps; §3.6), plus S for the equal updates."""
    f = folds[str(k)]
    trg = laps.fold_group.isin(f["train"]).to_numpy(); vag = laps.fold_group.isin(f["val"]).to_numpy()
    P = {a: (np.flatnonzero(rs & trg & m), np.flatnonzero(rs & vag & m))
         for a, m in [("pooled", usable), ("dry", is_dry), ("wet", is_wet)]}
    assert not set(laps.fold_group.iloc[P["pooled"][0]]) & set(f["test"] + f["val"])     # leakage guard (§8)
    if args.quick:                                    # 3 sessions per pool, so the whole run takes < 2 min
        first3 = lambda i: i[np.isin(laps.session_id.to_numpy()[i], laps.session_id.iloc[i].unique()[:3])]
        P = {a: (first3(tr), first3(va)) for a, (tr, va) in P.items()}
    S = -(-len(P["dry"][0]) // 256)
    small = np.sort(np.random.default_rng(args.seed).choice(P["dry"][0], len(P["wet"][0]), replace=False))
    P["dry_small"] = (small, P["dry"][1]); P["wet_ft"] = P["wet"]
    return P, S


def test_rows(sc, k, arm):
    s = sc[(sc.fold == k) & sc.cond.isin(DOMAIN[arm])]
    return row_of[s.lap_uid].to_numpy(), s


def preds_file(model, arm, k):
    return out / "preds" / f"E30__{model}__{arm}__f{k}__s{args.seed}.csv.gz"


def ab(idx):
    ps = laps.pair_season.to_numpy()[idx]
    return np.array([D[p.split("_")[2]] for p in ps]), np.array([D[p.split("_")[3]] for p in ps])


# ---------- C2 and C1-LR: the 12 lap features, centred per (session, condition) over the usable laps ----------
# F stays a DataFrame and every C2 step takes .iloc slices of it, as 10_classical.py does. The slices are
# column-major, and the scaler's means then round exactly as there: with λ near 0, L-BFGS turns a last-bit
# difference in them into up to 0.03 in s, and the E02 gate below would fail on layout alone (measured 12 Nov).
F = (view[STYLE] - view[view.clean].groupby("session_cond")[STYLE].mean().reindex(view.session_cond).to_numpy()).fillna(0.0)
mask_c2 = np.zeros((len(laps), len(drivers)), bool)
mask_c2[usable] = teammate_mask(laps[usable], drivers)     # team-session driver sets over the laps C2 sees


def c2_fit(tr, lam, ss=None, W0=None):
    ss = ss or StandardScaler().fit(F.iloc[tr])
    return ss, fit_c2(ss.transform(F.iloc[tr]), y[tr], mask_c2[tr], lam, W0)


def c2_acc(ss, W, va):
    if len(va) == 0:                                  # the pilot's fold 1 has no wet validation laps
        return float("nan")
    L = ss.transform(F.iloc[va]) @ W; L[~mask_c2[va]] = -np.inf
    return float((L.argmax(1) == y[va]).mean())


NO_LAPS = pd.DataFrame({"lap_uid": pd.Series(dtype=str), "s": pd.Series(dtype=float), "split": pd.Series(dtype=str)})


def c2_df(ss, W, idx, s):
    if len(idx) == 0:                                 # the pilot's fold 2 has no wet test laps: an empty file
        return NO_LAPS
    a, b = ab(idx)
    return pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[idx], "s": c2_scores(ss.transform(F.iloc[idx]), W, a, b),
                         "split": s.split.to_numpy()})


def gate_c2_e02():
    """C2 through this script's code, on clean laps with session centring and the same λ rule, must reproduce
    E02's fold-0 prediction file."""
    f = results(args.subset) / "preds" / f"E02__C2__style__f0__s{args.seed}.csv.gz"
    if not f.exists():
        return "skipped (no E02 file)"
    clean = laps.clean.to_numpy()
    Fs = (laps[STYLE] - laps[laps.clean].groupby("session_id")[STYLE].mean().reindex(laps.session_id).to_numpy()).fillna(0.0)
    m = np.zeros_like(mask_c2); m[clean] = teammate_mask(laps[clean], drivers)
    fo = folds["0"]
    tr = np.flatnonzero(clean & rs & laps.fold_group.isin(fo["train"]).to_numpy())
    va = np.flatnonzero(clean & rs & laps.fold_group.isin(fo["val"]).to_numpy())
    ss = StandardScaler().fit(Fs.iloc[tr]); acc = {}
    for lam in LAMBDAS:
        W = fit_c2(ss.transform(Fs.iloc[tr]), y[tr], m[tr], lam)
        L = ss.transform(Fs.iloc[va]) @ W; L[~m[va]] = -np.inf; acc[lam] = float((L.argmax(1) == y[va]).mean())
    W = fit_c2(ss.transform(Fs.iloc[tr]), y[tr], m[tr], max(acc, key=acc.get))
    ref = pd.read_csv(f, float_precision="round_trip")
    idx = row_of[ref.lap_uid].to_numpy(); a, b = ab(idx)
    s = c2_scores(ss.transform(Fs.iloc[idx]), W, a, b)
    d = float(np.abs(s - ref.s.to_numpy()).max())
    assert d < 1e-9, f"C2 gate: max |s - E02| = {d}"
    return f"identical to E02 fold 0 (max |diff| {d:.1e}, λ {max(acc, key=acc.get):g})"


def run_c2(sc):
    """λ per arm on fold 0's validation laps of that arm's pool; wet_ft's λ on fold 0's wet validation."""
    P0, _ = pools(0); lam, val = {}, {}
    for arm in ["pooled", "dry", "wet", "dry_small"]:
        tr, va = P0[arm]; ss = StandardScaler().fit(F.iloc[tr]); acc = {}
        for l in LAMBDAS:
            acc[l] = c2_acc(ss, fit_c2(ss.transform(F.iloc[tr]), y[tr], mask_c2[tr], l), va)
        lam[arm] = max(acc, key=acc.get); val[arm] = acc[lam[arm]]
        log(f"C2 {arm}: λ on fold-0 validation {({k: round(v, 4) for k, v in acc.items()})} -> {lam[arm]:g}")
    ss_d, W_d = c2_fit(P0["dry"][0], lam["dry"]); acc = {}
    for l in FT_LAMBDAS:
        acc[l] = c2_acc(ss_d, c2_fit(P0["wet"][0], l, ss_d, W_d)[1], P0["wet"][1])
    lam["wet_ft"] = max(acc, key=acc.get); val["wet_ft"] = acc[lam["wet_ft"]]
    log(f"C2 wet_ft: λ on fold-0 wet validation {({k: round(v, 4) for k, v in acc.items()})} -> {lam['wet_ft']:g}")
    for k in run_folds:
        P, _ = pools(k); fits = {}; cost = []
        for arm in TRAINED:
            t1 = time.time()
            if arm == "wet_ft":
                ss, W = fits["dry"]; fits[arm] = (ss, c2_fit(P["wet"][0], lam[arm], ss, W)[1])
            else:
                fits[arm] = c2_fit(P[arm][0], lam[arm])
            idx, s = test_rows(sc, k, arm)
            ev.write_preds(c2_df(*fits[arm], idx, s), "E30", "C2", arm, k, args.seed, out=out)
            cost.append(dict(fold=k, seed=args.seed, model="C2", variant=arm, lam=lam[arm], n_train=len(P[arm][0]),
                             n_val=len(P[arm][1]), best_val_acc=round(c2_acc(*fits[arm], P[arm][1]), 4),
                             train_s=round(time.time() - t1)))
        save_cost(cost)
        log(f"fold {k} C2: {', '.join(f'{a} {len(P[a][0])}' for a in TRAINED)} training laps")
    return lam, val


def run_c1(sc):
    """C1-LR on each pair-season's dry training laps, scoring its dry and wet test laps. A pair-season with fewer
    than 100 dry training laps has no C1 model; its laps get s = 0 (a tie) and are counted."""
    cols = [f"f_{c}" for c in STYLE]; ties = 0
    frame = laps[["lap_uid", "pair_season", "driver"]].copy(); frame[cols] = F.to_numpy()
    for k in run_folds:
        if args.resume and preds_file("C1-LR", "dry", k).exists():
            continue
        P, _ = pools(k); idx, s = test_rows(sc, k, "dry")
        p = fit_pair_models(frame.iloc[P["dry"][0]], frame.iloc[idx], cols, seed=args.seed, models=("C1-LR",))
        d = s[["lap_uid", "split"]].merge(p[["lap_uid", "s"]], on="lap_uid", how="left")
        ties += int(d.s.isna().sum()); d["s"] = d.s.fillna(0.0)
        ev.write_preds(d, "E30", "C1-LR", "dry", k, args.seed, out=out)
    log(f"C1-LR dry: {ties} scored laps without a model (tie)")
    return ties


# ---------- M1 ----------
def m1_fit(arm, k, P, S, dry=None):
    """One M1 arm on fold k. dry = (model, data) of the dry arm, which wet_ft starts from (its weights and its
    normalisation). Returns (model, data, cost row)."""
    tr, va = P[arm]
    stop = va if len(va) else P["dry"][1]             # no validation laps of its own (pilot fold 1, wet): as E31 does
    if arm == "wet_ft":
        model, data = copy.deepcopy(dry[0]), dry[1]; lr, max_ep = FT_LR, 10
    else:
        data = LapData(view, X, tr, drivers, centring="condition", seed=args.seed)
        torch.manual_seed(args.seed)                  # the same initial weights for every fold and arm
        model = CNN(c_in=data.batch(tr[:1])[0].shape[1], n_drivers=len(drivers), width=WIDTH); lr, max_ep = LR, 15
    spe = (min(S, 20) if args.quick else S) if arm in SMALL else None
    t1 = time.time()
    model, hist = train_supervised(model, data, tr, stop, lr, seed=args.seed, max_epochs=1 if args.quick else max_ep,
                                   steps_per_epoch=spe,
                                   log=lambda h: log(f"fold {k} M1 {arm} check {h['epoch'] + 1} loss {h['loss']:.4f} "
                                                     f"val {h['val_acc']:.4f} {h['sec']:.0f} s"))
    best = int(hist.val_acc.idxmax())
    steps = spe if spe else -(-len(tr) // 256)
    cost = dict(fold=k, seed=args.seed, model="M1", variant=arm, lr=lr, n_train=len(tr), n_val=len(va),
                val_from="arm" if len(va) else "all dry", best_epoch=best + 1, best_val_acc=round(hist.val_acc[best], 4), epochs=len(hist),
                steps_per_check=steps, steps=steps * len(hist), train_s=round(time.time() - t1))
    return model, data, cost


def save_cost(rows):
    t = out / "tables" / "E30_folds.csv"; t.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame(rows)
    if t.exists():                                    # a rerun replaces its own rows, nothing else
        old = pd.read_csv(t)
        key = ["fold", "seed", "model", "variant"]
        old = old[~old.set_index(key).index.isin(new.set_index(key).index)]
        new = pd.concat([old, new], ignore_index=True)
    new.sort_values(["model", "variant", "fold"]).to_csv(t, index=False)


def run_m1(sc):
    for k in run_folds:
        P, S = pools(k); dry = None
        for arm in TRAINED:
            if args.resume and preds_file("M1", arm, k).exists() and not (arm == "dry" and not
                                                                         preds_file("M1", "wet_ft", k).exists()):
                continue
            if arm == "wet_ft" and dry is None:
                raise RuntimeError("wet_ft needs the dry arm of the same fold in the same run")
            if arm == "dry" and args.resume and preds_file("M1", "dry", k).exists() and (runs / f"model_M1_dry_f{k}_s{args.seed}.pt").exists():
                data = LapData(view, X, P["dry"][0], drivers, centring="condition", seed=args.seed)
                model = CNN(c_in=data.batch(P["dry"][0][:1])[0].shape[1], n_drivers=len(drivers), width=WIDTH)
                model.load_state_dict(torch.load(runs / f"model_M1_dry_f{k}_s{args.seed}.pt")); dry = (model, data)
                log(f"fold {k} M1 dry: weights reloaded for wet_ft"); continue
            model, data, cost = m1_fit(arm, k, P, S, dry)
            if arm == "dry":
                dry = (model, data); torch.save(model.state_dict(), runs / f"model_M1_dry_f{k}_s{args.seed}.pt")
            idx, s = test_rows(sc, k, arm)
            d = pair_scores(model, data, idx, laps, drivers).merge(s[["lap_uid", "split"]], on="lap_uid") if len(idx) else NO_LAPS
            ev.write_preds(d, "E30", "M1", arm, k, args.seed, out=out)
            save_cost([cost])
            log(f"fold {k} M1 {arm}: {cost['n_train']} training laps, {cost['train_s']} s, best val {cost['best_val_acc']} "
                f"at check {cost['best_epoch']} of {cost['epochs']}")


def routed(sc, model, choice):
    """dry's scores on dry laps and the chosen wet arm's on wet laps, fold by fold."""
    for k in run_folds:
        a = pd.read_csv(preds_file(model, "dry", k), float_precision="round_trip")
        b = pd.read_csv(preds_file(model, choice, k), float_precision="round_trip")
        a = a[cond_of.reindex(a.lap_uid).to_numpy() == "dry"]
        ev.write_preds(pd.concat([a, b])[["lap_uid", "s", "split"]], "E30", model, "routed", k, args.seed, out=out)


# ---------- the summary: the T1 evaluator on each condition's laps ----------
INFO = laps[["lap_uid", "pair_season", "team_session", "fold_group", "driver", "ses", "lap", "push_k", "session_id"]].assign(
    cond=cond, push_k_wet=W_.push_k_wet.to_numpy())


def with_keys(g):
    """summarise's input: scores joined to the lap table, key = lap for R/S, push_k for dry Q laps and push_k_wet
    for wet ones (prefixed, so a dry Q lap never pairs with a wet one)."""
    e = g[["lap_uid", "s"]].merge(INFO, on="lap_uid")
    qkey = np.where(e.cond == "wet", "w" + e.push_k_wet.astype("Int64").astype(str), "d" + e.push_k.astype("Int64").astype(str))
    e["key"] = np.where(e.ses == "Q", qkey, e.lap.astype(str))
    return e


def scores(model, arm, laps_sub):
    """One arm's scores on the given scored laps, over the run's folds, ready for summarise."""
    g = pd.concat([pd.read_csv(preds_file(model, arm, k), float_precision="round_trip") for k in run_folds])
    return with_keys(g[g.lap_uid.isin(set(laps_sub.lap_uid))])


def summarise_e30(sc):
    """summary.csv rows for E30, through evaluate.summarise. Each (model, variant) must score its domain's laps
    exactly once. Splits: R_dry, Q_dry, R_wet, Q_wet, and R_all, Q_all for arms that score both."""
    files = sorted((out / "preds").glob("E30__*.csv.gz"))
    P = pd.concat([pd.read_csv(f, float_precision="round_trip") for f in files], ignore_index=True)
    P = P[P.fold.isin(run_folds)]
    rows, commit, date = [], ev.git_commit(), time.strftime("%Y-%m-%d %H:%M:%S")
    for (model, variant, seed), g in P.groupby(["model", "variant", "seed"]):
        dom = DOMAIN[variant]
        want = sc[sc.cond.isin(dom) & sc.fold.isin(run_folds)]
        if set(g.lap_uid) != set(want.lap_uid) or g.lap_uid.duplicated().any():
            raise ValueError(f"E30 {model}/{variant}: scores {len(g)} laps, its domain has {len(want)}")
        e = with_keys(g)
        parts = [(f"{ses}_{c}", e[(e.ses == ses) & (e.cond == c)], 10 if c == "wet" else 20) for c in dom for ses in ("R", "Q")]
        if len(dom) == 2:
            parts += [(f"{ses}_all", e[e.ses == ses], 20) for ses in ("R", "Q")]
        for split, q, m in parts:
            if not ev._any_eligible(q, m):
                r = dict.fromkeys(["single", "single_lo", "single_hi", "pairs", "pairs_lo", "pairs_hi", "perm_p",
                                   "f1", "f1_lo", "f1_hi", "f1_perm_p"], np.nan) | dict(n_pair_seasons=0, n_laps=0, n_pairs=0)
            else:
                r = ev.summarise(q, n_boot=draws, n_perm=draws, min_laps=m)
            base = dict(exp_id="E30", model=model, variant=variant, seed=seed, split=split, perm_p=r["perm_p"],
                        n_pair_seasons=r["n_pair_seasons"], n_laps=r["n_laps"], n_pairs=r["n_pairs"],
                        git_commit=commit, date=date)
            rows.append(dict(base, metric="single", value=r["single"], ci_lo=r["single_lo"], ci_hi=r["single_hi"]))
            rows.append(dict(base, metric="pairs", value=r["pairs"], ci_lo=r["pairs_lo"], ci_hi=r["pairs_hi"]))
            rows.append(dict(base, metric="f1", value=r["f1"], ci_lo=r["f1_lo"], ci_hi=r["f1_hi"], perm_p=r["f1_perm_p"]))
    new = pd.DataFrame(rows)[["exp_id", "model", "variant", "seed", "split", "metric", "value", "ci_lo", "ci_hi",
                              "perm_p", "n_pair_seasons", "n_laps", "n_pairs", "git_commit", "date"]]
    ev._save_rows(out / "summary.csv", new)
    ev._record_hash(out, "E30")
    return new


def coverage(sc):
    """Test drivers on wet laps with no wet training laps in their fold (their wet-from-scratch scores are
    guesses, which is why wet_ft exists)."""
    rows = []
    for k in run_folds:
        P, _ = pools(k); seen = set(laps.driver.to_numpy()[P["wet"][0]])
        w = sc[(sc.fold == k) & (sc.cond == "wet")]
        d = set(laps.driver.to_numpy()[row_of[w.lap_uid].to_numpy()])
        rows.append(dict(fold=k, wet_test_drivers=len(d), without_wet_training=len(d - seen),
                         wet_train=len(P["wet"][0]), wet_val=len(P["wet"][1])))
    return pd.DataFrame(rows)


def write_table(new, lam, choice, cov, ties, extra=()):
    t = new[new.metric == "single"].copy()
    cell = lambda r: "–" if pd.isna(r.value) else f"{r.value:.3f} [{r.ci_lo:.3f}, {r.ci_hi:.3f}] ({r.n_pair_seasons:.0f})"
    t["cell"] = [cell(r) for r in t.itertuples()]
    sp = ["R_dry", "R_wet", "R_all", "Q_dry", "Q_all"]
    tab = t.pivot_table(index=["model", "variant"], columns="split", values="cell", aggfunc="first").reindex(columns=sp)
    order = {v: i for i, v in enumerate(TRAINED + ["routed"])}
    tab = tab.sort_index(key=lambda ix: ix.map(lambda v: order.get(v, -1)) if ix.name == "variant" else ix)
    L = ["# E30: classifiers per weather condition, routed by the known condition (T09)", "",
         f"{'Pilot subset' if args.subset else 'Full data'}, seed {args.seed}, folds {run_folds}. Single-lap balanced "
         "accuracy [95% circuit-bootstrap CI] (eligible pair-seasons). Dry = clean laps on slicks; wet = wet-clean laps "
         "on inters or wets (T08). Eligibility: 20 laps per driver (dry, all), 10 (wet). Q_wet has no eligible "
         "pair-season (decisions 12 Nov).", "",
         "| model | arm | " + " | ".join(sp) + " |", "|---|---|" + "---|" * len(sp)]
    for (m, v), r in tab.iterrows():
        L.append(f"| {m} | {v} | " + " | ".join("–" if pd.isna(x) else x for x in r) + " |")
    L += ["", "## Choices on fold-0 validation", ""]
    L += [f"- C2 λ: " + ", ".join(f"{a} {l:g}" for a, l in lam.items())] if lam else []
    L += [f"- routed uses: " + ", ".join(f"{m} {c}" for m, c in choice.items())]
    L += ["", "## Coverage", "", f"- C1-LR dry: {ties} scored laps have s = 0 (no per-pair model, or an exact tie).", "",
          "| fold | wet test drivers | without wet training laps | wet training laps | wet validation laps |",
          "|---|---|---|---|---|"]
    L += [f"| {r.fold} | {r.wet_test_drivers} | {r.without_wet_training} | {r.wet_train} | {r.wet_val} |" for r in cov.itertuples()]
    L += list(extra)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "tables" / "E30.md").write_text("\n".join(L) + "\n")
    log("\n".join(L))


def mahalanobis(Xa, Xb):
    """E28's measure 2 for one team-session and condition, without its bootstrap: the distance between the two
    drivers' mean centred STYLE vectors, with their pooled within-driver covariance (pinv: a feature that is
    constant within one session would make it singular)."""
    d = Xa.mean(0) - Xb.mean(0)
    C = ((len(Xa) - 1) * np.cov(Xa, rowvar=False) + (len(Xb) - 1) * np.cov(Xb, rowvar=False)) / (len(Xa) + len(Xb) - 2)
    return float(np.sqrt(max(d @ np.linalg.pinv(C) @ d, 0.0)))


def distance_wet_dry(min_laps=15):
    """Measure 2 per team-session of a race that has both conditions, wet against dry. Each driver keeps the same
    number of laps in both conditions (the smallest of the four counts, drawn with the seed), because the
    distance grows with the noise of fewer laps. Uses every usable race lap: it needs no model."""
    rng = np.random.default_rng(args.seed); Fv = F.to_numpy(); rows = []
    sub = np.flatnonzero((laps.ses.to_numpy() == "R") & usable)
    for ts, pos in laps.iloc[sub].groupby("team_session").indices.items():
        r = sub[pos]; drv = laps.driver.to_numpy()[r]; ds = np.unique(drv)
        if len(ds) != 2:
            continue
        cnt = {(d, c): np.flatnonzero((drv == d) & (cond[r] == c)) for d in ds for c in ("dry", "wet")}
        n = min(len(v) for v in cnt.values())
        if n < min_laps:
            continue
        pick = {key: r[rng.choice(v, n, replace=False)] for key, v in cnt.items()}
        rows.append(dict(team_session=ts, laps_per_driver=n,
                         **{c: mahalanobis(Fv[pick[(ds[0], c)]], Fv[pick[(ds[1], c)]]) for c in ("dry", "wet")}))
    return pd.DataFrame(rows, columns=["team_session", "laps_per_driver", "dry", "wet"])


def report(sc, choice):
    """E30.md's questions 1-4 (paired differences through evaluate.paired_diff), the per-session table of the wet
    races and measure 2 wet against dry. Race laps only: no wet Q pair is eligible."""
    from scipy.stats import binomtest
    if not choice:
        return []
    R = sc[sc.split == "R"]; wetR, dryR = R[R.cond == "wet"], R[R.cond == "dry"]
    rows = []
    for m, cw in choice.items():
        qs = [("1", f"wet laps: {cw} − pooled", cw, "pooled", wetR, 10), ("1", "wet laps: dry − pooled", "dry", "pooled", wetR, 10),
              ("1", f"wet laps: {cw} − dry", cw, "dry", wetR, 10), ("2", "dry laps: dry − pooled", "dry", "pooled", dryR, 20),
              ("3", "every lap: routed − pooled", "routed", "pooled", R, 20)]
        for q, name, a, b, sub, ml in qs:
            d = ev.paired_diff(scores(m, a, sub), scores(m, b, sub), n_boot=draws, seed=args.seed, min_a=ml, min_b=ml)
            rows.append(dict(q=q, model=m, comparison=name, **d))
        # T09's row first. With wet_ft chosen it isn't a same-size comparison (wet_ft starts from the dry model,
        # fitted on every dry lap), so two like-for-like rows follow: one model on both kinds of lap, and the two
        # arms that really train on as many laps (16 Nov).
        for a, b in dict.fromkeys([(cw, "dry_small"), ("dry", "dry"), ("wet", "dry_small")]):
            d = ev.paired_diff(scores(m, a, wetR), scores(m, b, dryR), n_boot=draws, seed=args.seed, min_a=10, min_b=20)
            rows.append(dict(q="4", model=m, comparison=f"wet laps ({a}) − dry laps ({b})", **d))
    T = pd.DataFrame(rows); T.to_csv(out / "tables" / "E30_questions.csv", index=False)
    L = ["", "## Questions 1-4: paired differences on race laps", "",
         "a − b over the pair-seasons eligible in both (wet: 10 laps per driver, dry and every lap: 20), with a circuit "
         "bootstrap that draws the same circuits for both. Q4 compares different laps of the same pair-seasons, wet "
         "against dry, three ways: the wet arm routed uses against dry_small (T09's row; the two train on as many laps "
         "only when that arm is `wet`, because wet_ft starts from the dry model, fitted on every dry lap); the dry "
         "model on both kinds of lap; and wet from scratch against dry_small, which do train on as many laps.", "",
         "| Q | model | comparison | single a | single b | single a − b [95% CI] | macro-F1 a − b [95% CI] | pairs a − b | pair-seasons |",
         "|---|---|---|---|---|---|---|---|---|"]
    f = lambda x: "–" if pd.isna(x) else f"{x:+.3f}"
    for r in T.itertuples():
        L.append(f"| {r.q} | {r.model} | {r.comparison} | {r.single_a:.3f} | {r.single_b:.3f} | {f(r.single_diff)} "
                 f"[{f(r.single_lo)}, {f(r.single_hi)}] | {f(r.f1_diff)} [{f(r.f1_lo)}, {f(r.f1_hi)}] | {f(r.pairs_diff)} | "
                 f"{r.n_pair_seasons} |")
    m = "M1" if "M1" in choice else next(iter(choice))
    a, b = scores(m, choice[m], wetR), scores(m, "dry_small", dryR)
    ta, tb = ev.pair_table(a, min_laps=10), ev.pair_table(b, min_laps=20)
    pt = ta[ta.eligible].merge(tb[tb.eligible], on="pair_season", suffixes=("_wet", "_dry"))
    pt["diff"] = pt.single_wet - pt.single_dry
    pt.to_csv(out / "tables" / "E30_q4_pairs.csv", index=False)
    L += ["", f"## Q4 per pair-season ({m}: wet laps by {choice[m]}, dry laps by dry_small)", "",
          f"Wet beats dry in {int((pt['diff'] > 0).sum())} of {len(pt)} pair-seasons (sign test p = "
          f"{binomtest(int((pt['diff'] > 0).sum()), int((pt['diff'] != 0).sum()), 0.5).pvalue:.3f})." if len(pt) else "No pair-season is eligible in both.",
          *(["", "wet_ft starts from the dry model, so this table is not a same-size comparison: see the Q4 rows above."]
            if choice[m] == "wet_ft" else []),
          "", "| pair-season | wet single (laps) | dry single (laps) | wet − dry |", "|---|---|---|---|"]
    L += [f"| {r.pair_season} | {r.single_wet:.3f} ({r.nA_wet + r.nB_wet:.0f}) | {r.single_dry:.3f} ({r.nA_dry + r.nB_dry:.0f}) | "
          f"{r.diff:+.3f} |" for r in pt.sort_values("diff").itertuples()]
    def session_single(p):
        """Mean single-lap accuracy of one session's laps over the pair-seasons with >= 5 laps per driver, and how
        many there are. evaluate.pair_table needs laps of both drivers somewhere in the frame, and a race run wet
        from start to finish has no dry laps at all: such a session has no eligible pair-season."""
        isA = p.driver == p.pair_season.str.split("_").str[2]
        if len(p) == 0 or isA.all() or not isA.any():
            return float("nan"), 0
        t = ev.pair_table(p, min_laps=5)
        return t.single[t.eligible].mean(), int(t.eligible.sum())

    ses = []
    for sid, g in a[a.session_id.isin(WET_SESSIONS)].groupby("session_id"):
        (w, n), (d, _) = session_single(g), session_single(b[b.session_id == sid])
        ses.append(dict(session_id=sid, wet_laps=len(g), dry_laps=int((b.session_id == sid).sum()),
                        wet_single=w, dry_single=d, pairs=n))
    ses = pd.DataFrame(ses)
    L += ["", f"## The wet races at the test circuits ({m}, race laps; pair-seasons with >= 5 laps per driver in the "
          f"session). {len(WET_SESSIONS)} sessions have >= 40 wet relaxed laps (P11.4); these are its races, each "
          "scored in the fold that tests its circuit. Wet Q and sprint sessions have no eligible pair.", "", "| session | wet laps | dry laps | wet single | dry single (dry_small) | pairs |", "|---|---|---|---|---|---|"]
    L += [f"| {r.session_id} | {r.wet_laps} | {r.dry_laps} | {'–' if pd.isna(r.wet_single) else f'{r.wet_single:.3f}'} | "
          f"{'–' if pd.isna(r.dry_single) else f'{r.dry_single:.3f}'} | {r.pairs} |" for r in ses.itertuples()]
    D = distance_wet_dry()
    if len(D):
        dd = (D.wet - D.dry).to_numpy()
        bs = np.random.default_rng(args.seed).choice(dd, (draws, len(dd))).mean(1)
        L += ["", "## E28's measure 2, wet against dry, in the same race", "",
              f"{len(D)} team-sessions of races with both conditions and >= 15 laps per driver in each (the same number of "
              f"laps per driver in both, at most {int(D.laps_per_driver.max())}). Distance on the 12 lap features, centred "
              f"per (session, condition): wet {D.wet.median():.2f} against dry {D.dry.median():.2f} (medians); wet − dry "
              f"mean {dd.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] (bootstrap over "
              f"team-sessions); wet is larger in {int((dd > 0).sum())} of {len(dd)} (sign test p = "
              f"{binomtest(int((dd > 0).sum()), len(dd), 0.5).pvalue:.3f})."]
        D.to_csv(out / "tables" / "E30_distance.csv", index=False)
    return L


def plot_f23(new):
    """F23: single-lap accuracy by condition and arm, C2 and M1 side by side, from summary.csv's rows."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from f1style import plots
    st = plots.use_style("report"); t = new[new.metric == "single"]
    fig, axes = plt.subplots(1, 2, figsize=st["fig"], sharey=True, constrained_layout=True)
    arms = TRAINED + ["routed"]
    for ax, split, title in zip(axes, ["R_dry", "R_wet"], ["dry race laps", "wet race laps"]):
        for j, (m, col) in enumerate([("C2", plots.CLASSICAL), ("M1", plots.MODERN)]):
            for i, a in enumerate(arms):
                r = t[(t.model == m) & (t.variant == a) & (t.split == split)]
                if len(r) and pd.notna(r.value.iloc[0]):
                    plots.dot_ci(ax, i + (j - 0.5) * 0.25, r.value.iloc[0], r.ci_lo.iloc[0], r.ci_hi.iloc[0], col, size=6)
        ax.set_title(title); ax.set_xlabel("single-lap accuracy"); ax.grid(axis="x")
    axes[0].set_yticks(range(len(arms)), arms); axes[0].invert_yaxis()
    axes[1].plot([], [], "o", color=plots.CLASSICAL, label="C2"); axes[1].plot([], [], "o", color=plots.MODERN, label="M1")
    axes[1].legend(loc="lower right")
    d = out / "figures"; d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / "F23.png", dpi=200); fig.savefig(d / "F23.pdf", metadata={"CreationDate": None}); plt.close(fig)
    return d / "F23.png"


# ---------------------------------------------------------------- E31 (T10): track-temperature strata, dry laps

STRATA = ("cool", "mid", "hot")


def e31():
    """T10 (E31): dry laps only. Each session's median track temperature falls in one of T08's tertiles (30.5 and
    38.5 C; label-free). Arms: `dry` (E30's dry model) and `temp_routed`, three specialists fine-tuned from it, one per
    stratum, each lap scored by its stratum's. M1: lr 5e-4, at most 10 epochs, early stopping on the stratum's own
    validation laps (the fold's whole dry validation if it has none there). C2: W starts at the dry W, with a pull
    lambda ||W - W_dry||^2 whose lambda is chosen once on fold 0's validation laps."""
    strat = laps.session_id.map(pd.read_csv(P_ / "session_weather.csv").set_index("session_id").temp_stratum).to_numpy()
    sc = scored_e30(); sc = sc[sc.fold.isin(run_folds) & (sc.cond == "dry")].copy()
    sc["stratum"] = strat[row_of[sc.lap_uid].to_numpy()]
    if sc.stratum.isna().any():                       # a session without weather has no stratum (12 pilot sessions; 0 in full)
        log(f"E31: {sc.stratum.isna().sum()} scored dry laps have no temperature stratum and are left out of E31")
        sc = sc[sc.stratum.notna()]
    log(f"E31 scored dry laps by stratum: {sc.groupby(['stratum', 'split']).size().to_dict()}")
    e30_runs = out / "runs" if args.quick else RUNS / ("E30" + ("_pilot" if args.subset else ""))   # E30's dry models, whatever --exp says
    c30 = out / "tables" / "E30_folds.csv"
    lam_dry = pd.read_csv(c30).query("model == 'C2' and variant == 'dry'").lam.iloc[0] if c30.exists() else 0.0
    cost = []
    if "C2" in args.models:                           # the pull's λ, once, on fold 0's validation laps of every stratum
        P0, _ = pools(0); ss, W = c2_fit(P0["dry"][0], lam_dry); acc = {}
        for l in FT_LAMBDAS:
            hit = n = 0
            for st in STRATA:
                tr, va = [r[strat[r] == st] for r in P0["dry"]]
                if len(tr) and len(va):
                    hit += c2_acc(ss, c2_fit(tr, l, ss, W)[1], va) * len(va); n += len(va)
            acc[l] = hit / n
        lam_ft = max(acc, key=acc.get)
        log(f"E31 C2 pull λ on fold-0 validation {({k: round(v, 4) for k, v in acc.items()})} -> {lam_ft:g} (dry λ {lam_dry:g})")
    for k in run_folds:
        P, S = pools(k); tr_d, va_d = P["dry"]
        if "C2" in args.models:
            ss, W = c2_fit(tr_d, lam_dry); parts = []
            idx, s = test_rows(sc.assign(cond="dry"), k, "dry_small")
            ev.write_preds(c2_df(ss, W, idx, s), "E31", "C2", "dry", k, args.seed, out=out)
            for st in STRATA:
                tr = tr_d[strat[tr_d] == st]; t = s[s.stratum == st]
                Wst = c2_fit(tr, lam_ft, ss, W)[1] if len(tr) else W
                parts.append(c2_df(ss, Wst, row_of[t.lap_uid].to_numpy(), t))
            ev.write_preds(pd.concat(parts), "E31", "C2", "temp_routed", k, args.seed, out=out)
        if "M1" in args.models:
            f = e30_runs / f"model_M1_dry_f{k}_s{args.seed}.pt"
            if f.exists():
                data = LapData(view, X, tr_d, drivers, centring="condition", seed=args.seed)
                dry = CNN(c_in=data.batch(tr_d[:1])[0].shape[1], n_drivers=len(drivers), width=WIDTH)
                dry.load_state_dict(torch.load(f))
            elif args.quick:
                dry, data, _ = m1_fit("dry", k, P, S)
            else:
                raise SystemExit(f"{f} is missing: run E30 first (its dry model is E31's starting point)")
            idx, s = test_rows(sc.assign(cond="dry"), k, "dry_small")
            d = pair_scores(dry, data, idx, laps, drivers).merge(s[["lap_uid", "split"]], on="lap_uid")
            ev.write_preds(d, "E31", "M1", "dry", k, args.seed, out=out); parts = []
            # Control (17 Nov): the same fine-tune on every dry training lap. temp_routed's gain over dry_ft is the
            # strata's; its gain over dry alone could be just the extra epochs at the lower lr.
            fc = out / "preds" / f"E31__M1__dry_ft__f{k}__s{args.seed}.csv.gz"
            if not (args.resume and fc.exists()):
                t1 = time.time()
                m, hist = train_supervised(copy.deepcopy(dry), data, tr_d, va_d, FT_LR, seed=args.seed,
                                           max_epochs=1 if args.quick else 10,
                                           log=lambda h: log(f"fold {k} M1 dry_ft epoch {h['epoch'] + 1} loss {h['loss']:.4f} "
                                                             f"val {h['val_acc']:.4f} {h['sec']:.0f} s"))
                b = int(hist.val_acc.idxmax())
                cost.append(dict(fold=k, seed=args.seed, model="M1", stratum="all (dry_ft)", n_train=len(tr_d), n_val=len(va_d),
                                 val_from="all dry", best_epoch=b + 1, best_val_acc=round(hist.val_acc[b], 4),
                                 epochs=len(hist), train_s=round(time.time() - t1)))
                ev.write_preds(pair_scores(m, data, idx, laps, drivers).merge(s[["lap_uid", "split"]], on="lap_uid"),
                               "E31", "M1", "dry_ft", k, args.seed, out=out)
                log(f"fold {k} M1 dry_ft: {len(tr_d)} training laps, best val {cost[-1]['best_val_acc']} at epoch {b + 1}")
            if args.resume and (out / "preds" / f"E31__M1__temp_routed__f{k}__s{args.seed}.csv.gz").exists():
                continue                              # the specialists of this fold are on disk
            for st in STRATA:
                tr, va = tr_d[strat[tr_d] == st], va_d[strat[va_d] == st]
                stop = va if len(va) else va_d
                t = s[s.stratum == st]
                if len(tr) == 0:                      # no training laps in this stratum (only on --quick's 3 sessions)
                    log(f"fold {k} M1 {st}: no training laps, the dry model scores its laps")
                    parts.append(d[d.lap_uid.isin(set(t.lap_uid))]); continue
                t1 = time.time()
                m, hist = train_supervised(copy.deepcopy(dry), data, tr, stop, FT_LR, seed=args.seed,
                                           max_epochs=1 if args.quick else 10,
                                           log=lambda h: log(f"fold {k} M1 {st} epoch {h['epoch'] + 1} loss {h['loss']:.4f} "
                                                             f"val {h['val_acc']:.4f} {h['sec']:.0f} s"))
                b = int(hist.val_acc.idxmax())
                cost.append(dict(fold=k, seed=args.seed, model="M1", stratum=st, n_train=len(tr), n_val=len(va),
                                 val_from="stratum" if len(va) else "all dry", best_epoch=b + 1,
                                 best_val_acc=round(hist.val_acc[b], 4), epochs=len(hist), train_s=round(time.time() - t1)))
                parts.append(pair_scores(m, data, row_of[t.lap_uid].to_numpy(), laps, drivers).merge(t[["lap_uid", "split"]],
                                                                                                      on="lap_uid"))
                log(f"fold {k} M1 {st}: {len(tr)} training laps, best val {cost[-1]['best_val_acc']} at epoch {b + 1}")
            ev.write_preds(pd.concat(parts), "E31", "M1", "temp_routed", k, args.seed, out=out)
    if cost:
        (out / "tables").mkdir(parents=True, exist_ok=True)
        t = out / "tables" / "E31_folds.csv"
        new = pd.DataFrame(cost)
        if t.exists():
            old = pd.read_csv(t); key = lambda d: d.fold.astype(str) + "/" + d.stratum.astype(str)
            old = old[~key(old).isin(key(new))]; new = pd.concat([old, new], ignore_index=True)
        new.sort_values(["fold", "stratum"]).to_csv(t, index=False)
    summarise_e31(sc)


def summarise_e31(sc):
    """E31's summary.csv rows (splits R_cool ... Q_hot and R_all, Q_all) and E31.md with the paired differences."""
    files = sorted((out / "preds").glob("E31__*.csv.gz"))
    P = pd.concat([pd.read_csv(f, float_precision="round_trip") for f in files], ignore_index=True)
    P = P[P.fold.isin(run_folds)]
    stratum = sc.set_index("lap_uid").stratum
    rows, commit, date = [], ev.git_commit(), time.strftime("%Y-%m-%d %H:%M:%S")
    for (model, variant, seed), g in P.groupby(["model", "variant", "seed"]):
        if set(g.lap_uid) != set(sc.lap_uid) or g.lap_uid.duplicated().any():
            raise ValueError(f"E31 {model}/{variant}: scores {len(g)} laps, the dry scored set has {len(sc)}")
        e = with_keys(g); e["stratum"] = e.lap_uid.map(stratum).to_numpy()
        for split, q in [(f"{ses}_{st}", e[(e.ses == ses) & (e.stratum == st)]) for ses in ("R", "Q") for st in STRATA] + \
                        [(f"{ses}_all", e[e.ses == ses]) for ses in ("R", "Q")]:
            r = ev.summarise(q, n_boot=draws, n_perm=draws) if ev._any_eligible(q) else dict.fromkeys(
                ["single", "single_lo", "single_hi", "pairs", "pairs_lo", "pairs_hi", "perm_p", "f1", "f1_lo", "f1_hi",
                 "f1_perm_p"], np.nan) | dict(n_pair_seasons=0, n_laps=0, n_pairs=0)
            base = dict(exp_id="E31", model=model, variant=variant, seed=seed, split=split, perm_p=r["perm_p"],
                        n_pair_seasons=r["n_pair_seasons"], n_laps=r["n_laps"], n_pairs=r["n_pairs"], git_commit=commit, date=date)
            rows.append(dict(base, metric="single", value=r["single"], ci_lo=r["single_lo"], ci_hi=r["single_hi"]))
            rows.append(dict(base, metric="pairs", value=r["pairs"], ci_lo=r["pairs_lo"], ci_hi=r["pairs_hi"]))
            rows.append(dict(base, metric="f1", value=r["f1"], ci_lo=r["f1_lo"], ci_hi=r["f1_hi"], perm_p=r["f1_perm_p"]))
    new = pd.DataFrame(rows)[["exp_id", "model", "variant", "seed", "split", "metric", "value", "ci_lo", "ci_hi",
                              "perm_p", "n_pair_seasons", "n_laps", "n_pairs", "git_commit", "date"]]
    ev._save_rows(out / "summary.csv", new); ev._record_hash(out, "E31")
    D = []
    for model in sorted(P.model.unique()):
        for st in STRATA + ("all",):
            sub = sc[(sc.split == "R") & ((sc.stratum == st) if st != "all" else True)]
            g = lambda v: with_keys(P[(P.model == model) & (P.variant == v) & P.lap_uid.isin(set(sub.lap_uid))])
            r = ev.paired_diff(g("temp_routed"), g("dry"), n_boot=draws, seed=args.seed)
            c = ev.paired_diff(g("temp_routed"), g("dry_ft"), n_boot=draws, seed=args.seed) \
                if ((P.model == model) & (P.variant == "dry_ft")).any() else {}
            D.append(dict(model=model, stratum=st, **r, ft=c.get("single_b", np.nan), vs_ft=c.get("single_diff", np.nan),
                          vs_ft_lo=c.get("single_lo", np.nan), vs_ft_hi=c.get("single_hi", np.nan)))
    D = pd.DataFrame(D)
    f = lambda x: "–" if pd.isna(x) else f"{x:+.3f}"
    L = ["# E31: track-temperature strata for dry laps (T10)", "",
         f"{'Pilot subset' if args.subset else 'Full data'}, seed {args.seed}, folds {run_folds}. Dry laps of E30's scored "
         "set. Strata: each session's median track temperature against T08's tertile edges (30.5, 38.5 C; label-free). "
         "`temp_routed` = one specialist per stratum, fine-tuned from E30's dry model, each lap scored by its stratum's; "
         "`dry` = that dry model; `dry_ft` (M1, the control) = the same fine-tune on every dry training lap, so "
         "routed − dry_ft is what the strata add beyond the extra epochs. Paired differences on race laps, the same "
         "circuit draws for both.", "",
         "| model | stratum | dry | dry_ft | temp_routed | routed − dry [95% CI] | routed − dry_ft [95% CI] | macro-F1 routed − dry "
         "| pair-seasons |", "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r.model} | {r.stratum} | {r.single_b:.3f} | {'–' if pd.isna(r.ft) else f'{r.ft:.3f}'} | {r.single_a:.3f} | "
          f"{f(r.single_diff)} [{f(r.single_lo)}, {f(r.single_hi)}] | {f(r.vs_ft)} [{f(r.vs_ft_lo)}, {f(r.vs_ft_hi)}] | "
          f"{f(r.f1_diff)} | {r.n_pair_seasons} |" for r in D.itertuples()]
    (out / "tables").mkdir(parents=True, exist_ok=True); (out / "tables" / "E31.md").write_text("\n".join(L) + "\n")
    log("\n".join(L))


def e30():
    log(f"{len(laps)} laps: dry {is_dry.sum()}, wet {is_wet.sum()}, wet sessions {len(WET_SESSIONS)} ({time.time() - t0:.0f} s); "
        f"one-condition sessions checked: {check_centring()}")
    sc = scored_e30()
    sc = sc[sc.fold.isin(run_folds)]
    log(f"E30 scored laps: {sc.groupby(['cond', 'split']).size().to_dict()}")
    if not args.quick:
        log(f"C2 gate: {gate_c2_e02()}")
    if not args.report:
        if "C2" in args.models:
            run_c2(sc)
        if "C1-LR" in args.models:
            run_c1(sc)
        if "M1" in args.models:
            run_m1(sc)
    if args.seed != 0 and not args.report:            # extra seeds only train; tables and summary rows come from --report
        log(f"seed {args.seed}: prediction files written; run --report for the tables"); return
    cost = pd.read_csv(out / "tables" / "E30_folds.csv")
    cost = cost[cost.seed == 0]                           # choices use seed 0 only; extra seeds are spread, not selection
    lam = cost[(cost.model == "C2") & (cost.fold == run_folds[0])].set_index("variant").lam.to_dict()
    choice = {}
    for m in ("C2", "M1"):                                # the wet arm with the better fold-0 wet validation accuracy
        f0 = cost[(cost.fold == 0) & (cost.model == m)].set_index("variant").best_val_acc
        if {"wet", "wet_ft"} <= set(f0.index):
            choice[m] = "wet" if f0["wet"] >= f0["wet_ft"] else "wet_ft"
            log(f"routed {m}: {choice[m]} on wet laps (fold-0 wet validation {f0['wet']:.4f} against wet_ft {f0['wet_ft']:.4f})")
            routed(sc, m, choice[m])
    ties = 0
    if any(preds_file("C1-LR", "dry", k).exists() for k in run_folds):
        ties = int(sum((pd.read_csv(preds_file("C1-LR", "dry", k)).s == 0).sum() for k in run_folds))
    new = summarise_e30(sc)
    write_table(new, lam, choice, coverage(sc), ties, report(sc, choice))
    log(f"F23: {plot_f23(new)}")
    log(f"done in {time.time() - t0:.0f} s")


if "E30" in args.exp:
    e30()
if "E31" in args.exp:
    e31()

