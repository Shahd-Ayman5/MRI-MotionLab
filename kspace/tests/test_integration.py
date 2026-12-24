"""I1-I9 of the spec: the real motion package and, where installed, the real Bloch simulation.

    python -m pytest kspace/tests/test_integration.py
"""
import numpy as np
import pytest

from kspace import (SCENARIOS, ReadoutClock, acquire, cartesian, place_cartesian, displacement_motion, echo_times,
                    frames_and_poses, rotation_motion, stack_of_stars)
from kspace.providers import BlochProvider, MotionProvider, RadialSequenceMissing
from motion import instantaneous, rotation_matrix, spin_transform

from .mocks import FourierBloch

reference = pytest.importorskip("kspace.tests.reference", exc_type=ImportError)
from .helpers import blobs, reference_signal, relative_error  # noqa: E402

N, FRAMES = 16, 8
THETA, AXIS = 10, "x"  # test values only, not a decision on Q2
MOVING = [s for s in SCENARIOS.values() if s.motion != "static"]
CARTESIAN = [s for s in MOVING if s.trajectory == "cartesian"]


def trajectory_of(scenario, n, frames):
    if scenario.trajectory == "cartesian":
        return cartesian(n, scenario.ordering)
    rpf = MotionProvider().readouts_per_frame("sos", n, frames)
    return stack_of_stars(n, scenario.ordering, rpf * frames)


# ---- I6: the table of spec section 5, at full size ----
@pytest.mark.parametrize("kind, rpf, last, jump, jump_echo, end", [
    ("cartesian", 41, 37, 2050, 18.802, 35.162), ("sos", 2, 128, 6400, 53.602, 104.794)])
def test_I6_full_size_table(kind, rpf, last, jump, jump_echo, end):
    motion = MotionProvider()
    assert motion.readouts_per_frame(kind, 64, 100) == rpf
    scenario = next(s for s in MOVING if s.trajectory == kind)
    trajectory = trajectory_of(scenario, 64, 100)
    frame, poses = frames_and_poses(trajectory, motion.engine("instantaneous", 10, "x", 100, 64),
                                    rpf, 100)
    times = echo_times(trajectory.n_readouts, 8e-3, 2e-3, 300)
    assert np.count_nonzero(frame == 99) == last
    assert (np.flatnonzero(np.diff(poses[:, 5])) + 1).tolist() == [jump]
    np.testing.assert_allclose(times[[0, jump, -1]], [2.402, jump_echo, end])
    if kind == "sos":
        assert trajectory.coords.shape == (12800, 181, 3)
        assert trajectory.valid.mean() == pytest.approx(0.79, abs=0.005)


# ---- I7: order and frames against the reference code ----
@pytest.mark.parametrize("ordering", ["smooth", "non-smooth"])
def test_I7_cartesian_order(ordering):
    # One readout per frame, so the mask shows the exact acquisition order
    mask = reference.cartesian_mask(8, 64, ordering == "smooth")
    kz, ky = np.array([np.argwhere(m[:, :, 0])[0] for m in mask]).T
    np.testing.assert_array_equal(cartesian(8, ordering).order, np.stack([ky, kz], 1) - 4)


@pytest.mark.parametrize("scenario", CARTESIAN[::2], ids=lambda s: s.ordering)
def test_I7_cartesian_frames(scenario):
    trajectory = trajectory_of(scenario, N, FRAMES)
    motion = MotionProvider()
    frame, _ = frames_and_poses(trajectory, motion.engine("drift", 10, "x", FRAMES, N),
                                motion.readouts_per_frame("cartesian", N, FRAMES))
    ky, kz = (trajectory.order + N // 2).T
    mask = reference.cartesian_mask(N, FRAMES, scenario.ordering == "smooth")
    np.testing.assert_array_equal(mask[:, kz, ky, 0].argmax(axis=0), frame)
    assert (mask.sum(axis=0) == 1).all()


@pytest.mark.parametrize("ordering", ["smooth", "non-smooth"])
@pytest.mark.parametrize("n, frames", [(N, FRAMES), (64, 100)])
def test_I7_sos_coordinates(ordering, n, frames):
    spokes_per_frame, coords = reference.sos_coords(n, frames, ordering == "smooth")
    assert MotionProvider().readouts_per_frame("sos", n, frames) == spokes_per_frame
    ours = stack_of_stars(n, ordering, spokes_per_frame * frames).coords[::n]
    # The reference columns are array axes 1 and 2, i.e. ky and kx
    np.testing.assert_allclose(ours[..., [1, 0]], coords, atol=1e-4)


# ---- I8 without Bloch physics: all 8 scenarios on an exact Fourier signal ----
@pytest.mark.parametrize("formulation", ["rotation", "displacement"])
@pytest.mark.parametrize("scenario", MOVING, ids=lambda s: s.name)
def test_I8_fourier_mock_matches_reference(scenario, formulation):
    pd = blobs(N)
    data = acquire(scenario, FourierBloch(pd), n=N, frames=FRAMES, tissue="U", theta=THETA,
                   rot_axis=AXIS, formulation=formulation)
    engine = MotionProvider().engine(scenario.motion, THETA, AXIS, FRAMES, N)
    expected = reference_signal(pd, data, engine)
    assert relative_error(data["signal"], expected, data["valid"]) < 0.02
    still = MotionProvider().engine("static", None, None, FRAMES, N)
    assert relative_error(data["signal"], reference_signal(pd, data, still), data["valid"]) > 0.05


# ---- the real Bloch simulation (Cartesian; Stack-of-Stars waits for Q5) ----
@pytest.fixture(scope="module")
def bloch():
    pytest.importorskip("MRzeroCore")
    return BlochProvider()


def as_phantom(pd, fov):
    """`pd` as an MRzero phantom with the uniform relaxation times of Config U."""
    import torch
    import MRzeroCore as mr0
    n = len(pd)
    ones, tissue = torch.ones(1, n, n, n), torch.tensor(pd > 0).float()
    affine = torch.diag(torch.tensor([fov / n * 1000] * 3 + [1.0]))[:3]
    affine[:, 3] = -fov / 2 * 1000
    return mr0.VoxelGridPhantom(PD=torch.tensor(pd), T1=tissue, T2=0.1 * tissue,
                                T2dash=0.1 * tissue, D=0 * tissue, B0=0 * tissue, B1=ones,
                                coil_sens=ones, affine=affine)


class BlobBloch(BlochProvider):
    """The real simulation on the smooth test object; records the motion MRzero asks for."""

    def load_phantom(self, tissue, n):
        return as_phantom(blobs(n), self.fov)

    def simulate(self, sequence, phantom):
        self.calls, motion = [], phantom.phantom_motion
        if motion is not None:
            def recorded(times):
                rot, offset = motion(times)
                self.calls.append((times.numpy().copy(), rot.numpy().copy()))
                return rot, offset
            phantom.phantom_motion = recorded
        return super().simulate(sequence, phantom)


@pytest.fixture(scope="module")
def static_scan(bloch):
    return acquire(SCENARIOS["S9_cartesian"], bloch, n=8, frames=FRAMES, tissue="T")


def test_I1_static_scan_equals_person2_pipeline(bloch, static_scan):
    from bloch import build_gre, readout_times, simulate
    from phantom import load_phantom
    order = cartesian(8, SCENARIOS["S9_cartesian"].ordering).order
    signal = simulate(build_gre(order, 8), load_phantom("T", 8))
    expected = place_cartesian(np.asarray(signal).reshape(len(order), 8), order, 8)
    np.testing.assert_array_equal(static_scan["kspace"], expected)
    np.testing.assert_allclose(static_scan["times"], readout_times(64), rtol=1e-12)


def test_static_scan_does_not_depend_on_order(bloch, static_scan):
    """Why one Cartesian S9 file is enough."""
    from bloch import build_gre, simulate
    from phantom import load_phantom
    from kspace import place_cartesian
    order = cartesian(8, "non-smooth").order
    shuffled = place_cartesian(simulate(build_gre(order, 8), load_phantom("T", 8)).reshape(64, 8),
                               order, 8)
    assert relative_error(shuffled, static_scan["kspace"]) < 1e-3


def test_I2_zero_motion_equals_no_motion(bloch, static_scan):
    moved = acquire(SCENARIOS["S1"], bloch, n=8, frames=FRAMES, tissue="T", theta=0, rot_axis="x")
    difference = np.linalg.norm(moved["signal"] - static_scan["signal"])
    assert difference / np.linalg.norm(static_scan["signal"]) < 1e-3


@pytest.mark.parametrize("formulation", ["rotation", "displacement"])
@pytest.mark.parametrize("axis", ["x", "y", "z"])
def test_I3_rotation_direction(bloch, axis, formulation):
    """A blob must land where Person 3's spin_transform says, on every axis."""
    n = 16
    grid = np.stack(np.meshgrid(*[np.arange(n) - n // 2] * 3, indexing="ij"), axis=-1)

    def centroid(image):
        image = np.where(image < 0.1 * image.max(), 0, image)
        return (image[..., None] * grid).sum((0, 1, 2)) / image.sum()

    pd = blobs(n, centres=((4, 1, -2, 1.0),))
    pose = instantaneous(20, axis).poses[-1]
    trajectory = cartesian(n, "smooth")
    sequence = bloch.build_sequence(trajectory)
    clock = ReadoutClock(bloch.tr_durations(sequence), bloch.dummies)
    poses = np.tile(pose, (n * n, 1))
    phantom = as_phantom(pd, bloch.fov)
    if formulation == "rotation":
        phantom.phantom_motion = rotation_motion(poses, clock)
    else:
        phantom.voxel_motion = displacement_motion(poses, clock, phantom.build().voxel_pos, n,
                                                   bloch.fov)
    signal = bloch.simulate(sequence, phantom).reshape(n * n, n)
    from kspace import place_cartesian
    kspace = place_cartesian(signal, trajectory.order, n)
    image = np.abs(np.fft.fftshift(np.fft.ifftn(np.fft.ifftshift(kspace))))

    expected = spin_transform(centroid(pd)[::-1] + n / 2, pose, (n,) * 3)[::-1] - n / 2
    assert np.abs(expected - centroid(pd)).max() > 0.5
    np.testing.assert_allclose(centroid(image), expected, atol=0.05)


@pytest.mark.parametrize("scenario", CARTESIAN, ids=lambda s: s.name)
def test_I4_I5_I8_real_bloch(bloch, scenario):
    provider = BlobBloch()
    data = acquire(scenario, provider, n=N, frames=FRAMES, tissue="U", theta=THETA, rot_axis=AXIS)

    # I5: one pose per TR. I4: it is the prescribed one, within 0.05 degrees (proposal T3).
    # MRzero asks once per TR, in order; the test object fits in one voxel group.
    rotations = [rot for _, rot in provider.calls]
    assert len(rotations) == provider.dummies + N * N
    assert all((rot == rot[0]).all() for rot in rotations)
    received = np.array([rot[0] for rot in rotations[provider.dummies:]])[:, ::-1, ::-1]
    prescribed = np.array([rotation_matrix(*pose[3:]) for pose in data["poses"]])
    relative = np.einsum("rij,rkj->rik", received, prescribed)
    # |R - R^T| = 2 sqrt(2) sin(angle), accurate for small angles
    angle = np.rad2deg(np.arcsin(np.linalg.norm(
        relative - relative.transpose(0, 2, 1), axis=(1, 2)) / np.sqrt(8)))
    assert angle.max() < 0.05 and np.trace(relative, axis1=1, axis2=2).min() > 2.9

    # I8: the signal is what the authors' code samples
    engine = MotionProvider().engine(scenario.motion, THETA, AXIS, FRAMES, N)
    assert relative_error(data["signal"], reference_signal(blobs(N), data, engine)) < 0.02


def test_I9_formulations_agree(bloch):
    settings = dict(n=8, frames=FRAMES, tissue="T", theta=THETA, rot_axis=AXIS)
    a, b = (acquire(SCENARIOS["S4"], bloch, formulation=f, **settings)["signal"]
            for f in ("rotation", "displacement"))
    assert np.linalg.norm(a - b) / np.linalg.norm(a) < 1e-3


def test_T7_clock_equals_mrzero_accumulation(bloch):
    """ReadoutClock against MRzero's own `t0 += event_time.sum()`, over a full SoS scan."""
    import torch
    sequence = bloch._bloch.build_gre(cartesian(8, "smooth").order[:4], 8, dummies=2)
    reps = [rep.event_time.sum() for rep in bloch._bloch.to_mrzero(sequence)]
    totals = [reps[3]] * 13100
    t0, starts = 0, []
    for total in totals:
        starts.append(float(t0))
        t0 += total
    assert isinstance(t0, torch.Tensor) and t0.dtype == torch.float32
    clock = ReadoutClock([float(total) for total in totals], 300)
    np.testing.assert_array_equal(clock.starts, np.array(starts, dtype=np.float32))
    assert abs(starts[-1] - 13099 * 8e-3) > 8e-3  # drifts by more than one TR


def test_sos_sequence_uses_the_provider_settings(bloch):
    """The clock assumes the provider's TR and dummies, so the radial sequence must use them."""
    provider = BlochProvider(bloch._bloch.build_sos, bloch._bloch.SOS_DWELL, dummies=5)
    provider.tr = 10e-3
    trajectory = stack_of_stars(8, "smooth", 2)
    durations = provider.tr_durations(provider.build_sequence(trajectory))
    assert len(durations) == 5 + trajectory.n_readouts
    # MRzero ends the last TR after its final sample
    np.testing.assert_allclose(durations[:-1], 10e-3, rtol=1e-4)


def test_sos_reports_the_missing_sequence(bloch):
    with pytest.raises(RadialSequenceMissing, match="Q5"):
        acquire(SCENARIOS["S5"], bloch, n=8, frames=FRAMES, tissue="U", theta=5, rot_axis="x")
