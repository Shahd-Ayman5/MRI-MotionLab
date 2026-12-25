"""Profile runtime and peak memory of one Bloch scan, stage by stage.

    python Bloch/profile_memory.py --n 16 --trajectory cartesian
    python Bloch/profile_memory.py --n 64 --trajectory sos --group 2000 --json out.json

Peak resident memory (RSS) is sampled every 20 ms in a background thread, so short
spikes can be missed by up to that interval. Stages: phantom, sequence (PyPulseq
events), simulate (bloch.simulate: MRzero import, graph and all voxel groups).
"""
import argparse
import json
import platform
import sys
import threading
import time
from pathlib import Path

import numpy as np
import psutil
import torch

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / "Bloch"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import bloch                                   # noqa: E402
from kspace import cartesian, stack_of_stars    # noqa: E402
from motion import readouts_per_frame        # noqa: E402
from phantom import load_phantom               # noqa: E402
import config                                  # noqa: E402


class PeakRSS:
    """Highest RSS of this process seen since the last reset, in bytes."""

    def __init__(self, interval=0.02):
        self.process, self.interval = psutil.Process(), interval
        self.peak, self._stop = 0, threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            self.peak = max(self.peak, self.process.memory_info().rss)
            time.sleep(self.interval)

    def reset(self):
        self.peak = self.process.memory_info().rss
        return self.peak

    def stop(self):
        self._stop.set()
        self._thread.join()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=16)
    parser.add_argument("--trajectory", choices=("cartesian", "sos"), default="cartesian")
    parser.add_argument("--tissue", choices=("U", "T"), default="U")
    parser.add_argument("--frames", type=int, default=100, help="sets the SoS spoke count")
    parser.add_argument("--group", type=int, default=bloch.VOXELS_PER_GROUP,
                        help="voxels simulated together (bloch.VOXELS_PER_GROUP)")
    parser.add_argument("--threads", type=int, default=None, help="torch.set_num_threads")
    parser.add_argument("--json", type=Path, help="append the result as one JSON line")
    args = parser.parse_args(argv)
    if args.threads:
        torch.set_num_threads(args.threads)
    bloch.VOXELS_PER_GROUP = args.group

    rss = PeakRSS()
    result = dict(n=args.n, trajectory=args.trajectory, tissue=args.tissue,
                  voxels_per_group=args.group, torch_threads=torch.get_num_threads(),
                  python=platform.python_version(), torch=torch.__version__,
                  cpu=platform.processor(), ram_total_gb=psutil.virtual_memory().total / 2**30,
                  baseline_rss_mb=rss.reset() / 2**20, stages={})

    def stage(name, work):
        before = rss.reset()
        start = time.perf_counter()
        out = work()
        result["stages"][name] = dict(seconds=time.perf_counter() - start,
                                      peak_rss_mb=rss.peak / 2**20,
                                      increase_mb=(rss.peak - before) / 2**20)
        print(f"{name:9s} {result['stages'][name]['seconds']:8.1f} s  "
              f"peak {rss.peak / 2**20:8.0f} MB", flush=True)
        return out

    phantom = stage("phantom", lambda: load_phantom(args.tissue, args.n, config.FOV))
    if args.trajectory == "sos":
        spokes = readouts_per_frame("sos", args.n, args.frames) * args.frames
        trajectory = stack_of_stars(args.n, "smooth", spokes)
        seq = stage("sequence", lambda: bloch.build_sos(trajectory, bloch.SOS_DWELL))
    else:
        trajectory = cartesian(args.n, "smooth")
        seq = stage("sequence", lambda: bloch.build_gre(trajectory.order, args.n))
    result["readouts"], result["samples"] = trajectory.n_readouts, trajectory.n_samples
    data = phantom.build()
    result["voxels"] = int(len(data.PD))
    signal = stage("simulate", lambda: bloch.simulate(seq, phantom, "ideal"))
    result["signal_finite"] = bool(np.isfinite(signal).all())
    result["total_seconds"] = sum(s["seconds"] for s in result["stages"].values())
    result["peak_rss_mb"] = max(s["peak_rss_mb"] for s in result["stages"].values())
    rss.stop()
    print(json.dumps(result, indent=1))
    if args.json:
        with open(args.json, "a") as file:
            file.write(json.dumps(result) + "\n")


if __name__ == "__main__":
    main()
