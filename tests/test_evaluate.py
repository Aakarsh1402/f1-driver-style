"""Checks for f1style/evaluate.py (PLAN P3.1), on the pilot lap table with synthetic scores.

    python scripts/02_build_dataset.py --subset pilot      (once)
    python tests/test_evaluate.py
"""
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.paths import proc                                                # noqa: E402

laps = lp.load_laps(proc("pilot"))
folds = splits.load_split("t1_folds.json")
t0 = time.time(); sc = ev.scored_laps(laps, folds)
print(f"scored set: {len(sc)} laps ({time.time() - t0:.1f} s), by split {sc.split.value_counts().to_dict()}")
assert len(sc) == 44967 and sc.lap_uid.is_unique                                # Appendix G3

# 0b (P8.1, E16): the T2a scored set is T1's, cut to 2024-25 pair-seasons whose drivers both have >= 200 training
# laps in 2018-23 and are linked in that teammate graph; ANT is a 2025 rookie, so MER ANT-RUS can't be scored
t2a = splits.load_split("t2a.json"); s2 = ev.scored_laps(laps, folds, t2a=t2a)
j = s2.merge(laps[["lap_uid", "year", "pair_season"]], on="lap_uid")
assert set(s2.lap_uid) <= set(sc.lap_uid) and j.year.isin(t2a["test_seasons"]).all()
assert "2025_MER_ANT_RUS" not in set(j.pair_season) and len(s2) == 18501
print(f"T2a scored set: {len(s2)} laps, {j.pair_season.nunique()} pair-seasons, all inside T1's")


def is_a(q):
    return q.driver.to_numpy() == q.pair_season.str.split("_").str[2].to_numpy()


def eligible_ref(q):
    """The slow reference, restricted to pair-seasons with >= 20 laps of each driver (as summarise does)."""
    ref = ev.pair_metrics(q).set_index("pair_season")
    cnt = q.groupby(["pair_season", is_a(q)]).size().unstack()
    return ref.loc[cnt.index[(cnt[True] >= 20) & (cnt[False] >= 20)]]


# 1-5: the four synthetic score sets of the plan, each against the reference to 1e-9
base = ev.join_laps(sc[sc.split == "R"][["lap_uid"]].assign(s=0.0), laps)
A = is_a(base); rng = np.random.default_rng(1)
cases = [("perfect", np.where(A, 1.0, -1.0)), ("flipped", np.where(A, -1.0, 1.0)), ("random", rng.normal(size=len(base))),
         ("ties30", np.where(rng.random(len(base)) < 0.3, 0.0, np.where(A, 1.0, -1.0)))]
res = {}
for name, s in cases:
    q = base.assign(s=s); t0 = time.time(); r = ev.summarise(q); dt = time.time() - t0
    ref = eligible_ref(q)
    assert abs(r["single"] - ref.single.mean()) < 1e-9 and abs(r["pairs"] - ref.pairs.mean()) < 1e-9, name
    assert dt <= 30, f"{name}: summarise took {dt:.1f} s on {len(q)} laps"
    res[name] = r
    print(f"{name:8s} single {r['single']:.4f} [{r['single_lo']:.4f}, {r['single_hi']:.4f}] pairs {r['pairs']:.4f} "
          f"p {r['perm_p']:.4f} | {r['n_laps']} laps, {r['n_pair_seasons']} pair-seasons | {dt:.1f} s, = reference")
assert res["perfect"]["single"] == 1 and res["perfect"]["pairs"] == 1
assert res["flipped"]["single"] == 0 and res["flipped"]["pairs"] == 0
assert abs(res["random"]["single"] - 0.5) < 0.02 and res["random"]["perm_p"] > 0.05
assert abs(res["ties30"]["single"] - 0.85) < 0.01
assert res["perfect"]["perm_p"] == 1 / 1001                                     # the floor, "p <= 0.001"
assert res["perfect"]["n_laps"] == 43313 and res["perfect"]["n_pair_seasons"] == 34   # Appendix G3
q = ev.join_laps(sc[sc.split == "Q"][["lap_uid"]].assign(s=0.0), laps)
r = ev.summarise(q.assign(s=np.where(is_a(q), 1.0, -1.0)), n_boot=10, n_perm=10)
assert r["n_laps"] == 1520 and r["n_pair_seasons"] == 10, r                     # Appendix G3

# 5b (T02): macro-F1, A positive, per pair-season then the macro mean over the eligible ones
from sklearn.metrics import f1_score                                          # noqa: E402
assert res["perfect"]["f1"] == 1 and res["flipped"]["f1"] == 0
q = base.assign(s=cases[2][1]); keep = set(eligible_ref(q).index)         # "random": no ties, so sklearn applies
ref = np.mean([f1_score(is_a(g), g.s > 0, average="macro") for ps, g in q.groupby("pair_season") if ps in keep])
assert abs(res["random"]["f1"] - ref) < 1e-9, (res["random"]["f1"], ref)
q = base.assign(s=1.0); t = ev.pair_table(q)                                     # every lap sent to A
t = t[t.eligible]; assert np.allclose(t.f1, 0.5 * 2 * t.nA / (2 * t.nA + t.nB)), "all-A: F1_A = 2nA/(2nA+nB), F1_B = 0"
assert abs(ev.summarise(q, n_boot=10, n_perm=10)["f1"] - t.f1.mean()) < 1e-12
assert abs(ev._f1(10, 8, 10, 6) - 0.5 * (16 / 22 + 12 / 18)) < 1e-12            # by hand: 2 A and 4 B laps wrong
assert abs(ev._f1(2, 1, 2, 2) - 0.5 * (2 / 3 + 4 / 5)) < 1e-12                  # ties: A's 2 laps tied = 1 hit
assert 0 < res["ties30"]["f1"] < 1 and abs(res["ties30"]["f1"] - res["ties30"]["single"]) < 0.01
print(f"macro-F1: perfect 1, flipped 0, random {res['random']['f1']:.4f} = sklearn, all-A per pair-season "
      f"= nA/(2nA+nB), hand cases and ties exact")

# 5c (T34): blocks of n consecutive laps voting as one lap
q = base.assign(s=cases[2][1]); r1 = ev.block_accuracy(q, 1); r = res["random"]
assert abs(r1["single"] - r["single"]) < 1e-12 and abs(r1["single_lo"] - r["single_lo"]) < 1e-12 \
    and abs(r1["single_hi"] - r["single_hi"]) < 1e-12, "n = 1 must be summarise's single and its interval"
assert r1["n_blocks"] == r["n_laps"] and r1["n_pair_seasons"] == r["n_pair_seasons"]
r5 = ev.block_accuracy(q, 5, n_boot=20)                                        # the same thing, done slowly
keep = eligible_ref(q).index; ref = {}
for (ps, ts, d), g in q[q.pair_season.isin(keep)].sort_values("key").groupby(["pair_season", "team_session", "driver"]):
    m = g.s.to_numpy()[:len(g) // 5 * 5].reshape(-1, 5).mean(1)
    ref.setdefault((ps, d == ps.split("_")[2]), []).extend(ev.hit(m if d == ps.split("_")[2] else -m))
per = [0.5 * (np.mean(ref[(ps, True)]) + np.mean(ref[(ps, False)])) for ps in keep if (ps, True) in ref and (ps, False) in ref]
assert abs(r5["single"] - np.mean(per)) < 1e-12 and r5["n_blocks"] == sum(len(v) for v in ref.values())
sig = base.assign(s=np.where(A, 1.0, -1.0) * 0.3 + rng.normal(size=len(base)))   # weak signal, independent noise
acc = [ev.block_accuracy(sig, n, n_boot=20)["single"] for n in (1, 5, 20)]
assert acc[0] < acc[1] < acc[2] and acc[2] > 0.85, acc                          # independent errors average away
assert ev.block_accuracy(base.assign(s=np.where(A, -1.0, 1.0)), 10, n_boot=20)["single"] == 0   # a constant error doesn't
print(f"block accuracy: n = 1 is summarise's row, n = 5 = the slow reference; independent noise {acc[0]:.3f} -> "
      f"{acc[1]:.3f} -> {acc[2]:.3f} at n = 1, 5, 20")

# 6: a lap whose teammate has no lap with the same key is left out of the pairs, not paired with anything
q = base.assign(s=np.where(A, 1.0, -1.0))
q = q[A | (np.random.default_rng(2).random(len(q)) > 0.3)]                     # drop ~30% of B's laps
r = ev.summarise(q, n_boot=10, n_perm=10); ref = eligible_ref(q)
assert r["n_pairs"] == ref.n_pairs.sum() < res["perfect"]["n_pairs"] and r["pairs"] == 1, (r, ref.n_pairs.sum())
print(f"pairs without a partner skipped: {res['perfect']['n_pairs']} -> {r['n_pairs']} pairs")

# 7: prediction files round trip, and a model that misses a scored lap is an error
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for k in range(5):
        f = ev.join_laps(sc[sc.fold == k][["lap_uid", "split"]].assign(s=0.0), laps)
        good = np.where(is_a(f), 1.0, -1.0)
        ev.write_preds(f.assign(s=good), "TEST", "good", "x", k, 0, out=tmp)
        ev.write_preds(f.assign(s=-good), "TEST", "bad", "x", k, 0, out=tmp)
    out = ev.summarise_exp("TEST", laps, sc, out=tmp, n_boot=20, n_perm=20).set_index(["model", "split", "metric"])
    assert out.loc[("good", "R", "single"), "value"] == 1 and out.loc[("bad", "R", "single"), "value"] == 0
    assert out.loc[("good", "R_clean_air", "single"), "n_laps"] < out.loc[("good", "R", "single"), "n_laps"]
    ev.summarise_exp("TEST", laps, sc, out=tmp, n_boot=20, n_perm=20)           # a rerun replaces its rows
    assert len(pd.read_csv(tmp / "summary.csv")) == 2 * 3 * 3                 # models x splits x (single, pairs, f1)
    # 7b: summary_inputs.json records what was summarised; copying files (a clone) keeps the hash, rewriting changes it
    import json, shutil, os
    h = ev.preds_hash(tmp, "TEST"); assert json.loads((tmp / "summary_inputs.json").read_text())["TEST"] == h
    clone = tmp / "clone"; shutil.copytree(tmp / "preds", clone / "preds")
    for x in (clone / "preds").iterdir():
        os.utime(x, (0, 0))                                                    # a clone's files get other dates
    assert ev.preds_hash(clone, "TEST") == h
    ev.write_preds(f.assign(s=good), "TEST", "good", "x", 4, 0, out=tmp)        # the same scores, rewritten
    assert ev.preds_hash(tmp, "TEST") != h
    print("prediction hash: same after a copy with new dates, different after a rewrite")
    (tmp / "preds" / "TEST__bad__x__f4__s0.csv.gz").unlink()
    try:
        ev.summarise_exp("TEST", laps, sc, out=tmp, n_boot=20, n_perm=20)
        raise AssertionError("a model with missing scored laps must raise")
    except ValueError as e:
        print("missing laps raise:", str(e)[:70], "...")

# 7c: the commit stamp is HEAD, marked -dirty when f1style/ or scripts/ differ from it
c = ev.git_commit(); assert len(c.split("-")[0]) == 40 and c.split("-", 1)[1:] in ([], ["dirty"]), c
print("commit stamp:", c[:12] + ("... -dirty" if c.endswith("-dirty") else "..."))

# 8: N-way metrics on synthetic logits
drivers = sorted(laps.driver.unique())
q = laps[laps.lap_uid.isin(sc.lap_uid)].sample(3000, random_state=0)
onehot = (q.driver.to_numpy()[:, None] == np.array(drivers)[None]).astype(float)
P = q[["lap_uid"]].assign(**{f"logit_{d}": onehot[:, i] for i, d in enumerate(drivers)})
m, conf = ev.nway_metrics(P, laps)
assert m["top1"] == 1 and m["top3"] == 1 and np.isnan(m["teammate_share"])
mate = {(ts, d): o for ts, g in laps.drop_duplicates(["team_session", "driver"]).groupby("team_session")
        for d in g.driver for o in g.driver if o != d}
wrong = np.array([[float(d == mate.get((ts, t))) for d in drivers] for ts, t in zip(q.team_session, q.driver)])
m, _ = ev.nway_metrics(q[["lap_uid"]].assign(**{f"logit_{d}": 2 * wrong[:, i] + onehot[:, i] for i, d in enumerate(drivers)}), laps)
assert m["top1"] == 0 and m["top3"] == 1 and m["teammate_share"] == 1 and 0 < m["chance_share"] < 0.1
print(f"nway: one-hot -> top1 1.0; teammate ranked first -> top1 0, teammate share 1.0 (chance {m['chance_share']:.3f})")

# 8b: N-way prediction files into summary.csv (E10's path): one-hot logits -> top-1 = 1; the teammate first -> 0
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp); R = sc[sc.split == "R"]
    q = laps.set_index("lap_uid").loc[R.lap_uid]
    onehot = (q.driver.to_numpy()[:, None] == np.array(drivers)[None]).astype(float)
    for k in range(5):
        m = (R.fold == k).to_numpy()
        df = R[m][["lap_uid", "split"]].assign(s=np.nan, **{f"logit_{d}": onehot[m, i] for i, d in enumerate(drivers)})
        ev.write_preds(df, "TESTN", "oracle", "x", k, 0, out=tmp)
    new = ev.summarise_nway("TESTN", laps, sc, out=tmp, n_boot=20).set_index("metric")
    assert new.loc["top1", "value"] == 1 and new.loc["top3", "value"] == 1 and new.loc["top1", "n_laps"] == len(R)
    assert (tmp / "summary_inputs.json").exists()
    print(f"nway summary: oracle -> top1 1.0 on {len(R)} scored R laps")

# 8b' (T24, E10b): team-ID prediction files: one-hot on the lap's lineage -> top-1 = 1; chance = 1/(season's lineages)
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp); R = sc[sc.split == "R"]; teams = sorted(laps.lineage.unique())
    q = laps.set_index("lap_uid").loc[R.lap_uid]
    onehot = (q.lineage.to_numpy()[:, None] == np.array(teams)[None]).astype(float)
    for k in range(5):
        m = (R.fold == k).to_numpy()
        ev.write_preds(R[m][["lap_uid", "split"]].assign(s=0.0, **{f"logit_{t}": onehot[m, i] for i, t in enumerate(teams)}),
                       "TESTT", "oracle", "x", k, 0, out=tmp)
    new = ev.summarise_team("TESTT", laps, sc, out=tmp, n_boot=20).set_index("metric")
    assert new.loc["top1", "value"] == 1 and new.loc["top3", "value"] == 1
    assert 0.05 < new.loc["chance_top1", "value"] < 0.2 and new.loc["top1", "n_laps"] == res["perfect"]["n_laps"]
    print(f"team summary: oracle -> top1 1.0, chance {new.loc['chance_top1', 'value']:.3f} on {int(new.loc['top1', 'n_laps'])} laps")

# 8c: several seeds are reported as their mean ± sd; one seed as itself
S = pd.DataFrame([dict(exp_id="E", model="M", variant="v", seed=s, split="R", metric="single", value=v, ci_lo=v - .01,
                       ci_hi=v + .01, perm_p=p) for s, v, p in [(0, .90, .001), (1, .92, .002), (2, .94, .001)]])
r = ev.report_row(S, "E", "M", "v", "R")
assert abs(r.value - .92) < 1e-12 and abs(r.sd - .02) < 1e-12 and r.n_seeds == 3 and abs(r.ci_lo - .91) < 1e-12
assert r.perm_p == .002 and ev.report_row(S[S.seed == 0], "E", "M", "v", "R").value == .90
assert ev.report_row(S, "E", "M", "w", "R") is None
print("seeds: 0.90, 0.92, 0.94 -> 0.920 ± 0.020 (3 seeds)")

# 9: retrieval metrics on synthetic embeddings
rng = np.random.default_rng(0); y = rng.integers(0, 20, 4000); ses = rng.integers(0, 40, 4000)
Z = np.eye(20)[y] + 0.05 * rng.normal(size=(4000, 20))
r = ev.retrieval_metrics(Z[:2000], y[:2000], Z[2000:], y[2000:], ses[2000:], n_query=500)
assert r["knn10"] == 1 and r["map"] > 0.99, r
r = ev.retrieval_metrics(rng.normal(size=(2000, 20)), y[:2000], rng.normal(size=(2000, 20)), y[2000:], ses[2000:], n_query=500)
assert r["knn10"] < 0.15 and r["map"] < 0.15, r
print("retrieval: clean embeddings -> knn10 1.0, mAP > 0.99; random -> both near chance")
# 10 (T09): a paired difference draws the same circuits for both sides, so a model against itself has a zero CI
qp, qr = base.assign(s=np.where(A, 1.0, -1.0)), base.assign(s=cases[2][1])
d = ev.paired_diff(qp, qp, n_boot=200)
assert d["single_diff"] == 0 and d["single_lo"] == 0 and d["single_hi"] == 0 and d["n_pair_seasons"] == 34
d = ev.paired_diff(qp, qr, n_boot=200)
assert d["single_a"] == 1 and abs(d["single_b"] - res["random"]["single"]) < 1e-12 and d["single_lo"] > 0.4
print(f"paired_diff: a model against itself 0 [0, 0]; perfect against random {d['single_diff']:.3f} "
      f"[{d['single_lo']:.3f}, {d['single_hi']:.3f}]")
print("\nall evaluate checks passed")
