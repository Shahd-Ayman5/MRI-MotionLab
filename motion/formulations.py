"""Two ways to hand motion to the Bloch simulator (must agree to <1e-9 voxels)."""
import numpy as np

from .transforms import spin_transform


def rotation_angle_formulation(points, engine, acq_position, readouts_per_frame):
    """Per-readout M^-1 (4x4) applied to the spins -> (R, S, 3) positions."""
    Minv = np.linalg.inv(engine.matrices_per_readout(acq_position, readouts_per_frame))
    P = np.asarray(points, dtype=float)
    return np.einsum("rij,sj->rsi", Minv[:, :3, :3], P) + Minv[:, None, :3, 3]


def displacement_formulation(points, engine, acq_position, readouts_per_frame):
    """Per-spin displacement dp_i = M^-1 p_i - p_i (analytic inverse) -> (R, S, 3)."""
    P = np.asarray(points, dtype=float)
    poses = engine.pose_per_readout(acq_position, readouts_per_frame)
    out = np.empty((len(poses), len(P), 3))
    cache = {}
    for r, pose in enumerate(poses):
        key = tuple(pose)
        if key not in cache:
            cache[key] = spin_transform(P, pose, engine.shape) - P
        out[r] = cache[key]
    return out


def compare_formulations(points, engine, acq_position=None, readouts_per_frame=None):
    """(max, mean) abs difference in voxels between the two formulations."""
    if acq_position is None:
        acq_position = np.arange(engine.profile.F)
        readouts_per_frame = 1
    P = np.asarray(points, dtype=float)
    a = rotation_angle_formulation(P, engine, acq_position, readouts_per_frame)
    b = P[None] + displacement_formulation(P, engine, acq_position, readouts_per_frame)
    d = np.abs(a - b)
    return float(d.max()), float(d.mean())
