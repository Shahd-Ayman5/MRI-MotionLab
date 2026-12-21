"""PD, T1, T2 and T2' maps of the paper's Shepp-Logan phantom.

:func:`build` is the one place the maps are made.  It returns a :class:`Phantom`
of plain NumPy arrays with axes ``(x, y, z)``; :mod:`phantom.mrzero` wraps that
for the Bloch simulator and :mod:`phantom.visualize` plots it.
"""
from dataclasses import dataclass

import numpy as np

from .shepplogan import (LABEL_NAMES, PAD_RATIO, ZERO_TOL, core_size,
                         label_map, paper_pd)
from .tissues import CONFIGS, NO_SIGNAL, T2DASH, check_config

__all__ = ["Phantom", "build", "DEFAULT_N", "DEFAULT_FOV"]

#: Grid and field of view of the proposal's Bloch pilot.
DEFAULT_N = 64
DEFAULT_FOV = 0.2  # metres


@dataclass
class Phantom:
    """Parameter maps of one phantom configuration.

    Every map has shape ``(n, n, n)`` with axes ``(x, y, z)``; `T1`, `T2` and
    `T2dash` are in seconds and are zero wherever `PD` is zero.  `labels` holds
    the constants of :mod:`phantom.shepplogan`.
    """
    PD: np.ndarray
    T1: np.ndarray
    T2: np.ndarray
    T2dash: np.ndarray
    labels: np.ndarray
    config: str
    n: int
    fov: float
    core: int

    @property
    def mask(self):
        """Voxels that carry signal."""
        return self.PD > 0

    @property
    def voxel_size(self):
        """Edge length of one voxel, in metres."""
        return self.fov / self.n

    def summary(self):
        """Rows of (label, name, voxel count, PD, T1 ms, T2 ms) per class."""
        rows = []
        for label in np.unique(self.labels):
            where = self.labels == label
            rows.append((
                int(label), LABEL_NAMES[int(label)], int(where.sum()),
                float(np.unique(self.PD[where])[0]),
                float(np.unique(self.T1[where])[0]) * 1000,
                float(np.unique(self.T2[where])[0]) * 1000,
            ))
        return rows

    def __str__(self):
        head = (f"Shepp-Logan phantom, config {self.config}, {self.n}^3, "
                f"core {self.core}, FOV {self.fov * 100:g} cm\n"
                f"{'label':>5}  {'tissue':<18}{'voxels':>8}{'PD':>6}"
                f"{'T1/ms':>8}{'T2/ms':>8}")
        rows = [f"{a:>5}  {b:<18}{c:>8}{d:>6.1f}{e:>8.0f}{f:>8.0f}"
                for a, b, c, d, e, f in self.summary()]
        return "\n".join([head, *rows])


def build(config="T", n=DEFAULT_N, fov=DEFAULT_FOV, t2dash=T2DASH, core=None):
    """Build the PD, T1, T2 and T2' maps of one configuration.

    Args:
        config: ``"U"`` for uniform relaxation times, ``"T"`` for the
            tissue-dependent ones.  Both share exactly the same PD map.
        n: grid size; the phantom is ``n**3``.
        fov: field of view in metres, along each axis.
        t2dash: T2' in seconds, uniform (see :mod:`phantom.tissues`).
        core: Shepp-Logan size before zero-padding.  The default keeps the
            paper's 1.3 object-to-grid ratio; pass ``core=100, n=130`` to
            rebuild the paper's own phantom.

    Returns:
        Phantom: maps with axes ``(x, y, z)``.
    """
    check_config(config)
    core = core_size(n, PAD_RATIO) if core is None else core

    # (z, y, x) from SigPy and the paper -> (x, y, z) for the Bloch simulator
    labels, amplitude = label_map(core, n)
    labels = np.ascontiguousarray(labels.transpose(2, 1, 0))
    pd = np.ascontiguousarray(amplitude.transpose(2, 1, 0))
    pd[pd < ZERO_TOL] = 0.0  # see ZERO_TOL: cancels the 5.6e-17 ellipsoid residue

    t1, t2, t2d = (np.zeros_like(pd) for _ in range(3))
    for label, tissue in CONFIGS[config].items():
        where = labels == label
        t1[where], t2[where], t2d[where] = tissue.T1, tissue.T2, t2dash

    _verify(pd, t1, t2, t2d, labels, core, n)
    return Phantom(PD=pd, T1=t1, T2=t2, T2dash=t2d, labels=labels,
                   config=config, n=n, fov=fov, core=core)


def _verify(pd, t1, t2, t2dash, labels, core, n):
    """Check the maps voxel by voxel before anyone simulates with them."""
    if pd.shape != (n, n, n):
        raise RuntimeError(f"expected a {n}^3 phantom, got {pd.shape}")

    # The PD map must stay the paper's, so both approaches image one object.
    reference = paper_pd(core, n).transpose(2, 1, 0)
    error = np.abs(pd - reference).max()
    if error > ZERO_TOL:
        raise RuntimeError(
            f"PD map differs from the paper's sp.shepp_logan output by {error:.3g}")

    # Relaxation times belong to signal-carrying voxels and to no others.
    signal = pd > 0
    labelled = ~np.isin(labels, NO_SIGNAL)
    if not np.array_equal(signal, labelled):
        raise RuntimeError("PD > 0 and the tissue labels disagree")
    for name, m in (("T1", t1), ("T2", t2), ("T2dash", t2dash)):
        if (m[signal] <= 0).any():
            raise RuntimeError(f"{name} is not positive in every tissue voxel")
        if (m[~signal] != 0).any():
            raise RuntimeError(f"{name} is not zero outside the phantom")

    # The object must sit on the rotation centre, voxel n // 2, and keep the
    # paper's margin, or motion would rotate it into the edge of the grid.
    if signal[0].any() or signal[:, 0].any() or signal[:, :, 0].any():
        raise RuntimeError("the phantom touches the edge of the grid")
    centre = np.array(np.nonzero(signal)).mean(axis=1)
    if np.abs(centre - n // 2).max() > 1.0:
        raise RuntimeError(f"phantom centre {centre} is not on voxel {n // 2}")
