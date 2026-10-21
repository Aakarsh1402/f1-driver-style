"""Checks for f1style/data_torch.py (PLAN P5.1), on the pilot lap table, fold 0.

    python scripts/02_build_dataset.py --subset pilot      (once)
    python tests/test_data_torch.py
"""
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import laps as lp, splits                                        # noqa: E402
from f1style.data_torch import LapData, cap_laps, resample                    # noqa: E402
from f1style.paths import proc                                                # noqa: E402

torch.set_num_threads(8)
laps = lp.load_laps(proc("pilot")); X = lp.load_X(proc("pilot"))
f = splits.load_split("t1_folds.json")["0"]
drivers = sorted(laps.driver.unique())
rs = laps.clean & laps.ses.isin(["R", "S"])
tr = np.flatnonzero(rs & laps.fold_group.isin(f["train"]))
te = np.flatnonzero(laps.clean & laps.fold_group.isin(f["test"]))
print(f"fold 0: {len(tr)} training laps, {len(te)} clean test laps, {len(drivers)} drivers")

# 1. shapes: (B, 2·len(channels), T), or (B, len(channels), T) without centring
for kw, shape in [({}, (256, 10, 1024)), (dict(channels=(0, 1, 2)), (256, 6, 1024)),
                  (dict(centring="none"), (256, 5, 1024)), (dict(centring="team"), (256, 10, 1024)),
                  (dict(channels=(3, 4), centring="none"), (256, 2, 1024)), (dict(grid=200), (256, 10, 200))]:
    d = LapData(laps, X, tr, drivers, **kw)
    x, y, m, idx = d.batch(np.random.default_rng(0).choice(te, 256, replace=False))
    assert tuple(x.shape) == shape and x.dtype == torch.float32, (kw, x.shape)
    assert y.dtype == torch.long and tuple(m.shape) == (256, len(drivers)) and bool(m[np.arange(256), y].all())
    assert np.isfinite(x.numpy()).all() and (np.diff(idx) > 0).all()
    print(f"shape {kw or 'default'}: {tuple(x.shape)}")

# 2. statistics come only from train_idx: overwrite every lap of the test and validation circuits with noise;
#    μ, σ and σ_r must not move (the group means use all laps of a session, but no session spans two circuits)
other = np.flatnonzero(~laps.fold_group.isin(f["train"]).to_numpy())
Xn = np.array(X); Xn[other] = np.random.default_rng(1).normal(0, 500, Xn[other].shape)
for kw in [{}, dict(centring="team"), dict(grid=200), dict(centring="none")]:
    a, b = LapData(laps, X, tr, drivers, **kw), LapData(laps, Xn, tr, drivers, **kw)
    for s in ["mu", "sd"] + (["sdr"] if kw.get("centring") != "none" else []):
        assert np.array_equal(getattr(a, s), getattr(b, s)), (kw, s)
print(f"statistics unchanged when the {len(other)} test/validation-circuit laps are replaced by noise")

# 3. the 200-point grid equals np.interp at the new bin centres, lap by lap and channel by channel
x = X[te[:20]].astype(np.float32)
src, dst = (np.arange(1024) + 0.5) / 1024, (np.arange(200) + 0.5) / 200
ref = np.stack([np.stack([np.interp(dst, src, x[i, :, c]) for c in range(5)], 1) for i in range(len(x))])
assert np.allclose(resample(x, 200), ref, atol=1e-3), np.abs(resample(x, 200) - ref).max()
print(f"resample(200) = np.interp, max diff {np.abs(resample(x, 200) - ref).max():.1e}")

# 4. max_laps_per_driver_session
cap = cap_laps(laps, tr, 25, seed=0)
n = laps.iloc[cap].groupby(["session_id", "driver"]).size()
assert n.max() <= 25 and np.isin(cap, tr).all() and np.array_equal(cap, cap_laps(laps, tr, 25, seed=0))
assert not np.array_equal(cap, cap_laps(laps, tr, 25, seed=1))
print(f"cap 25: {len(tr)} -> {len(cap)} training laps, max {n.max()} per driver-session")

# 5. a batch of 256 builds in <= 50 ms on mains (PLAN G4: 7-15 ms)
for kw in [{}, dict(grid=200)]:
    d = LapData(laps, X, tr, drivers, **kw); rng = np.random.default_rng(2); ms = []
    for _ in range(50):
        b = rng.choice(tr, 256, replace=False); t0 = time.perf_counter(); d.batch(b); ms.append(1000 * (time.perf_counter() - t0))
    print(f"batch of 256 {kw or 'default'}: median {np.median(ms):.1f} ms, max {np.max(ms):.1f} ms")
    assert np.median(ms) <= 50

print("\nall data_torch checks passed")
