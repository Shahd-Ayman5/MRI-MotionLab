"""What does the Bloch simulation add to a plain Fourier model with moving point voxels?

    python -m experiments.bloch_vs_fourier --tissue U T --n 16 32 --frames 8 --theta 10 --axis x

For every real Bloch file, predict the signal WITHOUT simulation: weight each voxel by
its analytical spoiled-GRE signal, move the voxels as points with the same poses, and
Fourier transform (Person 4's FourierBloch mock). One complex scale per file is fitted
on the valid samples. residual_valid near 0 means that Bloch signal = static contrast
x geometry, i.e. the scan contains no additional motion-dependent spin physics.
residual_invalid covers the Stack-of-Stars corners outside Nyquist, which MRzero's
voxel dephasing suppresses and Protocol C excludes. Writes
Output/validation/bloch_vs_fourier.csv.

--readouts K checks a subset only (the direct Fourier sum is slow at 64^3): the K/4
readouts nearest the k-space centre plus random ones, seed 0.
"""
import argparse

import numpy as np
import pandas as pd

from kspace import SCENARIOS, acquire
from kspace.pipeline import file_name, load
from kspace.tests.mocks import FourierBloch

from .provenance import ROOT, git_state, relative
from .static_validation import expected


class SampledFourier(FourierBloch):
    """FourierBloch on some of the readouts; the others are left at zero."""

    def __init__(self, pd, picked):
        super().__init__(pd)
        self.picked = picked

    def simulate(self, sequence, phantom):
        pos, weight = phantom.build().voxel_pos, self.pd[self.pd > 0]
        durations = self.tr_durations(sequence)
        starts = np.concatenate([[0], np.add.accumulate(
            np.asarray(durations, np.float32), dtype=np.float32)[:-1]])
        signal = np.zeros((sequence.n_readouts, sequence.n_samples), complex)
        for r in self.picked:
            moved = pos
            if phantom.phantom_motion is not None:
                tr = r + self.dummies
                time = np.float32(starts[tr] + 0.3 * durations[tr])
                rot, offset = phantom.phantom_motion(np.array([time], np.float32))
                moved = pos @ rot[0] + offset[0]
            k = sequence.coords[r] / self.fov
            signal[r] = np.exp(-2j * np.pi * (k @ moved.T)) @ weight
        return signal.ravel()


def pick_readouts(coords, count):
    """Readout indices: count/4 nearest the centre of k-space, the rest random (seed 0)."""
    total = len(coords)
    if count is None or count >= total:
        return np.arange(total)
    nearest = np.argsort(np.linalg.norm(coords, axis=2).min(axis=1), kind="stable")[:count // 4]
    rest = np.setdiff1d(np.arange(total), nearest)
    chosen = np.random.default_rng(0).choice(rest, count - len(nearest), replace=False)
    return np.sort(np.concatenate([nearest, chosen]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tissue", nargs="+", default=["U"])
    parser.add_argument("--n", type=int, nargs="+", default=[16])
    parser.add_argument("--frames", type=int, required=True)
    parser.add_argument("--theta", type=float, required=True)
    parser.add_argument("--axis", required=True)
    parser.add_argument("--readouts", type=int, help="check only this many readouts per file")
    parser.add_argument("--out", default="Output/validation/bloch_vs_fourier.csv")
    args = parser.parse_args(argv)
    rows = []
    for tissue in args.tissue:
        for n in args.n:
            for name, scenario in SCENARIOS.items():
                pose = (args.theta, args.axis) if scenario.motion != "static" else ()
                path = ROOT / "Output" / "acquisition" / file_name(name, tissue, n, *pose)
                if not path.exists():
                    continue
                real = load(path)
                if int(real["frames"]) != args.frames:
                    raise SystemExit(f"{relative(path)} has {real['frames']} frames")
                kw = dict(theta=args.theta, rot_axis=args.axis) if pose else {}
                picked = pick_readouts(real["coords"], args.readouts)
                model = acquire(scenario, SampledFourier(expected(real), picked), n=n, tissue=tissue,
                                frames=args.frames, **kw)
                for key in ("order", "poses", "valid"):
                    if not np.array_equal(real[key], model[key]):
                        raise SystemExit(f"{name}: {key} differs, not the same scan")
                x, y, v = (d[key][picked] for d, key in (
                    (real, "signal"), (model, "signal"), (real, "valid")))
                scale = np.vdot(y[v], x[v]) / np.vdot(y[v], y[v])

                def residual(q):
                    return float(np.linalg.norm((x - scale * y)[q]) / np.linalg.norm(scale * y[q]))
                rows.append(dict(tissue=tissue, n=n, scenario=name, frames=args.frames,
                                 readouts_checked=len(picked), scale_abs=abs(scale), residual_valid=residual(v),
                                 residual_invalid=residual(~v) if (~v).any() else np.nan,
                                 file=relative(path), git_commit=git_state()["commit"]))
    frame = pd.DataFrame(rows)
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out, index=False)
    print(frame.drop(columns=["file", "git_commit"]).to_string(index=False))


if __name__ == "__main__":
    main()
