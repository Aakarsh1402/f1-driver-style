"""P11: the added questions. E28 = do long-term teammates converge? (Q7, PLAN P11.1). E27 = does a driver's style
drift, within a season, across years, and is a driver more like their own other seasons than their teammate?
(Q6, PLAN P11.3, TODO T19; its functions are under E28's.)

    python scripts/70_questions.py --exp E28 --subset pilot
    python scripts/70_questions.py --exp E28                 (full data)
    python scripts/70_questions.py --exp E28 --quick         (fold 0, 50 draws, output discarded)
    python scripts/70_questions.py --exp E27 [--subset pilot | --quick]   (Q6, P11.3: style drift; after E28)

E28 takes every pair that shares >= 2 seasons and measures each of its pair-seasons three ways:
  1. fixed-budget accuracy: C1-LR on centred STYLE with the T1 folds, but 250 training laps per driver per fold;
  2. the Mahalanobis distance between the two drivers' mean centred STYLE vectors, on clean race laps (2b: the
     same, bootstrap bias-corrected, because the plain distance is inflated more in seasons with fewer races);
  3. M1's single-lap accuracy in E03's predictions (once they exist; no retraining).
If teammates converge, the measures fall with years together: one OLS slope per pair, then the mean slope with a
bootstrap CI over pairs and a sign test over pairs. Every measure uses the pair-seasons that have measure 1.
"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import binomtest

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.classical import centre, fit_pair_models                         # noqa: E402
from f1style.features import STYLE                                            # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

BUDGET = 250                                          # training laps per driver per fold (P11.1)
# a driver's old teammate in their last year together, and the new one in the first year (P11.1)
NEW_MATE = [("HAM", "BOT", 2021, "RUS", 2022), ("NOR", "RIC", 2022, "PIA", 2023), ("LEC", "SAI", 2024, "HAM", 2025),
            ("SAI", "LEC", 2024, "ALB", 2025), ("VER", "PER", 2024, "TSU", 2025)]

ap = argparse.ArgumentParser()
ap.add_argument("--exp", nargs="+", choices=["E27", "E28"], required=True)
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="fold 0 only, 50 bootstrap draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
draws = 50 if args.quick else 1000
run_folds = [0] if args.quick else [0, 1, 2, 3, 4]
rng = np.random.default_rng(args.seed)

t0 = time.time()
laps = lp.load_laps(proc(args.subset))
folds = splits.load_split("t1_folds.json")
sc = ev.scored_laps(laps, folds)
split_of = sc.set_index("lap_uid").split
c = laps[laps.clean].copy()
c[STYLE] = centre(c, STYLE).to_numpy()                # centred by the session's clean laps, as in E01

# every pair-season, and the pairs (same two drivers, same team) that share >= 2 of them
ps = pd.Series(sorted(laps.pair_season.dropna().unique()))
info = ps.str.split("_", expand=True).set_axis(["year", "lineage", "A", "B"], axis=1).assign(pair_season=ps)
info["year"] = info.year.astype(int)
info["pair"] = info.A + "/" + info.B + " " + info.lineage
info["team"] = info.pair_season.map(laps.groupby("pair_season").team.agg(lambda t: t.mode()[0]))
info = info.sort_values(["pair", "year"]).reset_index(drop=True)
info["together"] = info.groupby("pair").cumcount() + 1       # seasons as teammates so far: 1, 2, ...
info["n_seasons"] = info.groupby("pair").year.transform("size")
long = info[info.n_seasons >= 2]
print(f"{len(c)} clean laps; {len(info)} pair-seasons; {long.pair.nunique()} pairs share >= 2 seasons, "
      f"{long[long.n_seasons >= 3].pair.nunique()} share >= 3 ({time.time() - t0:.0f} s)")


def budget_accuracy():
    """Measure 1, for every pair-season: R single-lap accuracy of C1-LR trained on 250 laps per driver per fold."""
    for k in run_folds:
        f = folds[str(k)]
        tr = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["train"])]
        te = c[c.lap_uid.isin(sc[sc.fold == k].lap_uid)]
        P = fit_pair_models(tr, te, STYLE, seed=args.seed, models=["C1-LR"], max_per_driver=BUDGET)
        ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E28", "C1-LR", f"budget{BUDGET}", k, args.seed,
                       out=out)
    files = [out / "preds" / f"E28__C1-LR__budget{BUDGET}__f{k}__s{args.seed}.csv.gz" for k in run_folds]
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    t = ev.pair_table(e[e.ses == "R"])
    return t[t.eligible].set_index("pair_season").single


def m1_accuracy():
    """Measure 3: M1's R single-lap accuracy per pair-season in E03's predictions; None until they exist."""
    files = sorted((results(args.subset) / "preds").glob(f"E03__M1__*__s{args.seed}.csv.gz"))
    if not files:
        return None
    P = pd.concat([pd.read_csv(f) for f in files])
    if P.variant.nunique() > 1:
        raise ValueError(f"E03 has variants {sorted(P.variant.unique())}: pick the main one here")
    e = ev.join_laps(P[["lap_uid", "s"]], laps)
    t = ev.pair_table(e[e.ses == "R"])
    return t[t.eligible].set_index("pair_season").single


def mahalanobis(r, n_boot):
    """Measure 2 for one set of a pair-season's clean race laps r: the Mahalanobis distance between the drivers'
    mean centred STYLE vectors, with the pooled within-driver covariance, and a 95% CI from resampling races.
    Each race keeps its per-driver lap count, sum and sum of outer products, so a draw only reweights races.
    The distance is biased upward by the noise in the two means, more so with fewer races, so it also returns
    the bootstrap bias-corrected value 2 D - mean(D*)."""
    X = r[STYLE].to_numpy(); s = pd.factorize(r.session_id)[0]; S, p = s.max() + 1, X.shape[1]
    isA = r.driver.to_numpy() == r.pair_season.iloc[0].split("_")[2]
    n, m1, m2 = np.zeros((S, 2)), np.zeros((S, 2, p)), np.zeros((S, 2, p, p))
    for d, rows in enumerate([isA, ~isA]):
        np.add.at(n[:, d], s[rows], 1); np.add.at(m1[:, d], s[rows], X[rows])
        np.add.at(m2[:, d], s[rows], np.einsum("ij,ik->ijk", X[rows], X[rows]))
    W = np.vstack([np.ones(S), rng.multinomial(S, np.ones(S) / S, size=n_boot)])     # row 0 is the data itself
    N = W @ n
    with np.errstate(invalid="ignore", divide="ignore"):
        M = np.einsum("bs,sdp->bdp", W, m1) / N[..., None]
        cov = (np.einsum("bs,sdpq->bpq", W, m2) - np.einsum("bd,bdp,bdq->bpq", N, M, M)) / (N.sum(1) - 2)[:, None, None]
    ok = N.min(1) >= 2                                # a draw that left out one driver's races is dropped
    D = np.full(len(W), np.nan); delta = M[ok, 0] - M[ok, 1]
    with np.errstate(invalid="ignore"):              # a near-singular draw's form can come out < 0: dropped
        D[ok] = np.sqrt(np.einsum("bp,bp->b", delta, np.linalg.solve(cov[ok], delta[..., None])[..., 0]))
    lo, hi = np.nanpercentile(D[1:], [2.5, 97.5]) if n_boot else (np.nan, np.nan)
    bc = 2 * D[0] - np.nanmean(D[1:]) if n_boot else np.nan
    return D[0], lo, hi, bc, int(n[:, 0].sum()), int(n[:, 1].sum()), S


def distances(n_boot):
    """Measure 2 per pair-season, and for the first and last h races of its season (h = half, rounded down,
    so that both halves have the same number of races and so the same bias)."""
    R = c[(c.ses == "R") & c.pair_season.notna()]
    rows = []
    for ps_, r in R.groupby("pair_season"):
        order = r.drop_duplicates("session_id").sort_values("rnd").session_id.to_numpy(); h = len(order) // 2
        d, lo, hi, bc, nA, nB, S = mahalanobis(r, n_boot)
        h1 = mahalanobis(r[r.session_id.isin(order[:h])], 0)[0] if h >= 2 else np.nan
        h2 = mahalanobis(r[r.session_id.isin(order[-h:])], 0)[0] if h >= 2 else np.nan
        rows.append(dict(pair_season=ps_, dist=d, dist_lo=lo, dist_hi=hi, dist_bc=bc, laps_A=nA, laps_B=nB,
                         races=S, half1=h1, half2=h2))
    return pd.DataFrame(rows).set_index("pair_season")


def slope_test(y, n_boot):
    """One OLS slope per long pair (measure against seasons together), the mean slope with a bootstrap CI over
    pairs, and a two-sided sign test of the slopes against 0 (convergence predicts slopes below 0)."""
    d = long.assign(y=long.pair_season.map(y)).dropna(subset=["y"])
    b = pd.Series({p: np.polyfit(g.together, g.y, 1)[0] for p, g in d.groupby("pair") if len(g) >= 2})
    boot = rng.choice(b.to_numpy(), (n_boot, len(b))).mean(1)
    return b, dict(mean=b.mean(), lo=np.percentile(boot, 2.5), hi=np.percentile(boot, 97.5), neg=int((b < 0).sum()),
                   n=len(b), p=sign_p(b.to_numpy()))


def sign_p(x):
    x = x[x != 0]
    return binomtest(int((x < 0).sum()), len(x), 0.5).pvalue if len(x) else np.nan


def plot_f15(acc, slope, test, path):
    """F15: measure 1 against the season, one small multiple per pair with >= 3 seasons together."""
    pairs = (long[long.n_seasons >= 3].groupby("pair").n_seasons.first().sort_values(ascending=False, kind="stable")
             .index.tolist())
    nc = 3; nr = int(np.ceil(len(pairs) / nc))
    fig, axes = plt.subplots(nr, nc, figsize=(11, 2.6 * nr + 0.6), sharey=True, squeeze=False)
    for ax, p in zip(axes.flat, pairs):
        g = long[long.pair == p].assign(y=lambda d: d.pair_season.map(acc)).dropna(subset=["y"])
        ax.plot(g.year, g.y, color="#2a78d6", lw=2, marker="o", ms=7, mec="white", mew=1.5, zorder=3)
        ax.set_title(f"{p.split()[0]} · {g.team.iloc[-1]}", fontsize=11, color="#0b0b0b", loc="left")
        if p in slope:
            ax.text(0.98, 0.06, f"slope {slope[p]:+.3f} per season", transform=ax.transAxes, ha="right",
                    fontsize=9, color="#52514e")
        ax.set_xticks(g.year); ax.set_xlim(g.year.min() - 0.4, g.year.max() + 0.4)
    for ax in axes.flat[len(pairs):]:
        ax.set_visible(False)
    for ax in axes.flat:
        ax.set_ylim(0.6, 1.0); ax.grid(axis="y", color="#e1e0d9", lw=0.6); ax.set_axisbelow(True)
        ax.tick_params(colors="#898781", labelsize=9)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color("#c3c2b7")
    for ax in axes[:, 0]:
        ax.set_ylabel("single-lap accuracy", color="#52514e")
    verdict = ("No clear convergence" if test["p"] >= 0.05 else
               "Teammates converge" if test["mean"] < 0 else "Teammates drift apart")
    fig.suptitle(f"{verdict}: accuracy falls with seasons together for {test['neg']} of {test['n']} pairs "
                 f"(sign test p = {test['p']:.2f})", x=0.01, y=0.985, ha="left", fontsize=12.5, color="#0b0b0b")
    fig.text(0.01, 0.985 - 0.45 / fig.get_figheight(), f"C1-LR, {BUDGET} training laps per driver per fold, race "
             f"laps of unseen circuits (E28). The {len(pairs)} pairs with >= 3 seasons are shown; the test uses all "
             f"{test['n']}.", fontsize=9, color="#52514e", va="top")
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.75 / fig.get_figheight())); path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150); plt.close(fig)


def fmt_series(g, col, digits=3):
    return " · ".join(f"{y} {v:.{digits}f}" if pd.notna(v) else f"{y} –" for y, v in zip(g.year, g[col]))


# ---------------------------------------------------------------- E27: does a driver's style drift? (P11.3, T19)
F19_DRIVERS = ["VER", "LEC", "HAM", "NOR", "ALO", "RUS"]   # ALO and RUS both changed teams


def pair_accuracy(P, ps):
    """R single-lap accuracy of one pair-season from prediction rows (evaluate.pair_table); NaN if not eligible."""
    if len(P) == 0:
        return np.nan
    t = ev.pair_table(ev.join_laps(P[["lap_uid", "s"]], laps)).set_index("pair_season")
    return t.single[ps] if ps in t.index and t.eligible[ps] else np.nan


def boot_mean(x, n_boot):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    b = rng.choice(x, (n_boot, len(x))).mean(1)
    return x.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)


def within_season(n_boot):
    """(a) Per pair-season with >= 8 races in which both drivers have >= 10 clean R laps: C1-LR trained on the early
    half and tested on the late half (forward), the reverse (backward), and odd races against even ones both ways
    (interleaved: no time gap). All four training sets get the same laps per driver (default_rng(0)), and a test race
    at a circuit already among the training races is dropped, so every test circuit is unseen."""
    r = c[(c.ses == "R") & c.pair_season.notna()]; rows = []
    groups = list(r.groupby("pair_season"))
    for ps, g in groups[:12] if args.quick else groups:
        A, B = ps.split("_")[2:4]
        n = g.groupby(["rnd", "driver"]).size().unstack(fill_value=0).reindex(columns=[A, B], fill_value=0)
        races = sorted(n.index[(n[A] >= 10) & (n[B] >= 10)])
        if len(races) < 8:
            continue
        g = g[g.rnd.isin(races)]; h = len(races) // 2; circ = g.groupby("rnd").circuit.first()
        splits_ = {"forward": (races[:h], races[h:]), "backward": (races[h:], races[:h]),
                   "odd_even": (races[0::2], races[1::2]), "even_odd": (races[1::2], races[0::2])}
        budget = min(g[g.rnd.isin(tr)].groupby("driver").size().reindex([A, B], fill_value=0).min()
                     for tr, _ in splits_.values())
        acc = {}
        for name, (tr, te) in splits_.items():
            te = [x for x in te if circ[x] not in set(circ[tr])]
            P = fit_pair_models(g[g.rnd.isin(tr)], g[g.rnd.isin(te)], STYLE, seed=args.seed, models=["C1-LR"],
                                max_per_driver=budget)
            acc[name] = pair_accuracy(P, ps)
        rows.append(dict(pair_season=ps, races=len(races), train_laps_per_driver=budget, **acc))
    W = pd.DataFrame(rows)
    W["interleaved"] = W[["odd_even", "even_odd"]].mean(1); W["gapped"] = W[["forward", "backward"]].mean(1)
    W["drift"] = W.interleaved - W.gapped
    return W.dropna(subset=["drift"])


def e28_accuracy():
    """E28's measure 1 (C1-LR, 250 laps per driver per fold, R laps of unseen circuits), from its prediction files."""
    files = sorted((results(args.subset) / "preds").glob(f"E28__C1-LR__budget{BUDGET}__f*__s{args.seed}.csv.gz"))
    if not files:
        return None
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    t = ev.pair_table(e[e.ses == "R"])
    return t[t.eligible].set_index("pair_season").single


def across_years():
    """(b) Every pair (lineage, A, B) together in y and y + k, k = 1-3: C1-LR on the pair's y laps at each fold's training
    circuits (250 per driver, as E28), tested on their y + k R laps at the fold's test circuits. Retention = that
    accuracy / E28's accuracy in y + k (the same unseen-circuit test, trained on the same season)."""
    e28 = e28_accuracy()
    key = {(int(p[:4]), *p.split("_")[1:]): p for p in c.pair_season.dropna().unique()}
    rows = []
    for (y, lin, A, B), p0 in sorted(key.items()):
        for k in (1, 2, 3):
            p1 = key.get((y + k, lin, A, B))
            if p1 is None:
                continue
            preds = []
            for f in run_folds:
                fd = folds[str(f)]
                tr = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(fd["train"]) & (c.pair_season == p0)]
                te = c[c.lap_uid.isin(sc[(sc.fold == f) & (sc.split == "R")].lap_uid) & (c.pair_season == p1)]
                preds.append(fit_pair_models(tr, te.assign(pair_season=p0), STYLE, seed=args.seed, models=["C1-LR"],
                                             max_per_driver=BUDGET))
            acc = pair_accuracy(pd.concat(preds, ignore_index=True), p1)
            base = e28.get(p1, np.nan) if e28 is not None else np.nan
            rows.append(dict(pair=f"{A}/{B} {lin}", train=p0, test=p1, k=k, acc=acc, e28_same_season=base,
                             retention=acc / base, crosses_2022=y <= 2021 < y + k))
    return pd.DataFrame(rows).dropna(subset=["retention"])


def profiles():
    """(c) Each driver-season's profile (member laps, >= 200 clean R laps): the mean of the centred STYLE features,
    standardised by their SD over every clean R lap. Self-similarity = the correlation between a driver's own
    profiles in two seasons; car similarity = the correlation with the teammate's profile in the same season."""
    r = c[(c.ses == "R") & c.pair_season.notna()]
    z = r[STYLE] / r[STYLE].std()
    n = r.groupby(["driver", "year"]).size()
    prof = z.groupby([r.driver, r.year]).mean()[n >= 200]
    mates = (r.drop_duplicates(["pair_season", "driver"]).groupby(["pair_season"]).driver.apply(list))
    corr = lambda u, v: float(np.corrcoef(u, v)[0, 1])
    rows, mats = [], {}
    for d, g in prof.groupby(level=0):
        years = sorted(g.index.get_level_values(1))
        if len(years) < 2:
            continue
        self_c = [corr(prof.loc[(d, a)], prof.loc[(d, b)]) for i, a in enumerate(years) for b in years[i + 1:]]
        car_c = []
        for y in years:
            for ps, ds in mates.items():
                if int(ps[:4]) == y and d in ds:
                    car_c += [corr(prof.loc[(d, y)], prof.loc[(m, y)]) for m in ds if m != d and (m, y) in prof.index]
        teams = r[r.driver == d].groupby("year").lineage.agg(lambda t: t.mode()[0])
        rows.append(dict(driver=d, seasons=len(years), teams=teams.nunique(), self=np.mean(self_c),
                         car=np.mean(car_c) if car_c else np.nan))
        mats[d] = pd.DataFrame([[corr(prof.loc[(d, a)], prof.loc[(d, b)]) for b in years] for a in years],
                               index=years, columns=years)
    T = pd.DataFrame(rows); T["self_minus_car"] = T.self - T.car
    return T, mats


def plot_e27(W, Y, T, mats):
    """F20: drift per pair-season; F18: retention against k; F19: season-by-season self-similarity heatmaps."""
    out_f = out / "figures"; out_f.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 4.2)); w = W.sort_values("drift")
    ax.bar(range(len(w)), w.drift, color=np.where(w.drift > 0, "#c98500", "#6250d6"))
    m, lo, hi = boot_mean(w.drift, draws); ax.axhline(0, color="#898781", lw=0.8)
    ax.axhspan(lo, hi, color="#0b0b0b", alpha=0.08); ax.axhline(m, color="#0b0b0b", lw=1)
    ax.set_xticks([]); ax.set_ylabel("interleaved − time-gapped accuracy")
    ax.set_title(f"Drift within a season: {len(w)} pair-seasons, mean {m:+.3f} [{lo:+.3f}, {hi:+.3f}] "
                 "(positive = the late half looks different from the early half)", loc="left", fontsize=11)
    fig.tight_layout(); fig.savefig(out_f / "F20.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for cross, col, lab in [(False, "#2a78d6", "same regulations"), (True, "#eb6834", "across 2021→2022")]:
        g = Y[Y.crosses_2022 == cross]
        ax.scatter(g.k + (0.08 if cross else -0.08), g.retention, s=14, color=col, alpha=0.6, label=lab)
    for k, g in Y.groupby("k"):
        m, lo, hi = boot_mean(g.retention, draws)
        ax.plot([k - 0.25, k + 0.25], [m, m], color="#0b0b0b", lw=2); ax.plot([k, k], [lo, hi], color="#0b0b0b", lw=1.2)
    ax.axhline(1, color="#898781", lw=0.8); ax.set_xticks([1, 2, 3], ["y+1", "y+2", "y+3"])
    ax.set_ylabel("accuracy ÷ same-season accuracy (E28)"); ax.legend(fontsize=9, loc="lower left")
    ax.set_title("Train on one season, test on a later one: how much separation is kept", loc="left", fontsize=11)
    fig.tight_layout(); fig.savefig(out_f / "F18.png", dpi=150); plt.close(fig)
    show = [d for d in F19_DRIVERS if d in mats]
    if show:
        fig, axes = plt.subplots(2, 3, figsize=(12, 7.5))
        for ax, d in zip(axes.flat, show):
            M = mats[d]; im = ax.imshow(M.to_numpy(), vmin=-1, vmax=1, cmap="RdBu_r")
            ax.set_xticks(range(len(M)), [str(y)[2:] for y in M.columns], fontsize=8)
            ax.set_yticks(range(len(M)), [str(y)[2:] for y in M.index], fontsize=8)
            t = T.set_index("driver").loc[d]
            ax.set_title(f"{d}: self {t.self:.2f}, teammate {t.car:.2f}", fontsize=10, loc="left")
        for ax in axes.flat[len(show):]:
            ax.set_visible(False)
        fig.colorbar(im, ax=axes, shrink=0.6, label="correlation between two seasons' profiles")
        fig.suptitle("Is a driver's style profile more like their own other seasons than their teammate's?",
                     x=0.01, ha="left", fontsize=12)
        fig.savefig(out_f / "F19.png", dpi=150); plt.close(fig)       # no tight_layout: the colour bar spans axes


def e27():
    W = within_season(draws); print(f"E27 (a): {len(W)} pair-seasons ({time.time() - t0:.0f} s)")
    Y = across_years(); print(f"E27 (b): {len(Y)} pair × k rows ({time.time() - t0:.0f} s)")
    T, mats = profiles(); print(f"E27 (c): {len(T)} drivers with >= 2 seasons ({time.time() - t0:.0f} s)")
    m, lo, hi = boot_mean(W.drift, draws)
    p_a = binomtest(int((W.drift > 0).sum()), int((W.drift != 0).sum()), 0.5).pvalue
    lines = ["# E27: does a driver's style drift? (Q6)", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick)' if args.quick else ''}, seed {args.seed}. "
             "C1-LR (C = 0.3) on centred STYLE, scored with `evaluate.pair_table` (R single-lap accuracy, >= 20 test "
             "laps per driver). Bootstrap CIs over pair-seasons, pairs or drivers; two-sided sign tests.", "",
             "## (a) Within a season", "",
             "Early half → late half (forward) and the reverse (backward) against odd races ↔ even races "
             "(interleaved, no time gap); equal training laps per driver in all four; test races at a circuit already "
             "in training are dropped. Drift = interleaved − mean(forward, backward).", "",
             f"- **{len(W)} pair-seasons:** mean drift {m:+.3f} [{lo:+.3f}, {hi:+.3f}]; positive in "
             f"{int((W.drift > 0).sum())} of {len(W)} (sign test p = {p_a:.3f}).",
             f"- Mean accuracy: forward {W.forward.mean():.3f}, backward {W.backward.mean():.3f}, interleaved "
             f"{W.interleaved.mean():.3f}.", "", "## (b) Across years, pairs that stay together", "",
             f"Train on y (250 laps per driver per fold, T1 circuits), test on y + k; retention = accuracy ÷ E28's "
             "accuracy in y + k.", "", "| k | pairs | mean accuracy | mean retention [95% CI] | across 2021→2022 |",
             "|---|---|---|---|---|"]
    for k, g in Y.groupby("k"):
        mk, lk, hk = boot_mean(g.retention, draws)
        lines.append(f"| {k} | {len(g)} | {g.acc.mean():.3f} | {mk:.3f} [{lk:.3f}, {hk:.3f}] | "
                     f"{int(g.crosses_2022.sum())} (retention {g[g.crosses_2022].retention.mean():.3f}) |")
    d = T.self_minus_car.dropna()
    p_c = binomtest(int((d > 0).sum()), int((d != 0).sum()), 0.5).pvalue
    mc, lc, hc = boot_mean(d, draws); moved = T[T.teams > 1].self_minus_car.dropna()
    lines += ["", "## (c) Same driver, or same car?", "",
              "Profile = a driver-season's mean centred, standardised STYLE (member laps, >= 200 clean R laps). Self = "
              "mean correlation between a driver's own seasons; car = mean correlation with the teammate in the same "
              "season.", "",
              f"- **{len(d)} drivers with >= 2 seasons:** self − car {mc:+.3f} [{lc:+.3f}, {hc:+.3f}]; self beats car "
              f"for {int((d > 0).sum())} of {len(d)} (sign test p = {p_c:.3f}).",
              f"- Drivers who changed teams ({len(moved)}): self beats car for {int((moved > 0).sum())} of {len(moved)}.",
              "", "| driver | seasons | teams | self | car (teammate) | self − car |", "|---|---|---|---|---|---|"]
    for r in T.sort_values("self_minus_car", ascending=False).itertuples():
        lines.append(f"| {r.driver} | {r.seasons} | {r.teams} | {r.self:.2f} | {r.car:.2f} | {r.self_minus_car:+.2f} |")
    lines += ["", "## (a) per pair-season", "", "| pair-season | races | train laps/driver | forward | backward | "
              "odd→even | even→odd | drift |", "|---|---|---|---|---|---|---|---|"]
    for r in W.sort_values("drift").itertuples():
        lines.append(f"| {r.pair_season} | {r.races} | {r.train_laps_per_driver} | {r.forward:.3f} | {r.backward:.3f} | "
                     f"{r.odd_even:.3f} | {r.even_odd:.3f} | {r.drift:+.3f} |")
    lines += ["", "## (b) per pair", "", "| pair | train | test | k | accuracy | E28 same season | retention |",
              "|---|---|---|---|---|---|---|"]
    for r in Y.itertuples():
        lines.append(f"| {r.pair} | {r.train[:4]} | {r.test[:4]} | {r.k} | {r.acc:.3f} | {r.e28_same_season:.3f} | "
                     f"{r.retention:.3f}{' (2022)' if r.crosses_2022 else ''} |")
    path = out / "tables" / "E27.md"; path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[lines.index("## (a) Within a season"):lines.index("## (a) per pair-season")]))
    plot_e27(W, Y, T, mats)
    print(f"wrote {path}, F18-F20 ({time.time() - t0:.0f} s){' (quick: output discarded)' if args.quick else ''}")


if "E28" in args.exp:
    acc = budget_accuracy()
    print(f"measure 1: {len(acc)} eligible pair-seasons ({time.time() - t0:.0f} s)")
    dist = distances(draws)
    print(f"measure 2: {len(dist)} pair-seasons ({time.time() - t0:.0f} s)")
    bias = dist.dist - dist.dist_bc                   # = mean(D*) - D
    m1 = m1_accuracy()
    same = lambda y: y[y.index.isin(acc.index)]        # every slope uses measure 1's pair-seasons
    measures = [("1. fixed-budget accuracy (C1-LR)", acc), ("2. Mahalanobis distance", same(dist.dist)),
                ("2b. Mahalanobis distance, bias-corrected", same(dist.dist_bc))]
    if m1 is not None:
        measures.append(("3. M1 single-lap accuracy (E03)", same(m1)))
    tests = [(name, *slope_test(y, draws)) for name, y in measures]
    L = long.assign(acc=long.pair_season.map(acc), dist=long.pair_season.map(dist.dist),
                    m1=long.pair_season.map(m1) if m1 is not None else np.nan)

    lines = ["# E28: do long-term teammates converge?", "",
             f"{'Pilot subset' if args.subset else 'Full data'}{' (quick: fold 0 only)' if args.quick else ''}. "
             f"Pairs = the same two drivers in the same team for >= 2 seasons ({long.pair.nunique()} pairs, "
             f"{len(long)} pair-seasons).", "",
             f"- **Measure 1:** C1-LR on centred STYLE with the T1 folds, as in E01, but trained on {BUDGET} laps per "
             "driver per fold (`default_rng(0)`). R single-lap accuracy per pair-season from `evaluate.pair_table` "
             "(>= 20 test laps per driver). A pair-season-fold with fewer training laps is skipped.",
             "- **Measure 2:** the Mahalanobis distance between the two drivers' mean centred STYLE vectors on the "
             "pair-season's clean race laps, with the pooled within-driver covariance. 95% CI from "
             f"{draws} bootstrap draws of races. The distance is biased upward by the noise in the two means, "
             "more in a season with fewer races (the bootstrap's own estimate of the bias, mean(D*) - D, has a "
             f"median of {bias[dist.races >= 22].median():.2f} at 22-24 races and {bias[dist.races <= 9].median():.2f} "
             "at <= 9), and seasons got longer over the years, which by itself "
             "would look like convergence. **2b** is the bootstrap bias-corrected distance 2 D - mean(D*), as "
             "a check.",
             "- **Measure 3:** M1's R single-lap accuracy in E03's predictions" +
             (" (no retraining)." if m1 is not None else ": pending E03."),
             "- **Test:** per pair, the OLS slope of the measure against seasons together (1, 2, ...). Mean slope "
             f"with a 95% CI from {draws} bootstrap draws of pairs; a two-sided sign test of the slopes. "
             "Convergence predicts slopes below 0 for all three measures. Every slope uses the pair-seasons "
             "that have measure 1, so the two substitute pairings (HUL/STR, LAW/TSU: 1-5 races a season) have "
             "none.",
             "- **Caveat:** years together come with car changes and with experience (the 2022 regulations fall "
             "inside VER/PER and LEC/SAI), and one pair is not evidence: the sign test over pairs is.", "",
             "## The test", "",
             "| measure | pairs with a slope | mean slope per season together [95% CI] | slopes < 0 | sign-test p |",
             "|---|---|---|---|---|"]
    for name, b, t in tests:
        lines.append(f"| {name} | {t['n']} | {t['mean']:+.4f} [{t['lo']:+.4f}, {t['hi']:+.4f}] | {t['neg']} of "
                     f"{t['n']} | {t['p']:.3f} |")
    lines += ["", "## Per pair", "",
              "| pair | team | measure 1 by season | slope | measure 2 by season | slope |", "|---|---|---|---|---|---|"]
    for p, g in L.groupby("pair", sort=False):
        b1, b2 = tests[0][1].get(p, np.nan), tests[1][1].get(p, np.nan)
        lines.append(f"| {p.split()[0]} | {' / '.join(g.team.unique())} | {fmt_series(g, 'acc')} | "
                     f"{b1:+.3f} | {fmt_series(g, 'dist', 2)} | {b2:+.3f} |".replace("| +nan |", "| – |"))
    lines += ["", "## Measure 2 per pair-season", "",
              "| pair-season | seasons together | distance [95% CI] | bias-corrected | clean race laps A / B | races |",
              "|---|---|---|---|---|---|"]
    for r in L.itertuples():
        d = dist.loc[r.pair_season]
        lines.append(f"| {r.pair_season} | {r.together} | {d.dist:.2f} [{d.dist_lo:.2f}, {d.dist_hi:.2f}] | "
                     f"{d.dist_bc:.2f} | {int(d.laps_A)} / {int(d.laps_B)} | {int(d.races)} |")
    h = dist.dropna(subset=["half1", "half2"]); ch = h.half2 - h.half1
    lines += ["", "## Within a season (descriptive)", "",
              "Measure 2 on the first h races of the season against the last h (h = half the races, rounded "
              "down, so both halves are biased alike), for every pair-season with >= 4 races (all pairs, not only "
              "long ones).", "",
              "| pair-seasons | closer in the second half | median change | sign-test p |", "|---|---|---|---|",
              f"| {len(h)} | {int((ch < 0).sum())} | {ch.median():+.2f} | {sign_p(ch.to_numpy()):.3f} |",
              "", "## A new teammate (descriptive)", "",
              "The driver's separation from the old teammate in their last season together, against the new "
              "teammate in their first.", "",
              "| driver | old teammate | measure 1 | measure 2 | new teammate | measure 1 | measure 2 |",
              "|---|---|---|---|---|---|---|"]
    by = info.set_index(["A", "B", "year"]).pair_season
    for drv, old, y0, new, y1 in NEW_MATE:
        cells = []
        for mate, y in [(old, y0), (new, y1)]:
            k = by.get((min(drv, mate), max(drv, mate), y))
            a = acc.get(k, np.nan) if k else np.nan
            dd = dist.dist.get(k, np.nan) if k else np.nan
            cells += [f"{mate} {y}", "–" if pd.isna(a) else f"{a:.3f}", "–" if pd.isna(dd) else f"{dd:.2f}"]
        lines.append(f"| {drv} | " + " | ".join(cells) + " |")
    path = out / "tables" / "E28.md"; path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[lines.index("## The test"):lines.index("## Per pair")]))
    if long[long.n_seasons >= 3].pair.nunique():
        plot_f15(acc, tests[0][1], tests[0][2], out / "figures" / "F15.png")
    print(f"wrote {path} ({time.time() - t0:.0f} s){' (quick: output discarded)' if args.quick else ''}")
if "E27" in args.exp:
    e27()
