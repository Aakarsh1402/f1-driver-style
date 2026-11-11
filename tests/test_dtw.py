"""Checks for f1style/dtw.py (P4.5, B8): the fast DTW equals B8 as printed, cell for cell.

    python tests/test_dtw.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style.dtw import dtw_all, dtw_all_b8, dtw_all_multi                      # noqa: E402

r = np.random.default_rng(0)
for L, ws in [(30, [0, 1, 2, 5, 29, 40]), (200, [0, 1, 10]), (1024, [0, 5, 50])]:
    A, B = r.normal(size=(4, L)).astype(np.float32), r.normal(size=(3, L)).astype(np.float32)
    for w in ws:
        assert np.array_equal(dtw_all(A, B, w), dtw_all_b8(A, B, w)), (L, w)
print("dtw_all equals B8 as printed (np.array_equal) for L 30, 200, 1024 and windows up to and past L")
A, B = r.normal(size=(5, 80)), r.normal(size=(6, 80))
assert np.allclose(dtw_all(A, B, 0), ((A[:, None] - B[None]) ** 2).sum(-1))       # Appendix G4
assert (dtw_all(A, B, 5) <= dtw_all(A, B, 0) + 1e-9).all()
assert np.array_equal(dtw_all_multi(A[..., None], B[..., None], 5), dtw_all(A, B, 5))
A3, B3 = r.normal(size=(4, 60, 3)), r.normal(size=(3, 60, 3))
assert np.allclose(dtw_all_multi(A3, B3, 0), ((A3[:, None] - B3[None]) ** 2).sum((-1, -2)))
print("w = 0 is squared Euclidean; a wider band never costs more; one-channel multi DTW = dtw_all")
print("all dtw checks passed")
