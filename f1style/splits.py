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
    text = json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text() != text:
        raise RuntimeError(f"{path} already exists with different content; split files are never regenerated")
    path.write_text(text)


def load_split(name):
    return json.loads((SPLITS / name).read_text())


def t2b_pairs(*args, **kwargs):
    raise NotImplementedError("P2.5")


def t3_seasons(*args, **kwargs):
    raise NotImplementedError("P2.5")
