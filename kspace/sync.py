"""Acquisition timing and motion synchronization (spec sections 5 and 6)."""
import warnings

import numpy as np

# Person 3's array axes 0/1/2 are the simulator's z/y/x (spec section 6, Q1).
AXIS_FLIP = np.eye(3)[::-1]


def echo_times(n_readouts, tr, te, dummies):
    """Nominal echo time of every readout in seconds; equals Bloch readout_times()."""
    return (dummies + np.arange(n_readouts)) * tr + te


def frames_and_poses(trajectory, engine, readouts_per_frame, n_frames=None):
    """Motion frame (readouts,) and pose (readouts, 6) of every readout.

    `readouts_per_frame` counts lines for Cartesian and spokes for Stack-of-Stars, as
    Person 3's function of the same name does. With `n_frames`, warn if some are unused.
    """
    unit = trajectory.motion_unit
    frame = np.asarray(engine.frame_of_readout(unit, readouts_per_frame))
    poses = np.asarray(engine.pose_per_readout(unit, readouts_per_frame), dtype=float)
    if n_frames is not None and n_frames > frame.max() + 1:
        warnings.warn(f"only {frame.max() + 1} of {n_frames} motion frames are used; "
                      "choose fewer frames for this matrix size", stacklevel=2)
    return frame, poses


class ReadoutClock:
    """Which readout is being acquired at a time on MRzero's own clock.

    MRzero sums the TR durations in float32, which drifts from the nominal time by more
    than one TR in a long scan. So sum them the same way and look times up; never use
    floor(t / TR).
    """

    def __init__(self, tr_durations, dummies):
        durations = np.asarray(tr_durations, dtype=np.float32)
        if durations.ndim != 1 or not 0 <= dummies < len(durations):
            raise ValueError("need a list of TR durations longer than the number of dummies")
        if not (durations > 0).all():
            raise ValueError("TR durations must be positive")
        ends = np.add.accumulate(durations, dtype=np.float32)
        self.starts = np.concatenate([np.zeros(1, np.float32), ends[:-1]])
        self.dummies = dummies
        self.n_readouts = len(durations) - dummies

    def readout_at(self, times):
        """Readout index; dummy TRs count as readout 0, so they hold its pose (frame 0)."""
        times = np.asarray(times, dtype=np.float32)
        if times.size and times.min() < 0:
            raise ValueError("negative time")
        tr_index = np.searchsorted(self.starts, times, side="right") - 1
        return np.maximum(tr_index - self.dummies, 0)


def _pose_table(poses, clock):
    """Unique poses, and a function from times to indices into them."""
    poses = np.asarray(poses, dtype=float)
    if poses.shape != (clock.n_readouts, 6):
        raise ValueError(f"expected poses of shape ({clock.n_readouts}, 6), got {poses.shape}")
    if poses[:, :3].any():
        raise ValueError("the pilot supports rotation only, but the poses contain translation")
    unique, index = np.unique(poses, axis=0, return_inverse=True)
    index = index.reshape(-1)
    return unique, lambda times: index[clock.readout_at(times)]


def _like(times, array):
    """`array` as a torch tensor if MRzero asked with one, else as NumPy."""
    if isinstance(times, np.ndarray):
        return array
    import torch
    return torch.from_numpy(array).to(times.device)


def rotation_motion(poses, clock, rotation_matrix=None):
    """Function for `phantom.phantom_motion`: times -> (rotations, offsets).

    MRzero computes `position @ rot`. Spins must move by the inverse of Person 3's
    matrix, whose transpose is that matrix again, so it is not transposed here.
    """
    if rotation_matrix is None:
        from motion import rotation_matrix
    unique, lookup = _pose_table(poses, clock)
    table = np.array([AXIS_FLIP @ rotation_matrix(*pose[3:]) @ AXIS_FLIP.T for pose in unique],
                     dtype=np.float32)

    def motion(times):
        rot = table[lookup(times)]
        return _like(times, rot), _like(times, np.zeros((len(rot), 3), np.float32))
    return motion


def displacement_motion(poses, clock, voxel_pos, n, fov, spin_transform=None):
    """Function for `phantom.voxel_motion`: times -> positions (times, voxels, 3) in metres.

    `voxel_pos` holds the resting (x, y, z) positions in metres, in MRzero's voxel order
    (`phantom.build().voxel_pos`).
    """
    if spin_transform is None:
        from motion import spin_transform
    unique, lookup = _pose_table(poses, clock)
    voxel = fov / n
    points = np.asarray(voxel_pos, dtype=float)[:, ::-1] / voxel + n / 2  # (z, y, x) voxels
    table = np.array([(spin_transform(points, pose, (n,) * 3) - n / 2)[:, ::-1] * voxel
                      for pose in unique], dtype=np.float32)

    def motion(times):
        return _like(times, table[lookup(times)])
    return motion
