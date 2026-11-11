"""Masked-span reconstruction pretraining (PLAN P7.1, B12): the M1 trunk learns to fill in hidden stretches of a lap,
with no driver labels, and is then read by a linear probe (C2 on its pooled output) or fine-tuned (M4)."""
import time

import numpy as np
import pandas as pd
import torch


def masked_recon_loss(trunk, decoder, x, frac=0.3, span=32):
    keep = (torch.rand(x.shape[0], 1, x.shape[2] // span) > frac).repeat_interleave(span, 2)   # (B, 1, T)
    recon = decoder(trunk(x * keep))
    return (((recon - x) ** 2) * ~keep).sum() / ((~keep).sum() * x.shape[1])  # loss on masked positions only


def pretrain(trunk, decoder, data, idx, epochs=20, lr=1e-3, bs=256, seed=0, log=print):
    """B12's objective over the laps idx with AdamW (weight decay 1e-2, as in B13's trainer). The masks come from
    torch's generator, seeded here. Returns the mean loss per epoch: E11's check is that it falls."""
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    opt = torch.optim.AdamW(list(trunk.parameters()) + list(decoder.parameters()), lr, weight_decay=1e-2)
    hist = []
    for ep in range(epochs):
        t0 = time.time(); perm = rng.permutation(idx); tot = 0.0
        for k in range(0, len(perm), bs):
            x = data.batch(perm[k:k + bs])[0]
            loss = masked_recon_loss(trunk, decoder, x)
            opt.zero_grad(); loss.backward(); opt.step(); tot += loss.item() * len(x)
        hist.append(dict(epoch=ep, loss=tot / len(perm), sec=time.time() - t0))
        log(f"epoch {ep + 1} reconstruction loss {hist[-1]['loss']:.4f} {hist[-1]['sec']:.0f} s")
    return pd.DataFrame(hist)


def pooled(trunk, data, idx, bs=1024):
    """The frozen trunk's output averaged over the length: one 4w-d (128-d) vector per lap, for the probe."""
    trunk.eval(); idx = np.sort(idx); out = []
    with torch.no_grad():
        for k in range(0, len(idx), bs):
            out.append(trunk(data.batch(idx[k:k + bs])[0]).mean(-1))
    trunk.train()
    return torch.cat(out).numpy(), idx
