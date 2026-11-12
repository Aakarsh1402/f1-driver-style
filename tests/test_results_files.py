"""The shared result files merge by union since 12 Nov (.gitattributes), so two laptops can append at once. Union never
fails, but it can keep both versions of a line: a duplicate summary row, or a duplicate key in summary_inputs.json
(which json.load would accept silently, the last copy winning). This test catches both, on every push."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
KEY = ["exp_id", "model", "variant", "seed", "split", "metric"]


def no_dup_pairs(pairs):
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    assert not dup, f"duplicate keys in summary_inputs.json: {dup}"
    return dict(pairs)


for sub in ["results", "results/pilot"]:
    f = ROOT / sub / "summary.csv"
    if f.exists():
        s = pd.read_csv(f)
        assert list(s.columns[:len(KEY)]) == KEY, f"{f}: unexpected header {list(s.columns)}"
        d = s[s.duplicated(KEY, keep=False)]
        assert d.empty, f"{f}: {len(d)} rows share a key, e.g.\n{d.head(4).to_string()}"
        print(f"ok {sub}/summary.csv: {len(s)} rows, no duplicate keys")
    j = ROOT / sub / "summary_inputs.json"
    if j.exists():
        json.loads(j.read_text(), object_pairs_hook=no_dup_pairs)
        print(f"ok {sub}/summary_inputs.json: valid, no duplicate keys")
for line in (ROOT / "docs/decisions.md").read_text().splitlines():
    assert not line.startswith(("<<<<<<< ", ">>>>>>> ")), "conflict markers in docs/decisions.md"
print("ok docs/decisions.md: no conflict markers")
sys.exit(0)
