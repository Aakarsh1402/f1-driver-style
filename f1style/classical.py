"""Classical models: per-pair C0/C1, the global teammate-masked LR (C2), centring (PLAN §3.8, B5)."""
import numpy as np
import pandas as pd
import torch
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .models import masked_ce


def teammate_mask(laps, drivers):
    D = {d: i for i, d in enumerate(drivers)}
    mask = np.zeros((len(laps), len(drivers)), bool)
    drv = laps.driver.to_numpy()
    for _, rows in laps.groupby("team_session").indices.items():
        mask[np.ix_(rows, sorted({D[d] for d in drv[rows]}))] = True
    return mask


def centre(laps, cols):
    """Subtract each feature's mean over the session's clean laps; NaN becomes 0 (= the session mean)."""
    mean = laps[laps.clean].groupby("session_id")[cols].mean()
    return (laps[cols] - mean.reindex(laps.session_id).to_numpy()).fillna(0.0)


def fit_c2(X, y, mask, lam, W0=None):
    """Global teammate-masked logistic regression: W (n_features, n_drivers), no bias, L-BFGS.
    W0 (T09's wet_ft): start from W0 and penalise lam * ||W - W0||^2 instead of lam * ||W||^2, a prior towards it."""
    W0 = torch.zeros(X.shape[1], mask.shape[1]) if W0 is None else torch.tensor(W0, dtype=torch.float32)
    W = W0.clone().requires_grad_(True)
    Xt, yt, mt = torch.tensor(X, dtype=torch.float32), torch.tensor(y), torch.tensor(mask)
    opt = torch.optim.LBFGS([W], max_iter=200, line_search_fn="strong_wolfe")
    def closure():
        opt.zero_grad(); loss = masked_ce(Xt @ W, yt, mt) + lam * ((W - W0) ** 2).sum(); loss.backward(); return loss
    opt.step(closure)
    return W.detach().numpy()


def c2_scores(X, W, a, b):                            # a, b: driver indices of each lap's A and B
    L = X @ W
    return L[np.arange(len(X)), a] - L[np.arange(len(X)), b]


def fit_pair_models(train, test, feats, seed=0, models=("C0", "C1-LR", "C1-LDA", "C1-SVM", "C1-RF"),
                    max_per_driver=None, c0_cols=("lap_time_s",)):
    """Per pair-season C0/C1. Each model scores ONLY its own pair-season's test laps (v1's bug was not doing this).
    max_per_driver (E28): train on exactly that many laps of each driver, drawn with default_rng(seed), so that
    a season with more races isn't more separable just from having more data; a pair-season with fewer is skipped.
    c0_cols (T03): the pace columns C0 sees; the default is the lap time alone, as in E01."""
    makers = {"C1-LR": lambda: LogisticRegression(C=0.3, max_iter=2000), "C1-LDA": LinearDiscriminantAnalysis,
              "C1-SVM": lambda: SVC(C=1, gamma="scale"),
              "C1-RF": lambda: RandomForestClassifier(300, min_samples_leaf=5, random_state=seed, n_jobs=8)}
    rng = np.random.default_rng(seed)
    out = []
    for ps, g in train[train.pair_season.notna()].groupby("pair_season"):
        if max_per_driver:
            rows = list(g.groupby("driver").indices.values())
            if len(rows) < 2 or min(map(len, rows)) < max_per_driver:
                continue
            g = g.iloc[np.sort(np.concatenate([rng.choice(r, max_per_driver, replace=False) for r in rows]))]
        t = test[test.pair_season == ps]
        y = (g.driver == ps.split("_")[2]).to_numpy()
        if len(g) < 100 or len(t) == 0 or y.all() or not y.any():
            continue
        for name, cols, make in [("C0", list(c0_cols), LogisticRegression)] + [(n, feats, m) for n, m in makers.items()]:
            if name not in models:
                continue
            sc = StandardScaler().fit(g[cols]); m = make().fit(sc.transform(g[cols]), y); Z = sc.transform(t[cols])
            s = m.predict_proba(Z)[:, 1] - 0.5 if name == "C1-RF" else m.decision_function(Z)
            out.append(pd.DataFrame({"lap_uid": t.lap_uid.to_numpy(), "model": name, "s": s}))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["lap_uid", "model", "s"])
