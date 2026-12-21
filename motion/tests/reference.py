"""Ground-truth copies of the reference functions (spec Appendix B).
Source: paper/motion_sampling_simulations.py, MIT licence, (c) Schauman et al."""
import numpy as np
from scipy import ndimage


def create_affine_transform_matrix(tx, ty, tz, rx, ry, rz, shape):
    center = np.array(shape) / 2
    cx, sx = np.cos(np.deg2rad(rx)), np.sin(np.deg2rad(rx))
    cy, sy = np.cos(np.deg2rad(ry)), np.sin(np.deg2rad(ry))
    cz, sz = np.cos(np.deg2rad(rz)), np.sin(np.deg2rad(rz))
    R_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    R_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    R_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    R = np.dot(R_z, np.dot(R_y, R_x))
    T = np.array([tx, ty, tz])
    A = np.eye(4); A[:3, :3] = R
    to_c = np.eye(4); to_c[:3, 3] = -center
    back = np.eye(4); back[:3, 3] = center + T
    return back @ A @ to_c


def get_params_from_affine_matrix(m):
    tx, ty, tz = m[0][3], m[1][3], m[2][3]
    rx = np.arctan2(m[2][1], m[2][2])
    ry = np.arctan2(-m[2][0], np.sqrt(m[2][1]**2 + m[2][2]**2))
    rz = np.arctan2(m[1][0], m[0][0])
    return tx, ty, tz, np.rad2deg(rx), np.rad2deg(ry), np.rad2deg(rz)


_SLOT = {'z': 3, 'y': 4, 'x': 5}


def save_motion_pattern(num_frames, pattern, inst_fraction=0.5, rot_angle=10,
                        rot_axis='z', real_data=None):
    import json
    angles = np.linspace(-rot_angle, rot_angle, num_frames)
    if real_data is not None:
        with open(real_data) as f:
            d = json.load(f)['MotionData'][0]
        step = len(d['M11']) // num_frames
    motion = np.zeros((num_frames, 6))
    for t in range(num_frames):
        if pattern == 'Instantaneous':
            motion[t, _SLOT[rot_axis]] = -rot_angle if t < num_frames*inst_fraction else rot_angle
        elif pattern == 'Drift':
            motion[t, _SLOT[rot_axis]] = angles[t]
        elif pattern == 'Realistic':
            k = t*step
            M = [[d['M11'][k], d['M12'][k], d['M13'][k], 0.5*d['M14'][k]],
                 [d['M21'][k], d['M22'][k], d['M23'][k], 0.5*d['M24'][k]],
                 [d['M31'][k], d['M32'][k], d['M33'][k], 0.5*d['M34'][k]],
                 [0, 0, 0, 1]]
            motion[t] = get_params_from_affine_matrix(M)
            motion[t] = motion[t, [2, 1, 0, 5, 4, 3]]
    return motion


def realistic_volume(phantom, M):
    return np.transpose(ndimage.affine_transform(np.transpose(phantom, (2, 1, 0)), M), (2, 1, 0))
