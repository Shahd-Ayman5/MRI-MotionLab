"""Provenance, runtime and peak-memory records for every experiment.

Each experiment output gets a JSON sidecar with: what was run (label, arguments),
the code (git commit, uncommitted changes), the environment (package versions,
CPU, RAM), the seed where one is used, runtime and peak memory. Paths are
written relative to the repository, so no local machine path ends up in a file.
"""
import json
import platform
import subprocess
import threading
import time
from importlib import metadata
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]

# How every result is labelled (the instruction: never mix mock, Original and Bloch)
LABELS = {
    "bloch": "real Bloch (MRzeroCore) acquisition",
    "original": "Original pipeline (authors' image-domain motion model, SigPy NUFFT)",
    "mock": "MOCK - Fourier stand-in for the Bloch simulation, development only",
}

# Settings the team has not decided yet (spec Q2, Q8): used for development only
PROVISIONAL = {
    "theta_axis": "Q2 open: pilot magnitude/axis 10 deg about 'x' is PROVISIONAL "
                  "(paper: +-1.5/5/10 deg about x/y/z; location shift x +-10 deg)",
    "tissue": "Q8 open: Config U is PROVISIONAL (U values not yet confirmed by the team)",
}

PACKAGES = ("numpy", "scipy", "torch", "MRzeroCore", "pypulseq", "sigpy", "scikit-image",
            "matplotlib", "pandas", "psutil")


class PeakRSS:
    """Highest resident memory of this process, sampled every `interval` seconds."""

    def __init__(self, interval=0.05):
        self.process, self.interval = psutil.Process(), interval
        self.peak = self.process.memory_info().rss
        self._stop = threading.Event()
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


def git_state():
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                                  check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    status = run("status", "--porcelain")
    return dict(commit=run("rev-parse", "HEAD"),
                uncommitted_changes=None if status is None else sorted(
                    line[3:] for line in status.splitlines()))


def environment():
    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return dict(python=platform.python_version(), platform=platform.platform(),
                cpu=platform.processor(), logical_cpus=psutil.cpu_count(),
                ram_gb=round(psutil.virtual_memory().total / 2**30, 1), packages=versions)


def relative(path):
    """Path relative to the repository, with forward slashes."""
    path = Path(path).resolve()
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.name


def write_sidecar(path, record):
    """Write `record` next to `path` as <path>.json; returns the sidecar path."""
    sidecar = Path(str(path) + ".json")
    sidecar.write_text(json.dumps(record, indent=1, default=str))
    return sidecar
