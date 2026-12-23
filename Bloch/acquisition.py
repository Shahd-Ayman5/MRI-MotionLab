"""Cartesian readout order and k-space sorting. Stand-in for Person 4's module."""
import numpy as np

from config import MATRIX


def cartesian_order(n=MATRIX):
    """Default readout order: (n*n, 2) integers (ky, kz), kz running fastest."""
    k = np.arange(n) - n // 2
    return np.stack(np.meshgrid(k, k, indexing="ij"), axis=-1).reshape(-1, 2)


def to_kspace(signal, order, n=MATRIX):
    """Sort samples into a centred k-space array with axes (kx, ky, kz)."""
    order = np.asarray(order)
    kspace = np.zeros((n, n, n), dtype=np.complex64)
    kspace[:, order[:, 0] + n // 2, order[:, 1] + n // 2] = signal.reshape(len(order), n).T
    return kspace


GOLDEN_ANGLE = np.pi * (np.sqrt(5) - 1) / 2   # 111.25 deg, for spokes over 0..2pi


def radial_order(n=MATRIX, spokes=None, golden=True):
    """Stack-of-stars readout order: (spokes*n, 2) rows of (angle in radians, kz).

    spokes: spokes per kz partition; default ceil(pi/2 * n), the Nyquist number.
    golden: golden-angle increments, otherwise uniform over 0..pi.
    kz runs fastest, so each angle is acquired for all partitions in a row.
    """
    spokes = int(np.ceil(np.pi / 2 * n)) if spokes is None else spokes
    s = np.arange(spokes)
    angles = (s * GOLDEN_ANGLE) % (2 * np.pi) if golden else s * np.pi / spokes
    kz = np.arange(n) - n // 2
    a, z = np.meshgrid(angles, kz, indexing="ij")
    return np.stack([a.ravel(), z.ravel()], axis=-1)


def radial_coords(order, n=MATRIX):
    """k-space position of every sample in units of 1/fov: (readouts, n, 3) (kx, ky, kz)."""
    order = np.asarray(order, dtype=float)
    r = np.arange(n) - n // 2
    kx = np.cos(order[:, :1]) * r
    ky = np.sin(order[:, :1]) * r
    kz = np.broadcast_to(order[:, 1:], kx.shape)
    return np.stack([kx, ky, kz], axis=-1)
