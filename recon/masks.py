"""Evaluation masks, built from the phantom only (never from reconstructed images).

All volumes use the simulator axes (x, y, z). Poses follow Person 3's convention
(array axes of the reference volume, which is (z, y, x)); they are applied the way
the authors' code and kspace/tests/helpers.reference_signal apply them.

* tissue: PD > 0. Leaves out the ventricles (PD = 0 inside the brain).
* head:   PD > 0 with the enclosed holes filled = the phantom's labels 1-4.
* motion envelope: the head in every pose of the comparison set, plus a margin.
"""
import numpy as np
from scipy import ndimage


def tissue(pd):
    """Voxels with signal, PD > 0."""
    return np.asarray(pd) > 0


def head(pd):
    """The whole object: tissue plus the PD = 0 regions it encloses (ventricles)."""
    return ndimage.binary_fill_holes(tissue(pd))


def move(volume, pose):
    """`volume` (x, y, z) in `pose`, as the authors' code moves the phantom.

    The reference applies ``affine_transform`` on (z, y, x) arrays, so transpose,
    move and transpose back. Linear interpolation.
    """
    from motion.transforms import apply_pose_volume
    zyx = np.asarray(volume, dtype=float).transpose(2, 1, 0)
    return apply_pose_volume(zyx, pose, order=1).transpose(2, 1, 0)


def motion_envelope(head_mask, poses, margin=1):
    """`head_mask` united with itself in every pose, then dilated by `margin` voxels.

    A moved voxel counts as inside where the interpolated mask is above 0.5.
    """
    envelope = np.asarray(head_mask, dtype=bool).copy()
    poses = np.atleast_2d(np.asarray(poses, dtype=float))
    for pose in np.unique(poses, axis=0):
        if pose.any():
            envelope |= move(head_mask, pose) > 0.5
    if margin:
        envelope = ndimage.binary_dilation(envelope, iterations=margin)
    return envelope


def evaluation_mask(pd, pose_sets, margin=1):
    """Main evaluation mask: the head's envelope over every pose of every scenario.

    `pose_sets` is an iterable of (P, 6) pose arrays, e.g. the ``poses`` of all the
    scenarios that will be compared. Use one mask for all of them.
    """
    poses = [np.atleast_2d(p) for p in pose_sets]
    stacked = np.concatenate(poses) if poses else np.zeros((1, 6))
    return motion_envelope(head(pd), stacked, margin)
