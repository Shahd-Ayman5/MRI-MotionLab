"""Hand the phantom to the Bloch simulator as an ``mr0.VoxelGridPhantom``.

MRzero is imported lazily, so :mod:`phantom.maps` and :mod:`phantom.visualize`
stay usable (and testable) without PyTorch installed.
"""
from .maps import DEFAULT_FOV, DEFAULT_N, build

__all__ = ["load_phantom", "to_mrzero"]


def to_mrzero(phantom):
    """Wrap a :class:`~phantom.maps.Phantom` as an ``mr0.VoxelGridPhantom``.

    Axes stay ``(x, y, z)``, relaxation times stay in seconds, and the affine is
    in millimetres with voxel ``n // 2`` on the isocentre - the point the motion
    module rotates the object about.  B0, B1, diffusion and coil sensitivity are
    the ideal values the proposal assumes.
    """
    import MRzeroCore as mr0
    import torch

    n, fov = phantom.n, phantom.fov
    voxel_mm = fov / n * 1000
    affine = torch.diag(torch.tensor([voxel_mm] * 3 + [1.0]))[:3]
    affine[:, 3] = -(n // 2) * voxel_mm  # voxel n // 2 at the isocentre
    ones = torch.ones(1, n, n, n)
    return mr0.VoxelGridPhantom(
        PD=phantom.PD.copy(), T1=phantom.T1.copy(), T2=phantom.T2.copy(),
        T2dash=phantom.T2dash.copy(),
        D=torch.zeros(n, n, n), B0=torch.zeros(n, n, n),
        B1=ones, coil_sens=ones, affine=affine,
    )


def load_phantom(config="T", n=DEFAULT_N, fov=DEFAULT_FOV, **kwargs):
    """The paper's Shepp-Logan phantom, ready for MRzero.

    `config` is ``"U"`` (uniform T1/T2) or ``"T"`` (tissue classes); both share
    the same PD map.  Remaining arguments go to :func:`phantom.maps.build`.
    Use that function directly when you want the NumPy maps instead.
    """
    return to_mrzero(build(config, n, fov, **kwargs))
