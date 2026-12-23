"""Original data: the authors' Fourier model, in Person 4's layout.

    original_acquisition(acq)   the same scenario as an existing acquisition (same
                                trajectory, order, frames, poses), signal replaced by
                                the authors' model
    original_scenario(...)      an Original acquisition without any Bloch data: Person 4's
                                own acquire() builds the trajectory, order, frames and
                                poses (with Person 3's motion package); the signal comes
                                from the authors' model

The authors' model is kspace/tests/helpers.reference_signal: Person 4's verbatim copy
of the authors' generate_kspace (kspace/tests/reference.py) applied to the authors'
moving phantom (scipy affine_transform, order 3), reordered into Person 4's readouts.
V2/V3 showed it equals the authors' kdata exactly. It is imported, never copied or
changed; Person 4 should keep it stable.

The object is the authors' phantom, paper_pd(core_size(n), n), unless a PD is passed
(the mock tests use Person 4's `blobs`). Person 1's PD map equals it to 6e-17.
"""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from . import io

ORIGINAL_MODEL = ("authors' generate_kspace (kspace/tests/reference.py) via "
                  "kspace/tests/helpers.reference_signal")
PD_TOLERANCE = 1e-6
# Person 4's acquire() needs a timing to build the echo times it stores; the Original
# model has no timing, so these are metadata only (the proposal's TR, TE; Bloch DUMMIES).
NOMINAL_TR, NOMINAL_TE, NOMINAL_DUMMIES = 8e-3, 2e-3, 300


def authors_pd(n):
    """The authors' phantom at size n, axes (x, y, z). Needs SigPy (Person 1's phantom)."""
    from phantom import core_size, paper_pd
    return np.ascontiguousarray(paper_pd(core_size(n), n).transpose(2, 1, 0))


def profile_of(meta):
    """Person 3's motion profile for a scenario's metadata."""
    from motion import drift, instantaneous, static
    frames = int(meta["frames"])
    if meta["motion"] == io.STATIC:
        return static(frames)
    make = {"instantaneous": instantaneous, "drift": drift}[meta["motion"]]
    return make(float(meta["theta"]), meta["rot_axis"], F=frames)


def original_acquisition(acq, pd=None):
    """`acq` with its signal (and Cartesian k-space) from the authors' Fourier model.

    Raises ValueError if the poses Person 4 assigned are not the motion profile's frames,
    or if no PD is given and the acquisition's object is not the authors' phantom.
    """
    from kspace import place_cartesian
    from kspace.tests.helpers import reference_signal
    from motion import MotionEngine

    n = acq.n
    if pd is None:
        pd, pd_source = authors_pd(n), "authors paper_pd(core_size(n), n)"
        gap = float(np.abs(pd - acq.pd).max())
        if gap > PD_TOLERANCE:
            raise ValueError(f"the acquisition's PD differs from the authors' phantom by {gap:.3g}; "
                             "pass pd= explicitly")
    else:
        pd, pd_source = np.asarray(pd), "given"
    if pd.shape != (n, n, n):
        raise ValueError(f"pd must have shape {(n, n, n)}")

    engine = MotionEngine(profile_of(acq.meta), (n,) * 3)
    if not np.allclose(acq.poses, engine.profile.poses[acq.frame]):
        raise ValueError("the acquisition's poses are not the motion profile's frames")

    data = dict(n=n, ordering=acq.ordering, trajectory=acq.trajectory, order=acq.order,
                signal=acq.signal)
    signal = reference_signal(pd, data, engine)
    kspace = place_cartesian(signal, acq.order, n) if acq.trajectory == io.CARTESIAN else None
    original = replace(acq, signal=signal, kspace=kspace, pd=pd, pipeline="original",
                       extra={**acq.extra, "original_model": ORIGINAL_MODEL,
                              "pd_source": pd_source, "layout_from": acq.pipeline})
    return io.check(original)


class _LayoutOnly:
    """What Person 4's acquire() needs to lay out a scenario; it simulates nothing.

    simulate() returns zeros, which original_acquisition() replaces. The phantom
    motion acquire() attaches is never used.
    """
    tr, te, dummies, sos_dwell = NOMINAL_TR, NOMINAL_TE, NOMINAL_DUMMIES, None

    def __init__(self, pd, fov):
        self.pd, self.fov = pd, fov

    def build_sequence(self, trajectory):
        return trajectory

    def tr_durations(self, sequence):
        return [self.tr] * (self.dummies + sequence.n_readouts)

    def load_phantom(self, tissue, n):
        zeros = np.zeros_like(self.pd)
        return SimpleNamespace(PD=self.pd, T1=zeros, T2=zeros, T2dash=zeros,
                               phantom_motion=None, voxel_motion=None)

    def simulate(self, sequence, phantom):
        return np.zeros(sequence.n_readouts * sequence.n_samples, np.complex64)


def original_scenario(name, n, frames, theta=None, rot_axis=None, pd=None, fov=0.2):
    """Original acquisition of Person 4's scenario `name` (e.g. "S5", "S9_sos_smooth").

    No Bloch data needed. The tissue label is "none": the Original model has no
    relaxation, so the same data pair with Config U and Config T.
    """
    from kspace import SCENARIOS, acquire

    obj = authors_pd(n) if pd is None else np.asarray(pd)
    data = acquire(SCENARIOS[name], _LayoutOnly(obj, fov), n=n, tissue="none", theta=theta,
                   rot_axis=rot_axis, frames=frames)
    layout_only = io.from_dict(data, "original", source=f"original_scenario({name})")
    return original_acquisition(layout_only, pd=pd)    # None: checked against the authors' PD
