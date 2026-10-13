"""Classical models: per-pair C0/C1, the global teammate-masked LR (C2), centring (PLAN §3.8, B5)."""


def teammate_mask(*args, **kwargs):
    raise NotImplementedError("P4.1")


def centre(laps, cols):
    """Subtract each feature's mean over the session's clean laps; NaN becomes 0 (= the session mean)."""
    mean = laps[laps.clean].groupby("session_id")[cols].mean()
    return (laps[cols] - mean.reindex(laps.session_id).to_numpy()).fillna(0.0)


def fit_pair_models(*args, **kwargs):
    raise NotImplementedError("P4.1")


def fit_c2(*args, **kwargs):
    raise NotImplementedError("P4.1")


def c2_scores(*args, **kwargs):
    raise NotImplementedError("P4.1")
