"""Triplet metric learning with teammate hard negatives (PLAN P7.3, M5): the E03 CNN's 64-d embedding is trained so
that a driver's laps from other sessions sit nearer to their lap than the teammate's laps from the same session do.
Scoring is by prototypes (one per driver-season), and retrieval is evaluate.retrieval_metrics."""
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F


def triplet_tables(laps, idx):
    """Lookups over the training laps idx (row numbers of laps) for triplet_batch."""
    d, ts = laps.driver.to_numpy(), laps.team_session.to_numpy()
    by_driver = {k: idx[v] for k, v in pd.Series(d[idx]).groupby(d[idx]).indices.items()}
    by_ts = {}                                        # team_session -> {driver: rows}
    for (t, k), v in pd.Series(idx).groupby([ts[idx], d[idx]]).indices.items():
        by_ts.setdefault(t, {})[k] = idx[v]
    drivers = np.array(sorted(by_driver))
    others = {t: drivers[~np.isin(drivers, list(g))] for t, g in by_ts.items()}   # drivers of other teams
    return dict(driver=d, session=laps.session_id.to_numpy(), ts=ts, by_driver=by_driver, by_ts=by_ts, others=others)


def triplet_batch(T, anchors, rng, p_mate=0.7, tries=10):
    """(anchor, positive, negative) rows for the anchors (P7.3):
    - positive: a training lap of the same driver from a different session;
    - negative: with probability p_mate a lap of the anchor's teammate in the same session, when there is one;
      otherwise a lap of a random driver of another team (any session).
    An anchor whose driver has no training lap in another session is dropped."""
    a_, p_, n_ = [], [], []
    for i in anchors:
        d, ts = T["driver"][i], T["ts"][i]
        own = T["by_driver"][d]
        pos = next((j for j in own[rng.integers(len(own), size=tries)] if T["session"][j] != T["session"][i]), None)
        if pos is None:
            continue
        mates = [r for k, r in T["by_ts"][ts].items() if k != d]
        if mates and rng.random() < p_mate:
            r = mates[rng.integers(len(mates))]
        else:
            o = T["others"][ts]; r = T["by_driver"][o[rng.integers(len(o))]]
        a_.append(i); p_.append(pos); n_.append(r[rng.integers(len(r))])
    return np.array(a_, int), np.array(p_, int), np.array(n_, int)


def _batch(data, rows):
    """data.batch sorts its rows; this gives the inputs back in the order asked for (rows may repeat)."""
    x, _, _, srt = data.batch(rows)
    return x[torch.from_numpy(np.searchsorted(srt, rows))]


def train_triplet(model, data, T, idx, lr=5e-4, epochs=5, bs=256, margin=0.2, p_mate=0.7, seed=0, log=print):
    """TripletMarginLoss(margin) on L2-normalised model.embed outputs, batches of bs anchors from idx, AdamW (B13's weight
    decay), a fixed number of epochs (P7.3 has no early stopping). The driver head isn't trained; it isn't used."""
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    params = [p for n, p in model.named_parameters() if not n.startswith("head")]
    opt = torch.optim.AdamW(params, lr, weight_decay=1e-2)
    loss_fn = nn.TripletMarginLoss(margin=margin, reduction="none")
    model.train(); hist = []
    for ep in range(epochs):
        t0 = time.time(); perm = rng.permutation(idx); tot = act = n = 0.0
        for k in range(0, len(perm), bs):
            a, p, q = triplet_batch(T, perm[k:k + bs], rng, p_mate)
            if not len(a):
                continue
            z = F.normalize(model.embed(_batch(data, np.concatenate([a, p, q]))), dim=1)
            loss = loss_fn(z[:len(a)], z[len(a):2 * len(a)], z[2 * len(a):])
            opt.zero_grad(); loss.mean().backward(); opt.step()
            tot += loss.sum().item(); act += (loss > 0).sum().item(); n += len(a)
        hist.append(dict(epoch=ep, loss=tot / n, active=act / n, triplets=int(n), sec=round(time.time() - t0, 1)))
        log(hist[-1])
    return model, pd.DataFrame(hist)


def embed(model, data, idx, bs=1024):
    """Unit-length embeddings of the laps idx (sorted), in eval mode."""
    model.eval(); idx = np.sort(idx); out = []
    with torch.no_grad():
        for k in range(0, len(idx), bs):
            out.append(F.normalize(model.embed(data.batch(idx[k:k + bs])[0]), dim=1))
    model.train()
    return torch.cat(out).numpy(), idx


def prototypes(Z, driver, year):
    """One prototype per driver-season: the normalised mean of its laps' unit embeddings. Index (driver, year)."""
    P = pd.DataFrame(Z).groupby([np.asarray(driver), np.asarray(year)]).mean()
    P.index.names = ["driver", "year"]
    return P.div(np.linalg.norm(P.to_numpy(), axis=1), axis=0)


def prototype_scores(Z, pair_season, P):
    """s = cos(z, p_A) - cos(z, p_B), with p the driver-season prototypes of the lap's pair (A = first in pair_season).
    A driver with no training laps in that season uses the normalised mean of their other seasons' prototypes, and one
    with none at all a zero vector (cos 0). Returns s and the number of laps that needed a fallback."""
    pair_season = np.asarray(pair_season); s = np.zeros(len(Z)); n_fb = 0
    Pd = P.groupby(level="driver").mean(); Pd = Pd.div(np.linalg.norm(Pd.to_numpy(), axis=1), axis=0)

    def proto(d, y):
        if (d, y) in P.index:
            return P.loc[(d, y)].to_numpy(), False
        return (Pd.loc[d].to_numpy() if d in Pd.index else np.zeros(P.shape[1])), True

    for ps in np.unique(pair_season):
        rows = pair_season == ps; y = int(ps[:4]); A, B = ps.split("_")[2:4]
        (pa, fa), (pb, fb) = proto(A, y), proto(B, y)
        s[rows] = Z[rows] @ pa - Z[rows] @ pb; n_fb += rows.sum() * (fa or fb)
    return s, int(n_fb)
