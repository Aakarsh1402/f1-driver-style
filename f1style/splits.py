"""Split definitions T1-T5 (PLAN §3.6, B14). T1 and T2a come from the manifest alone.

Split files in splits/ are committed and never regenerated: write_split refuses to change one.
"""
import json

import numpy as np

from .paths import SPLITS


def t1_folds(manifest, k=5):
    """Greedy circuit folds from session counts alone. Returns {"0": {"test", "val", "train"}, ...}."""
    n = manifest.ses.map({"R": 850, "S": 300, "Q": 0}).groupby(manifest.fold_group).sum()
    n = n.sort_index().sort_values(ascending=False, kind="stable")      # largest first, ties by name
    folds, tot = [[] for _ in range(k)], np.zeros(k)
    for g, laps in n.items():
        i = int(np.argmin(tot)); folds[i].append(g); tot[i] += laps
    out = {}
    for i in range(k):
        nxt = n[sorted(folds[(i + 1) % k])]
        val = sorted((nxt - nxt.median()).abs().sort_values(kind="stable").index[:3])
        out[str(i)] = dict(test=sorted(folds[i]), val=val, train=sorted(set(n.index) - set(folds[i]) - set(val)))
    return out


def t2a():
    """Unseen circuit and future season: T1's circuit folds, trained on 2018-23, tested on 2024-25."""
    return {"train_seasons": list(range(2018, 2024)), "test_seasons": [2024, 2025], "folds": "t1_folds.json"}


def write_split(name, obj):
    path = SPLITS / name
    text = obj.to_csv(index=False) if name.endswith(".csv") else json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text() != text:
        raise RuntimeError(f"{path} already exists with different content; split files are never regenerated")
    path.write_text(text)


def load_split(name):
    return json.loads((SPLITS / name).read_text())


def t2b_pairs(laps, tol=0.01):
    """T2b (§3.6): a pair (lineage, A, B) racing at circuit c in season y and again in y+1, both with clean R laps
    in a scorable team-session. Skipped if the circuit's median clean R lap length changed by more than 1% (a
    layout change); the 2020 Sakhir Outer race is out. Returns (pairs, layout changes that were skipped)."""
    r = laps[laps.clean & (laps.ses == "R") & laps.pair_season.notna() & (laps.circuit != "Sakhir Outer")]
    length = r.groupby(["circuit", "year"]).length_m.median()
    both = r.groupby(["circuit", "year", "pair_season"]).driver.nunique()
    both = both[both == 2].reset_index()
    ps = both.pair_season.str.split("_")
    both = both.assign(lineage=ps.str[1], A=ps.str[2], B=ps.str[3])[["circuit", "year", "lineage", "A", "B"]]
    nxt = both.assign(year=both.year - 1)                              # the same pair one season later
    pairs = both.merge(nxt, on=["circuit", "year", "lineage", "A", "B"])
    change = np.array([length[(c, y + 1)] / length[(c, y)] - 1 for c, y in zip(pairs.circuit, pairs.year)])
    skipped = pairs.assign(change=change)[np.abs(change) > tol].drop_duplicates(["circuit", "year"])
    keep = pairs[np.abs(change) <= tol].sort_values(["circuit", "year", "lineage"]).reset_index(drop=True)
    return keep, skipped[["circuit", "year", "change"]].reset_index(drop=True)


def t3_seasons(pairings):
    """T3 (§3.6): season -> the predictable first-time pairings [A, B] (from lineups.q3_pairings)."""
    p = pairings[pairings.predictable]
    return {str(s): [[a, b] for a, b in zip(g.A, g.B)] for s, g in p.groupby("season")}
