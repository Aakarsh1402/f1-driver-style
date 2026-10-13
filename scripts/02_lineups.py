"""P2.4: season lineups, movers and first-time teammate pairings, from the built lap table.

    python scripts/02_lineups.py --subset pilot   -> data/processed/pilot/{pairs,moves,q3_pairings}.csv
    python scripts/02_lineups.py                  -> data/processed/{pairs,moves,q3_pairings}.csv
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp, lineups                                       # noqa: E402
from f1style.paths import proc                                                # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
args = ap.parse_args()
pd.set_option("display.width", 200)

out = proc(args.subset)
laps = lp.load_laps(out)
primary, edges, moves = lineups.season_tables(laps)
pairs = lineups.pair_table(laps)
q3 = lineups.q3_pairings(laps)
pairs.to_csv(out / "pairs.csv", index=False)
moves.to_csv(out / "moves.csv", index=False)
q3[["season", "lineage", "A", "B", "linked", "predictable", "movers", "graph_distance"]].to_csv(out / "q3_pairings.csv",
                                                                                               index=False)

print("team names and their lineage:")
names = laps.drop_duplicates(["year", "team"]).groupby(["lineage", "team"]).year.agg(lambda y: f"{y.min()}-{y.max()}")
print(names.to_string(), "\n")
print("pair-seasons (team-sessions, clean laps):")
for y, g in pairs.groupby("year"):
    print(f"  {y}: " + ", ".join(f"{r.lineage} {r.A}/{r.B} ({r.n_sessions}, {r.n_clean_laps})" for r in g.itertuples()))

print("\nhand checks: drivers per lineage, by round")
for y, lins in [(2019, ["RBR", "RB2"]), (2023, ["RB2"]), (2025, ["RBR", "RB2"])]:
    s = laps[(laps.year == y) & laps.lineage.isin(lins)].drop_duplicates(["session_id", "lineage", "driver"])
    s = s.groupby(["lineage", "driver"]).rnd.agg(lambda r: f"R{r.min():02d}-R{r.max():02d} ({r.nunique()} rounds)")
    print(f"  {y}:", "; ".join(f"{lin} {d} {v}" for (lin, d), v in s.items()))

mv = moves[moves.mover]
print(f"\n{len(pairs)} pair-seasons, {len(edges)} edges, {len(mv)} movers:")
print("  " + ", ".join(f"{r.year} {r.driver} {r.prev}->{r.lineage}" for r in mv.itertuples()))
pred = q3[q3.predictable]
print(f"{len(q3)} first-time pairings, {int(q3.linked.sum())} linked, {len(pred)} predictable, "
      f"{int((pred.movers != '').sum())} of those with a mover:")
print(pred[["season", "lineage", "A", "B", "graph_distance", "movers"]].to_string(index=False) if len(pred) else "  none")
