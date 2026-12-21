"""Acquire one scenario: trajectory + motion + Bloch simulation -> k-space data (spec section 7)."""
from pathlib import Path

import numpy as np

from .providers import MotionProvider
from .scenarios import STATIC
from .sync import (ReadoutClock, displacement_motion, echo_times, frames_and_poses,
                   rotation_motion)
from .trajectory import CARTESIAN, CARTESIAN_SEED, NON_SMOOTH, cartesian, stack_of_stars

MAPS = ("PD", "T1", "T2", "T2dash")


def acquire(scenario, bloch, *, n, tissue, theta=None, rot_axis=None, frames=100,
            formulation="rotation", motion=None, trajectory=None):
    """Simulate `scenario` and return the arrays of its output file as a dict.

    bloch:       providers.BlochProvider, or a mock with the same methods
    tissue:      phantom configuration, "U" or "T" (no default, spec Q8)
    theta:       rotation magnitude in degrees; required with motion (spec Q2)
    rot_axis:    "x", "y" or "z", Person 3's labels; required with motion (spec Q2)
    formulation: "rotation" (phantom_motion) or "displacement" (voxel_motion)
    motion:      providers.MotionProvider, or a mock with the same methods
    trajectory:  use this one (e.g. from load_trajectory) instead of generating it
    """
    moving = scenario.motion != STATIC
    if moving and (theta is None or rot_axis is None):
        raise ValueError(f"{scenario.name} needs theta and rot_axis: "
                         "the pilot values are not decided (spec Q2)")
    if formulation not in ("rotation", "displacement"):
        raise ValueError(f"unknown formulation {formulation!r}")
    motion = MotionProvider() if motion is None else motion

    # Where, when, and in which pose
    rpf = motion.readouts_per_frame(scenario.trajectory, n, frames)
    if trajectory is not None:
        got = (trajectory.kind, trajectory.ordering, trajectory.n)
        if got != (scenario.trajectory, scenario.ordering, n):
            raise ValueError(f"trajectory {got} does not belong to {scenario.name} at n={n}")
    elif scenario.trajectory == CARTESIAN:
        trajectory = cartesian(n, scenario.ordering)
    else:
        trajectory = stack_of_stars(n, scenario.ordering, rpf * frames)
    engine = motion.engine(scenario.motion, theta, rot_axis, frames, n)
    frame, poses = frames_and_poses(trajectory, engine, rpf, frames if moving else None)

    # Simulate. A fresh phantom, so motion cannot leak from another scenario.
    sequence = bloch.build_sequence(trajectory)
    phantom = bloch.load_phantom(tissue, n)
    if moving:
        clock = ReadoutClock(bloch.tr_durations(sequence), bloch.dummies)
        if formulation == "rotation":
            phantom.phantom_motion = rotation_motion(poses, clock, motion.rotation_matrix)
        else:
            phantom.voxel_motion = displacement_motion(
                poses, clock, phantom.build().voxel_pos, n, bloch.fov,
                motion.spin_transform)
    signal = np.asarray(bloch.simulate(sequence, phantom))
    shape = (trajectory.n_readouts, trajectory.n_samples)
    if signal.size != np.prod(shape):
        raise ValueError(f"the simulation returned {signal.size} samples, expected {shape}")
    signal = signal.reshape(shape)
    if not np.isfinite(signal).all():
        raise ValueError("the simulated signal contains NaN or Inf")

    data = dict(
        signal=signal, coords=trajectory.coords, valid=trajectory.valid, order=trajectory.order,
        times=echo_times(trajectory.n_readouts, bloch.tr, bloch.te, bloch.dummies),
        frame=frame, poses=poses, fov=bloch.fov,
        **{name: np.asarray(getattr(phantom, name)) for name in MAPS},
        scenario=scenario.name, trajectory=scenario.trajectory, ordering=scenario.ordering,
        motion=scenario.motion, tissue=tissue, n=n, frames=frames, readouts_per_frame=rpf,
        tr=bloch.tr, te=bloch.te, dummies=bloch.dummies,
    )
    if moving:
        data.update(theta=theta, rot_axis=rot_axis, formulation=formulation)
    if scenario.trajectory == CARTESIAN:
        data["kspace"] = place_cartesian(signal, trajectory.order, n)
        if scenario.ordering == NON_SMOOTH:
            data["seed"] = CARTESIAN_SEED
    else:
        data["sos_dwell"] = np.nan if bloch.sos_dwell is None else bloch.sos_dwell
    return data


def place_cartesian(signal, order, n):
    """Centred k-space (kx, ky, kz) from the readouts; every line must appear exactly once."""
    order = np.asarray(order)
    lines = (order[:, 0] + n // 2) * n + order[:, 1] + n // 2
    if (np.abs(order + 0.5) > n / 2).any() or not np.array_equal(np.sort(lines), np.arange(n * n)):
        raise ValueError("order must contain every (ky, kz) line exactly once")
    kspace = np.empty((n, n, n), dtype=np.complex64)
    kspace[:, order[:, 0] + n // 2, order[:, 1] + n // 2] = np.asarray(signal).T
    return kspace


def file_name(scenario, tissue, n, theta=None, rot_axis=None, formulation="rotation"):
    """E.g. S1_U_64_10deg_x.npz, S9_cartesian_U_64.npz."""
    name = f"{scenario}_{tissue}_{n}"
    if theta is not None:
        name += f"_{theta:g}deg_{rot_axis}"
        if formulation != "rotation":
            name += f"_{formulation}"
    return name + ".npz"


def save(data, folder, overwrite=False):
    keys = ("scenario", "tissue", "n", "theta", "rot_axis", "formulation")
    path = Path(folder) / file_name(**{key: data[key] for key in keys if key in data})
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **data)
    return path


def load(path):
    """Saved scenario as a dict; scalars come back as Python values."""
    with np.load(path) as file:
        return {key: file[key].item() if file[key].ndim == 0 else file[key]
                for key in file.files}
