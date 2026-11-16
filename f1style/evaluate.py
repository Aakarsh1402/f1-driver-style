"""The one evaluator every model goes through: scored laps, pair metrics, CIs, permutation test (PLAN §3.7, B6)."""
import hashlib
import json
import subprocess
import time

import numpy as np
import pandas as pd

from .lineups import graph_distance
from .paths import ROOT, results


def scored_laps(laps, folds, min_train=100, t2a=None, min_driver=200):
    """T1 scored set: clean R/Q test laps whose pair-season has >= 100 clean R+S training laps in that fold.

    t2a (P8.1, E16; splits/t2a.json): the T1 scored laps of its test seasons whose two drivers each have >= 200
    clean R+S laps in the fold's training circuits of its train seasons, and are linked in those seasons'
    teammate graph. The models never see the pairing's own season; the T1 models have, so on these same laps the
    two can be compared."""
    c = laps[laps.clean]; out = []
    if t2a:
        train_years = c.year.isin(t2a["train_seasons"])
        edges = [tuple(p.split("_")[2:4]) for p in c.loc[train_years, "pair_season"].dropna().unique()]
    for k, f in folds.items():
        n = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["train"])].pair_season.value_counts()
        te = c[c.fold_group.isin(f["test"]) & c.ses.isin(["R", "Q"]) & c.pair_season.isin(n.index[n >= min_train])]
        if t2a:
            nd = c[c.ses.isin(["R", "S"]) & c.fold_group.isin(f["train"]) & train_years].driver.value_counts()
            ok = {p for p in te.pair_season.unique() if int(p[:4]) in t2a["test_seasons"]
                  and min(nd.get(d, 0) for d in p.split("_")[2:4]) >= min_driver
                  and graph_distance(edges, *p.split("_")[2:4]) is not None}
            te = te[te.pair_season.isin(ok)]
        out.append(pd.DataFrame({"lap_uid": te.lap_uid.to_numpy(), "fold": int(k), "split": te.ses.to_numpy()}))
    return pd.concat(out, ignore_index=True)


def hit(x):                                           # a lap or pair is right if x > 0; a tie counts half
    return (x > 0) + 0.5 * (x == 0)


def pair_metrics(p):
    """Reference (slow) version. p: pair_season, team_session, fold_group, driver, key, s (A minus B)."""
    out = []
    for ps, g in p.groupby("pair_season"):
        isA = (g.driver == ps.split("_")[2]).to_numpy()
        a = g[isA].set_index(["team_session", "key"]).s; b = g[~isA].set_index(["team_session", "key"]).s
        j = a.to_frame("a").join(b.to_frame("b"), how="inner")
        out.append(dict(pair_season=ps, single=0.5 * (hit(g.s[isA]).mean() + hit(-g.s[~isA]).mean()),
                        pairs=hit(j.a - j.b).mean() if len(j) else np.nan, n=len(g), n_pairs=len(j)))
    return pd.DataFrame(out)


def _counts(p):
    """Per (fold_group, pair_season): laps and hits of A and B, same-lap pairs and pair hits."""
    isA = p.driver.to_numpy() == p.pair_season.str.split("_").str[2].to_numpy()
    p = p.assign(isA=isA, ok=hit(np.where(isA, p.s, -p.s)))
    g = p.groupby(["fold_group", "pair_season", "isA"]).ok.agg(["size", "sum"]).unstack("isA", fill_value=0)
    a = p[p.isA].set_index(["team_session", "key"]); b = p[~p.isA].set_index(["team_session", "key"])
    j = a[["fold_group", "pair_season", "s"]].join(b[["s"]].rename(columns={"s": "sb"}), how="inner")
    pr = j.assign(win=hit(j.s - j.sb)).groupby(["fold_group", "pair_season"]).win.agg(["size", "sum"])
    st = pd.DataFrame({"nA": g[("size", True)], "cA": g[("sum", True)], "nB": g[("size", False)], "cB": g[("sum", False)]})
    return st.join(pr.rename(columns={"size": "nP", "sum": "cP"})).fillna(0)


def _f1(nA, cA, nB, cB):
    """Two-class macro-F1 of each pair-season, A positive (T02). A missed A lap is a lap given to B and vice
    versa, so F1_A = 2cA / (2cA + (nA - cA) + (nB - cB)); unlike balanced accuracy it drops when a model sends
    most laps to one driver."""
    with np.errstate(invalid="ignore", divide="ignore"):
        wrong = (nA - cA) + (nB - cB)
        return 0.5 * (2 * cA / (2 * cA + wrong) + 2 * cB / (2 * cB + wrong))


def _macro(M):                                        # M: (..., n_pair_seasons, 6) summed counts
    with np.errstate(invalid="ignore", divide="ignore"):
        single = 0.5 * (M[..., 1] / M[..., 0] + M[..., 3] / M[..., 2]); pairs = M[..., 5] / M[..., 4]
    f1 = _f1(M[..., 0], M[..., 1], M[..., 2], M[..., 3])
    return np.nanmean(single, -1), np.nanmean(pairs, -1), np.nanmean(f1, -1)


def summarise(p, n_boot=1000, n_perm=1000, seed=0, min_laps=20):
    """Macro single-lap and same-lap-pair accuracy, and macro-F1 (T02), over eligible pair-seasons, with circuit
    bootstrap CIs and permutation p. F1 reuses the same draws and permutations, so adding it moves no other number."""
    rng = np.random.default_rng(seed)
    st = _counts(p); tot = st.groupby("pair_season").sum()
    keep = tot.index[(tot.nA >= min_laps) & (tot.nB >= min_laps)]
    st = st[st.index.get_level_values("pair_season").isin(keep)]
    grp = st.index.get_level_values("fold_group").unique()
    T = np.zeros((len(grp), len(keep), 6))
    T[grp.get_indexer(st.index.get_level_values("fold_group")), keep.get_indexer(st.index.get_level_values("pair_season"))] = \
        st[["nA", "cA", "nB", "cB", "nP", "cP"]].to_numpy()
    single, pairs, f1 = _macro(T.sum(0))
    W = rng.multinomial(len(grp), np.ones(len(grp)) / len(grp), size=n_boot)   # how often each circuit is drawn
    bs, bp, bf = _macro(np.einsum("bc,cpk->bpk", W, T))
    q = p[p.pair_season.isin(keep)].reset_index(drop=True)                      # permutation test
    ts = pd.factorize(q.team_session)[0]; code, names = pd.factorize(q.pair_season)
    isA = q.driver.to_numpy() == names.str.split("_").str[2].to_numpy()[code]
    sv = q.s.to_numpy(); pos, neg = hit(sv), hit(-sv)
    order = np.argsort(ts, kind="stable"); null = np.empty(n_perm); null_f1 = np.empty(n_perm)
    for k in range(n_perm):
        perm = np.lexsort((rng.random(len(q)), ts))  # positions grouped by team-session, shuffled within
        lab = np.empty(len(q), bool); lab[perm] = isA[order]                    # same label counts per team-session
        ok = np.where(lab, pos, neg)
        nA = np.bincount(code, lab, len(names)); cA = np.bincount(code, lab * ok, len(names))
        nB = np.bincount(code, ~lab, len(names)); cB = np.bincount(code, ~lab * ok, len(names))
        with np.errstate(invalid="ignore", divide="ignore"):
            null[k] = np.nanmean(0.5 * (cA / nA + cB / nB))
        null_f1[k] = np.nanmean(_f1(nA, cA, nB, cB))
    return dict(single=single, single_lo=np.percentile(bs, 2.5), single_hi=np.percentile(bs, 97.5),
                pairs=pairs, pairs_lo=np.nanpercentile(bp, 2.5), pairs_hi=np.nanpercentile(bp, 97.5),
                perm_p=(1 + np.sum(null >= single)) / (n_perm + 1), n_pair_seasons=len(keep),
                n_laps=int(T[..., [0, 2]].sum()), n_pairs=int(T[..., 4].sum()),
                f1=f1, f1_lo=np.nanpercentile(bf, 2.5), f1_hi=np.nanpercentile(bf, 97.5),
                f1_perm_p=(1 + np.sum(null_f1 >= f1)) / (n_perm + 1))


def paired_diff(pa, pb, n_boot=1000, seed=0, min_a=20, min_b=20):
    """T09: a minus b in macro single-lap accuracy, same-lap pairs and macro-F1, with a circuit-bootstrap CI that
    draws the same circuits for both, so the CI is for the difference. pa and pb are summarise's input (join_laps
    plus key). They may hold different laps (Q9 compares wet laps with dry laps); only the pair-seasons eligible in
    both count (min_a, min_b laps per driver)."""
    sa, sb = _counts(pa), _counts(pb)
    ta, tb = sa.groupby("pair_season").sum(), sb.groupby("pair_season").sum()
    keep = ta.index[(ta.nA >= min_a) & (ta.nB >= min_a)].intersection(tb.index[(tb.nA >= min_b) & (tb.nB >= min_b)])
    sa = sa[sa.index.get_level_values("pair_season").isin(keep)]; sb = sb[sb.index.get_level_values("pair_season").isin(keep)]
    grp = sa.index.get_level_values("fold_group").union(sb.index.get_level_values("fold_group")).unique()
    def table(st):
        T = np.zeros((len(grp), len(keep), 6))
        T[grp.get_indexer(st.index.get_level_values("fold_group")), keep.get_indexer(st.index.get_level_values("pair_season"))] = \
            st[["nA", "cA", "nB", "cB", "nP", "cP"]].to_numpy()
        return T
    Ta, Tb = table(sa), table(sb)
    W = np.random.default_rng(seed).multinomial(len(grp), np.ones(len(grp)) / len(grp), size=n_boot)
    a, b = _macro(Ta.sum(0)), _macro(Tb.sum(0))
    ba, bb = _macro(np.einsum("bc,cpk->bpk", W, Ta)), _macro(np.einsum("bc,cpk->bpk", W, Tb))
    out = dict(n_pair_seasons=len(keep), n_circuits=len(grp))
    for i, m in enumerate(["single", "pairs", "f1"]):
        d = ba[i] - bb[i]
        out |= {f"{m}_a": a[i], f"{m}_b": b[i], f"{m}_diff": a[i] - b[i],
                f"{m}_lo": np.nanpercentile(d, 2.5) if len(keep) else np.nan,
                f"{m}_hi": np.nanpercentile(d, 97.5) if len(keep) else np.nan}
    return out


def block_accuracy(p, n, n_boot=1000, seed=0, min_laps=20):
    """T34: single-lap accuracy when n laps vote as one. Within each (team-session, driver) the scored laps are put
    in order of `key` and cut into consecutive blocks of n; a block's score is the mean of its laps' s, and it is
    right or wrong as one lap is. A last block with fewer than n laps is dropped.

    The pair-seasons are summarise's (>= min_laps laps per driver, counted in laps, so the set is the same for
    every n); one with no complete block for a driver has no accuracy at that n and is left out of the macro mean.
    The bootstrap draws circuits with summarise's own weights, so n = 1 returns summarise's single, lo and hi."""
    st = _counts(p); tot = st.groupby("pair_season").sum()
    keep = tot.index[(tot.nA >= min_laps) & (tot.nB >= min_laps)]
    grp = st[st.index.get_level_values("pair_season").isin(keep)].index.get_level_values("fold_group").unique()
    q = p[p.pair_season.isin(keep)].sort_values(["team_session", "driver", "key"])
    q = q.assign(block=q.groupby(["team_session", "driver"]).cumcount() // n)
    b = q.groupby(["pair_season", "team_session", "fold_group", "driver", "block"]).s.agg(["mean", "size"]).reset_index()
    b = b[b["size"] == n].rename(columns={"mean": "s", "block": "key"})
    sb = _counts(b)
    T = np.zeros((len(grp), len(keep), 6))
    T[grp.get_indexer(sb.index.get_level_values("fold_group")), keep.get_indexer(sb.index.get_level_values("pair_season"))] = \
        sb[["nA", "cA", "nB", "cB", "nP", "cP"]].to_numpy()
    W = np.random.default_rng(seed).multinomial(len(grp), np.ones(len(grp)) / len(grp), size=n_boot)
    tot = T.sum(0); bs = _macro(np.einsum("bc,cpk->bpk", W, T))[0]
    return dict(n=n, single=_macro(tot)[0], single_lo=np.nanpercentile(bs, 2.5), single_hi=np.nanpercentile(bs, 97.5),
                n_pair_seasons=int(((tot[:, 0] > 0) & (tot[:, 2] > 0)).sum()), n_blocks=int(tot[:, [0, 2]].sum()))


def join_laps(pred, laps):
    """What summarise needs: the prediction joined to the lap table, key = lap for R/S and push_k for Q."""
    p = pred.merge(laps[["lap_uid", "pair_season", "team_session", "fold_group", "driver", "ses", "lap", "push_k",
                         "clean_air"]], on="lap_uid")
    p["key"] = np.where(p.ses == "Q", p.push_k, p.lap)
    return p


def pair_table(p, min_laps=20):
    """Per pair-season accuracies (the rows behind the macro means), for per-pairing tables such as Q3."""
    t = _counts(p).groupby("pair_season").sum()
    with np.errstate(invalid="ignore", divide="ignore"):
        t["single"] = 0.5 * (t.cA / t.nA + t.cB / t.nB); t["pairs"] = t.cP / t.nP
    t["f1"] = _f1(t.nA, t.cA, t.nB, t.cB)
    t["eligible"] = (t.nA >= min_laps) & (t.nB >= min_laps)
    return t.reset_index()[["pair_season", "single", "pairs", "f1", "nA", "nB", "nP", "eligible"]]


def git_commit():
    """HEAD, plus "-dirty" when f1style/ or scripts/ have uncommitted or new files: the numbers then come from code
    that HEAD doesn't contain."""
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return git("rev-parse", "HEAD") + ("-dirty" if git("status", "--porcelain", "--", "f1style", "scripts") else "")


def preds_hash(root, exp_id):
    """One SHA-1 over an experiment's prediction files, names and bytes. It changes when a file is added, removed or
    rewritten, and not when a clone or a copy gives the files new dates."""
    h = hashlib.sha1()
    for f in sorted((root / "preds").glob(f"{exp_id}__*.csv.gz")):
        h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()


def _record_hash(root, exp_id):
    """summary_inputs.json: which prediction files each experiment's summary.csv rows were computed from."""
    f = root / "summary_inputs.json"
    done = json.loads(f.read_text()) if f.exists() else {}
    done[exp_id] = preds_hash(root, exp_id)
    f.write_text(json.dumps(dict(sorted(done.items())), indent=1) + "\n")


def write_preds(df, exp_id, model, variant, fold, seed, subset=None, out=None):
    """One prediction file per (exp, model, variant, fold, seed) (D3). df needs lap_uid, s and split."""
    d = (out or results(subset)) / "preds"; d.mkdir(parents=True, exist_ok=True)
    f = d / f"{exp_id}__{model}__{variant}__f{fold}__s{seed}.csv.gz"
    df = df.assign(exp_id=exp_id, model=model, variant=variant, fold=int(fold), seed=int(seed))
    cols = ["lap_uid", "s", "exp_id", "model", "variant", "fold", "seed", "split"]
    df[cols + [c for c in df.columns if c.startswith("logit_")]].to_csv(f, index=False)
    return f


def _any_eligible(q, min_laps=20):
    if len(q) == 0:
        return False
    t = _counts(q).groupby("pair_season").sum()
    return bool(((t.nA >= min_laps) & (t.nB >= min_laps)).any())


def summarise_exp(exp_id, laps, scored, subset=None, out=None, n_boot=1000, n_perm=1000):
    """Summarise every prediction file of one experiment into summary.csv (D4), one row per metric.

    Groups by (model, variant, seed); keeps the scored laps only, and a scored lap a model didn't score is
    an error (every model is evaluated on the same set). Splits: R, Q and R_clean_air (derived from R)."""
    root = out or results(subset)
    files = sorted((root / "preds").glob(f"{exp_id}__*.csv.gz"))
    if not files:
        raise FileNotFoundError(f"no prediction files for {exp_id} in {root / 'preds'}")
    P = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    want = set(scored.lap_uid)
    rows, commit, date = [], git_commit(), time.strftime("%Y-%m-%d %H:%M:%S")
    for (model, variant, seed), g in P.groupby(["model", "variant", "seed"]):
        g = g[g.lap_uid.isin(want)]
        missing = want - set(g.lap_uid)
        if missing:
            raise ValueError(f"{exp_id} {model}/{variant}/s{seed} misses {len(missing)} scored laps, e.g. "
                             f"{sorted(missing)[:3]}")
        if g.lap_uid.duplicated().any():
            raise ValueError(f"{exp_id} {model}/{variant}/s{seed} scores some laps twice")
        e = join_laps(g[["lap_uid", "s"]], laps)
        for split, q in [("R", e[e.ses == "R"]), ("Q", e[e.ses == "Q"]), ("R_clean_air", e[(e.ses == "R") & e.clean_air])]:
            if not _any_eligible(q):                  # e.g. Q laps of a single fold; summarise needs >= 1
                r = dict.fromkeys(["single", "single_lo", "single_hi", "pairs", "pairs_lo", "pairs_hi", "perm_p",
                                   "f1", "f1_lo", "f1_hi", "f1_perm_p"], np.nan) | dict(n_pair_seasons=0, n_laps=0, n_pairs=0)
            else:
                r = summarise(q, n_boot=n_boot, n_perm=n_perm)
            base = dict(exp_id=exp_id, model=model, variant=variant, seed=seed, split=split, perm_p=r["perm_p"],
                        n_pair_seasons=r["n_pair_seasons"], n_laps=r["n_laps"], n_pairs=r["n_pairs"],
                        git_commit=commit, date=date)
            rows.append(dict(base, metric="single", value=r["single"], ci_lo=r["single_lo"], ci_hi=r["single_hi"]))
            rows.append(dict(base, metric="pairs", value=r["pairs"], ci_lo=r["pairs_lo"], ci_hi=r["pairs_hi"]))
            rows.append(dict(base, metric="f1", value=r["f1"], ci_lo=r["f1_lo"], ci_hi=r["f1_hi"], perm_p=r["f1_perm_p"]))
    new = pd.DataFrame(rows)[["exp_id", "model", "variant", "seed", "split", "metric", "value", "ci_lo", "ci_hi",
                              "perm_p", "n_pair_seasons", "n_laps", "n_pairs", "git_commit", "date"]]
    _save_rows(root / "summary.csv", new)
    _record_hash(root, exp_id)
    return new


def copy_split(exp_id, sources, split, subset=None, out=None):
    """E05/E06: already-summarised experiments' rows for one split, filed again under exp_id (no retraining)."""
    f = (out or results(subset)) / "summary.csv"
    s = pd.read_csv(f)
    new = s[s.exp_id.isin(sources) & (s.split == split)].assign(exp_id=exp_id)
    if not len(new):
        raise ValueError(f"{exp_id}: no {split} rows of {sources} in {f}; summarise them first")
    _save_rows(f, new)
    return new


def summary_row(S, exp, model, variant, split, metric="single", seed=0):
    """One row of summary.csv, or None if it isn't there yet. variant=None means the experiment's only variant
    (for rows whose variant name isn't fixed yet)."""
    t = S[(S.exp_id == exp) & (S.model == model) & (S.split == split) & (S.metric == metric) & (S.seed == seed)]
    if variant is not None:
        t = t[t.variant == variant]
    elif t.variant.nunique() > 1:
        raise ValueError(f"{exp} {model} has variants {sorted(t.variant.unique())}: name one")
    return t.iloc[0] if len(t) and pd.notna(t.iloc[0].value) else None


def report_row(S, exp, model, variant, split, metric="single"):
    """The number we report. With one seed in summary.csv, that seed's row. With several (deep models, PLAN §3.10),
    a row whose value is the mean over the seeds, with sd (ddof 1) and n_seeds added; its ci_lo/ci_hi are the seeds'
    circuit-bootstrap bounds averaged and perm_p is the largest. None if no seed has the row."""
    t = S[(S.exp_id == exp) & (S.model == model) & (S.split == split) & (S.metric == metric)]
    rows = [r for s in sorted(t.seed.unique()) if (r := summary_row(S, exp, model, variant, split, metric, s)) is not None]
    if not rows:
        return None
    r = rows[0].copy(); r["n_seeds"] = len(rows); r["sd"] = np.nan
    if len(rows) > 1:
        T = pd.DataFrame(rows)
        r[["value", "ci_lo", "ci_hi"]] = T[["value", "ci_lo", "ci_hi"]].mean().to_numpy()
        r["sd"] = T.value.std(ddof=1); r["perm_p"] = T.perm_p.max(); r["seed"] = "mean"
    return r


def _save_rows(f, new):
    if f.exists():                                    # a rerun replaces its own rows, nothing else
        old = pd.read_csv(f)
        key = ["exp_id", "model", "variant", "seed", "split", "metric"]
        old = old[~old.set_index(key).index.isin(new.set_index(key).index)]
        new = pd.concat([old, new], ignore_index=True)
    new.to_csv(f, index=False)


NWAY = {"E10"}                                       # N-way experiments (T4): scored by summarise_nway, not summarise_exp


def _nway_laps(p, laps):
    """Per lap of an N-way prediction: the true driver's rank among the season's drivers, the prediction, whether it
    is wrong and goes to the teammate, and the chance of that, 1/(n_season_drivers - 1). A driver whose logit column
    is missing or NaN (absent from that fold's training) can't be predicted."""
    drivers = np.array([c[len("logit_"):] for c in p.columns if c.startswith("logit_")])
    q = p.merge(laps[["lap_uid", "driver", "year", "team_session", "pair_season", "fold_group"]], on="lap_uid")
    L = q[[f"logit_{d}" for d in drivers]].to_numpy(float)
    season = laps.groupby("year").driver.unique(); years = q.year.to_numpy()
    allowed = np.zeros(L.shape, bool)
    for y in np.unique(years):
        allowed[years == y] = np.isin(drivers, season[y])
    L[~allowed | np.isnan(L)] = -np.inf
    true = q.driver.map({d: i for i, d in enumerate(drivers)}).to_numpy()
    rank = (L > L[np.arange(len(q)), true][:, None]).sum(1)
    pred = drivers[L.argmax(1)]
    mates = laps.drop_duplicates(["team_session", "driver"]).groupby("team_session").driver.agg(set)
    wrong = pred != q.driver.to_numpy()
    to_mate = np.array([pr in mates[ts] for pr, ts in zip(pred, q.team_session)])
    return q.assign(rank_true=rank, pred=pred, wrong=wrong, to_mate=wrong & to_mate, chance=1 / (allowed.sum(1) - 1))


def nway_metrics(p, laps):
    """N-way driver identification (T4). p: lap_uid plus one logit_<DRV> column per driver.

    Candidates are the drivers with laps in the lap's season. Returns top-1, top-3, the share of errors that
    go to the teammate and its chance level 1/(n_season_drivers - 1), and the confusion matrix."""
    q = _nway_laps(p, laps); w = q[q.wrong]
    return dict(top1=float((q.rank_true == 0).mean()), top3=float((q.rank_true < 3).mean()),
                teammate_share=float(w.to_mate.mean()) if len(w) else np.nan,
                chance_share=float(w.chance.mean()) if len(w) else np.nan,
                n=len(q)), pd.crosstab(q.driver, q.pred.rename("predicted"))


def summarise_nway(exp_id, laps, scored, subset=None, out=None, n_boot=1000, seed=0, min_laps=20):
    """Summarise an N-way experiment (T4) into summary.csv: top1, top3, teammate_share and chance_share per (model,
    variant, seed), with circuit-bootstrap CIs as in summarise. Every scored R lap must be predicted; the metrics use
    those of pair-seasons with >= 20 laps per driver, the same laps as summarise's R rows.
    The prediction files carry logit_<DRV> columns; their s isn't used."""
    root = out or results(subset)
    files = sorted((root / "preds").glob(f"{exp_id}__*.csv.gz"))
    if not files:
        raise FileNotFoundError(f"no prediction files for {exp_id} in {root / 'preds'}")
    P = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    want = set(scored.lap_uid[scored.split == "R"])
    rng = np.random.default_rng(seed)
    rows, commit, date = [], git_commit(), time.strftime("%Y-%m-%d %H:%M:%S")
    for (model, variant, s), g in P.groupby(["model", "variant", "seed"]):
        g = g[g.lap_uid.isin(want)]
        missing = want - set(g.lap_uid)
        if missing:
            raise ValueError(f"{exp_id} {model}/{variant}/s{s} misses {len(missing)} scored R laps, e.g. "
                             f"{sorted(missing)[:3]}")
        if g.lap_uid.duplicated().any():
            raise ValueError(f"{exp_id} {model}/{variant}/s{s} scores some laps twice")
        q = _nway_laps(g, laps)
        n = pd.crosstab(q.pair_season, q.driver.to_numpy() == q.pair_season.str.split("_").str[2].to_numpy())
        q = q[q.pair_season.isin(n.index[(n.get(True, 0) >= min_laps) & (n.get(False, 0) >= min_laps)])]
        grp, gi = np.unique(q.fold_group, return_inverse=True)
        C = np.zeros((len(grp), 6))                   # per circuit: laps, top-1, top-3, wrong, to the mate, chance
        np.add.at(C, gi, np.column_stack([np.ones(len(q)), q.rank_true == 0, q.rank_true < 3, q.wrong, q.to_mate,
                                          np.where(q.wrong, q.chance, 0.0)]))
        W = rng.multinomial(len(grp), np.ones(len(grp)) / len(grp), size=n_boot)
        B = np.vstack([C.sum(0), W @ C])              # row 0: the data; then the bootstrap draws
        with np.errstate(invalid="ignore", divide="ignore"):
            M = dict(top1=B[:, 1] / B[:, 0], top3=B[:, 2] / B[:, 0], teammate_share=B[:, 4] / B[:, 3],
                     chance_share=B[:, 5] / B[:, 3])
        for metric, v in M.items():
            rows.append(dict(exp_id=exp_id, model=model, variant=variant, seed=s, split="R", metric=metric,
                             value=v[0], ci_lo=np.nanpercentile(v[1:], 2.5), ci_hi=np.nanpercentile(v[1:], 97.5),
                             perm_p=np.nan, n_pair_seasons=q.pair_season.nunique(), n_laps=len(q), n_pairs=0,
                             git_commit=commit, date=date))
    new = pd.DataFrame(rows)
    _save_rows(root / "summary.csv", new)
    _record_hash(root, exp_id)
    return new


TEAM = {"E10b"}                                      # team identification (P5.5 step 2): scored by summarise_team


def summarise_team(exp_id, laps, scored, subset=None, out=None, n_boot=1000, seed=0, min_laps=20):
    """Summarise a team-ID experiment (P5.5 step 2, E10b) into summary.csv: top1 and top3 among the lineages with laps
    in the lap's season, and chance_top1 = the mean of 1 / (that season's lineages), on the same race laps as
    summarise's R rows, with circuit-bootstrap CIs. The prediction files carry logit_<LINEAGE> columns; s isn't used.
    A team model has nothing to say about which teammate drove, so this is the car-confound side of T4."""
    root = out or results(subset)
    files = sorted((root / "preds").glob(f"{exp_id}__*.csv.gz"))
    if not files:
        raise FileNotFoundError(f"no prediction files for {exp_id} in {root / 'preds'}")
    P = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    want = set(scored.lap_uid[scored.split == "R"])
    rng = np.random.default_rng(seed); season = laps.groupby("year").lineage.unique()
    rows, commit, date = [], git_commit(), time.strftime("%Y-%m-%d %H:%M:%S")
    for (model, variant, s), g in P.groupby(["model", "variant", "seed"]):
        g = g[g.lap_uid.isin(want)]
        if want - set(g.lap_uid) or g.lap_uid.duplicated().any():
            raise ValueError(f"{exp_id} {model}/{variant}/s{s}: scored R laps missing or scored twice")
        cols = [c for c in g.columns if c.startswith("logit_")]; teams = np.array([c[len("logit_"):] for c in cols])
        q = g.merge(laps[["lap_uid", "lineage", "year", "driver", "pair_season", "fold_group"]], on="lap_uid")
        n = pd.crosstab(q.pair_season, q.driver.to_numpy() == q.pair_season.str.split("_").str[2].to_numpy())
        q = q[q.pair_season.isin(n.index[(n.get(True, 0) >= min_laps) & (n.get(False, 0) >= min_laps)])]
        L = q[cols].to_numpy(float); years = q.year.to_numpy(); allowed = np.zeros(L.shape, bool)
        for y in np.unique(years):
            allowed[years == y] = np.isin(teams, season[y])
        L[~allowed | np.isnan(L)] = -np.inf
        true = q.lineage.map({t: i for i, t in enumerate(teams)}).to_numpy()
        rank = (L > L[np.arange(len(q)), true][:, None]).sum(1)
        grp, gi = np.unique(q.fold_group, return_inverse=True)
        C = np.zeros((len(grp), 4))                   # per circuit: laps, top-1, top-3, chance
        np.add.at(C, gi, np.column_stack([np.ones(len(q)), rank == 0, rank < 3, 1 / allowed.sum(1)]))
        W = rng.multinomial(len(grp), np.ones(len(grp)) / len(grp), size=n_boot)
        B = np.vstack([C.sum(0), W @ C])
        for j, metric in [(1, "top1"), (2, "top3"), (3, "chance_top1")]:
            v = B[:, j] / B[:, 0]
            rows.append(dict(exp_id=exp_id, model=model, variant=variant, seed=s, split="R", metric=metric, value=v[0],
                             ci_lo=np.nanpercentile(v[1:], 2.5), ci_hi=np.nanpercentile(v[1:], 97.5), perm_p=np.nan,
                             n_pair_seasons=q.pair_season.nunique(), n_laps=len(q), n_pairs=0, git_commit=commit,
                             date=date))
    new = pd.DataFrame(rows)
    _save_rows(root / "summary.csv", new)
    _record_hash(root, exp_id)
    return new


def _unit(Z):
    return Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-12)


def retrieval_metrics(Z_train, y_train, Z_test, y_test, ses_test, k=10, n_query=5000, seed=0, chunk=500):
    """Embedding metrics (M5), cosine similarity throughout.

    knn10: label of each test lap = majority driver among its k nearest training laps.
    map: mean average precision of 5,000 test queries (seed 0) against the test laps of other sessions,
    where a lap of the same driver is a positive."""
    Ztr, Zte = _unit(np.asarray(Z_train, np.float32)), _unit(np.asarray(Z_test, np.float32))
    y_train, y_test, ses_test = map(np.asarray, (y_train, y_test, ses_test))
    hits = []
    for i in range(0, len(Zte), chunk):
        nn = np.argpartition(-(Zte[i:i + chunk] @ Ztr.T), k, axis=1)[:, :k]
        for row, y in zip(y_train[nn], y_test[i:i + chunk]):
            vals, cnt = np.unique(row, return_counts=True)
            hits.append(vals[cnt.argmax()] == y)
    qi = np.sort(np.random.default_rng(seed).choice(len(Zte), min(n_query, len(Zte)), replace=False))
    ap = []
    for i in range(0, len(qi), chunk):
        S = Zte[qi[i:i + chunk]] @ Zte.T
        for r, q in enumerate(qi[i:i + chunk]):
            g = ses_test != ses_test[q]                 # gallery: laps from other sessions
            rel = (y_test[g] == y_test[q])[np.argsort(-S[r, g], kind="stable")]
            if rel.any():
                ap.append(np.mean(np.cumsum(rel)[rel] / (np.flatnonzero(rel) + 1)))
    return dict(knn10=float(np.mean(hits)), map=float(np.mean(ap)), n_test=len(Zte), n_query=len(ap))
