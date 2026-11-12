"""One supervised training loop with early stopping on the validation circuits (PLAN B13)."""
import copy
import time

import numpy as np
import pandas as pd
import torch

from .models import masked_ce


def predict(model, data, idx, bs=1024):
    model.eval(); idx = np.sort(idx); out = []
    with torch.no_grad():
        for k in range(0, len(idx), bs):
            out.append(model(data.batch(idx[k:k + bs])[0]))
    model.train()
    return torch.cat(out).numpy(), idx


def masked_acc(model, data, idx):
    L, idx = predict(model, data, idx); L[~data.mask[idx]] = -np.inf
    return float((L.argmax(1) == data.y[idx]).mean())


def train_supervised(model, data, tr_idx, va_idx, lr, seed=0, max_epochs=15, patience=2, fixed_epochs=None,
                     warmup=False, log=print, clip=None, steps_per_epoch=None):
    """B13. steps_per_epoch (E12's equal updates, decisions 12 Nov): an "epoch" is that many batches of 256, drawn by
    cycling through fresh permutations of tr_idx, so a small training set gets as many updates and validation checks
    as the full one. None = one pass over tr_idx, as everywhere else (that path is unchanged)."""
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    opt = torch.optim.AdamW(model.parameters(), lr, weight_decay=1e-2)
    steps = max(1, len(tr_idx) // 256)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda st: min(1.0, (st + 1) / steps)) if warmup else None
    best, bad, state, hist = -1.0, 0, None, []
    stream = np.asarray(tr_idx)[:0]

    def next_batch():                                 # steps_per_epoch: one long stream of permutations, 256 at a time
        nonlocal stream
        while len(stream) < 256:
            stream = np.concatenate([stream, rng.permutation(tr_idx)])
        b, stream = stream[:256], stream[256:]
        return b
    for ep in range(fixed_epochs or max_epochs):
        t0 = time.time(); tot = 0.0; n = 0
        if steps_per_epoch is None:
            perm = rng.permutation(tr_idx); batches = (perm[k:k + 256] for k in range(0, len(perm), 256))
        else:
            batches = (next_batch() for _ in range(steps_per_epoch))
        for b in batches:
            x, y, m, _ = data.batch(b)
            loss = masked_ce(model(x), y, m); opt.zero_grad(); loss.backward()
            if clip:                                  # RNNs: cap the gradient norm (exploding gradients through time)
                torch.nn.utils.clip_grad_norm_(model.parameters(), clip)
            opt.step(); tot += loss.item() * len(y); n += len(y)
            if sched:
                sched.step()
        acc = masked_acc(model, data, va_idx) if fixed_epochs is None else np.nan
        hist.append(dict(epoch=ep, loss=tot / n, val_acc=acc, sec=round(time.time() - t0, 1))); log(hist[-1])
        if fixed_epochs is None:
            if acc > best:
                best, bad, state = acc, 0, copy.deepcopy(model.state_dict())
            else:
                bad += 1
                if bad >= patience:
                    break
    if state is not None:
        model.load_state_dict(state)
    return model, pd.DataFrame(hist)


def pair_scores(model, data, idx, laps, drivers):
    """s = logit_A - logit_B for each lap's pair-season (A = alphabetically first driver)."""
    L, idx = predict(model, data, idx); D = {d: i for i, d in enumerate(drivers)}
    ps = laps.pair_season.to_numpy()[idx]
    a = np.array([D[p.split("_")[2]] for p in ps]); b = np.array([D[p.split("_")[3]] for p in ps])
    return pd.DataFrame({"lap_uid": laps.lap_uid.to_numpy()[idx], "s": L[np.arange(len(idx)), a] - L[np.arange(len(idx)), b]})
