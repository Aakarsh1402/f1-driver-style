"""T34 (E33): how many laps does it take to identify a driver, and what makes a pair hard?

No training: everything is read from the T1 prediction files on disk (race laps, unseen circuits).

(a) Laps to identify. evaluate.block_accuracy lets n consecutive laps of a driver in one race vote as one lap
    (the mean of their scores), n = 1, 2, 3, 5, 10, 20. If a model's errors were independent from lap to lap, the
    accuracy would climb towards 1. The reference row keeps every lap and every score but shuffles the scores
    within each driver's pair-season first, so a block mixes laps of different races: it shows how far averaging
    would go if a pair's errors were spread evenly over its season.
(b) Pair difficulty, for the CNN: its accuracy against the pair's |pace gap| (lineups.pace_gaps, as T03), its error
    rate by lap-time decile within a driver's race, and the ten hardest pair-seasons.

    python scripts/78_laps_needed.py --quick     (50 draws, output discarded)
    python scripts/78_laps_needed.py             -> results/tables/E33.md, E33_blocks.csv, E33_pairs.csv, F27, F28
"""
import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, lineups                       # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="50 bootstrap draws, output discarded")
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()
root = results(args.subset)
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else root
draws = 50 if args.quick else 1000
NS = [1, 2, 3, 5, 10, 20]
MODELS = [("C0 lap time", "E01", "C0", "style"), ("C1-LR", "E01", "C1-LR", "style"), ("CNN", "E03", "M1", "all"),
          ("GRU", "E04", "M7-GRU", "all")]
laps = lp.load_laps(proc(args.subset))
S = pd.read_csv(root / "summary.csv")


def preds(exp, model, variant, seed):
    files = sorted((root / "preds").glob(f"{exp}__{model}__{variant}__f*__s{seed}.csv.gz"))
    if not files:
        return None
    e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    return e[e.ses == "R"]


def shuffled(p):
    """The same laps with the scores dealt again at random within each (pair-season, driver)."""
    rng = np.random.default_rng(args.seed)
    return p.assign(s=p.groupby(["pair_season", "driver"]).s.transform(lambda x: rng.permutation(x.to_numpy())))


# ---------------------------------------------------------------- (a) laps to identify
P, rows = {}, []
for name, exp, model, variant in MODELS:
    for seed in range(3):
        p = preds(exp, model, variant, seed)
        if p is None:
            continue
        P[name, seed] = p
        for order, q in [("consecutive", p)] + ([("shuffled", shuffled(p))] if seed == 0 else []):
            for n in NS:
                rows.append(dict(model=name, seed=seed, order=order) | ev.block_accuracy(q, n, n_boot=draws, seed=args.seed))
        r = S[(S.exp_id == exp) & (S.model == model) & (S.variant == variant) & (S.seed == seed) & (S.split == "R") & (S.metric == "single")]
        assert len(r) == 1 and abs(r.value.iloc[0] - rows[-2 * len(NS) if seed == 0 else -len(NS)]["single"]) < 1e-9, \
            f"{name} seed {seed}: n = 1 is not its summary.csv row"
B = pd.DataFrame(rows)
names = [m[0] for m in MODELS if (m[0], 0) in P]
if not names:
    raise SystemExit("78_laps_needed.py found none of its prediction files (E01, E03, E04)")
cell = lambda r: f"{r.single:.3f} [{r.single_lo:.3f}, {r.single_hi:.3f}]"
L = ["# E33: laps to identify a driver, and what makes a pair hard (T34)", "",
     f"{'Pilot subset' if args.subset else 'Full data'}, race laps of unseen circuits (T1), read from the prediction files; nothing is "
     "trained. Every n = 1 cell is the model's row in summary.csv.", "",
     "## (a) n laps voting as one", "",
     "`evaluate.block_accuracy`: a driver's scored laps in one race, in order, cut into blocks of n; a block's score is the "
     "mean of its laps' scores. Macro mean over pair-seasons, 95% CI from the circuit bootstrap (seed 0). A pair-season needs "
     "20 laps per driver, as always; one with no complete block for a driver drops out at that n.", "",
     "| model | " + " | ".join(f"n = {n}" for n in NS) + " |", "|---|" + "---|" * len(NS)]
for name in names:
    b = B[(B.model == name) & (B.order == "consecutive")]
    L.append(f"| {name}" + (", seed 0" if b.seed.nunique() > 1 else "") + " | " + " | ".join(cell(r) for r in b[b.seed == 0].itertuples()) + " |")
    if b.seed.nunique() > 1:
        m = b.groupby("n").single.agg(["mean", "min", "max"])
        L.append(f"| {name}, mean of {b.seed.nunique()} seeds (range) | " + " | ".join(f"{r['mean']:.3f} ({r['min']:.3f}–{r['max']:.3f})" for _, r in m.iterrows()) + " |")
b0 = B[(B.model == names[0]) & (B.seed == 0) & (B.order == "consecutive")]
L += ["| pair-seasons with a block | " + " | ".join(str(v) for v in b0.n_pair_seasons) + " |",
      "| blocks | " + " | ".join(f"{v:,}" for v in b0.n_blocks) + " |", "",
      "**If the errors were spread evenly.** The same laps and scores, with each driver's scores shuffled within his "
      "pair-season before the blocks are cut (seed 0), so a block mixes laps from different races:", "",
      "| model | " + " | ".join(f"n = {n}" for n in NS) + " |", "|---|" + "---|" * len(NS)]
for name in names:
    b = B[(B.model == name) & (B.order == "shuffled")]
    L.append(f"| {name}, shuffled | " + " | ".join(f"{v:.3f}" for v in b.single) + " |")
top = "CNN" if "CNN" in names else names[-1]                                 # the pilot subset has no E03 files
a1, a10 = [B[(B.model == top) & (B.seed == 0) & (B.order == "consecutive") & (B.n == n)].single.iloc[0] for n in (1, 10)]
s10 = B[(B.model == top) & (B.order == "shuffled") & (B.n == 10)].single.iloc[0]
vote = 1 - binom.cdf(5, 10, a1) + 0.5 * binom.pmf(5, 10, a1)
L += ["", f"**The binomial argument.** If every lap were an independent vote that is right with probability {a1:.3f} (the {top}'s "
      f"single-lap accuracy), a majority of 10 laps would be right {vote:.4f} of the time. Ten consecutive laps give {a10:.3f}, "
      f"and ten laps shuffled within the pair's season give {s10:.3f}."]

# ---------------------------------------------------------------- (b) what makes a pair hard
acc = {name: ev.pair_table(P[name, 0]).set_index("pair_season") for name in names}
keep = acc[names[0]].index[acc[names[0]].eligible]
T = lineups.pace_gaps(laps).reindex(keep); T["abs_gap"] = T.gap.abs()
for name in names:
    T[name] = acc[name].single[keep]
T["laps"] = (acc[top].nA + acc[top].nB)[keep].astype(int)
for seed in (1, 2):
    if (top, seed) in P:
        T[f"{top}_s{seed}"] = ev.pair_table(P[top, seed]).set_index("pair_season").single[keep]
rho = {name: spearmanr(T[name], T.abs_gap, nan_policy="omit") for name in names}

e = P[top, 0][P[top, 0].pair_season.isin(keep)].merge(laps[["lap_uid", "session_id", "lap_time_s"]], on="lap_uid")
isA = e.driver.to_numpy() == e.pair_season.str.split("_").str[2].to_numpy()
e["err"] = 1 - ev.hit(np.where(isA, e.s, -e.s))
e["adj"] = e.err - e.groupby("pair_season").err.transform("mean")             # the lap's error minus its pair-season's rate
e["decile"] = np.ceil(e.groupby(["session_id", "driver"]).lap_time_s.rank(pct=True) * 10).clip(1, 10).astype(int)
D = e.groupby("decile").agg(laps=("err", "size"), error=("err", "mean"), adj=("adj", "mean"))
hard = T.sort_values(top).head(10)

L += ["", f"## (b) What makes a pair hard for the {top}", "",
      f"{len(T)} eligible pair-seasons, seed 0. Pace gap = the median over races of the two drivers' median clean lap times, "
      "A minus B (`lineups.pace_gaps`, as in E01_pace.md).", "",
      "**Is it pace?** Spearman correlation between a pair-season's single-lap accuracy and its |pace gap|:", "",
      "| model | ρ | p |", "|---|---|---|"] + [f"| {name} | {rho[name].statistic:+.2f} | {rho[name].pvalue:.3f} |" for name in names]
L += ["", f"**Is a slow lap harder?** The {top}'s error rate by the lap's time within its driver's race (decile 1 = his fastest "
      "tenth of scored laps, 10 = his slowest). `minus pair` subtracts the pair-season's own error rate, so a pair that is hard "
      "everywhere doesn't count as a slow-lap effect.", "",
      "| lap-time decile | laps | error rate | minus pair |", "|---|---|---|---|"]
L += [f"| {d} | {r.laps:,.0f} | {r.error:.3f} | {r.adj:+.3f} |" for d, r in D.iterrows()]
seeds = [c for c in T.columns if c.startswith(f"{top}_s")]
L += ["", f"**The ten hardest pair-seasons** (lowest {top} accuracy, seed 0):", "",
      "| pair-season | laps | " + " | ".join([top] + [f"{top} seed {c[-1]}" for c in seeds] + [n for n in names if n != top]) + " | pace gap (s) |",
      "|---|---|" + "---|" * (len(names) + len(seeds)) + "---|"]
L += [f"| {ps} | {r.laps:.0f} | " + " | ".join(f"{r[c]:.3f}" for c in [top] + seeds + [n for n in names if n != top]) + f" | {r.gap:+.2f} |"
      for ps, r in hard.iterrows()]
L += ["", "Per-n numbers for every seed: `E33_blocks.csv`. Per pair-season: `E33_pairs.csv`. Figures: F27 (a), F28 (b)."]
(out / "tables").mkdir(parents=True, exist_ok=True)
(out / "tables" / "E33.md").write_text("\n".join(L) + "\n")
B.to_csv(out / "tables" / "E33_blocks.csv", index=False); T.to_csv(out / "tables" / "E33_pairs.csv")
print("\n".join(L))

import matplotlib                                                             # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                               # noqa: E402
from f1style import plots                                                     # noqa: E402
st = plots.use_style("report")
look = {"C0 lap time": (plots.INK3, "o"), "C1-LR": (plots.CLASSICAL, "o"), "CNN": (plots.MODERN, "o"), "GRU": (plots.MODERN, "s")}
d = out / "figures"; d.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=st["fig"], constrained_layout=True)             # F27: accuracy against n
for name in names:
    b = B[(B.model == name) & (B.seed == 0) & (B.order == "consecutive")]; col, mk = look[name]
    ax.fill_between(b.n, b.single_lo, b.single_hi, color=col, alpha=0.15, lw=0)
    ax.plot(b.n, b.single, mk + "-", color=col, mfc="white" if name == "GRU" else col, label=name)
b = B[(B.model == top) & (B.order == "shuffled")]
ax.plot(b.n, b.single, ":", color=look[top][0], label=f"{top}, scores shuffled within the pair's season")
ax.axhline(0.5, color=plots.BASE, lw=1, zorder=0); ax.set_xscale("log"); ax.set_xticks(NS, [str(n) for n in NS]); ax.minorticks_off()
ax.set_xlabel("laps voting as one (consecutive laps of one driver in one race)"); ax.set_ylabel("accuracy")
ax.set_ylim(0.45, 1.005); ax.grid(axis="y"); ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False)
fig.savefig(d / "F27.png", dpi=200); fig.savefig(d / "F27.pdf", metadata={"CreationDate": None}); plt.close(fig)

fig, ax = plt.subplots(figsize=st["fig"], constrained_layout=True)             # F28: accuracy against |pace gap|
for name in [names[0], top]:
    ax.plot(T.abs_gap, T[name], "o", ms=5, color=look[name][0], alpha=0.8, label=f"{name} (ρ = {rho[name].statistic:+.2f})")
ax.axhline(0.5, color=plots.BASE, lw=1, zorder=0)
ax.set_xlabel("|pace gap| between the teammates (s per lap, median over races)"); ax.set_ylabel("single-lap accuracy of the pair-season")
ax.grid(axis="y"); ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
fig.savefig(d / "F28.png", dpi=200); fig.savefig(d / "F28.pdf", metadata={"CreationDate": None}); plt.close(fig)
print(f"F27, F28: {d}")
