"""Teammate-masked head and the deep encoders: CNN, patch Transformer, RNN (LSTM/GRU), InceptionTime-lite, SSL decoder
(PLAN B5, B11, B11b, B12; the RNN is TODO T04)."""
import torch
import torch.nn as nn
import torch.nn.functional as F


class DriverHead(nn.Module):
    def __init__(self, dim, n_drivers):
        super().__init__(); self.W = nn.Linear(dim, n_drivers, bias=False)
    def forward(self, z):
        return self.W(z)                              # raw logits; the mask is applied in the loss


def masked_ce(logits, y, mask):                       # mask[i, d]: driver d is in lap i's team-session
    return F.cross_entropy(logits.masked_fill(~mask, -1e9), y)


def block(i, o, k, s):
    return nn.Sequential(nn.Conv1d(i, o, k, s, k // 2), nn.BatchNorm1d(o), nn.ReLU())


class CNN(nn.Module):                                # ~140k params with 50 driver rows
    def __init__(self, c_in=10, n_drivers=50, width=32):
        super().__init__(); w = width
        self.f = nn.Sequential(block(c_in, w, 9, 2), block(w, 2 * w, 7, 2), block(2 * w, 2 * w, 5, 1),
                               block(2 * w, 4 * w, 5, 2), block(4 * w, 4 * w, 3, 1))
        self.emb = nn.Linear(4 * w, 64); self.head = DriverHead(64, n_drivers)
    def embed(self, x):
        return self.emb(self.f(x).mean(-1))          # global average pool over distance
    def forward(self, x):
        return self.head(self.embed(x))


class Fused(nn.Module):                               # T03b: late fusion of lap-level features (E07 all_pace, E08 all_zf)
    """The last n_extra input channels are LapData's constant extra-feature channels. Their mean over the length is
    concatenated with the base encoder's 64-d embedding, and a new driver head reads the 64 + n_extra numbers."""
    def __init__(self, base, n_extra, n_drivers):
        super().__init__(); self.base, self.n = base, n_extra
        self.base.head = nn.Identity()                # the base's own head is replaced, not trained unused
        self.head = DriverHead(64 + n_extra, n_drivers)
    def embed(self, x):
        return torch.cat([self.base.embed(x[:, :-self.n]), x[:, -self.n:].mean(-1)], 1)
    def forward(self, x):
        return self.head(self.embed(x))


class PatchTransformer(nn.Module):                   # ~635k params
    def __init__(self, c_in=10, n_drivers=50, p=16, d=128, layers=3, heads=4, T=1024):
        super().__init__(); self.p, self.T = p, T
        self.proj = nn.Linear(c_in * p, d); self.pos = nn.Parameter(torch.zeros(1, T // p, d))
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, 0.1, batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers)
        self.emb = nn.Linear(d, 64); self.head = DriverHead(64, n_drivers)
    def embed(self, x):
        b = x.shape[0]
        z = x.unfold(2, self.p, self.p).permute(0, 2, 1, 3).reshape(b, self.T // self.p, -1)
        return self.emb(self.enc(self.proj(z) + self.pos).mean(1))
    def forward(self, x):
        return self.head(self.embed(x))


class RNN(nn.Module):                                # M7: bidirectional LSTM or GRU, ~73k (LSTM) / ~60k (GRU) params at h 64
    """A strided convolution turns the 1024 points into 256 steps of ~20 m (an RNN over all 1024 steps is ~6x slower
    on the CPU, and its gradients have to cross 1024 steps), then a bidirectional LSTM or GRU reads the lap.
    pool: "meanmax" = mean and max of the outputs over the lap; "last" = the forward state at the end and the
    backward state at the start (the textbook RNN classifier, kept as the first attempt)."""
    def __init__(self, cell="lstm", c_in=10, n_drivers=50, hidden=64, stem=4, pool="meanmax"):
        super().__init__(); self.pool = pool
        self.stem = (nn.Sequential(nn.Conv1d(c_in, 32, 2 * stem + 1, stride=stem, padding=stem), nn.BatchNorm1d(32),
                                   nn.ReLU()) if stem > 1 else nn.Identity())
        self.rnn = {"lstm": nn.LSTM, "gru": nn.GRU}[cell](32 if stem > 1 else c_in, hidden, batch_first=True,
                                                          bidirectional=True)
        self.emb = nn.Linear((4 if pool == "meanmax" else 2) * hidden, 64); self.head = DriverHead(64, n_drivers)
    def embed(self, x):
        o, h = self.rnn(self.stem(x).transpose(1, 2))   # o: (B, steps, 2 * hidden)
        if self.pool == "last":
            h = h[0] if isinstance(h, tuple) else h      # the LSTM also returns its cell state
            return self.emb(torch.cat([h[0], h[1]], 1))  # forward state after the last step, backward after the first
        return self.emb(torch.cat([o.mean(1), o.max(1).values], 1))
    def forward(self, x):
        return self.head(self.embed(x))


class Inception(nn.Module):
    def __init__(self, c_in, nf=32, ks=(9, 19, 39)):
        super().__init__()
        self.bottleneck = nn.Conv1d(c_in, nf, 1, bias=False)
        self.convs = nn.ModuleList([nn.Conv1d(nf, nf, k, padding=k // 2, bias=False) for k in ks])
        self.pool = nn.Sequential(nn.MaxPool1d(3, 1, 1), nn.Conv1d(c_in, nf, 1, bias=False))
        self.bn = nn.BatchNorm1d(nf * (len(ks) + 1))
    def forward(self, x):
        b = self.bottleneck(x)
        return F.relu(self.bn(torch.cat([c(b) for c in self.convs] + [self.pool(x)], 1)))


class InceptionLite(nn.Module):                      # M1b: stride-4 stem, 3 inception blocks, one residual
    def __init__(self, c_in=10, n_drivers=50, nf=32):
        super().__init__()
        self.stem = block(c_in, 4 * nf, 9, 4)          # 1024 -> 256 points
        self.blocks = nn.Sequential(Inception(4 * nf, nf), Inception(4 * nf, nf), Inception(4 * nf, nf))
        self.emb = nn.Linear(4 * nf, 64); self.head = DriverHead(64, n_drivers)
    def embed(self, x):
        h = self.stem(x)
        return self.emb(F.relu(self.blocks(h) + h).mean(-1))
    def forward(self, x):
        return self.head(self.embed(x))


class Decoder(nn.Module):                            # CNN.f output (B, 4w, T/8) -> (B, C, T)
    def __init__(self, c_out=10, width=32):
        super().__init__(); self.net = nn.Sequential(nn.Upsample(scale_factor=8), nn.Conv1d(4 * width, c_out, 5, padding=2))
    def forward(self, h):
        return self.net(h)
