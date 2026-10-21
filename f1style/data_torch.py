"""Normalised (C, T) model inputs built on the fly from the float16 lap array (PLAN §3.4, B13)."""
import numpy as np
import torch

from .classical import teammate_mask


def group_means(laps, X, key="session_id"):
    """Mean trace over the clean laps of each group (session or team-session); returns (means, group index per lap)."""
    names, idx = np.unique(laps[key].to_numpy(), return_inverse=True)
    M = np.zeros((len(names), X.shape[1], X.shape[2]), np.float32); clean = laps.clean.to_numpy()
    for g in range(len(names)):
        r = np.flatnonzero((idx == g) & clean)
        M[g] = X[r if len(r) else np.flatnonzero(idx == g)].astype(np.float32).mean(0)
    return M, idx


def resample(x, T):
    """(n, 1024, C) -> (n, T, C): np.interp at the bin centres (i + 0.5)/T of the 1024 bin centres (P5.1, E23).
    Every new centre lies between two old ones, so this is np.interp written once for all laps and channels."""
    src = (np.arange(x.shape[1]) + 0.5) / x.shape[1]; dst = (np.arange(T) + 0.5) / T
    j = np.searchsorted(src, dst); w = ((dst - src[j - 1]) / (src[j] - src[j - 1]))[:, None].astype(np.float32)
    return x[:, j - 1] * (1 - w) + x[:, j] * w


def cap_laps(laps, idx, k, seed=0):
    """max_laps_per_driver_session: at most k of the laps idx per (session, driver), drawn with the seed."""
    rng = np.random.default_rng(seed)
    groups = laps.iloc[idx].groupby(["session_id", "driver"]).indices.values()
    return np.sort(np.concatenate([idx[r] if len(r) <= k else rng.choice(idx[r], k, replace=False) for r in groups]))


class LapData:
    """Normalised (C, T) inputs built on the fly (§3.4). Statistics come from train_idx only.
    centring: "session" (m_s), "team" (the team-session's mean, both teammates; label-free) or "none".
    grid: 1024, or 200 for E23 (lap and group mean resampled before normalising)."""
    def __init__(self, laps, X, train_idx, drivers, channels=(0, 1, 2, 3, 4), centring="session", seed=0, grid=1024):
        self.X, self.ch, self.centring, self.grid = X, list(channels), centring, grid
        self.y = laps.driver.map({d: i for i, d in enumerate(drivers)}).to_numpy()
        self.mask = teammate_mask(laps, drivers)
        if centring != "none":
            self.M, self.g = group_means(laps, X, "session_id" if centring == "session" else "team_session")
            if grid != X.shape[1]:
                self.M = resample(self.M, grid)
        sub = np.sort(np.random.default_rng(seed).choice(train_idx, min(5000, len(train_idx)), replace=False))
        assert np.isin(sub, train_idx).all()          # μ, σ and σ_r never see a validation or test lap
        x = self.laps(sub)
        self.mu, self.sd = x.mean((0, 1)), x.std((0, 1)) + 1e-6
        if centring != "none":
            self.sdr = (x - self.M[self.g[sub]][:, :, self.ch]).std((0, 1)) + 1e-6
    def laps(self, idx):
        x = self.X[idx].astype(np.float32)[:, :, self.ch]
        return resample(x, self.grid) if self.grid != x.shape[1] else x
    def batch(self, idx):
        idx = np.sort(idx); x = self.laps(idx)
        parts = [(x - self.mu) / self.sd]
        if self.centring != "none":
            parts.append((x - self.M[self.g[idx]][:, :, self.ch]) / self.sdr)
        z = np.ascontiguousarray(np.concatenate(parts, 2).transpose(0, 2, 1))
        return torch.from_numpy(z), torch.from_numpy(self.y[idx]), torch.from_numpy(self.mask[idx]), idx
