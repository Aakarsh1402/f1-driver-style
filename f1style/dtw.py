"""Banded DTW, vectorised over all (test, train) pairs (PLAN B8).

dtw_all_b8 is B8 as printed. It refills a whole (pairs, L + 1) array with inf at every step i, which at L = 1024 is
~100 GB of memory writes per call (20 s even at w = 0), so E15's 1024-point sweep would take ~17 h. dtw_all keeps the
same recurrence and the same operations on every cell, but sweeps the anti-diagonals, whose cells are independent,
so each diagonal is a few array operations. tests/test_dtw.py checks the two give identical arrays
(np.array_equal) (decisions 12 Nov)."""
import numpy as np


def dtw_all_b8(A, B, w):                             # A (n, L), B (m, L); squared cost; Sakoe-Chiba band w
    n, L = A.shape; m = B.shape[0]
    a = np.repeat(A, m, axis=0); b = np.tile(B, (n, 1))
    prev = np.full((len(a), L + 1), np.inf); prev[:, 0] = 0
    for i in range(1, L + 1):
        cur = np.full((len(a), L + 1), np.inf)
        for j in range(max(1, i - w), min(L, i + w) + 1):
            cur[:, j] = (a[:, i - 1] - b[:, j - 1]) ** 2 + np.minimum(np.minimum(prev[:, j], cur[:, j - 1]), prev[:, j - 1])
        prev = cur
    return prev[:, L].reshape(n, m)                  # w = 0 is plain squared Euclidean distance


def _dtw(cost, P, L, w):
    """B8's recurrence over P pairs, one anti-diagonal (i + j = d) at a time: its cells don't depend on each other, so
    each is a few array operations instead of up to 2w + 1 Python steps. Every cell gets the same operands in the same
    order as in B8, so the result is the same to the bit. cost(lo, hi, d) is the (hi - lo + 1, P) step cost of
    matching points i = lo..hi of A with points j = d - i of B. A diagonal's buffer is indexed by i (rows, so a slice
    is contiguous) and holds D[i, d - i]; outside the band, and at i = 0 or j = 0, D is inf (D[0, 0] = 0)."""
    bufs = [np.full((L + 2, P), np.inf) for _ in range(3)]
    bufs[0][0] = 0                                    # d = 0: D[0, 0]; d = 1 is all inf
    for d in range(2, 2 * L + 1):
        D2, D1, cur = bufs[(d - 2) % 3], bufs[(d - 1) % 3], bufs[d % 3]
        lo, hi = max(1, d - L, -((w - d) // 2)), min(L, d - 1, (d + w) // 2)     # |i - j| <= w, i.e. |2i - d| <= w
        cur[max(0, lo - 2):min(L + 2, hi + 3)] = np.inf            # what diagonal d - 3 left in this buffer
        if lo <= hi:
            cur[lo:hi + 1] = cost(lo, hi, d) + np.minimum(np.minimum(D1[lo - 1:hi], D1[lo:hi + 1]), D2[lo - 1:hi])
    return bufs[(2 * L) % 3][L]


def dtw_all(A, B, w):                                # A (n, L), B (m, L); identical to dtw_all_b8
    n, L = A.shape; m = B.shape[0]
    a = np.ascontiguousarray(np.repeat(A, m, axis=0).T); b = np.ascontiguousarray(np.tile(B, (n, 1)).T)   # (L, pairs)
    return _dtw(lambda lo, hi, d: (a[lo - 1:hi] - b[d - hi - 1:d - lo][::-1]) ** 2, n * m, L, w).reshape(n, m)


def dtw_all_multi(A, B, w):
    """P4.5 step 4, dependent multichannel DTW: A (n, L, C), B (m, L, C); one warping path for every channel, each step
    costing the squared differences summed over the channels."""
    n, L, _ = A.shape; m = B.shape[0]
    a = np.ascontiguousarray(np.repeat(A, m, axis=0).transpose(1, 0, 2))            # (L, pairs, C)
    b = np.ascontiguousarray(np.tile(B, (n, 1, 1)).transpose(1, 0, 2))
    return _dtw(lambda lo, hi, d: ((a[lo - 1:hi] - b[d - hi - 1:d - lo][::-1]) ** 2).sum(-1), n * m, L,
                w).reshape(n, m)
