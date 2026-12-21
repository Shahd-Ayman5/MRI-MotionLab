"""Cartesian and Stack-of-Stars trajectories in acquisition order (spec section 4).

Coordinates are (kx, ky, kz) in units of 1/FOV, on the simulator's (x, y, z) axes.
The formulas follow generate_kspace() and gen_radial_coords() of the reference code,
whose arrays are (z, y, x).
"""
from dataclasses import dataclass

import numpy as np

SMOOTH, NON_SMOOTH = "smooth", "non-smooth"
CARTESIAN, SOS = "cartesian", "sos"  # the names motion.readouts_per_frame() uses
CARTESIAN_SEED = 0                   # np.random.default_rng(0) in the reference
TINY_GOLDEN = 1.61803398875 + 2      # tiny golden angle, level 3, as in the reference


@dataclass(frozen=True)
class Trajectory:
    """One row per readout, in the order they are acquired."""
    kind: str            # "cartesian" | "sos"
    ordering: str        # "smooth" | "non-smooth"
    n: int               # matrix size
    order: np.ndarray    # (readouts, 2) integers: (ky, kz) or (spoke, kz)
    coords: np.ndarray   # (readouts, samples, 3): (kx, ky, kz)

    @property
    def n_readouts(self):
        return self.coords.shape[0]

    @property
    def n_samples(self):
        return self.coords.shape[1]

    @property
    def motion_unit(self):
        """Index that motion frames are counted in: the line, or the spoke for SoS."""
        return self.order[:, 0] if self.kind == SOS else np.arange(self.n_readouts)

    @property
    def valid(self):
        """False where MRzero returns no signal: |kx| or |ky| beyond N/2 (spec section 7)."""
        # The tolerance only absorbs rounding, e.g. the tip of a 45 degree spoke.
        return np.abs(self.coords[..., :2]).max(axis=-1) <= self.n / 2 + 1e-4


def _check_args(n, ordering):
    if n < 2 or n % 2:
        raise ValueError(f"n must be even, got {n}")
    if ordering not in (SMOOTH, NON_SMOOTH):
        raise ValueError(f"ordering must be {SMOOTH!r} or {NON_SMOOTH!r}, got {ordering!r}")


def cartesian(n, ordering):
    """N*N readouts along kx."""
    _check_args(n, ordering)
    position = np.arange(n * n)
    if ordering == SMOOTH:
        ky, kz = position // n, position % n
    else:
        # ky and kz swap roles here: the reference transposes only the smooth mask.
        line = np.random.default_rng(CARTESIAN_SEED).permutation(n * n)
        ky, kz = line % n, line // n
    order = np.stack([ky, kz], axis=1) - n // 2
    return Trajectory(CARTESIAN, ordering, n, order, _cartesian_coords(order, n))


def _cartesian_coords(order, n):
    coords = np.empty((len(order), n, 3), dtype=np.float32)
    coords[..., 0] = np.arange(n) - n // 2
    coords[..., 1:] = order[:, None, :]
    return coords


def spoke_angles(n_spokes, ordering):
    """Spoke angles in degrees, measured from the ky axis."""
    spoke = np.arange(n_spokes)
    if ordering == SMOOTH:
        return spoke * 180.0 / n_spokes
    return 180.0 * spoke / TINY_GOLDEN % 180


def spoke_radii(n):
    """Signed sample positions along a spoke, 2x oversampled, reaching the grid corner."""
    return np.linspace(-0.5, 0.5, int(np.sqrt(2) * n * 2)) * np.sqrt(2) * n


def stack_of_stars(n, ordering, n_spokes):
    """Every kz partition of a spoke, then the next spoke.

    `n_spokes` is motion.readouts_per_frame("sos", n, F) * F (200 for n=64, F=100).
    """
    _check_args(n, ordering)
    if n_spokes < 1:
        raise ValueError("n_spokes must be positive")
    order = np.stack([np.repeat(np.arange(n_spokes), n),
                      np.tile(np.arange(n) - n // 2, n_spokes)], axis=1)
    phi = np.deg2rad(spoke_angles(n_spokes, ordering))[order[:, 0], None]
    r = spoke_radii(n)
    coords = np.empty((len(order), len(r), 3), dtype=np.float32)
    coords[..., 0] = r * np.sin(phi)
    coords[..., 1] = r * np.cos(phi)
    coords[..., 2] = order[:, 1:]
    return Trajectory(SOS, ordering, n, order, coords)


def save_trajectory(path, trajectory):
    np.savez_compressed(path, trajectory=trajectory.kind, ordering=trajectory.ordering,
                        n=trajectory.n, order=trajectory.order, coords=trajectory.coords)


def load_trajectory(path):
    """Load coordinates written by save_trajectory() or pipeline.save(), with checks.

    The reference's Sampling_pattern_*.npy files are not accepted: they do not
    keep the acquisition order (spec section 4).
    """
    if not str(path).endswith(".npz"):
        raise ValueError("expected an .npz trajectory file; the reference "
                         "Sampling_pattern_*.npy files do not keep the acquisition order")
    with np.load(path) as data:
        missing = {"trajectory", "ordering", "n", "order", "coords"} - set(data.files)
        if missing:
            raise ValueError(f"{path} has no {sorted(missing)}")
        trajectory = Trajectory(str(data["trajectory"]), str(data["ordering"]), int(data["n"]),
                                data["order"], data["coords"])
    check(trajectory)
    return trajectory


def check(trajectory):
    """Raise ValueError unless shape, range, readout count and order are consistent."""
    t, n = trajectory, trajectory.n
    _check_args(n, t.ordering)
    if t.kind not in (CARTESIAN, SOS):
        raise ValueError(f"unknown trajectory {t.kind!r}")
    if t.coords.ndim != 3 or t.coords.shape[2] != 3 or t.order.shape != (len(t.coords), 2):
        raise ValueError(f"bad shapes: coords {t.coords.shape}, order {t.order.shape}")
    if not np.issubdtype(t.order.dtype, np.integer) or not np.isfinite(t.coords).all():
        raise ValueError("order must hold integers and coords must be finite")
    if t.kind == CARTESIAN:
        count, samples = n * n, n
    else:
        count, samples = (int(t.order[:, 0].max()) + 1) * n, int(np.sqrt(2) * n * 2)
    if t.coords.shape[:2] != (count, samples):
        raise ValueError(f"expected {count} readouts of {samples} samples, "
                         f"got {t.coords.shape[:2]}")
    if t.order[:, 1].min() < -n // 2 or t.order[:, 1].max() >= n // 2:
        raise ValueError("kz is out of range")
    if len(np.unique(t.order, axis=0)) != count:
        raise ValueError("a readout is missing or repeated")
    if t.kind == CARTESIAN:
        if t.order[:, 0].min() < -n // 2 or t.order[:, 0].max() >= n // 2:
            raise ValueError("ky is out of range")
        if not np.allclose(t.coords, _cartesian_coords(t.order, n), atol=1e-3):
            raise ValueError("coords do not match order")
    else:
        if not np.array_equal(t.order[:, 0], np.arange(count) // n):
            raise ValueError("all kz partitions of a spoke must be acquired together")
        if not np.allclose(t.coords[..., 2], t.order[:, 1:], atol=1e-3):
            raise ValueError("coords do not match order")
        radius = np.hypot(t.coords[..., 0], t.coords[..., 1])
        if not np.allclose(radius, np.abs(spoke_radii(n)), atol=1e-3):
            raise ValueError("spoke samples are out of range or unevenly spaced")
