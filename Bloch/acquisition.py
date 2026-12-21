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
