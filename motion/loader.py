"""Load / export motion profiles (reference .npy, reference JSON, CSV)."""
import numpy as np

from .profiles import MotionProfile, realistic

_HEADER = "tx,ty,tz,rx,ry,rz"


def validate_poses(poses, F=None):
    poses = np.asarray(poses, dtype=float)
    if poses.ndim != 2 or poses.shape[1] != 6:
        raise ValueError(f"poses must have shape (F,6), got {poses.shape}")
    if F is not None and poses.shape[0] != F:
        raise ValueError(f"expected F={F} frames, got {poses.shape[0]}")
    if not np.all(np.isfinite(poses)):
        raise ValueError("poses contain NaN/inf")
    if np.abs(poses[:, 3:]).max() > 360:
        raise ValueError("rotation angles exceed 360: are they in degrees?")
    return poses


def load_reference_npy(path, F=None, kind="Reference"):
    poses = validate_poses(np.load(path), F)
    return MotionProfile(poses, kind, dict(source=str(path)))


def load_reference_json(path, F=100, per_readout=False, trans_scale=0.5):
    prof = realistic(path, F, trans_scale, per_readout)
    validate_poses(prof.poses, F)
    return prof


def load_csv(path, F=None, kind="Reference"):
    poses = validate_poses(np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2), F)
    return MotionProfile(poses, kind, dict(source=str(path)))


def export(profile, path):
    path = str(path)
    validate_poses(profile.poses)
    if path.endswith(".npy"):
        np.save(path, profile.poses)
    elif path.endswith(".csv"):
        np.savetxt(path, profile.poses, delimiter=",", header=_HEADER, comments="")
    else:
        raise ValueError("export supports .npy and .csv")
