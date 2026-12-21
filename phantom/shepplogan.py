"""The reference paper's 3D Shepp-Logan phantom, plus a tissue label map.

Geometry source: Schauman et al. (2025), ``paper/motion_sampling_simulations.py``,
``generate_phantom``::

    phantom = sp.resize(np.abs(sp.shepp_logan((s, s, s))), (int(s * 1.3),) * 3)

with ``s = 100``, so the paper's grid is 130**3.  We call the same SigPy
functions on the same grid, so :func:`paper_pd` is the paper's phantom voxel for
voxel; nothing here re-implements it.

SigPy builds the phantom by *adding* the amplitudes of ten ellipsoids, so a
voxel's intensity already identifies which structure it belongs to.
:func:`label_map` recovers that by evaluating the same ten ellipsoids
separately; :func:`check_labels` asserts the two agree.

Array axes are ``(z, y, x)`` here, the order SigPy and the paper use.
:mod:`phantom.maps` transposes to the ``(x, y, z)`` order the Bloch simulator
wants.
"""
import numpy as np
import sigpy as sp

# Private-ish SigPy tables, used so the ellipsoids here are by construction the
# ones sp.shepp_logan draws. check_labels() fails loudly if that ever breaks.
from sigpy.sim import rotation_matrix, sl_amps, sl_angles, sl_offsets, sl_scales

__all__ = [
    "BACKGROUND", "SKULL", "WHITE_MATTER", "GRAY_MATTER", "VENTRICLE",
    "LABEL_NAMES", "PAD_RATIO", "PAPER_CORE", "PAPER_GRID", "ZERO_TOL",
    "core_size", "paper_pd", "label_map", "check_labels",
]

#: Proton density below this counts as no tissue.  The amplitudes of the two
#: "black" ellipsoids cancel the brain's to 5.6e-17 instead of a clean 0, so a
#: bare ``PD > 0`` would call 1594 empty voxels tissue and then divide by their
#: zero T1.  :func:`phantom.maps.build` rounds anything this small to zero.
ZERO_TOL = 1e-9

#: Object-to-grid ratio of the paper: the phantom fills 1 / 1.3 of the field of
#: view, which is the room the object has to rotate without wrapping around.
PAD_RATIO = 1.3
#: Shepp-Logan size and padded grid used in the paper.
PAPER_CORE = 100
PAPER_GRID = int(PAPER_CORE * PAD_RATIO)  # 130

# Tissue labels.  The paper's phantom has exactly three structures with signal.
BACKGROUND = 0    # air, outside every ellipsoid
SKULL = 1         # bright outer shell, PD = 1.0
WHITE_MATTER = 2  # brain interior, PD = 0.2
GRAY_MATTER = 3   # central blob and the small dots, PD = 0.3
VENTRICLE = 4     # the two "black" ellipsoids: PD = 0, so they never signal

LABEL_NAMES = {
    BACKGROUND: "background",
    SKULL: "skull / scalp",
    WHITE_MATTER: "white matter",
    GRAY_MATTER: "gray matter",
    VENTRICLE: "ventricle (PD = 0)",
}

# Proton density of each label, i.e. the summed ellipsoid amplitudes.
LABEL_PD = {BACKGROUND: 0.0, SKULL: 1.0, WHITE_MATTER: 0.2, GRAY_MATTER: 0.3,
            VENTRICLE: 0.0}


def core_size(n, pad_ratio=PAD_RATIO):
    """Shepp-Logan size whose zero-padded grid is `n`.

    The paper goes the other way (``grid = int(core * 1.3)``), which cannot hit
    64 exactly: core 49 gives 63 and core 50 gives 65.  The proposal fixes the
    grid at 64**3, so we pick the core closest to the paper's ratio (49 for 64,
    a ratio of 1.306) and pad to exactly `n`.
    """
    core = round(n / pad_ratio)
    if not 0 < core <= n:
        raise ValueError(f"no Shepp-Logan core fits a grid of {n}")
    return core


def paper_pd(core=PAPER_CORE, grid=None):
    """Proton density on a `grid`**3 array, axes (z, y, x), values 0 to 1.

    This is the paper's one-liner.  `grid` defaults to the paper's
    ``int(core * 1.3)``; :func:`core_size` gives the core for a wanted grid.
    """
    grid = int(core * PAD_RATIO) if grid is None else grid
    if grid < core:
        raise ValueError(f"grid {grid} is smaller than the phantom core {core}")
    return np.abs(sp.resize(np.abs(sp.shepp_logan((core,) * 3)), (grid,) * 3))


def _ellipsoid_masks(core):
    """One boolean mask per Shepp-Logan ellipsoid, exactly as SigPy draws them.

    Mirrors ``sigpy.sim.phantom`` and ``sigpy.sim.ellipsoid``, but keeps the
    ellipsoids apart instead of summing their amplitudes.
    """
    shape = (core,) * 3
    low, high = -(core // 2), (core + 1) // 2
    z, y, x = np.mgrid[low:high, low:high, low:high]
    coords = np.stack((x.ravel() / core * 2, y.ravel() / core * 2, z.ravel() / core * 2))
    masks = []
    for scale, offset, angle in zip(sl_scales, sl_offsets, sl_angles):
        local = ((rotation_matrix(angle) @ coords - np.reshape(offset, (3, 1)))
                 / np.reshape(scale, (3, 1)))
        masks.append((np.sum(local**2, axis=0) <= 1).reshape(shape))
    return masks


def label_map(core=PAPER_CORE, grid=None):
    """Tissue label per voxel, same shape and axes as :func:`paper_pd`.

    Returns ``(labels, amplitude)``: `labels` holds the constants above and
    `amplitude` is the summed ellipsoid amplitude, which must equal the proton
    density.  Zero-padding outside the core is :data:`BACKGROUND`.
    """
    grid = int(core * PAD_RATIO) if grid is None else grid
    masks = _ellipsoid_masks(core)
    amplitude = sum(amp * mask for amp, mask in zip(sl_amps, masks))

    head = masks[0]  # every structure lies inside the outer ellipsoid
    labels = np.full((core,) * 3, BACKGROUND, dtype=np.int8)
    for label in (SKULL, WHITE_MATTER, GRAY_MATTER, VENTRICLE):
        labels[head & (np.abs(amplitude - LABEL_PD[label]) < ZERO_TOL)] = label

    missed = head & (labels == BACKGROUND)
    if missed.any():
        raise RuntimeError(
            f"{missed.sum()} voxels inside the phantom match no known amplitude; "
            "SigPy's Shepp-Logan definition has changed"
        )
    return sp.resize(labels, (grid,) * 3), np.abs(sp.resize(np.abs(amplitude), (grid,) * 3))


def check_labels(core=PAPER_CORE, grid=None, atol=1e-12):
    """Raise unless the label map reproduces :func:`paper_pd` voxel for voxel.

    This is the guard that keeps the label map honest: if SigPy's ellipsoid
    tables or its ``resize`` ever change, the two paths stop agreeing.
    """
    _, amplitude = label_map(core, grid)
    error = np.abs(amplitude - paper_pd(core, grid)).max()
    if error > atol:
        raise RuntimeError(
            f"label map disagrees with sp.shepp_logan by {error:.3g} (> {atol:g})"
        )
    return error
