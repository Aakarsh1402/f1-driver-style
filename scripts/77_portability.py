"""T33: the portability ladder. How much of the fingerprint survives each kind of change, on one scale.

Every rung compares a transfer score with the normal T1 model's score for the same pairs (the bound), and the scale is
the share of the above-chance signal that is kept:

    share = (mean score − 0.5) / (mean bound − 0.5)        means over the rung's pairs

    rung                         score                               bound
    next season, same pair       E19 stayers, C1-LR                  E01 C1-LR, T1 in the test season
    later seasons                E16 `all` (trained on 2018-23)      E16 `all_t1` (E03) on the same laps
    first-time pairing           E17 M1                              E03 on the same laps (the laps both scored)
    new regulations (2026)       E25 M1, continuing pairs            E03 on the same pairs in 2025

No training and no scoring of its own: per-pair accuracies come from evaluate.pair_table on the prediction files, or
from the experiment's own per-pair table where it kept no files (E19) or the bound is on other laps (E25). The main
interval resamples pairs, the same pairs for score and bound. Where both sides are prediction files on the same laps
(E16, E17) the circuit-bootstrap interval is given too.

    python scripts/77_portability.py --quick     (50 draws, output discarded)
    python scripts/77_portability.py             -> results/tables/portability.md, portability.csv, figures/F26
"""
import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp                                # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="50 bootstrap draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()
root = results(args.subset); T = root / "tables"
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else root
draws = 50 if args.quick else 1000
laps = lp.load_laps(proc(args.subset))
RUNGS = ["next season, same pair", "later seasons (2024-25 from 2018-23)", "first-time pairing", "new regulations (2026 from 2018-25)"]


def table(name):
    return pd.read_csv(T / name) if (T / name).exists() else None


def preds(exp, model, variant, like=None, seed=0):
    """An experiment's race-lap predictions (seed 0 unless asked) joined to the lap table; `like` keeps only
    another file's laps."""
    files = sorted((root / "preds").glob(f"{exp}__{model}__{variant}__f*__s{seed}.csv.gz"))
    if not files:
        return None
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    e = e[e.ses == "R"]
    return e if like is None else e[e.lap_uid.isin(like.lap_uid)]


def over_pairs(a, b):
    """The share with a 95% interval from resampling pairs, the same pairs on both sides."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    i = np.random.default_rng(args.seed).integers(0, len(a), (draws, len(a)))
    s = (a[i].mean(1) - 0.5) / (b[i].mean(1) - 0.5)
    return dict(pairs=len(a), score=a.mean(), bound=b.mean(), share=(a.mean() - 0.5) / (b.mean() - 0.5),
                lo=np.percentile(s, 2.5), hi=np.percentile(s, 97.5))


def over_circuits(pa, pb):
    """The share's interval from evaluate.paired_diff's bootstrap: circuits drawn once for both sides, pairs fixed.
    The tables are built as paired_diff builds them, and the point values are checked against it."""
    sa, sb = ev._counts(pa), ev._counts(pb)
    ta, tb = sa.groupby("pair_season").sum(), sb.groupby("pair_season").sum()
    keep = ta.index[(ta.nA >= 20) & (ta.nB >= 20)].intersection(tb.index[(tb.nA >= 20) & (tb.nB >= 20)])
    grp = sa.index.get_level_values("fold_group").union(sb.index.get_level_values("fold_group")).unique()

    def counts(st):
        st = st[st.index.get_level_values("pair_season").isin(keep)]
        M = np.zeros((len(grp), len(keep), 6))
        M[grp.get_indexer(st.index.get_level_values("fold_group")), keep.get_indexer(st.index.get_level_values("pair_season"))] = \
            st[["nA", "cA", "nB", "cB", "nP", "cP"]].to_numpy()
        return M
    A, B = counts(sa), counts(sb)
    d = ev.paired_diff(pa, pb, n_boot=2, seed=args.seed)
    assert abs(ev._macro(A.sum(0))[0] - d["single_a"]) < 1e-12 and abs(ev._macro(B.sum(0))[0] - d["single_b"]) < 1e-12
    W = np.random.default_rng(args.seed).multinomial(len(grp), np.ones(len(grp)) / len(grp), size=draws)
    s = (ev._macro(np.einsum("bc,cpk->bpk", W, A))[0] - 0.5) / (ev._macro(np.einsum("bc,cpk->bpk", W, B))[0] - 0.5)
    return dict(circ_lo=np.nanpercentile(s, 2.5), circ_hi=np.nanpercentile(s, 97.5), circuits=len(grp))


def from_files(pa, pb):
    """One rung from two prediction files: the laps both scored, the pairs eligible on those laps, both intervals.
    `left_out` names the pairs the transfer model scored that have no bound (the T1 model scored under 20 of a
    driver's laps: its fold had under 100 training laps for the pair)."""
    had = ev.pair_table(pa); had = set(had.pair_season[had.eligible])
    pa, pb = pa[pa.lap_uid.isin(pb.lap_uid)], pb[pb.lap_uid.isin(pa.lap_uid)]
    ta, tb = ev.pair_table(pa).set_index("pair_season"), ev.pair_table(pb).set_index("pair_season")
    k = ta.index[ta.eligible].intersection(tb.index[tb.eligible])
    return over_pairs(ta.single[k], tb.single[k]) | over_circuits(pa, pb) | dict(left_out=" ".join(sorted(had - set(k))), kept=list(k))


rows, own = [], []                    # own: the team-centred input against the team-centred T1 model


def add(rung, model, inp, source, r=None, note="", to=rows):
    to.append(dict(rung=rung, model=model, input=inp, source=source, note=note, **{k: v for k, v in (r or {}).items() if k != "kept"}))


# rung 1: next season, the same pair (E19 kept no prediction files, so pairs only)
g = table("E19_gap1.csv")
add(RUNGS[0], "C1-LR", "12 lap features", "E19", over_pairs(g[g.eligible].stayer, g[g.eligible].t1_same_season) if g is not None else None,
    "bound: E01 C1-LR in the test season" if g is not None else "not run")

# rung 2: later seasons (E16), score and bound on the same laps
for model, v, vb, inp in [("M1", "all", "all_t1", "full"), ("M1", "team_centred", "all_t1", "team-centred"),
                          ("M7-GRU", "all", "all_t1", "full"), ("C2", "style", "style_t1", "12 lap features")]:
    pa, pb = preds("E16", model, v), preds("E16", model, vb)
    if pa is None or pb is None:
        add(RUNGS[1], model, inp, "E16", note="not run" + (" yet (machine B, NEEL_TASKS B3)" if v == "team_centred" else ""))
        continue
    add(RUNGS[1], model, inp, "E16", from_files(pa, pb), "bound: the T1 model (E03's recipe) on the same laps")
    if v == "team_centred" and (pc := preds("E07", "M1", "team_centred", like=pa)) is not None:
        add(RUNGS[1], model, inp, "E16, E07", from_files(pa, pc), to=own)

# rung 3: first-time pairings (E17); the bound is E03 on the same laps, for every input
e17 = table("E17.csv")
for v, inp in [("full", "full"), ("team_centred", "team-centred"), ("car_agnostic", "speed, throttle, brake")]:
    pa = preds("E17", "M1", v)
    if pa is None or e17 is None:
        add(RUNGS[2], "M1", inp, "E17", note="not run"); continue
    r = from_files(pa, preds("E03", "M1", "all", like=pa))
    q = e17[(e17.split == "R") & (e17.model == "M1") & (e17.variant == v)]                     # E17's own table agrees
    q = q[(q.season.astype(str) + "_" + q.lineage + "_" + q.pairing.str.replace("/", "_")).isin(r["kept"])]
    assert len(q) == r["pairs"] and abs(q.single.mean() - r["score"]) < 1e-9 and abs(q.t1_e03.mean() - r["bound"]) < 1e-9
    # the other seeds (T25): the same rung with that seed's E17 and E03 files, quoted as a mean beside seed 0's row
    more = [from_files(p, preds("E03", "M1", "all", like=p, seed=k)) for k in (1, 2)
            if (p := preds("E17", "M1", v, seed=k)) is not None and preds("E03", "M1", "all", seed=k) is not None]
    sc, bd = np.mean([x["score"] for x in [r] + more]), np.mean([x["bound"] for x in [r] + more])
    add(RUNGS[2], "M1", inp, "E17", r, "bound: E03 on the same laps" + (
        f"; mean of {len(more) + 1} seeds: {sc:.3f} of {bd:.3f}, {(sc - 0.5) / (bd - 0.5):.0%} kept" if more else ""))
    if v == "team_centred" and (pc := preds("E07", "M1", "team_centred", like=pa)) is not None:
        add(RUNGS[2], "M1", inp, "E17, E07", from_files(pa, pc), to=own)

# rung 4: the 2026 cars (E25), continuing pairs; the bound is last season's T1 of the same pair, so pairs only
g = table("E25.csv"); p03 = preds("E03", "M1", "all")
t03 = ev.pair_table(p03).set_index("pair_season") if p03 is not None else None
for v, inp in [("full", "full"), ("car_agnostic", "speed, throttle, brake")]:
    q = None if g is None or t03 is None else g[(g.split == "R") & g.eligible & (g.model == "M1") & (g.group == "continuing") & (g.variant == v)]
    if q is None or len(q) < 2:
        add(RUNGS[3], "M1", inp, "E25", note="not run"); continue
    old = "2025_" + q.lineage + "_" + q.pair.str.replace("/", "_")           # the pair's 2025 pair-season
    ok = old.map(t03.eligible).fillna(False).to_numpy(bool)                  # a bound needs 20 laps per driver, as a score does
    assert np.allclose(q.t1_2025[ok], old[ok].map(t03.single))
    add(RUNGS[3], "M1", inp, "E25", over_pairs(q.single[ok], q.t1_2025[ok]) | dict(left_out=" ".join(sorted(old[~ok]))),
        "bound: E03 on the same pairs in 2025; continuing pairs only")
add(RUNGS[3], "M1", "team-centred", "E25", note="not run (E25 has two inputs, P8.3)")
R = pd.DataFrame(rows)
if "left_out" not in R:
    R["left_out"] = ""

pct = lambda x: f"{x:.0%}"


def line(r):
    if pd.isna(r.get("share", np.nan)):
        return f"| {r.rung} | {r.model} | {r.input} | – | – | – | {r.note} | – | {r.source} |"
    circ = f"[{pct(r.circ_lo)}, {pct(r.circ_hi)}]" if pd.notna(r.get("circ_lo", np.nan)) else "–"
    return (f"| {r.rung} | {r.model} | {r.input} | {r.pairs:.0f} | {r.score:.3f} | {r.bound:.3f} | **{pct(r.share)}** "
            f"[{pct(r.lo)}, {pct(r.hi)}] | {circ} | {r.source} |")


head = ["| rung | model | input | pairs | score | bound | share kept [95% CI, pairs] | [95% CI, circuits] | source |", "|---|---|---|---|---|---|---|---|---|"]
L = ["# The portability ladder (T33)", "",
     f"{'Pilot subset' if args.subset else 'Full data'}, race laps, single-lap accuracy, seed 0. Each rung asks a model for "
     "something it wasn't trained on. **Share kept** = (score − 0.5) / (bound − 0.5): how much of the above-chance signal "
     "survives, where the bound is what the normal T1 model gets for the same pairs. Score and bound are means over the "
     f"rung's pairs. The first interval resamples pairs, the same ones for score and bound ({draws} draws); it is the one "
     "to quote, because the pairs are the small sample. Where both sides are prediction files on the same laps, the second "
     "interval is `evaluate.paired_diff`'s bootstrap: circuits drawn once for both sides, pairs held fixed. Nothing here is "
     "trained or scored afresh.", ""] + head + [line(r) for _, r in R.iterrows()]
L += ["", "**How to read the bounds.**",
      "- Next season: the bound is the T1 classifier's accuracy for the same pair in the test season (E19's own table; it "
      "kept no prediction files, so there is no circuit interval).",
      "- Later seasons and first-time pairing: score and bound are on exactly the same laps. The bound is the plain CNN with "
      "the full input for every row, so the inputs of one rung are on one scale.",
      *[f"- {rung}: the pair of {lo.replace('_', ' ')} is left out, because it has no bound (the T1 model scored fewer than "
        "20 of a driver's laps there)." for rung, lo in R[["rung", "left_out"]].drop_duplicates().itertuples(index=False) if isinstance(lo, str) and lo],
      *[f"- {r.rung}, {r.input} input, {r.note.split('; ')[1]} (seeds 1 and 2 from T25; the row above is seed 0)."
        for r in R.itertuples() if "; mean of" in str(r.note)],
      "- 2026: the bound is E03's accuracy for the same two drivers in 2025, on other laps. There is no T1 model on 2026 laps "
      "(TODO T37), so this rung mixes the change of car with a change of season.",
      "- The rungs don't share pairs or seasons. A difference between two rungs is a difference between experiments, not a "
      "paired test, and the intervals say how sure each rung is on its own."]
if own:
    L += ["", "## The team-centred input against its own T1 model", "",
          "Above, the team-centred rows are divided by the plain CNN's bound. The team-centred CNN is also better on T1 (E07 "
          "`team_centred`), so here the same scores are divided by that model's accuracy on the same laps: the share of its "
          "own signal that the input keeps.", ""] + head + [line(r) for _, r in pd.DataFrame(own).iterrows()]

# E18's split: a new car against a new teammate
e18 = table("E18.csv")
if e18 is not None:
    grp = {k: v for k, v in e18.groupby("group")}
    mv, nt, sm = grp["moved team"], grp["new teammate, same team"], grp["same teammate (control)"]
    two = pd.concat([mv, nt]); names = two.driver.unique()
    by = {d: (two[(two.driver == d) & (two.group == "moved team")].accuracy.to_numpy(),
              two[(two.driver == d) & (two.group != "moved team")].accuracy.to_numpy()) for d in names}
    rng = np.random.default_rng(args.seed); bd = []
    for _ in range(draws):                       # a driver is drawn with all his rows: one driver has up to 7 seasons
        pick = rng.choice(names, len(names))
        a, b = np.concatenate([by[d][0] for d in pick]), np.concatenate([by[d][1] for d in pick])
        if len(a) and len(b):
            bd.append(a.mean() - b.mean())
    L += ["", "## A new car, or a new teammate? (E18)", "",
          "E18 carries one driver's pair classifier (C1-LR on same-lap differences) to his next season. It is the one experiment "
          "where a new car and a new teammate can be told apart. A row is one driver in one season:", "",
          "| the driver's next season | rows | drivers | mean accuracy |", "|---|---|---|---|",
          f"| moved to another team (new car, new teammate) | {len(mv)} | {mv.driver.nunique()} | {mv.accuracy.mean():.3f} |",
          f"| stayed, with a new teammate (same car line) | {len(nt)} | {nt.driver.nunique()} | {nt.accuracy.mean():.3f} |",
          f"| stayed, same teammate (control) | {len(sm)} | {sm.driver.nunique()} | {sm.accuracy.mean():.3f} |", "",
          f"Moved team − new teammate in the same team: {mv.accuracy.mean() - nt.accuracy.mean():+.3f} "
          f"[{np.percentile(bd, 2.5):+.3f}, {np.percentile(bd, 97.5):+.3f}] (bootstrap over the {len(names)} drivers in the two "
          "groups, each drawn with all his rows)."]
L += ["", "Per-rung numbers: `portability.csv`. Figure: F26."]
(out / "tables").mkdir(parents=True, exist_ok=True)
(out / "tables" / "portability.md").write_text("\n".join(L) + "\n")
pd.concat([R.assign(bound_model="plain CNN / the rung's T1 model"), pd.DataFrame(own).assign(bound_model="E07 team_centred")]).to_csv(
    out / "tables" / "portability.csv", index=False)
print("\n".join(L))

import matplotlib                                                             # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402
from f1style import plots                                                     # noqa: E402
st = plots.use_style("report")
fig, ax = plt.subplots(figsize=st["fig"], constrained_layout=True)
for y, rung in enumerate(RUNGS):
    marks = [(R[(R.rung == rung) & (R.input == inp) & R.model.isin(["C1-LR", "M1"])], hollow) for inp, hollow in
             [("12 lap features", False), ("full", False), ("team-centred", True)]]
    marks = [(r.iloc[0], hollow) for r, hollow in marks if len(r) and pd.notna(r.iloc[0].get("share", np.nan))]
    for k, (r, hollow) in enumerate(marks):      # two inputs on one rung sit side by side, one sits on the line
        plots.dot_ci(ax, y + (k - (len(marks) - 1) / 2) * 0.3, r.share, r.lo, r.hi, plots.CLASSICAL if r.model == "C1-LR" else plots.MODERN,
                     hollow=hollow)
ax.axvline(1.0, color=plots.BASE, lw=1, zorder=0)
ax.set_yticks(range(len(RUNGS)), [r.replace(" (", "\n(") for r in RUNGS]); ax.set_ylim(len(RUNGS) - 0.5, -0.5)
ax.set_xlim(0, 1.1); ax.grid(axis="x")
ax.set_xlabel("share of the above-chance signal kept (1 = the normal T1 model)")
ax.plot([], [], "o", color=plots.CLASSICAL, label="classical (C1-LR)"); ax.plot([], [], "o", color=plots.MODERN, label="CNN, full input")
ax.plot([], [], "o", mfc="white", mec=plots.MODERN, mew=1.8, label="CNN, team-centred input")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False)
d = out / "figures"; d.mkdir(parents=True, exist_ok=True)
fig.savefig(d / "F26.png", dpi=200); fig.savefig(d / "F26.pdf", metadata={"CreationDate": None}); plt.close(fig)
print(f"F26: {d / 'F26.png'}")
