"""Real Bloch acquisitions with a provenance record per file.

    python -m experiments.acquire all --tissue U --theta 10 --axis x --n 16 --frames 8

Runs Person 4's kspace.pipeline.acquire / save unchanged, one scenario at a time
(never two simulations at once), and writes <file>.npz.json next to each file with
the arguments, seed, versions, git commit, runtime and peak memory. A scenario that
fails (e.g. out of memory) is recorded in the log and the run continues.
"""
import argparse
import gc
import json
import time
import traceback
from pathlib import Path

from kspace.pipeline import acquire, file_name, save
from kspace.providers import BlochProvider
from kspace.scenarios import STATIC, select
from kspace.trajectory import CARTESIAN_SEED

from .provenance import (LABELS, PROVISIONAL, ROOT, PeakRSS, environment, git_state,
                         relative, write_sidecar)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenarios", nargs="+")
    parser.add_argument("--tissue", choices=("U", "T"), required=True)
    parser.add_argument("--theta", type=float, required=True)
    parser.add_argument("--axis", choices=("x", "y", "z"), required=True)
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--frames", type=int, required=True)
    parser.add_argument("--formulation", choices=("rotation", "displacement"),
                        default="rotation")
    parser.add_argument("--out", type=Path, default=ROOT / "Output" / "acquisition")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    scenarios = select(args.scenarios)
    bloch = BlochProvider()
    bloch.build_radial, bloch.sos_dwell = bloch._bloch.build_sos, bloch._bloch.SOS_DWELL
    args.out.mkdir(parents=True, exist_ok=True)
    log = args.out / f"acquire_log_n{args.n}_{args.tissue}.jsonl"
    rss = PeakRSS()
    common = dict(label=LABELS["bloch"], git=git_state(), environment=environment(),
                  provisional=[PROVISIONAL["theta_axis"]]
                  + ([PROVISIONAL["tissue"]] if args.tissue == "U" else []),
                  voxels_per_group=bloch._bloch.VOXELS_PER_GROUP,
                  device=bloch._bloch.DEVICE)

    for scenario in scenarios:
        moving = scenario.motion != STATIC
        pose = (args.theta, args.axis, args.formulation) if moving else ()
        path = args.out / file_name(scenario.name, args.tissue, args.n, *pose)
        if path.exists() and not args.overwrite:
            print(f"{scenario.name}: {relative(path)} exists, skipped", flush=True)
            continue
        record = dict(common, scenario=scenario.name, trajectory=scenario.trajectory,
                      ordering=scenario.ordering, motion=scenario.motion,
                      n=args.n, frames=args.frames, tissue=args.tissue,
                      theta=args.theta if moving else None,
                      rot_axis=args.axis if moving else None,
                      formulation=args.formulation if moving else None,
                      seed=CARTESIAN_SEED if (scenario.trajectory == "cartesian"
                                              and scenario.ordering == "non-smooth") else None,
                      acquisition=dict(tr=bloch.tr, te=bloch.te, dummies=bloch.dummies,
                                       fov=bloch.fov, spoiling="ideal",
                                       sos_dwell=bloch.sos_dwell))
        gc.collect()
        before = rss.reset()
        start = time.perf_counter()
        try:
            data = acquire(scenario, bloch, n=args.n, tissue=args.tissue, theta=args.theta,
                           rot_axis=args.axis, frames=args.frames,
                           formulation=args.formulation)
            saved = save(data, args.out, args.overwrite)
            record.update(status="ok", file=relative(saved),
                          readouts=int(data["signal"].shape[0]),
                          samples_per_readout=int(data["signal"].shape[1]))
            del data
        except Exception as error:               # noqa: BLE001 - record and go on
            record.update(status="failed", error=f"{type(error).__name__}: {error}",
                          traceback=traceback.format_exc(limit=5))
            saved = None
        record.update(runtime_s=round(time.perf_counter() - start, 1),
                      peak_rss_mb=round(rss.peak / 2**20),
                      rss_before_mb=round(before / 2**20))
        if saved is not None:
            write_sidecar(saved, record)
        with open(log, "a") as file:
            file.write(json.dumps({k: v for k, v in record.items()
                                   if k not in ("environment",)}, default=str) + "\n")
        print(f"{scenario.name}: {record['status']} in {record['runtime_s']} s, "
              f"peak {record['peak_rss_mb']} MB", flush=True)
        gc.collect()
    rss.stop()


if __name__ == "__main__":
    main()
