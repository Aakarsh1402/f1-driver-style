"""T41 (E35): matched tyres. Is the CNN recognising the tyre strategy rather than the driver?

Teammates often run different strategies, so on one lap one car may be on hards 20 laps old and the other on
mediums 5 laps old. Session centring doesn't remove that. From the prediction files alone (no training), race laps:
  1. matched laps: the teammate drove a lap of the same race on the same compound with tyre_life within ±3;
     accuracy on matched laps, on the rest, and the difference to all laps (paired_diff, same circuit draws);
  2. same-lap matched: both cars on the same lap on the same compound, tyre_life within ±3 (single and pairs);
  3. the error rate by tyre_life decile and by compound.
Reading, fixed in TODO T41 before the run: tyres are ruled out as a shortcut if matched-lap accuracy lies inside
the full set's 95% interval.

    python scripts/81_tyres.py [--quick | --subset pilot]   -> results/tables/E35.md, E35.csv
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
ap.add_argument("--quick", action="store_true", help="fold 0 only, 100 draws, output discarded")
ap.add_argument("--seed", type=int, default=0, help="the prediction files' seed")
args = ap.parse_args()
root = results(args.subset)
out = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else root
DRAWS, AGE = (100 if args.quick else 1000), 3
MODELS = [("C1-LR", "E01", "C1-LR", "style"), ("CNN", "E03", "M1", "all")]

laps = lp.load_laps(proc(args.subset))
R = laps[(laps.ses == "R") & laps.pair_season.notna() & laps.compound.notna() & laps.tyre_life.notna()]
R = R[["lap_uid", "team_session", "driver", "lap", "compound", "tyre_life"]]

# 1. matched in the race: the teammate has some lap on the same compound within ±AGE laps of tyre age
m = R.merge(R, on=["team_session", "compound"], suffixes=("", "_t"))
m = m[(m.driver != m.driver_t) & ((m.tyre_life - m.tyre_life_t).abs() <= AGE)]
race_matched = set(m.lap_uid)
# 2. matched on the same lap
s = R.merge(R, on=["team_session", "lap"], suffixes=("", "_t"))
s = s[(s.driver != s.driver_t) & (s.compound == s.compound_t) & ((s.tyre_life - s.tyre_life_t).abs() <= AGE)]
lap_matched = set(s.lap_uid)


def preds(exp, model, variant):
    files = sorted((root / "preds").glob(f"{exp}__{model}__{variant}__f*__s{args.seed}.csv.gz"))[:1 if args.quick else None]
    if not files:
        return None
    p = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
    return p[p.ses == "R"]


rows, err = [], []
for name, exp, model, variant in MODELS:
    p = preds(exp, model, variant)
    if p is None:
        continue
    full = ev.summarise(p, n_boot=DRAWS, n_perm=10)
    subsets = {"all": p, "matched in the race": p[p.lap_uid.isin(race_matched)],
               "not matched in the race": p[~p.lap_uid.isin(race_matched)], "matched on the same lap": p[p.lap_uid.isin(lap_matched)]}
    for sub, q in subsets.items():
        r = ev.summarise(q, n_boot=DRAWS, n_perm=10) if ev._any_eligible(q) else {}
        d = ev.paired_diff(q, p, n_boot=DRAWS) if sub != "all" and r else {}
        rows.append(dict(model=name, subset=sub, laps=len(q), share=len(q) / len(p), pair_seasons=r.get("n_pair_seasons", 0),
                         single=r.get("single", np.nan), single_lo=r.get("single_lo", np.nan), single_hi=r.get("single_hi", np.nan),
                         pairs=r.get("pairs", np.nan), diff=d.get("single_diff", np.nan), diff_lo=d.get("single_lo", np.nan),
                         diff_hi=d.get("single_hi", np.nan), inside=full["single_lo"] <= r.get("single", np.nan) <= full["single_hi"]))
    # 3. error rate by tyre age and compound (per lap, descriptive, as E33 did by lap time)
    q = p.merge(R[["lap_uid", "compound", "tyre_life"]], on="lap_uid")
    a = q.pair_season.str.split("_").str[2].to_numpy()
    q["error"] = 1 - ev.hit(np.where(q.driver.to_numpy() == a, q.s, -q.s))
    q["age_decile"] = pd.qcut(q.tyre_life.rank(method="first"), 10, labels=False) + 1
    for k, g in q.groupby("age_decile"):
        err.append(dict(model=name, by="tyre_life decile", group=f"{k} ({g.tyre_life.min():.0f}-{g.tyre_life.max():.0f} laps)",
                        laps=len(g), error=g.error.mean()))
    for k, g in q.groupby("compound"):
        if len(g) >= 500:
            err.append(dict(model=name, by="compound", group=k, laps=len(g), error=g.error.mean()))
T, E = pd.DataFrame(rows), pd.DataFrame(err)

f = lambda x: "–" if pd.isna(x) else f"{x:+.3f}"
L = ["# E35: matched tyres (T41)", "",
     f"{'Pilot subset' if args.subset else 'Full data'}, race laps, prediction files of seed {args.seed} (E01 C1-LR, E03 CNN), no "
     f"training. Matched in the race: the teammate drove a lap of the same race on the same compound with tyre age within "
     f"±{AGE} laps. Matched on the same lap: both cars, same lap, same compound, tyre age within ±{AGE}. The difference is "
     "the subset minus all laps, with the same circuit draws (evaluate.paired_diff); pair-seasons need 20 laps per driver "
     "in the subset.", "",
     "| model | laps | share | pair-seasons | single [95% CI] | same-lap pairs | minus all [95% CI] |", "|---|---|---|---|---|---|---|"]
for r in T.itertuples():
    L.append(f"| {r.model}, {r.subset} | {r.laps} | {r.share:.0%} | {r.pair_seasons} | {r.single:.3f} [{r.single_lo:.3f}, "
             f"{r.single_hi:.3f}] | {r.pairs:.3f} | {f(r.diff)} [{f(r.diff_lo)}, {f(r.diff_hi)}] |")
L += ["", "Reading (rule fixed in TODO T41): " + "; ".join(
    f"{mo}: matched-in-the-race accuracy {'inside' if g.inside.iloc[0] else 'outside'} the full set's interval"
    for mo, g in T[T.subset == "matched in the race"].groupby("model", sort=False)) + ".", "",
      "## Error rate by tyre state (per lap)", "", "| model | by | group | laps | error |", "|---|---|---|---|---|"]
L += [f"| {r.model} | {r.by} | {r.group} | {r.laps} | {r.error:.3f} |" for r in E.itertuples()]
(out / "tables").mkdir(parents=True, exist_ok=True)
pd.concat([T.assign(part="subsets"), E.assign(part="error")]).to_csv(out / "tables" / "E35.csv", index=False)
(out / "tables" / "E35.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
