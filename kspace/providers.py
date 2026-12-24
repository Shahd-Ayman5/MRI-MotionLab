"""Thin adapters to the other members' modules. Tests replace them with mocks."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class MotionProvider:
    """Person 3's motion package."""

    def readouts_per_frame(self, trajectory, n, frames):
        from motion import readouts_per_frame
        return readouts_per_frame(trajectory, n, frames)

    def engine(self, kind, theta, rot_axis, frames, n):
        from motion import MotionEngine, drift, instantaneous, static
        if kind == "static":
            profile = static(frames)
        else:
            profile = {"instantaneous": instantaneous, "drift": drift}[kind](
                theta, rot_axis, F=frames)
        return MotionEngine(profile, (n,) * 3)

    def rotation_matrix(self, rx, ry, rz):
        from motion import rotation_matrix
        return rotation_matrix(rx, ry, rz)

    def spin_transform(self, points, pose, shape):
        from motion import spin_transform
        return spin_transform(points, pose, shape)


class RadialSequenceMissing(NotImplementedError):
    """Stack-of-Stars needs a radial GRE sequence that does not exist yet (Q5)."""


class BlochProvider:
    """Person 2's Bloch simulation with Person 1's phantom.

    Stack-of-Stars needs `build_radial(trajectory, dwell, *, fov, tr, te, dummies) ->
    PyPulseq sequence` and `sos_dwell` in seconds. Neither has a default: both are open (spec Q5).
    """

    def __init__(self, build_radial=None, sos_dwell=None, dummies=None):
        for folder in (ROOT, ROOT / "Bloch"):  # Bloch/ is not a package
            if str(folder) not in sys.path:
                sys.path.insert(0, str(folder))
        import bloch
        import config
        self._bloch = bloch
        self.tr, self.te, self.fov = config.TR, config.TE, config.FOV
        self.dummies = bloch.DUMMIES if dummies is None else dummies
        self.build_radial, self.sos_dwell = build_radial, sos_dwell

    def check_supported(self, trajectory_kind):
        if trajectory_kind == "sos" and (self.build_radial is None or self.sos_dwell is None):
            raise RadialSequenceMissing(
                "Stack-of-Stars needs a radial GRE sequence and its dwell time; "
                "both are still open (kspace_acquisition_spec.md, Q5)")

    def build_sequence(self, trajectory):
        self.check_supported(trajectory.kind)
        if trajectory.kind == "sos":
            return self.build_radial(trajectory, self.sos_dwell, fov=self.fov,
                                     tr=self.tr, te=self.te, dummies=self.dummies)
        return self._bloch.build_gre(trajectory.order, trajectory.n, fov=self.fov,
                                     tr=self.tr, te=self.te, dummies=self.dummies)

    def tr_durations(self, sequence):
        """Duration of every TR as MRzero sums it, dummies included."""
        return [float(rep.event_time.sum()) for rep in self._bloch.to_mrzero(sequence)]

    def load_phantom(self, tissue, n):
        from phantom import load_phantom
        return load_phantom(tissue, n, self.fov)

    def simulate(self, sequence, phantom):
        return self._bloch.simulate(sequence, phantom, spoiling="ideal")
