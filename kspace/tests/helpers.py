"""Shared by the integration tests."""
import numpy as np
from scipy.ndimage import affine_transform

from motion import pose_to_matrix

from . import reference


def blobs(n, centres=((3, 1, -2, 1.0), (-2, -3, 1, 0.6), (0, 3, 3, 0.4)), sigma=1.2):
    """Smooth, off-centre and asymmetric proton density, axes (x, y, z)."""
    grid = np.stack(np.meshgrid(*[np.arange(n) - n // 2] * 3, indexing="ij"), axis=-1)
    pd = sum(a * np.exp(-((grid - np.array(c)) ** 2).sum(-1) / (2 * sigma ** 2))
             for *c, a in centres)
    return np.where(pd < 1e-4, 0, pd).astype(np.float32)


def reference_signal(pd, data, engine):
    """What the authors' code samples for this scenario, shaped like data["signal"]."""
    n, smooth = data["n"], data["ordering"] == "smooth"
    volume = pd.transpose(2, 1, 0)  # (z, y, x)
    moving = np.array([affine_transform(volume, pose_to_matrix(pose, volume.shape))
                       for pose in engine.profile.poses])
    kspace = reference.generate_kspace(moving, data["trajectory"], smooth)
    if data["trajectory"] == "cartesian":
        ky, kz = (data["order"] + n // 2).T
        return kspace.sum(axis=0)[kz, ky]
    return kspace.transpose(0, 2, 1, 3).reshape(data["signal"].shape)


def relative_error(signal, expected, mask=...):
    """After one overall complex scale."""
    a, b = signal[mask].ravel(), expected[mask].ravel()
    return np.linalg.norm(a - np.vdot(b, a) / np.vdot(b, b) * b) / np.linalg.norm(a)
