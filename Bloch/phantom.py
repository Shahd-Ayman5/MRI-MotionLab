"""3D Shepp-Logan phantom (mrtwin) as an MRzero phantom.

Stand-in for Person 1's module: anything that returns an
mr0.VoxelGridPhantom can replace load_phantom().
"""
import MRzeroCore as mr0
import numpy as np
import torch
from mrtwin import shepplogan_phantom

from config import FIELD_STRENGTH, FOV, MATRIX, T1, T2, T2DASH


def load_phantom(configuration="T", n=MATRIX, fov=FOV):
    """Return an n^3 phantom with axes (x, y, z).

    configuration "T": tissue-dependent T1/T2/T2' from mrtwin.
    configuration "U": same PD, uniform T1/T2/T2' from config.py.
    """
    if configuration not in ("U", "T"):
        raise ValueError("configuration must be 'U' or 'T'")

    maps = shepplogan_phantom(
        ndim=3, shape=n, B0=FIELD_STRENGTH, segtype=False, cache=False
    )
    # mrtwin arrays are (z, y, x); MRzero uses (x, y, z)
    pd, t1, t2, t2star = (
        np.asarray(m).transpose(2, 1, 0) for m in (maps.M0, maps.T1, maps.T2, maps.T2s)
    )
    tissue = pd > 0
    if configuration == "U":
        t1, t2, t2dash = T1 * tissue, T2 * tissue, T2DASH * tissue
    else:
        t1, t2, t2star = t1 / 1000, t2 / 1000, t2star / 1000  # ms -> s
        t2dash = np.zeros_like(t2)
        t2dash[tissue] = 1 / (1 / t2star[tissue] - 1 / t2[tissue])

    affine = torch.diag(torch.tensor([fov / n * 1000] * 3 + [1.0]))[:3]  # mm
    affine[:, 3] = -(n // 2) * fov / n * 1000  # voxel n//2 at the isocentre
    ones = torch.ones(1, n, n, n)
    return mr0.VoxelGridPhantom(
        PD=pd.copy(), T1=t1, T2=t2, T2dash=t2dash,
        D=torch.zeros(n, n, n), B0=torch.zeros(n, n, n),
        B1=ones, coil_sens=ones, affine=affine,
    )
