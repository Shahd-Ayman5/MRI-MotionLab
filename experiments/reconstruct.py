"""recon.run with runtime and peak memory added to its run.json.

    python -m experiments.reconstruct --protocol C --source files --acq Output/acquisition \
        --tissue U --scenarios all --n 16 --theta 10 --axis x

Takes exactly the arguments of `python -m recon.run` and runs it unchanged; afterwards
it adds `label`, `peak_rss_mb`, `git` and the provisional-setting notes to run.json.
Pass relative paths (--acq Output/acquisition) so no local path is written.
"""
import json
import sys
import time

from recon import run

from .provenance import LABELS, PROVISIONAL, PeakRSS, git_state


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    rss = PeakRSS()
    start = time.perf_counter()
    out = run.main(argv)
    seconds, peak = time.perf_counter() - start, rss.peak
    rss.stop()
    info = json.loads((out / "run.json").read_text())
    if "--acq" in argv:                               # keep only a relative path
        info["acq"] = argv[argv.index("--acq") + 1].replace("\\", "/")
    pipelines = set(info["pipelines"])
    info["label"] = {p: LABELS["mock" if p == "mock" else p] for p in pipelines}
    info["git"] = git_state()
    info["runtime_s"] = round(seconds, 1)
    info["peak_rss_mb"] = round(peak / 2**20)
    info["provisional"] = ([PROVISIONAL["theta_axis"]] if info.get("theta") is not None else []) \
        + ([PROVISIONAL["tissue"]] if info.get("tissue") == "U" else [])
    (out / "run.json").write_text(json.dumps(info, indent=1))
    print(f"{out.name}: {seconds:.0f} s, peak {peak / 2**20:.0f} MB")


if __name__ == "__main__":
    main()
