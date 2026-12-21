"""Mock Bloch and motion providers (spec section 9). NumPy only."""
from types import SimpleNamespace

import numpy as np

N, FRAMES, DUMMIES = 4, 4, 2
RX = {"instantaneous": (-5.0, -5.0, 5.0, 5.0), "drift": (-5.0, -5 / 3, 5 / 3, 5.0),
      "static": (0.0,) * 4}


class MockEngine:
    """Same methods as motion.MotionEngine; rotation about array axis 0 only."""

    def __init__(self, kind):
        self.table = np.zeros((FRAMES, 6))
        self.table[:, 3] = RX[kind]

    def frame_of_readout(self, acq_position, readouts_per_frame):
        frame = np.asarray(acq_position) // readouts_per_frame
        if frame.max() >= FRAMES:
            raise ValueError("frame index out of range")
        return frame

    def pose_per_readout(self, acq_position, readouts_per_frame):
        return self.table[self.frame_of_readout(acq_position, readouts_per_frame)]


class MockMotion:
    def readouts_per_frame(self, trajectory, n, frames):
        assert (n, frames) == (N, FRAMES)
        return {"cartesian": 4, "sos": 2}[trajectory]

    def engine(self, kind, theta, rot_axis, frames, n):
        return MockEngine(kind)

    def rotation_matrix(self, rx, ry, rz):
        c, s = np.cos(np.deg2rad(rx)), np.sin(np.deg2rad(rx))
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


class TagBloch:
    """Sample i of readout r returns r + 1j*i, so every value shows where it came from."""
    tr, te, fov, dummies, sos_dwell = 8e-3, 2e-3, 0.2, DUMMIES, None

    def build_sequence(self, trajectory):
        return trajectory

    def tr_durations(self, sequence):
        return [self.tr] * (self.dummies + sequence.n_readouts)

    def load_phantom(self, tissue, n):
        maps = {name: np.ones((n,) * 3) for name in ("PD", "T1", "T2", "T2dash")}
        return SimpleNamespace(phantom_motion=None, voxel_motion=None, **maps)

    def simulate(self, sequence, phantom):
        r, i = np.mgrid[:sequence.n_readouts, :sequence.n_samples]
        return (r + 1j * i).ravel()


def tr_times(durations, fractions=(1e-3, 0.25, 0.6, 0.999)):
    """Times inside every TR on a clock summed in float32, like MRzero's."""
    start = np.float32(0)
    for duration in np.asarray(durations, dtype=np.float32):
        yield start + duration * np.asarray(fractions, dtype=np.float32)
        start = np.float32(start + duration)


class ClockBloch(TagBloch):
    """Asks for the motion during every TR and records the rotation it receives."""

    def simulate(self, sequence, phantom):
        rot = [phantom.phantom_motion(t)[0] for t in tr_times(self.tr_durations(sequence))]
        self.rotations = np.array(rot)  # (TRs, times, 3, 3)
        return super().simulate(sequence, phantom)


class FourierBloch(TagBloch):
    """Exact Fourier signal of the moving voxels: tests geometry without Bloch physics.

    Like MRzero, it asks for the motion on its own clock and moves the voxels.
    """
    dummies = 3

    def __init__(self, pd):
        self.pd = pd

    def load_phantom(self, tissue, n):
        voxels = np.argwhere(self.pd > 0)
        pos = (voxels - n // 2) * self.fov / n
        phantom = super().load_phantom(tissue, n)
        phantom.PD = self.pd
        phantom.build = lambda: SimpleNamespace(voxel_pos=pos)
        return phantom

    def simulate(self, sequence, phantom):
        pos, weight = phantom.build().voxel_pos, self.pd[self.pd > 0]
        signal = []
        for tr, times in enumerate(tr_times(self.tr_durations(sequence), (0.3,))):
            if tr < self.dummies:
                continue
            moved = pos
            if phantom.voxel_motion is not None:
                moved = phantom.voxel_motion(times)[0]
            elif phantom.phantom_motion is not None:
                rot, offset = phantom.phantom_motion(times)
                moved = pos @ rot[0] + offset[0]
            k = sequence.coords[tr - self.dummies] / self.fov
            signal.append(np.exp(-2j * np.pi * (k @ moved.T)) @ weight)
        return np.concatenate(signal)
