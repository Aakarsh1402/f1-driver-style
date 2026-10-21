"""P11: the added questions. E28 = do long-term teammates converge? (Q7, PLAN P11.1)

    python scripts/70_questions.py --exp E28 --subset pilot
    python scripts/70_questions.py --exp E28                 (full data)
    python scripts/70_questions.py --exp E28 --quick         (fold 0, 50 draws, output discarded)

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
ap.add_argument("--exp", nargs="+", choices=["E28"], required=True)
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
