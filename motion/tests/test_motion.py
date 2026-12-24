import json
import math

import numpy as np
import pytest
from scipy import ndimage

from motion import (MAGNITUDES, MotionEngine, drift, instantaneous, readouts_per_frame, static)
from motion import transforms as T
from motion.formulations import compare_formulations
from motion.loader import export, load_csv, load_reference_npy
from motion.profiles import AXIS_SLOT, realistic

SHAPE = (32, 30, 28)


from . import reference as REF


def ref_affine(pose, shape):
    return REF.create_affine_transform_matrix(*pose, shape)


def ref_motion_pattern(kind, theta, axis, F=100):
    return REF.save_motion_pattern(F, "Instantaneous" if kind == "inst" else "Drift",
                                   rot_angle=theta, rot_axis=axis)


def sphere_blob(shape, center, sigma):
    g = np.meshgrid(*[np.arange(n) for n in shape], indexing="ij")
    return np.exp(-sum((g[i] - center[i]) ** 2 for i in range(3)) / (2 * sigma ** 2))


# ---- transforms ----
def test_U1_rotation_orthonormal():
    R = T.rotation_matrix(10, -7, 33)
    assert np.abs(R @ R.T - np.eye(3)).max() < 1e-12
    assert abs(np.linalg.det(R) - 1) < 1e-12


@pytest.mark.parametrize("axis,col,arr", [("z", 3, 0), ("y", 4, 1), ("x", 5, 2)])
def test_U2_axis_quirk(axis, col, arr):
    p = instantaneous(5, axis).poses
    nz = np.flatnonzero(np.any(p != 0, axis=0))
    assert list(nz) == [col]
    R = T.rotation_matrix(*p[0, 3:])
    e = np.eye(3)[arr]
    assert np.array_equal(R @ e, e) or np.abs(R @ e - e).max() < 1e-15


def test_U3_matches_reference():
    for pose in ([0, 0, 0, 5, 0, 0], [1, -2, 3, 10, -5, 7], [0, 0, 0, 0, 0, 1.5]):
        assert np.abs(T.pose_to_matrix(pose, SHAPE) - ref_affine(pose, SHAPE)).max() < 1e-12


def test_U4_roundtrip():
    pose = np.array([1.5, -2, 3, 10, -5, 7])
    assert np.abs(T.matrix_to_pose(T.pose_to_matrix(pose, SHAPE), SHAPE) - pose).max() < 1e-9


def test_U5_center_fixed():
    M = T.pose_to_matrix([0, 0, 0, 10, 5, -3], SHAPE)
    c = np.append(np.array(SHAPE) / 2, 1)
    assert np.abs(M @ c - c).max() < 1e-12


# ---- profiles ----
def test_U6_instantaneous():
    p = instantaneous(5, "z").poses[:, 3]
    assert np.all(p[:50] == -5) and np.all(p[50:] == 5)


def test_U7_drift():
    assert np.abs(drift(5).poses[:, 3] - np.linspace(-5, 5, 100)).max() < 1e-12


def test_U8_equals_reference():
    for th in MAGNITUDES.values():
        for ax in "xyz":
            assert np.array_equal(instantaneous(th, ax).poses, ref_motion_pattern("inst", th, ax))
            assert np.array_equal(drift(th, ax).poses, ref_motion_pattern("drift", th, ax))


def test_U17_integrity():
    for pr in (static(), instantaneous(5), drift(5)):
        assert pr.poses.shape == (100, 6) and np.isfinite(pr.poses).all()
    assert len(np.unique(instantaneous(5).poses[:, 3])) == 2
    d = drift(5).poses[:, 3]
    assert np.all(np.diff(d) > 0)
    assert not static().poses.any()


# ---- engine ----
def test_U9_pose_per_readout():
    prof = drift(5)
    eng = MotionEngine(prof, SHAPE)
    acq = np.arange(1000)
    rpf = 10
    poses = eng.pose_per_readout(acq, rpf)
    Ms = eng.matrices_per_readout(acq, rpf)
    for r in (0, 123, 999):
        assert np.abs(poses[r] - prof.poses[r // rpf]).max() < 0.05
        assert np.abs(T.matrix_to_pose(Ms[r], SHAPE) - prof.poses[r // rpf]).max() < 0.05


def test_U10_cartesian_mapping():
    N = 64
    rpf = readouts_per_frame("cartesian", N)
    assert rpf == math.ceil(4096 / 100) == 41
    fr = MotionEngine(static(), SHAPE).frame_of_readout(np.arange(N * N), rpf)
    assert np.all(fr[:41] == 0) and fr[41] == 1


def test_U18_coverage():
    N = 64
    for traj in ("cartesian", "sos", "kooshball"):
        rpf = readouts_per_frame(traj, N)
        n = {"cartesian": N * N, "sos": int(N * math.pi / 2), "kooshball": int(N * N * math.pi / 2)}[traj]
        fr = MotionEngine(static(), SHAPE).frame_of_readout(np.arange(n), rpf)
        assert len(fr) == n and fr.max() < 100 and np.all(np.diff(fr) >= 0)
        counts = np.bincount(fr)
        assert np.all(counts[:-1] == rpf) and counts[-1] <= rpf
    with pytest.raises(ValueError):
        MotionEngine(static(), SHAPE).frame_of_readout([100 * 41], 41)


def test_table(tmp_path):
    eng = MotionEngine(instantaneous(5), SHAPE)
    perm = np.random.default_rng(0).permutation(200)
    df = eng.to_table(perm, 2)
    assert list(df.columns) == ["readout_idx", "acq_pos", "frame", "tx", "ty", "tz", "rx", "ry", "rz"]
    assert np.array_equal(df.frame.values, perm // 2)


# ---- formulations / direction ----
def test_U11_formulations_agree():
    eng = MotionEngine(instantaneous(10, "y"), (64, 64, 64))
    pts = np.random.default_rng(1).uniform(0, 64, (500, 3))
    mx, mean = compare_formulations(pts, eng)
    assert mx < 1e-9


def test_U12_volume_equals_spin_path():
    shape = (32, 32, 32)
    c0 = np.array([19.0, 14.0, 17.0])
    vol = sphere_blob(shape, c0, 4.0)
    pose = [1.0, -0.5, 0.7, 5, 0, 0]
    vol_path = T.apply_pose_volume(vol, pose)
    # spin path: move every spin by M^-1 and splat (trilinear) onto the grid
    g = np.stack(np.meshgrid(*[np.arange(n) for n in shape], indexing="ij"), -1).reshape(-1, 3)
    w = vol.ravel()
    q = T.spin_transform(g, pose, shape)
    out = np.zeros(shape)
    f = np.floor(q).astype(int)
    fr = q - f
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                idx = f + [dx, dy, dz]
                wt = (np.where(dx, fr[:, 0], 1 - fr[:, 0]) * np.where(dy, fr[:, 1], 1 - fr[:, 1])
                      * np.where(dz, fr[:, 2], 1 - fr[:, 2]))
                ok = np.all((idx >= 0) & (idx < shape), 1)
                np.add.at(out, tuple(idx[ok].T), (w * wt)[ok])
    nrmse = np.linalg.norm(out - vol_path) / np.linalg.norm(vol_path)
    assert nrmse < 0.01


def test_U14_rotation_direction():
    shape = (32, 32, 32)
    c = np.array(shape) / 2
    p = c + np.array([3.0, 4.0, 5.0])
    s, co = math.sin(math.radians(5)), math.cos(math.radians(5))
    for slot, ax in ((3, 0), (4, 1), (5, 2)):
        pose = np.zeros(6); pose[slot] = 5
        # image of a feature moves by M^-1: rotate by -5deg about array axis ax (right-handed)
        i, j = [(1, 2), (2, 0), (0, 1)][ax]
        d = p - c
        exp = d.copy()
        exp[i] = co * d[i] + s * d[j]
        exp[j] = -s * d[i] + co * d[j]
        got = T.spin_transform(p, pose, shape) - c
        assert np.abs(got - exp).max() < 1e-9
        M = T.pose_to_matrix(pose, shape)
        assert np.abs(M[:3, :3] @ got + c - p).max() < 1e-9  # M maps image coords back to input
        # after ARRAY_TO_BLOCH (also with a non-trivial table)
        for mp in (T.ARRAY_TO_BLOCH, {0: "z", 1: "x", 2: "y"}):
            b = T.array_to_bloch(got, mp)
            for k, name in mp.items():
                assert b["xyz".index(name)] == got[k]
            assert np.array_equal(T.bloch_to_array(b, mp), got)


@pytest.mark.parametrize("axis", ["x", "y", "z"])
def test_bloch_script_rotates_like_kspace(axis):
    """run_motion_from_bloch.move and kspace must agree on every rot_axis label."""
    from kspace.sync import AXIS_FLIP
    from run_motion_from_bloch import move
    n = 24
    grid = np.stack(np.meshgrid(*[np.arange(n) - n // 2] * 3, indexing="ij"), axis=-1)
    start = np.array([4.0, 2.0, -3.0])
    blob = np.exp(-((grid - start) ** 2).sum(-1) / 4.5).astype(complex)
    pose = instantaneous(20, axis).poses[-1]
    moved = np.abs(move(blob, pose))
    got = (moved[..., None] * grid).sum((0, 1, 2)) / moved.sum()
    expected = start @ (AXIS_FLIP @ T.rotation_matrix(*pose[3:]) @ AXIS_FLIP.T)
    np.testing.assert_allclose(got, expected, atol=0.02)
    label = "xyz".index(axis)
    assert abs(got[label] - start[label]) < 0.02   # the named axis stays fixed


def test_U16_translation():
    shape = (32, 32, 32)
    p = np.array([10.0, 11.0, 12.0])
    t = np.array([1.0, -2.0, 3.0])
    got = T.spin_transform(p, [*t, 0, 0, 0], shape)
    assert np.abs(got - (p - t)).max() < 1e-9  # image moves by M^-1 = -t
    pose = np.array([*t, 8, -4, 6])
    assert np.abs(T.matrix_to_pose(T.pose_to_matrix(pose, shape), shape)[:3] - t).max() < 1e-9


# ---- realistic ----
def _make_json(path, n=530, seed=0):
    rng = np.random.default_rng(seed)
    d = {f"M{i}{j}": [] for i in range(1, 4) for j in range(1, 5)}
    mats = []
    for k in range(n):
        M = np.hstack([T.rotation_matrix(*rng.uniform(-5, 5, 3)), rng.uniform(-4, 4, (3, 1))])
        mats.append(M)
        for i in range(3):
            for j in range(4):
                d[f"M{i + 1}{j + 1}"].append(M[i, j])
    d["TimeStamp"] = list(range(n))
    json.dump({"MotionData": [d]}, open(path, "w"))
    return np.array(mats)


def test_U13_realistic_subsampling(tmp_path):
    f = tmp_path / "m.json"
    _make_json(f)
    ref = REF.save_motion_pattern(100, "Realistic", real_data=f)
    assert np.abs(realistic(f, 100).poses - ref).max() < 1e-12
    mats = _make_json(tmp_path / "n.json", n=530)
    pr = realistic(f, 100, per_readout=True)  # no halving
    M = mats[5 * (530 // 100)]
    assert abs(pr.poses[5, 2] - M[0, 3]) < 1e-12


def test_circshift():
    base = instantaneous(10, "x", inst_fraction=0.1).poses
    for cs in (0, 0.25, 0.40):
        assert np.array_equal(instantaneous(10, "x", inst_fraction=0.1, circshift=cs).poses,
                              np.roll(base, int(cs * 100), axis=0))


def test_ref_params_and_euler():
    pose = np.array([1.5, -2, 3, 10, -5, 7])
    M = T.pose_to_matrix(pose, SHAPE)
    assert np.abs(T.ref_params_from_matrix(M) - np.array(REF.get_params_from_affine_matrix(M))).max() < 1e-12


def test_U15b_transpose_flag_and_synthetic_equivalence():
    vol = sphere_blob((20, 20, 20), (12, 9, 11), 3.0)
    M = T.pose_to_matrix([0, 0, 0, 4, 0, 0], vol.shape)
    assert np.allclose(T.apply_realistic_volume(vol, M, transpose=False),
                       ndimage.affine_transform(vol, M), atol=1e-12)
    assert np.abs(T.apply_pose_volume(vol, [0, 0, 0, 4, 0, 0], order=3)
                  - ndimage.affine_transform(vol, REF.create_affine_transform_matrix(0, 0, 0, 4, 0, 0, vol.shape))).max() < 1e-12


def test_U15_realistic_apply():
    rng = np.random.default_rng(3)
    vol = ndimage.gaussian_filter(rng.random((20, 22, 24)), 2)
    M = np.hstack([T.rotation_matrix(3, -2, 4), [[0.5], [-1.0], [0.8]]])
    ref = REF.realistic_volume(vol, M)
    out = T.apply_realistic_volume(vol, M)
    assert np.linalg.norm(out - ref) / np.linalg.norm(ref) < 1e-6
    # centre report: pure rotation matrix as is -> rotates about the ORIGIN, not the centre
    Mr = np.hstack([T.rotation_matrix(3, -2, 4), np.zeros((3, 1))])
    c = T.realistic_rotation_center(Mr)
    assert np.abs(c).max() < 1e-9


# ---- loader ----
def test_loader_roundtrip(tmp_path):
    pr = drift(5)
    for ext in ("npy", "csv"):
        p = tmp_path / f"m.{ext}"
        export(pr, p)
        back = load_reference_npy(p, 100) if ext == "npy" else load_csv(p, 100)
        assert np.abs(back.poses - pr.poses).max() < 1e-12
    bad = np.zeros((100, 6)); bad[0, 0] = np.nan
    np.save(tmp_path / "bad.npy", bad)
    with pytest.raises(ValueError):
        load_reference_npy(tmp_path / "bad.npy")


def test_visualize(tmp_path):
    from motion import visualize as V
    pr = instantaneous(5)
    V.plot_profile(pr, tmp_path / "a.png")
    V.plot_pose_vs_readout(MotionEngine(pr, SHAPE), np.arange(300), 3, tmp_path / "b.png")
    V.plot_phantom_poses(sphere_blob((32, 32, 32), (19, 14, 17), 4), pr, [0, 99], tmp_path / "c.png")
    assert (tmp_path / "c.png").exists()
