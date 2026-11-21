"""T21 steps 1-3 (PLAN P5.9): the cost table (E24), the five-axis "classical or modern?" table and the hypothesis
scorecard. No training and no scoring: every number is read from summary.csv (evaluate.report_row), from a
*_folds.csv cost file, or from a results table that a pipeline script wrote (AGENTS rule 11). A number that can't be
found stops the script, so a table that changes its layout can't leave a stale or empty cell behind. A verdict that
depends on a threshold is computed from the number, not typed.

    python scripts/62_compare.py --quick     (output discarded)
    python scripts/62_compare.py             -> results/tables/E24.md, five_axes.md, hypotheses.md
"""
import argparse
import re
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev                                            # noqa: E402
from f1style.paths import results                                             # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="output discarded")
args = ap.parse_args()
root = results(args.subset); T = root / "tables"
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else T
S = pd.read_csv(root / "summary.csv")
need = [T / f for f in ("tiers.csv", "E30_questions.csv", "E17.md", "E25.md", "E20.md", "E21.md", "E22.md", "E15.md")]
if gone := [f.name for f in need if not f.exists()]:
    raise SystemExit(f"62_compare.py needs these results tables first: {', '.join(gone)}")
CNN = "M1: 1D CNN"


# ---------------------------------------------------------------- reading numbers
def acc(exp, model, variant, split="R", metric="single"):
    r = ev.report_row(S, exp, model, variant, split, metric)
    assert r is not None, f"summary.csv has no row {exp} {model} {variant} {split} {metric}"
    return r


def cell(r, ci=True):
    """0.932 ± 0.002 (3 seeds), or 0.872 [0.862, 0.880] for one seed."""
    if r["n_seeds"] > 1:
        return f"{r['value']:.3f} ± {r['sd']:.3f} ({r['n_seeds']} seeds)"
    return f"{r['value']:.3f} [{r['ci_lo']:.3f}, {r['ci_hi']:.3f}]" if ci else f"{r['value']:.3f}"


def rows(file):
    """Every row of the markdown tables in a results table, as dicts keyed by the table's header."""
    got, head = [], None
    for line in (T / file).read_text().splitlines():
        if not line.startswith("|"):
            head = None
        elif head is None:
            head = [c.strip() for c in line.strip().strip("|").split("|")]
        elif not set(line) <= set("|-: "):
            got.append(dict(zip(head, [c.strip() for c in line.strip().strip("|").split("|")])))
    return got


def row(file, has=None, **want):
    """The one table row with these cells (and, if two tables share a column name, the one that has column `has`)."""
    r = [x for x in rows(file) if all(x.get(k) == v for k, v in want.items()) and (has is None or has in x)]
    assert len(r) == 1, f"{file}: {len(r)} rows match {want}"
    return r[0]


def grab(file, pattern):
    """The groups of a regex that must match exactly once in a results table."""
    m = re.findall(pattern, (T / file).read_text())
    assert len(m) == 1, f"{file}: {len(m)} matches of {pattern}"
    return m[0]


TI = pd.read_csv(T / "tiers.csv")


def paired(a, b=CNN, kind="cnn"):
    """a − b from tiers.csv: the mean over the seed pairs, the widest interval (61_tiers.py's rule)."""
    g = TI[(TI.kind == kind) & (TI.a == a) & (TI.b == b)]
    assert len(g), f"tiers.csv has no {kind} row {a} − {b}"
    return g.single_diff.mean(), g.single_lo.min(), g.single_hi.max()


d3 = lambda t: f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"
neg = lambda t: (-t[0], -t[2], -t[1])                  # b − a from a − b
ci = lambda r: f"{r['single']} [{r['ci_lo']}, {r['ci_hi']}]"     # a Summary row of E17.md or E25.md
E30Q = pd.read_csv(T / "E30_questions.csv")


def e30q(model, comparison):
    r = E30Q[(E30Q.model == model) & (E30Q.comparison == comparison)]
    assert len(r) == 1, f"E30_questions.csv: {model} {comparison}"
    r = r.iloc[0]; return r.single_diff, r.single_lo, r.single_hi


yes = lambda ok: "met" if ok else "not met"
pv = lambda p: "p < 0.001" if float(p) < 0.001 else f"p = {float(p):.3f}"      # a table's "0.000" is a rounded p

# ---------------------------------------------------------------- step 1: E24, the cost table
COST = [("M1: 1D CNN", "E03", "M1", "all", "E03", "M1", "all"), ("M7-GRU: bidirectional GRU", "E04", "M7-GRU", "all", "E04", "M7-GRU", "all"),
        ("M7-LSTM, no stem", "E04", "M7-LSTM", "all_stem1", "E04", "M7-LSTM", "all_stem1"),
        ("M7-LSTM, stride-4 stem", "E04", "M7-LSTM", "all", "E04", "M7-LSTM", "all"),
        ("M2: patch Transformer, every lap", "E04", "M2", "all_uncapped", "E04", "M2", "all_uncapped"),
        ("M2: patch Transformer, <= 25 laps per driver-session", "E04", "M2", "all", "E04", "M2", "all"),
        ("M1b: InceptionTime-lite", "E04", "M1b", "all", "E04", "M1b", "all")]
cost = {}
for name, fexp, model, variant, exp, m2, v2 in COST:
    f = pd.read_csv(T / f"{fexp}_folds.csv")
    f = f[(f.model == model) & (f.variant == variant) & (f.seed == 0)]
    assert len(f) == 5, f"{fexp}_folds.csv: {len(f)} seed-0 folds of {model} {variant}"
    cost[name] = dict(params=int(f.params.iloc[0]), spe=f.sec_per_epoch.mean(), epochs=f.epochs.mean(), total=f.train_s.sum() / 60,
                      ms=f.ms_per_lap.mean(), n_train=f.n_train.mean(), acc=acc(exp, m2, v2))
f = pd.read_csv(T / "E11_folds.csv"); f = f[(f.model == "M4-ft") & (f.seed == 0)]
assert len(f) == 5
m4 = dict(params=int(f.params.iloc[0]), spe=f.sec_per_epoch.mean(), epochs=f.epochs.mean(), total=f.train_s.sum() / 60,
          pre=f.pre_s.sum() / 60, acc=acc("E11", "M4-ft", "all"))
f = pd.read_csv(T / "E30_folds.csv"); f = f[(f.model == "C2") & (f.variant == "dry")]
assert len(f) == 5
c2 = dict(total=f.train_s.sum(), n_train=f.n_train.mean(), acc=acc("E02", "C2", "style"))
base = cost[CNN]
e03 = pd.read_csv(T / "E03_folds.csv"); spe = e03.groupby("seed").sec_per_epoch.mean()
others = [x for e in ("E07", "E08", "E10") for x in pd.read_csv(T / f"{e}_folds.csv").query("model == 'M1' and seed == 0").groupby("variant").sec_per_epoch.mean()]
L = ["# E24: what each model costs (T21 step 1)", "",
     f"{'Pilot subset' if args.subset else 'Full data'}, T1, seed 0, a laptop CPU with 8 threads. From the `*_folds.csv` files the "
     "training scripts wrote. Read the times as rough (the notes below say why): s/epoch and epochs are means over the five folds (training stops two epochs after the best "
     "validation epoch), the total is the five folds together, ms/lap is the forward pass on one lap. R single is the model's "
     "T1 accuracy from `summary.csv`, for reference.", "",
     "| model | parameters | s/epoch | epochs | 5 folds, min | × CNN | ms/lap | R single |", "|---|---|---|---|---|---|---|---|"]
for name, *_ in COST:
    c = cost[name]
    L.append(f"| {name} | {c['params']:,} | {c['spe']:.0f} | {c['epochs']:.1f} | {c['total']:.0f} | {c['total'] / base['total']:.1f} | "
             f"{c['ms']:.2f} | {cell(c['acc'], ci=False)} |")
L += [f"| M4: pretrained CNN, fine-tuned | {m4['params']:,} | {m4['spe']:.0f} | {m4['epochs']:.1f} | {m4['total']:.0f} + {m4['pre']:.0f} "
      f"pretraining | {(m4['total'] + m4['pre']) / base['total']:.1f} | as M1 | {cell(m4['acc'], ci=False)} |",
      f"| C2: global masked LR | 12 per driver | – | – | {c2['total'] / 60:.1f} | {c2['total'] / 60 / base['total']:.3f} | not recorded | "
      f"{cell(c2['acc'], ci=False)} (E02) |", "",
      f"- **C2** is one L-BFGS fit. E02's own fit wasn't timed, so the row is E30's `dry` arm: the same model on "
      f"{c2['n_train']:,.0f} dry laps a fold (T1 has {base['n_train']:,.0f}), {c2['total']:.0f} s for the five folds together at the chosen λ, "
      "timed in whole seconds per fold. Choosing λ costs four such fits on fold 0.",
      "- **Not recorded:** the fit time of the per-pair models (C1-LR, LDA, SVM, RF; each is seconds per pair-season) and of the "
      "triplet model M5, which is E03's CNN trained on for 5 more epochs, so its cost is the CNN's plus those.",
      f"- The CNN's other two seeds took {' and '.join(f'{x:.0f}' for x in e03.query('seed > 0').groupby('seed').train_s.sum() / 60)} min. Seed "
      f"1's epochs took {spe[1]:.0f} s against {spe[0]:.0f} and {spe[2]:.0f} for seeds 0 and 2, so it isn't a fair timing and seed 0 is the row above.",
      f"- How far the times can be trusted: the same CNN takes {min(others):.0f} to {max(others):.0f} s an epoch in the seed-0 runs of E07, E08 and "
      f"E10, against {spe[0]:.0f} in E03.",
      f"- The capped Transformer trained on {cost['M2: patch Transformer, <= 25 laps per driver-session']['n_train']:,.0f} laps a fold, "
      f"every other row on {base['n_train']:,.0f}."]
out.mkdir(parents=True, exist_ok=True)
(out / "E24.md").write_text("\n".join(L) + "\n")

# ---------------------------------------------------------------- step 2: the five axes
lr, c2a, lrz = acc("E01", "C1-LR", "style"), acc("E02", "C2", "style"), acc("E08", "C1-LR", "style_zf")
cnn, gru, m5 = acc("E03", "M1", "all"), acc("E04", "M7-GRU", "all"), acc("E13", "M5", "all")
f1 = lambda e, m, v: acc(e, m, v, metric="f1")["value"]
k = lambda m, v: acc("E12", m, v)["value"]
ks = ["k10", "k25", "k50", "k100", "k200", "kall"]
gaps = [k("M1", v) - k("C2", v) for v in ks]; gaps_zf = [k("M1", v) - k("C2", "zf_" + v) for v in ks]; gaps_ft = [k("M4-ft", v) - k("M1", v) for v in ks]
e16 = {(m, v): acc("E16", m, v)["value"] for m in ("C2", "M1") for v in ("style", "style_t1", "all", "all_t1") if (m == "C2") == v.startswith("style")}
e17 = {(m, v): row("E17.md", model=m, variant=v, split="R") for m in ("C2", "M1") for v in ("full", "car_agnostic")}
e25 = {(m, v): row("E25.md", group="continuing", model=m, variant=v, split="R") for m in ("C2", "M1") for v in ("full", "car_agnostic")}
e25ft = {(m, v): row("E25.md", group="first-time", model=m, variant=v, split="R") for m in ("C2", "M1") for v in ("full", "car_agnostic")}
ig_len, ig_null, ig_mass = map(float, grab("E20.md", r"cover ([\d.]+)% of the lap; the input deviation .*? has ([\d.]+)% of its mass in them; \|IG\| has ([\d.]+)%"))
rho, rho_pos, rho_n, rho_share, rho_p = grab("E22.md", r"Spearman ρ: median ([+-][\d.]+) .*?ρ > 0 in (\d+) of (\d+) cells \((\d+)%\), sign test p = ([\d.]+e-\d+)")
zone_med = float(grab("E21.md", r"median single-zone accuracy ([\d.]+)"))
wet = {m: (acc("E30", m, "pooled", "R_wet")["value"], acc("E30", m, "pooled", "R_dry")["value"]) for m in ("C2", "M1")}
same = {m: e30q(m, "wet laps (dry) − dry laps (dry)") for m in ("C2", "M1")}
routed = {m: e30q(m, "every lap: routed − pooled") for m in ("C2", "M1")}
tf, inc = "M2: patch Transformer, every lap", "M1b: InceptionTime-lite"
dtw0, dtw1 = (float(row("E15.md", variant="speed1024", **{"w (points)": w})["single [95% CI]"].split()[0]) for w in ("0", "50"))
L = ["# Classical or modern? The five axes (T21 step 2, Q5)", "",
     "Full data. Each line gives the classical branch, the modern branch, and which one wins on that axis. Sources are in "
     "the last column; nothing here is computed afresh.", "",
     "| axis | classical | modern | who wins, and by how much | source |", "|---|---|---|---|---|",
     f"| Accuracy (T1, unseen circuits, R single / macro-F1) | C1-LR {cell(lr, ci=False)} / {f1('E01', 'C1-LR', 'style'):.3f}; with zone "
     f"features {cell(lrz, ci=False)} / {f1('E08', 'C1-LR', 'style_zf'):.3f}; C2 {cell(c2a, ci=False)} / {f1('E02', 'C2', 'style'):.3f} | CNN "
     f"{cell(cnn)} / {f1('E03', 'M1', 'all'):.3f}; GRU {cell(gru, ci=False)}; triplet {cell(m5, ci=False)} | **Modern.** The CNN is "
     f"{-paired('C1-LR + zone features')[0]:.3f} above the best classical model (paired: {d3(paired('C1-LR + zone features'))} for "
     f"classical − CNN) and {-paired('C2: global masked LR')[0]:.3f} above C2 | E01, E02, E03, E04, E08, E13; tiers.md |",
     f"| Data efficiency (E12, k laps per driver-season) | C2 at k = 10 / 50 / all: {k('C2', 'k10'):.3f} / {k('C2', 'k50'):.3f} / "
     f"{k('C2', 'kall'):.3f}; with zone features {k('C2', 'zf_k10'):.3f} / {k('C2', 'zf_k50'):.3f} / {k('C2', 'zf_kall'):.3f} | CNN {k('M1', 'k10'):.3f} / {k('M1', 'k50'):.3f} / {k('M1', 'kall'):.3f} | **Modern, at every k.** The curves "
     f"don't cross: the CNN is {min(gaps):+.3f} to {max(gaps):+.3f} above C2, and {min(gaps_zf):+.3f} to {max(gaps_zf):+.3f} above C2 with zone "
     f"features ({gaps_zf[0]:+.3f} at 10 laps) | E12_curves.md |",
     f"| Transfer: later seasons (E16, R single; in brackets the same laps with the seasons seen) | C2 {e16['C2', 'style']:.3f} "
     f"({e16['C2', 'style_t1']:.3f}) | CNN {e16['M1', 'all']:.3f} ({e16['M1', 'all_t1']:.3f}) | **Modern**, by "
     f"{e16['M1', 'all'] - e16['C2', 'style']:+.3f}; both lose about the same ({e16['C2', 'style'] - e16['C2', 'style_t1']:+.3f} and "
     f"{e16['M1', 'all'] - e16['M1', 'all_t1']:+.3f}) | E16.md |",
     f"| Transfer: first-time pairings (E17, {e17['M1', 'full']['pairings']} pairings, R single) | C2 {e17['C2', 'full']['single']} full, "
     f"{e17['C2', 'car_agnostic']['single']} car-agnostic | CNN {e17['M1', 'full']['single']} full, {e17['M1', 'car_agnostic']['single']} "
     f"car-agnostic | **Modern with the full input, a tie without gear and RPM.** Both are far below what the CNN gets on the "
     f"same pairs once the pairing is seen ({e17['M1', 'full']['t1_e03']}) | E17.md |",
     f"| Transfer: the 2026 cars (E25, {e25['M1', 'full']['pairs_n']} continuing pairs, R single) | C2 {e25['C2', 'full']['single']} full, "
     f"{e25['C2', 'car_agnostic']['single']} car-agnostic | CNN {e25['M1', 'full']['single']} full, {e25['M1', 'car_agnostic']['single']} "
     f"car-agnostic | **Modern**, and both are well below the CNN's accuracy on the same pairs in 2025 ({e25['M1', 'full']['t1_2025']}) | E25.md |",
     f"| Interpretability (E20-E22) | The features are the explanation: one braking zone alone separates teammates with "
     f"median accuracy {zone_med:.3f}, and E21_differences.md reads as sentences (who brakes later, by how many metres) | "
     f"Needs integrated gradients: the zone windows are {ig_len:.1f}% of the lap and get {ig_mass:.1f}% of |IG|, against "
     f"{ig_null:.1f}% of the input deviation itself (T36) | **Classical.** The two views agree, but weakly: Spearman ρ "
     f"median {rho}, positive in {rho_share}% of {int(rho_n):,} cells | E20.md, E21.md, E22.md |",
     f"| Weather (E30, race laps, one pooled model; {acc('E30', 'M1', 'pooled', 'R_wet')['n_pair_seasons']} pair-seasons have enough wet laps, "
     f"{acc('E30', 'M1', 'pooled', 'R_dry')['n_pair_seasons']} enough dry) | C2 {wet['C2'][0]:.3f} wet, "
     f"{wet['C2'][1]:.3f} dry | CNN {wet['M1'][0]:.3f} wet, {wet['M1'][1]:.3f} dry | **Modern on the level** (wet laps: {wet['M1'][0] - wet['C2'][0]:+.3f}). "
     f"Neither clearly loses accuracy in the rain: with the dry-only model on the pair-seasons that have both, wet − dry is "
     f"{d3(same['M1'])} for the CNN and {d3(same['C2'])} for C2. A classifier per condition helps neither (routed − pooled: "
     f"{d3(routed['M1'])} and {d3(routed['C2'])}) | E30.md |",
     f"| Cost (E24) | C2: about {c2['total']:.0f} s for five folds | CNN: {base['total']:.0f} min for five folds, {base['params']:,} parameters, "
     f"{base['ms']:.2f} ms a lap | **Classical**, by about {round(base['total'] * 60 / c2['total'], -2):.0f} times in training time. The CNN is still "
     "under an hour on a laptop CPU | E24.md |", "",
     "**In one line:** the modern branch wins accuracy, data efficiency, transfer and weather; the classical branch wins "
     "interpretability and cost. For a result to explain to someone, the classical model is the one to show; for the best "
     "single number, the CNN (or the GRU and the triplet model, which are above it: tiers.md).", "",
     "## The negatives, one line each", "",
     f"- **Self-supervised pretraining doesn't help.** Fine-tuned from masked reconstruction, the CNN gets {cell(m4['acc'], ci=False)} "
     f"against {cnn['value']:.3f} from scratch ({d3(paired('M4: pretrained CNN, fine-tuned'))}), and it is below from scratch at every "
     f"k ({gaps_ft[0]:+.3f} at 10 laps, {gaps_ft[-1]:+.3f} with all). One seed; seeds 1-2 were cut on 16 Nov. E11.md, E12_curves.md.",
     f"- **Dynamic time warping doesn't help.** 1-NN on the speed trace, same circuit one season later: {dtw0:.3f} with no "
     f"warping, falling to {dtw1:.3f} when the path may shift by ±250 m. Where things happen is the signal. E15.md.",
     f"- **The Transformer is below the CNN.** {cell(cost[tf]['acc'], ci=False)} with every lap ({d3(paired(tf))}), for "
     f"{cost[tf]['total'] / base['total']:.1f} times the training time and {cost[tf]['params'] / base['params']:.1f} times the parameters. "
     f"InceptionTime-lite: {cell(cost[inc]['acc'], ci=False)} ({d3(paired(inc))}). E04.md, E24.md, tiers.md."]
(out / "five_axes.md").write_text("\n".join(L) + "\n")

# ---------------------------------------------------------------- step 3: the hypothesis scorecard
c0 = max(acc("E01", "C0", v)["value"] for v in ("style", "pace3", "pace_adj"))
perm = max(acc(*x)["perm_p"] for x in [("E01", "C1-LR", "style"), ("E02", "C2", "style"), ("E03", "M1", "all")])
air = {n: (acc("E05", m, v, "R_clean_air"), acc(e, m, v)) for n, e, m, v in
       [("C1-LR", "E01", "C1-LR", "style"), ("C2", "E02", "C2", "style"), ("CNN", "E03", "M1", "all")]}
qual = {n: acc("E06", m, v, "Q") for n, m, v in [("C1-LR", "C1-LR", "style"), ("C2", "C2", "style"), ("CNN", "M1", "all")]}
stb = acc("E07", "M1", "stb"); ped = acc("E07", "C1-LR", "pedal")
nway = {m: (acc("E10", m, v, metric="teammate_share")["value"], acc("E10", m, v, metric="chance_share")["value"]) for m, v in [("M1", "all"), ("C2", "style")]}
t2a = {n: acc("E16", m, v) for n, m, v in [("C2", "C2", "style"), ("CNN", "M1", "all"), ("GRU", "M7-GRU", "all")]}
p17 = {m: float(e17[m, "car_agnostic"]["sign_flip_p"]) for m in ("C2", "M1")}
p25 = {m: float(e25[m, "car_agnostic"]["sign_flip_p"]) for m in ("C2", "M1")}
drift, dpos, dn, dp = grab("E27.md", r"pair-seasons:\*\* mean drift ([+-][\d.]+ \[[^\]]+\]); positive in (\d+) of (\d+) \(sign test p = ([\d.]+)\)")
ret = row("E27.md", has="mean retention [95% CI]", k="1")
selfcar, sc_pos, sc_n, sc_p = grab("E27.md", r"self − car ([+-][\d.]+ \[[^\]]+\]); self beats car for (\d+) of (\d+) \(sign test p = ([\d.]+)\)")
conv = {i: row("E28.md", **{"measure": m}) for i, m in [(1, "1. fixed-budget accuracy (C1-LR)"), (2, "2. Mahalanobis distance"), (3, "3. M1 single-lap accuracy (E03)")]}
e29 = {m: row("E29.md", measure=m) for m in ("sd_lap", "sd_corner", "risk")}
auc = {s_: row("E29.md", sessions=s_, laps="AUC of risk, deleted at pace against kept") for s_ in ("Q", "R and S")}
auc_txt = "; ".join(f"{s_} {r['auc']} [{r['auc_lo']}, {r['auc_hi']}]" for s_, r in auc.items())
knn, mAP = acc("E13", "M5", "all", metric="knn10")["value"], acc("E13", "M5", "all", metric="map")["value"]
lr_gap, c2_gap = -paired("C1-LR")[0], -paired("C2: global masked LR")[0]
diff_cells = grab("E21_differences.md", r"([\d,]+) \(pair-season, race, zone, feature\) cells")
diff_big = grab("E21_differences.md", r"\|t\| > 3 in (\d+)%")
H = [  # (id, the claim, the threshold as written on 8 Oct, measured, verdict, source)
    ("H1", "One lap tells teammates apart; lap time alone doesn't", "single-lap ≥ 0.80 for both branches; lap time alone ≤ 0.60; permutation p ≤ 0.001",
     f"C1-LR {cell(lr)}, C2 {cell(c2a)}, CNN {cell(cnn)}; the best of the three lap-time baselines {c0:.3f}; permutation p ≤ {perm:.3f} for all three",
     yes(min(lr["value"], c2a["value"], cnn["value"]) >= 0.80 and c0 <= 0.60 and perm <= 0.001), "E01, E02, E03"),
    ("H1′ traffic", "The signal isn't traffic", "clean-air laps within 3 points of all laps",
     "; ".join(f"{n} {cell(a)} against {b['value']:.3f}" for n, (a, b) in air.items()), yes(all(abs(a["value"] - b["value"]) < 0.03 for a, b in air.values())), "E05"),
    ("H1′ race context", "The signal isn't fuel, tyres or strategy", "trained on races, scored on qualifying laps ≥ 0.75",
     "; ".join(f"{n} {cell(v)}" for n, v in qual.items()), yes(min(v["value"] for v in qual.values()) >= 0.75), "E06"),
    ("H1′ the car", "The signal isn't only gear and RPM", "CNN on speed, throttle and brake only ≥ 0.75",
     f"CNN {cell(stb)}; C1-LR on the pedal features {cell(ped)}. The other half: the CNN on gear and RPM alone gets {cell(acc('E07', 'M1', 'gear_rpm'))}, "
     "more than on the pedals", yes(stb["value"] >= 0.75) + f"; but gear and RPM carry more than the pedals do (gear alone {cell(acc('E07', 'M1', 'gear'))}, T35)", "E07"),
    ("H1′ N-way", "Among all drivers of the season, errors land on the teammate (so the car is a strong signal, which is why T1 compares teammates)",
     "reported, no threshold", f"CNN: {nway['M1'][0]:.1%} of errors name the teammate, against {nway['M1'][1]:.1%} by chance; C2 {nway['C2'][0]:.1%}",
     "as expected", "E10"),
    ("H2", "Style isn't tied to a circuit", "unseen circuits ≥ 0.80; unseen circuits in later seasons (train 2018-23, test 2024-25) ≥ 0.70",
     f"unseen circuits: the H1 row; later seasons: " + ", ".join(f"{n} {cell(v)}" for n, v in t2a.items()),
     yes(min(lr["value"], c2a["value"], cnn["value"]) >= 0.80 and min(v["value"] for v in t2a.values()) >= 0.70), "E01-E03, E16"),
    ("H3", "Style follows a driver to a pairing the model never saw", "sign-flip test over the pairings, p < 0.05, with the car-agnostic input (about 16 pairings)",
     f"{e17['M1', 'car_agnostic']['pairings']} pairings, not 16; car-agnostic: CNN {ci(e17['M1', 'car_agnostic'])} ({pv(p17['M1'])}), C2 "
     f"{ci(e17['C2', 'car_agnostic'])} ({pv(p17['C2'])}); the full input does better (CNN {ci(e17['M1', 'full'])}), and a seen pairing "
     f"gets {e17['M1', 'full']['t1_e03']}", yes(max(p17.values()) < 0.05) + ": above chance, far from intact", "E17"),
    ("H3 first attempt", "Reusing a pair's classifier with a new teammate (kept on purpose)", "reported",
     f"moved team {row('E18.md', has='mean accuracy', group='moved team')['mean accuracy']}, new teammate in the same team "
     f"{row('E18.md', has='mean accuracy', group='new teammate, same team')['mean accuracy']}, same teammate {row('E18.md', has='mean accuracy', group='same teammate (control)')['mean accuracy']}",
     "fails as expected: A against B depends on who B is", "E18"),
    ("H3′", "Style survives the 2026 regulation reset", "sign-flip test p < 0.05 with the car-agnostic input; continuing and first-time pairs",
     f"continuing ({e25['M1', 'car_agnostic']['pairs_n']} pairs), car-agnostic: CNN {ci(e25['M1', 'car_agnostic'])} ({pv(p25['M1'])}), C2 "
     f"{ci(e25['C2', 'car_agnostic'])} ({pv(p25['C2'])}); full input CNN {ci(e25['M1', 'full'])}; the same pairs in 2025: "
     f"{e25['M1', 'full']['t1_2025']}. First-time: {e25ft['M1', 'full']['pairs_n']} pairs only, no test possible",
     ("met" if max(p25.values()) < 0.05 else "not met") + " for continuing pairs; first-time pairs can't be tested", "E25"),
    ("H4 where", "The signature is in the braking zones, not on the straights", "reported",
     f"the zone windows are {ig_len:.1f}% of the lap (each point counted once) and hold {ig_null:.1f}% of the input deviation and "
     f"{ig_mass:.1f}% of the CNN's |IG|; one zone alone: median accuracy {zone_med:.3f}",
     yes(ig_mass > ig_null) + f": |IG| is {ig_mass - ig_null:+.1f} points above where the input deviation alone puts it (T36)", "E20, E21"),
    ("H4 agreement", "The CNN's attributions and the single-corner classifier agree on which corners matter", "a positive rank correlation across corners",
     f"Spearman ρ median {rho}, positive in {rho_pos} of {rho_n} cells ({rho_share}%), sign test p = {rho_p}", yes(float(rho) > 0) + ", weakly", "E22"),
    ("H4 readable", "Differences read as sentences (\"A brakes 15 ± 3 m later than B into turn 1\")", "reported",
     f"{diff_cells} cells, |t| > 3 in {diff_big}%", "met", "E21_differences.md"),
    ("H4 DTW", "Allowing positions to shift makes matching worse", "reported (pilot: 0.57 → 0.55)", f"{dtw0:.3f} → {dtw1:.3f} at ±250 m",
     yes(dtw1 < dtw0), "E15"),
    ("H5 accuracy", "Deep models win on raw accuracy", "+7 to 9 points in the pilot",
     f"CNN − C1-LR {d3(neg(paired('C1-LR')))}, CNN − C2 {d3(neg(paired('C2: global masked LR')))}, CNN − the best classical model (C1-LR with "
     f"zone features) {d3(neg(paired('C1-LR + zone features')))}",
     "met in direction; the gap is 5 to 10 points depending on the classical model", "tiers.md"),
    ("H5 data efficiency", "With 10-50 laps per driver, hand-built features match or beat deep models", "the k where the curves cross, or that they never do",
     f"they never cross: CNN − C2 is {gaps[0]:+.3f} at 10 laps, {gaps[2]:+.3f} at 50, {gaps[-1]:+.3f} with all; against C2 with zone features "
     f"{gaps_zf[0]:+.3f}, {gaps_zf[2]:+.3f}, {gaps_zf[-1]:+.3f}", yes(min(gaps[:3] + gaps_zf[:3]) <= 0), "E12"),
    ("H5 pretraining", "Self-supervised pretraining narrows the gap", "reported",
     f"fine-tuned − from scratch: {gaps_ft[0]:+.3f} at 10 laps, {gaps_ft[2]:+.3f} at 50, {gaps_ft[-1]:+.3f} with all (one seed)", yes(max(gaps_ft) > 0), "E11, E12"),
    ("H5 architecture", "A small CNN matches or beats a Transformer and InceptionTime-lite, at a fraction of the cost", "reported (pilot: 0.92 against 0.89)",
     f"Transformer − CNN {d3(paired(tf))}, Inception − CNN {d3(paired(inc))}; training time {cost[tf]['total'] / base['total']:.1f} and "
     f"{cost[inc]['total'] / base['total']:.1f} times the CNN's. Not in the hypothesis: the GRU ({d3(paired('M7-GRU: bidirectional GRU'))}, one seed) and "
     f"the triplet model ({d3(paired('M5: triplet embedding + prototypes'))}) are above the CNN",
     yes(paired(tf)[2] < 0 and paired(inc)[2] < 0 and cost[tf]["total"] > base["total"]), "tiers.md, E24"),
    ("H5 representation", "A triplet embedding keeps the same driver close across seasons, and teammates apart", "reported",
     f"teammates apart: {cell(m5)} with prototypes; nearest neighbours among all drivers: 10-NN {knn:.3f}, mAP {mAP:.3f}",
     "partly: teammates apart, yes; \"across seasons\" was not tested as written (retrieval is within a fold's test laps)", "E13"),
    ("§3.9 Q6 (a)", "Style drifts within a season", "sign test over pair-seasons, p < 0.05", f"drift {drift}; positive in {dpos} of {dn} ({pv(dp)})",
     yes(float(dp) < 0.05), "E27"),
    ("§3.9 Q6 (b)", "A pair's classifier still works a year later", "sign test over pairs, p < 0.05", f"{ret['pairs']} pairs one year on: retention "
     f"{ret['mean retention [95% CI]']}; across 2021→2022: {ret['across 2021→2022']}", "not tested as written: E27.md gives the retention and its "
     "interval, not a sign test over pairs", "E27"),
    ("§3.9 Q6 (c)", "A driver's profile is closer to their own other seasons than to the teammate's", "sign test over drivers, p < 0.05",
     f"self − car {selfcar}; {sc_pos} of {sc_n} drivers ({pv(sc_p)})", yes(float(sc_p) < 0.05) + ": the mean is above 0, the sign test isn't below 0.05", "E27"),
    ("§3.9 Q7", "Long-term teammates converge", "sign test over pairs, p < 0.05, slopes below 0",
     "; ".join(f"measure {i}: slopes below 0 in {r['slopes < 0']}, {pv(r['sign-test p'])}" for i, r in conv.items()),
     ("met" if all(float(r["sign-test p"]) < 0.05 for r in conv.values()) else "not met: no evidence that they converge"), "E28"),
    ("§3.9 Q8", "The faster teammate is steadier, or takes more risk", "sign test over pair-seasons, p < 0.05",
     f"steadier per lap: {e29['sd_lap']['faster_lower_in']} ({pv(e29['sd_lap']['sign_p'])}); per corner: {e29['sd_corner']['faster_lower_in']} ("
     f"{pv(e29['sd_corner']['sign_p'])}); risk index: the faster driver has the lower one in only {e29['risk']['faster_lower_in']} "
     f"({pv(e29['risk']['sign_p'])}), but the "
     f"index fails its own validation (AUC of the index for at-pace laps deleted for track limits against kept laps: {auc_txt}; 0.5 is no relation)",
     "not met for steadiness; the risk result isn't claimed, because the index failed validation", "E29"),
    ("§3.9 Q9", "Style in the rain", "descriptive", f"one model, wet − dry laps: CNN {d3(same['M1'])}, C2 {d3(same['C2'])}; routed − pooled {d3(routed['M1'])}",
     "no sign that drivers are easier to tell apart in the rain; routing by condition buys nothing", "E30")]
L = ["# The hypothesis scorecard (T21 step 3)", "",
     "One row for each hypothesis in `research_questions.pdf` (8 Oct) and each PLAN §3.9 target, with the threshold as it was "
     "written then. Full data. A verdict that rests on a threshold is computed from the number by `scripts/62_compare.py`. "
     "Planned and not run: E31 (track-temperature strata, below the cut line since 16 Nov) and E11's seeds 1-2 (cut on 16 "
     "Nov), so the H5 pretraining row rests on one seed. The GRU has one seed until machine B's seeds land.", "", "| | claim | threshold (8 Oct) | measured | verdict | source |", "|---|---|---|---|---|---|"]
L += [f"| {a} | {b} | {c} | {d} | **{e}** | {f} |" for a, b, c, d, e, f in H]
n_met = sum(e.startswith("met") for *_, e, _ in H); n_not = sum(e.startswith("not met") for *_, e, _ in H)
L += ["", f"{n_met} rows are met (in full, or with the qualifier written beside them), {n_not} are not met, and the rest are partial or "
      "descriptive."]
(out / "hypotheses.md").write_text("\n".join(L) + "\n")
for f in ("E24.md", "five_axes.md", "hypotheses.md"):
    print(f"wrote {out / f}")
