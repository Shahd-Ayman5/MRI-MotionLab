"""Rotation / pose / matrix helpers. Conventions: see README.md and spec section 4.

Pose = (tx, ty, tz, rx, ry, rz); degrees, voxels, array axes (0, 1, 2).
rx/ry/rz rotate about array axis 0/1/2.  R = Rz @ Ry @ Rx (right-handed).
"""
import numpy as np
from scipy import ndimage

# Array axis -> simulator axis.  PROVISIONAL (identity): must be confirmed with the
# Bloch / k-space owners using the axis order the phantom has when loaded in the simulator.
ARRAY_TO_BLOCH = {0: "x", 1: "y", 2: "z"}
_BLOCH_INDEX = {"x": 0, "y": 1, "z": 2}


def rotation_matrix(rx=0.0, ry=0.0, rz=0.0):
    """Rz @ Ry @ Rx, angles in degrees."""
    ax, ay, az = np.deg2rad([rx, ry, rz])
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _center(shape):
    return np.asarray(shape, dtype=float)[:3] / 2.0  # shape/2, NOT (N-1)/2 (as in the reference)


def pose_to_matrix(pose, shape):
    """4x4 M = T(center + t) . R . T(-center)  (reference M; maps output coords -> input coords)."""
    pose = np.asarray(pose, dtype=float)
    t, R, c = pose[:3], rotation_matrix(*pose[3:6]), _center(shape)
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = c + t - R @ c
    return M


def _euler_from_R(R):
    """Angles (deg) exactly as the reference get_params_from_affine_matrix (no gimbal-lock handling)."""
    rx = np.arctan2(R[2][1], R[2][2])
    ry = np.arctan2(-R[2][0], np.sqrt(R[2][1] ** 2 + R[2][2] ** 2))
    rz = np.arctan2(R[1][0], R[0][0])
    return np.rad2deg([rx, ry, rz])


def matrix_to_pose(M, shape):
    """Inverse of pose_to_matrix. t = b - c + R c (rotation is centred)."""
    M = np.asarray(M, dtype=float)
    R, b, c = M[:3, :3], M[:3, 3], _center(shape)
    t = b - c + R @ c
    return np.concatenate([t, _euler_from_R(R)])


def ref_params_from_matrix(M):
    """Copy of the reference get_params_from_affine_matrix: translation = last column as is.
    Only for realistic (non-centred) matrices. Returns (tx, ty, tz, rx, ry, rz)."""
    M = np.asarray(M, dtype=float)
    return np.concatenate([M[:3, 3], _euler_from_R(M[:3, :3])])


def apply_pose_volume(vol, pose, order=1):
    """Reference path: affine_transform(vol, M). Image = phantom moved by M^-1.
    Spec default order=1; the reference script uses scipy's default (order=3) - pass order=3 to match it."""
    return ndimage.affine_transform(vol, pose_to_matrix(pose, vol.shape), order=order)


def spin_transform(points, pose, shape):
    """Bloch path: p' = M^-1 p, analytic. points (...,3) in array coords (voxels)."""
    M = pose_to_matrix(pose, shape)
    R, b = M[:3, :3], M[:3, 3]
    return (np.asarray(points, dtype=float) - b) @ R  # row form of R^T (p - b)


def apply_realistic_volume(vol, M, transpose=True, order=3):
    """Realistic path (main script): transpose (2,1,0) -> affine_transform(M as is) -> transpose back.
    M is 3x4 or 4x4, NOT centred. transpose=False reproduces the location-shift script
    (matrix applied without transposing; spec App. A.2).
    order=3 is scipy's default, which the reference uses."""
    M = np.asarray(M, dtype=float)
    if not transpose:
        return ndimage.affine_transform(vol, M, order=order)
    out = ndimage.affine_transform(np.transpose(vol, (2, 1, 0)), M, order=order)
    return np.transpose(out, (2, 1, 0))


def realistic_rotation_center(M, tol=1e-12):
    """Fixed point of a (non-centred) matrix in the transposed volume's coordinates:
    solves (I - R) c = b. Near the origin -> rotates about the origin. None if R ~ I."""
    M = np.asarray(M, dtype=float)
    R, b = M[:3, :3], M[:3, 3]
    A = np.eye(3) - R
    if np.linalg.norm(A) < tol:
        return None
    return np.linalg.lstsq(A, b, rcond=None)[0]


def array_to_bloch(vec, mapping=None):
    """Reorder (...,3) array-axis components into simulator (x,y,z) components."""
    mapping = ARRAY_TO_BLOCH if mapping is None else mapping
    vec = np.asarray(vec, dtype=float)
    out = np.empty_like(vec)
    for k, name in mapping.items():
        out[..., _BLOCH_INDEX[name]] = vec[..., k]
    return out


def bloch_to_array(vec, mapping=None):
    mapping = ARRAY_TO_BLOCH if mapping is None else mapping
    vec = np.asarray(vec, dtype=float)
    out = np.empty_like(vec)
    for k, name in mapping.items():
        out[..., k] = vec[..., _BLOCH_INDEX[name]]
    return out
