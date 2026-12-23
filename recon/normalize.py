"""Intensity scaling for the two kinds of comparison. NumPy only.

Within a pipeline (motion vs its own static image): one factor ``s`` from the
static image, applied to both images.

Across pipelines (Bloch vs Original): one least-squares factor ``alpha`` that maps
the Bloch magnitude onto the Original magnitude, fitted on the static pair and then
applied to every scenario.
"""
import numpy as np


def static_scale(static_mag, mask, q=99.0):
    """1 / (q-th percentile of the static magnitude inside `mask`)."""
    values = np.abs(np.asarray(static_mag))[np.asarray(mask, dtype=bool)]
    if values.size == 0:
        raise ValueError("the mask is empty")
    level = np.percentile(values, q)
    if not level > 0:
        raise ValueError("the static image is zero inside the mask")
    return float(1.0 / level)


def ls_scale(b, o, mask):
    """alpha >= 0 minimising ||mask * (alpha * b - o)||^2 for magnitudes b, o."""
    m = np.asarray(mask, dtype=bool)
    b, o = np.abs(np.asarray(b))[m].astype(float), np.abs(np.asarray(o))[m].astype(float)
    denominator = float(np.dot(b, b))
    if denominator == 0:
        raise ValueError("b is zero inside the mask")
    return max(float(np.dot(b, o)) / denominator, 0.0)
