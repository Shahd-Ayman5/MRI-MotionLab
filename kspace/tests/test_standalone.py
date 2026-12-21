"""T1-T7 of the spec, on mocks. Needs neither MRzero, PyTorch nor the other modules.

    python -m pytest kspace/tests/test_standalone.py
"""
import dataclasses

import numpy as np
import pytest

from kspace import (SCENARIOS, ReadoutClock, acquire, cartesian, echo_times, frames_and_poses,
                    load, load_trajectory, place_cartesian, rotation_motion, save,
                    save_trajectory, select, stack_of_stars)
from kspace.sync import AXIS_FLIP
from kspace.trajectory import spoke_angles, spoke_radii

from .mocks import DUMMIES, FRAMES, N, RX, ClockBloch, MockEngine, MockMotion, TagBloch, tr_times

MOVING = [s for s in SCENARIOS.values() if s.motion != "static"]


def run(scenario, bloch, **kwargs):
    motion = {} if scenario.motion == "static" else dict(theta=5, rot_axis="z")
    return acquire(scenario, bloch, n=N, frames=FRAMES, tissue="U", motion=MockMotion(),
                   **{**motion, **kwargs})


# ---- T1, T2: Cartesian order ----
def test_T1_cartesian_smooth():
    expected = [(ky, kz) for ky in range(-2, 2) for kz in range(-2, 2)]
    assert cartesian(N, "smooth").order.tolist() == [list(line) for line in expected]


def test_T2_cartesian_nonsmooth():
    order = cartesian(N, "non-smooth").order
    assert order[:6].tolist() == [[0, -2], [1, 0], [1, -2], [0, 0], [-2, -2], [-2, -1]]
    assert len({tuple(line) for line in order.tolist()}) == 16
    np.testing.assert_array_equal(order, cartesian(N, "non-smooth").order)


# ---- T3: Stack-of-Stars ----
def test_T3_sos_angles_and_samples():
    np.testing.assert_allclose(spoke_angles(8, "smooth"), np.arange(8) * 22.5)
    np.testing.assert_allclose(spoke_angles(8, "non-smooth"),
                               [0, 49.75, 99.50, 149.25, 19.00, 68.75, 118.50, 168.26], atol=6e-3)
    r = spoke_radii(N)
    assert len(r) == 11 and r[5] == 0
    np.testing.assert_allclose(r[[0, -1]], [-2.828, 2.828], atol=1e-3)
    for ordering in ("smooth", "non-smooth"):
        t = stack_of_stars(N, ordering, 8)
        assert t.coords.shape == (32, 11, 3)
        assert t.order[:5].tolist() == [[0, -2], [0, -1], [0, 0], [0, 1], [1, -2]]
        np.testing.assert_allclose(t.coords[0, :, 0], 0, atol=1e-6)      # spoke 0 lies along ky
        np.testing.assert_allclose(t.coords[0, :, 1], r, atol=1e-6)
        np.testing.assert_array_equal(t.coords[..., 2], np.tile([-2, -1, 0, 1], 8)[:, None]
                                      * np.ones(11))
    quarter = stack_of_stars(N, "smooth", 8).coords[4 * N]               # 90 deg: along kx
    np.testing.assert_allclose(quarter[:, 0], r, atol=1e-6)


# ---- T4: timing ----
def test_T4_echo_times():
    t = echo_times(16, 8e-3, 2e-3, DUMMIES)
    np.testing.assert_allclose(t[[0, 15]], [18e-3, 138e-3])
    np.testing.assert_allclose(np.diff(t), 8e-3)


# ---- T5: frames and poses ----
def test_T5_frames_and_poses():
    engine = MockEngine("instantaneous")
    frame, poses = frames_and_poses(cartesian(N, "smooth"), engine, 4)
    assert frame.tolist() == [0] * 4 + [1] * 4 + [2] * 4 + [3] * 4
    assert poses[:, 3].tolist() == [-5] * 8 + [5] * 8

    frame, poses = frames_and_poses(stack_of_stars(N, "smooth", 8), engine, 2)
    assert (poses[:16, 3] == -5).all() and (poses[16:, 3] == 5).all()
    _, drift = frames_and_poses(stack_of_stars(N, "smooth", 8), MockEngine("drift"), 2)
    per_spoke = drift[:, 3].reshape(8, N)
    assert (per_spoke == per_spoke[:, :1]).all()
    np.testing.assert_allclose(per_spoke[:, 0], np.repeat(RX["drift"], 2))


def test_warns_when_motion_frames_are_unused():
    with pytest.warns(UserWarning, match="only 2 of 4"):
        frames_and_poses(cartesian(N, "smooth"), MockEngine("drift"), 8, FRAMES)


# ---- T6: placement ----
def test_T6_cartesian_placement():
    tag = 1j * np.arange(N)
    smooth = run(SCENARIOS["S1"], TagBloch())["kspace"]
    np.testing.assert_array_equal(smooth[:, 0, 0], 0 + tag)
    np.testing.assert_array_equal(smooth[:, 3, 3], 15 + tag)
    nonsmooth = run(SCENARIOS["S3"], TagBloch())["kspace"]
    np.testing.assert_array_equal(nonsmooth[:, 2, 0], 0 + tag)
    for kspace in (smooth, nonsmooth):
        assert len(np.unique(kspace)) == N ** 3  # no cell empty or written twice


def test_T6_sos_placement():
    data = run(SCENARIOS["S5"], TagBloch())
    assert "kspace" not in data
    assert data["signal"].shape == data["valid"].shape == data["coords"].shape[:2] == (32, 11)
    np.testing.assert_array_equal(data["signal"][17], 17 + 1j * np.arange(11))
    assert data["order"][17].tolist() == [4, -1]  # spoke 4, second partition


def test_placement_rejects_incomplete_order():
    order = cartesian(N, "smooth").order.copy()
    order[0] = order[1]
    with pytest.raises(ValueError, match="exactly once"):
        place_cartesian(np.zeros((16, N)), order, N)


# ---- T7: synchronization ----
def test_T7_long_scan_clock():
    dummies, readouts, tr = 300, 12800, 8e-3
    durations = [tr] * (dummies + readouts)
    poses = np.zeros((readouts, 6))
    poses[:, 3] = np.linspace(-10, 10, readouts)  # a different pose for every readout
    clock = ReadoutClock(durations, dummies)
    motion = rotation_motion(poses, clock, MockMotion().rotation_matrix)

    times = np.array(list(tr_times(durations)))
    expected = np.maximum(np.arange(len(durations)) - dummies, 0)[:, None]
    assert np.count_nonzero(clock.readout_at(times) != expected) == 0

    rot, offset = motion(times.ravel())
    # rx rotates about array axis 0 = simulator z; the axis flip reverses its sense
    angle = np.rad2deg(np.arctan2(rot[:, 0, 1], rot[:, 0, 0])).reshape(times.shape)
    np.testing.assert_allclose(angle, poses[expected[:, 0], 3][:, None] * np.ones(4), atol=1e-4)
    assert not offset.any()

    naive = np.maximum(np.floor(times.astype(float) / tr).astype(int) - dummies, 0)
    assert np.count_nonzero(naive != expected) > 1000  # why the clock is needed


@pytest.mark.parametrize("scenario", MOVING, ids=lambda s: s.name)
def test_every_readout_gets_its_pose(scenario):
    bloch = ClockBloch()
    data = run(scenario, bloch)
    expected = [AXIS_FLIP @ MockMotion().rotation_matrix(*pose[3:]) @ AXIS_FLIP
                for pose in data["poses"]]
    expected = np.array([expected[0]] * DUMMIES + expected)[:, None]  # dummies hold frame 0
    np.testing.assert_allclose(bloch.rotations, np.repeat(expected, 4, axis=1), atol=1e-6)


# ---- scenarios, output and loader ----
def test_scenario_table():
    assert len(MOVING) == 8 and len({(s.trajectory, s.ordering, s.motion) for s in MOVING}) == 8
    assert [s.name for s in select(["S9"])] == ["S9_cartesian", "S9_sos_smooth",
                                                "S9_sos_nonsmooth"]
    assert len(select(["all", "S1"])) == 11
    with pytest.raises(ValueError, match="unknown scenario"):
        select(["S10"])


@pytest.mark.parametrize("scenario", SCENARIOS.values(), ids=lambda s: s.name)
def test_output_file(scenario, tmp_path):
    data = run(scenario, TagBloch())
    path = save(data, tmp_path)
    loaded = load(path)
    assert set(loaded) == set(data)
    for key, value in data.items():
        np.testing.assert_array_equal(loaded[key], value)
    assert {"signal", "coords", "valid", "order", "times", "frame", "poses", "PD", "T1", "T2",
            "T2dash", "fov"} <= set(loaded)
    assert (scenario.motion == "static") == (not data["poses"].any())
    with pytest.raises(FileExistsError):
        save(data, tmp_path)
    again = load_trajectory(path)  # an output file also works as a trajectory
    np.testing.assert_array_equal(again.motion_unit, load_trajectory(path).motion_unit)
    np.testing.assert_array_equal(run(scenario, TagBloch(), trajectory=again)["coords"],
                                  data["coords"])


def test_valid_mask():
    assert cartesian(N, "smooth").valid.all()
    t = stack_of_stars(N, "smooth", 8)
    valid = t.valid.reshape(8, N, -1)
    # Along ky, the samples at +-2.26 and +-2.83 are beyond N/2 = 2
    assert valid[0, 0].tolist() == [False] * 2 + [True] * 7 + [False] * 2
    assert valid[2].all()  # a 45 degree spoke ends exactly in the corner


def test_loader_rejects_bad_files(tmp_path):
    good = stack_of_stars(N, "smooth", 8)
    swapped = good.order.copy()
    swapped[[0, 5]] = swapped[[5, 0]]
    line = cartesian(N, "smooth")
    bad = [dataclasses.replace(good, coords=good.coords[:, :-1]),   # shape
           dataclasses.replace(good, coords=good.coords * 2),       # range
           dataclasses.replace(good, coords=good.coords[:-1], order=good.order[:-1]),  # count
           dataclasses.replace(good, order=swapped),                # partitions split up
           dataclasses.replace(line, order=line.order[::-1])]       # order and coords disagree
    for i, trajectory in enumerate(bad):
        save_trajectory(tmp_path / f"{i}.npz", trajectory)
        with pytest.raises(ValueError):
            load_trajectory(tmp_path / f"{i}.npz")
    with pytest.raises(ValueError, match="acquisition order"):
        load_trajectory("Sampling_pattern_Hybrid_Smooth.npy")


# ---- open decisions are never filled in silently ----
def test_undecided_parameters_are_required():
    with pytest.raises(ValueError, match="Q2"):
        run(SCENARIOS["S1"], TagBloch(), theta=None)
    with pytest.raises(ValueError, match="Q2"):
        run(SCENARIOS["S1"], TagBloch(), rot_axis=None)
    with pytest.raises(TypeError, match="tissue"):
        acquire(SCENARIOS["S1"], TagBloch(), n=N, theta=5, rot_axis="z")


def test_translation_is_rejected():
    poses = np.zeros((16, 6))
    poses[0, 0] = 1
    with pytest.raises(ValueError, match="rotation only"):
        rotation_motion(poses, ReadoutClock([8e-3] * 16, 0), MockMotion().rotation_matrix)
