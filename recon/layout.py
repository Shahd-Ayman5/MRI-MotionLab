"""Conversions between Person 4's data layout and the authors' layout. NumPy only.

Person 4 (kspace package), simulator axes (x, y, z):
    signal (R, S), one row per readout; readout r = spoke * n + (kz + n // 2)
    coords (R, S, 3) = (kx, ky, kz) in units of 1/FOV; kx = r sin(phi), ky = r cos(phi)
    valid  (R, S)    False where MRzero returns no signal
    kspace (n, n, n) Cartesian, axes (kx, ky, kz), centre at n // 2

Authors (paper/motion_sampling_simulations.py), array axes (z, y, x):
    Hybrid kdata (frames, kz, spokes_per_frame, S)
    coord_2d     (spokes, S, 2) = (ky, kx): column 0 = r cos(phi), column 1 = r sin(phi)
    Cartesian kdata summed over frames: (kz, ky, kx)
    images       (z, y, x)
"""
import numpy as np


def check_sos_order(order, n):
    """Raise ValueError unless `order` is Person 4's Stack-of-Stars order.

    Every kz partition of a spoke is acquired together, kz from -n/2 upwards,
    spokes in increasing order: readout r = spoke * n + (kz + n // 2).
    """
    order = np.asarray(order)
    if order.ndim != 2 or order.shape[1] != 2 or len(order) % n:
        raise ValueError(f"order must have shape (spokes * {n}, 2), got {order.shape}")
    r = np.arange(len(order))
    if not np.array_equal(order[:, 0], r // n):
        raise ValueError("spokes are not in acquisition order (spoke = readout // n)")
    if not np.array_equal(order[:, 1], r % n - n // 2):
        raise ValueError("kz partitions are not in order -n/2 ... n/2 - 1 within each spoke")


def _per_spoke(array, n, name):
    """(R, S, ...) -> (spokes, n_kz, S, ...), checking R is a multiple of n."""
    array = np.asarray(array)
    if array.shape[0] % n:
        raise ValueError(f"{name} has {array.shape[0]} readouts, not a multiple of n={n}")
    return array.reshape(array.shape[0] // n, n, *array.shape[1:])


def to_authors_sos(signal, n, frames):
    """Person 4 signal (spokes * n, S) -> authors' Hybrid kdata (frames, n, spf, S).

    The inverse of the reordering in kspace/tests/helpers.reference_signal.
    """
    per = _per_spoke(signal, n, "signal")               # (spokes, kz, S)
    spokes = per.shape[0]
    if spokes % frames:
        raise ValueError(f"{spokes} spokes do not divide into {frames} frames")
    spf = spokes // frames
    return per.reshape(frames, spf, n, per.shape[2]).transpose(0, 2, 1, 3)


def from_authors_sos(kdata):
    """Authors' Hybrid kdata (frames, n, spf, S) -> Person 4 signal (spokes * n, S)."""
    kdata = np.asarray(kdata)
    return kdata.transpose(0, 2, 1, 3).reshape(-1, kdata.shape[3])


def spoke_coords(coords, n):
    """(kx, ky) of every spoke, (spokes, S, 2), taken once per spoke.

    Raises ValueError if the kz partitions of a spoke do not share exactly the same
    (kx, ky) samples - the reconstruction relies on that.
    """
    per = _per_spoke(coords, n, "coords")[..., :2]      # (spokes, kz, S, 2)
    if not (per == per[:, :1]).all():
        raise ValueError("the kz partitions of a spoke have different (kx, ky) samples")
    return per[:, 0]


def coords_to_authors(coords, n):
    """Person 4 coords (R, S, 3) -> authors' coord_2d (spokes, S, 2) = (ky, kx)."""
    return spoke_coords(coords, n)[..., ::-1]


def spoke_valid(valid, n):
    """Valid mask per spoke, (spokes, S); raises if it differs between kz partitions."""
    per = _per_spoke(valid, n, "valid").astype(bool)
    if not (per == per[:, :1]).all():
        raise ValueError("the valid mask differs between kz partitions of a spoke")
    return per[:, 0]


def kspace_to_authors(kspace):
    """Cartesian k-space (kx, ky, kz) -> authors' (kz, ky, kx)."""
    return np.asarray(kspace).transpose(2, 1, 0)


def kspace_from_authors(kspace):
    """Authors' Cartesian k-space (kz, ky, kx) -> (kx, ky, kz)."""
    return np.asarray(kspace).transpose(2, 1, 0)


def image_from_authors(image):
    """Authors' image (z, y, x) -> simulator axes (x, y, z)."""
    return np.asarray(image).transpose(2, 1, 0)


def image_to_authors(image):
    """Image (x, y, z) -> authors' axes (z, y, x)."""
    return np.asarray(image).transpose(2, 1, 0)
