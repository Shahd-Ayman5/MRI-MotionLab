"""Motion profiles -> MotionProfile (F,6) [tx,ty,tz,rx,ry,rz] (deg, voxels)."""
import json
from dataclasses import dataclass, field

import numpy as np

from .transforms import ref_params_from_matrix

MAGNITUDES = {"Large": 10, "Medium": 5, "Small": 1.5}
# rot_axis label -> pose column (reference quirk, see spec section 3)
AXIS_SLOT = {"z": 3, "y": 4, "x": 5}
ARRAY_AXIS_OF_LABEL = {"z": 0, "y": 1, "x": 2}


@dataclass
class MotionProfile:
    poses: np.ndarray
    kind: str
    meta: dict = field(default_factory=dict)

    @property
    def F(self):
        return self.poses.shape[0]


def _slot(rot_axis):
    if rot_axis not in AXIS_SLOT:
        raise ValueError(f"rot_axis must be one of {list(AXIS_SLOT)}, got {rot_axis!r}")
    return AXIS_SLOT[rot_axis]


def static(F=100):
    return MotionProfile(np.zeros((F, 6)), "No-motion", {})


def instantaneous(theta, rot_axis="z", F=100, inst_fraction=0.5, circshift=0.0):
    """-theta for frames t < F*inst_fraction, +theta after (jump = 2 theta).
    circshift (App. A.1): np.roll(poses, int(circshift*F), axis=0)."""
    poses = np.zeros((F, 6))
    t = np.arange(F)
    poses[:, _slot(rot_axis)] = np.where(t < F * inst_fraction, -theta, theta)
    if circshift:
        poses = np.roll(poses, int(circshift * F), axis=0)
    return MotionProfile(poses, "Instantaneous", dict(theta=theta, rot_axis=rot_axis,
                                                      inst_fraction=inst_fraction, circshift=circshift))


def drift(theta, rot_axis="z", F=100):
    poses = np.zeros((F, 6))
    poses[:, _slot(rot_axis)] = np.linspace(-theta, theta, F)
    return MotionProfile(poses, "Drift", dict(theta=theta, rot_axis=rot_axis))


def _read_json_matrices(json_path):
    with open(json_path) as f:
        d = json.load(f)["MotionData"][0]
    n = len(d["M11"])
    M = np.zeros((n, 3, 4))
    for i in range(3):
        for j in range(4):
            M[:, i, j] = d[f"M{i + 1}{j + 1}"]
    return M, np.asarray(d.get("TimeStamp", np.arange(n)), dtype=float)


def realistic_matrices(json_path, F=100, trans_scale=0.5, per_readout=False):
    """Subsampled (F,4,4) matrices as used by the reference (translation column scaled, no centring).
    step = len // F, frame t uses sample t*step.  per_readout: F = num_readouts, trans_scale=1."""
    M3, _ = _read_json_matrices(json_path)
    n = len(M3)
    if per_readout:
        trans_scale = 1.0
    step = n // F
    if step < 1:
        raise ValueError(f"JSON has only {n} samples, fewer than F={F}")
    idx = np.arange(F) * step
    out = np.tile(np.eye(4), (F, 1, 1))
    out[:, :3, :] = M3[idx]
    out[:, :3, 3] *= trans_scale
    return out


def realistic(json_path, F=100, trans_scale=0.5, per_readout=False):
    """Realistic profile. Saved columns: ref params (tx,ty,tz,rx,ry,rz) reordered [2,1,0,5,4,3].
    Translation units of the 0.5-scaled values are unverified (spec section 12)."""
    Ms = realistic_matrices(json_path, F, trans_scale, per_readout)
    poses = np.array([ref_params_from_matrix(M)[[2, 1, 0, 5, 4, 3]] for M in Ms])
    return MotionProfile(poses, "Realistic", dict(source=str(json_path), trans_scale=trans_scale,
                                                  per_readout=per_readout))
