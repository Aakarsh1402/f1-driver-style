"""Teammate-masked head and the deep encoders: CNN, patch Transformer, InceptionTime-lite, SSL decoder (PLAN B5, B11, B11b, B12)."""
import torch.nn as nn
import torch.nn.functional as F


class DriverHead(nn.Module):
    def __init__(self, dim, n_drivers):
        super().__init__(); self.W = nn.Linear(dim, n_drivers, bias=False)
    def forward(self, z):
        return self.W(z)                              # raw logits; the mask is applied in the loss


class CNN:
    def __init__(self, *args, **kwargs):
        raise NotImplementedError("P5.2")


class PatchTransformer:
    def __init__(self, *args, **kwargs):
        raise NotImplementedError("P5.2")


class Inception:
    def __init__(self, *args, **kwargs):
        raise NotImplementedError("P5.2")


class InceptionLite:
    def __init__(self, *args, **kwargs):
        raise NotImplementedError("P5.2")


class Decoder:
    def __init__(self, *args, **kwargs):
        raise NotImplementedError("P5.2")


def masked_ce(logits, y, mask):                       # mask[i, d]: driver d is in lap i's team-session
    return F.cross_entropy(logits.masked_fill(~mask, -1e9), y)
