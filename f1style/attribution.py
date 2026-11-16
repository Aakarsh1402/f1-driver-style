"""Integrated gradients and zone-level attribution mass (PLAN P9.1, B9)."""
import numpy as np
import torch

from .zones import OFF


def integrated_gradients(model, x, base, a, b, steps=32):
    alphas = torch.linspace(0, 1, steps).view(-1, 1, 1)
    path = (base + alphas * (x - base)).requires_grad_(True)    # (steps, C, T)
    logits = model(path)
    (logits[:, a] - logits[:, b]).sum().backward()
    return (x - base) * path.grad.mean(0, keepdim=True)         # (1, C, T); sum ≈ f(x) - f(base)
# base = the session-mean lap normalised the same way: first half (m_s - mu)/sigma, residual half 0


def session_base(data, i):
    """B9's baseline for lap row i: its session's mean lap, normalised as LapData.batch normalises a lap. The
    centred half is 0 because the mean lap minus the session mean is 0. Returns (1, C, T)."""
    m = data.M[data.g[i]][:, data.ch]                           # (T, channels)
    z = np.concatenate([(m - data.mu) / data.sd, np.zeros_like(m)], 1).T
    return torch.from_numpy(np.ascontiguousarray(z[None], dtype=np.float32))


def zone_mask(zone_rel, length_m, n=1024):
    """(zones, n) bool: the grid points inside each zone window, apex -300 m to +195 m (P9.1, as zones.OFF). A window
    that crosses the line wraps round, because the lap is a loop."""
    pos = (np.arange(n) + 0.5) / n * length_m
    d = (pos[None] - np.asarray(zone_rel)[:, None] * length_m + length_m / 2) % length_m - length_m / 2
    return (d >= OFF[0]) & (d <= OFF[-1])


def zone_mass(ig, zone_rel, length_m):
    """|IG| summed over channels, then over each zone window's grid points; the last entry is the rest of the lap
    ("straights"). ig: (C, T)."""
    a = np.abs(ig).sum(0)
    M = zone_mask(zone_rel, length_m, len(a))
    return np.append(M @ a, a[~M.any(0)].sum())
# zone_mass is right per zone (E22, F11), but its zones add up to more than the lap where two windows overlap, so a
# share built from their sum counts those points twice. Shares of the lap use zone_share.


def zone_share(a, zone_rel, length_m):
    """The share of a per-point map a (T,), a >= 0, that lies inside the union of the zone windows: each grid point
    counted once, however many windows hold it (T36). A uniform map gives the windows' coverage of the lap."""
    inside = zone_mask(zone_rel, length_m, len(a)).any(0)
    return float(a[inside].sum() / a.sum())
