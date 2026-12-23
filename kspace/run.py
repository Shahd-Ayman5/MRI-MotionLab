"""Acquire pilot scenarios with the real Bloch simulation.

    python -m kspace.run S1 S2 --tissue U --theta 10 --axis x --n 16 --frames 8
    python -m kspace.run S9_cartesian --tissue U

Tissue, magnitude and axis have no defaults: the team has not fixed them (spec Q2, Q8).
Stack-of-Stars scenarios cannot run until a radial GRE sequence exists (spec Q5).
"""
import argparse
import time
from pathlib import Path

from .pipeline import acquire, file_name, save
from .providers import ROOT, BlochProvider, RadialSequenceMissing
from .scenarios import STATIC, select


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenarios", nargs="+", help="S1 ... S8, S9, S9_cartesian, ... or all")
    parser.add_argument("--tissue", choices=("U", "T"), required=True)
    parser.add_argument("--theta", type=float, help="rotation magnitude in degrees")
    parser.add_argument("--axis", choices=("x", "y", "z"), help="Person 3's rot_axis label")
    parser.add_argument("--n", type=int, default=64, help="matrix size")
    parser.add_argument("--frames", type=int, default=100, help="motion frames")
    parser.add_argument("--formulation", choices=("rotation", "displacement"), default="rotation")
    parser.add_argument("--out", type=Path, default=ROOT / "Output" / "acquisition")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    # Report every problem before starting a long simulation
    try:
        scenarios = select(args.scenarios)
        bloch = BlochProvider()
        # Stack-of-Stars: radial GRE from Bloch/bloch.py (2x oversampled spokes)
        bloch.build_radial, bloch.sos_dwell = bloch._bloch.build_sos, bloch._bloch.SOS_DWELL
        for scenario in scenarios:
            bloch.check_supported(scenario.trajectory)
    except (ValueError, RadialSequenceMissing) as error:
        parser.error(str(error))
    if any(s.motion != STATIC for s in scenarios) and None in (args.theta, args.axis):
        parser.error("motion scenarios need --theta and --axis (not decided yet, spec Q2)")

    if not args.overwrite:
        for s in scenarios:
            pose = () if s.motion == STATIC else (args.theta, args.axis, args.formulation)
            path = args.out / file_name(s.name, args.tissue, args.n, *pose)
            if path.exists():
                parser.error(f"{path} already exists; use --overwrite to replace it")

    for scenario in scenarios:
        start = time.time()
        data = acquire(scenario, bloch, n=args.n, tissue=args.tissue, theta=args.theta,
                       rot_axis=args.axis, frames=args.frames, formulation=args.formulation)
        path = save(data, args.out, args.overwrite)
        print(f"{scenario.name}: {len(data['signal'])} readouts in "
              f"{time.time() - start:.0f} s -> {path}", flush=True)


if __name__ == "__main__":
    main()
