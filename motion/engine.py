"""MotionEngine: profile + readout order -> pose per readout (shared contract table)."""
import math

import numpy as np

from .transforms import pose_to_matrix


def readouts_per_frame(trajectory, N, F=100):
    """Readouts per motion frame (spec section 5). trajectory: 'cartesian' | 'sos' | 'kooshball'."""
    t = trajectory.lower()
    if t in ("cartesian",):
        return math.ceil(N * N / F)
    if t in ("sos", "stack-of-stars", "hybrid"):
        return math.ceil((N * math.pi / 2) / F)
    if t in ("kooshball", "non-cartesian"):
        return math.ceil(N * N * math.pi / 2 / F)
    raise ValueError(f"unknown trajectory {trajectory!r}")


class MotionEngine:
    def __init__(self, profile, shape):
        self.profile = profile
        self.shape = tuple(shape)
        self._last = None

    def frame_of_readout(self, acq_position, readouts_per_frame):
        acq = np.asarray(acq_position, dtype=np.int64)
        if readouts_per_frame < 1:
            raise ValueError("readouts_per_frame must be >= 1")
        if acq.size and acq.min() < 0:
            raise ValueError("negative acquisition position")
        frame = acq // int(readouts_per_frame)
        if frame.size and frame.max() >= self.profile.F:
            raise ValueError(f"frame index {frame.max()} >= F={self.profile.F}")
        self._last = (acq, int(readouts_per_frame))
        return frame

    def pose_per_readout(self, acq_position, readouts_per_frame, voxel_size_mm=None):
        poses = self.profile.poses[self.frame_of_readout(acq_position, readouts_per_frame)].copy()
        if voxel_size_mm is not None:
            poses[:, :3] *= voxel_size_mm
        return poses

    def matrices_per_readout(self, acq_position, readouts_per_frame):
        frames = self.frame_of_readout(acq_position, readouts_per_frame)
        per_frame = {f: pose_to_matrix(self.profile.poses[f], self.shape) for f in np.unique(frames)}
        return np.array([per_frame[f] for f in frames]).reshape(len(frames), 4, 4)

    def to_table(self, acq_position=None, readouts_per_frame=None, voxel_size_mm=None):
        """DataFrame[readout_idx, acq_pos, frame, tx, ty, tz, rx, ry, rz] (pandas imported lazily)."""
        import pandas as pd
        if acq_position is None:
            if self._last is None:
                raise ValueError("call a mapping method first or pass acq_position/readouts_per_frame")
            acq_position, readouts_per_frame = self._last
        acq = np.asarray(acq_position, dtype=np.int64)
        frame = self.frame_of_readout(acq, readouts_per_frame)
        poses = self.pose_per_readout(acq, readouts_per_frame, voxel_size_mm)
        df = pd.DataFrame(poses, columns=["tx", "ty", "tz", "rx", "ry", "rz"])
        df.insert(0, "frame", frame)
        df.insert(0, "acq_pos", acq)
        df.insert(0, "readout_idx", np.arange(len(acq)))
        return df
