"""Loading acquisitions and saving results. The only module that touches files.

Acquisitions
    load_acquisition(path, pipeline)  a file written by Person 4's kspace.pipeline.save
    from_dict(data, pipeline)         the same dict in memory (what kspace.acquire returns)
    load_legacy_static(path)          Person 2's Bloch/outputs/static_*_ideal.npz (Cartesian,
                                      static only), for development before Person 4's
                                      files exist. Not a Person 4 acquisition.

Every Acquisition carries a `pipeline` label:
    "bloch"     Bloch simulation (Person 2 via Person 4's pipeline)
    "original"  the authors' Fourier model (recon.baseline)
    "mock"      Person 4's NumPy mock simulators; stands in for Bloch in tests only

Results
    environment()               software versions, stored with every result
    save_reconstruction(...)    image + metadata (.npz)
    write_rows(...)             metric table (.csv)
Nothing is overwritten unless overwrite=True, as in Person 4's command line.
"""
import csv
import json
import platform
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from . import layout

PIPELINES = ("bloch", "original", "mock")
CARTESIAN, SOS, STATIC = "cartesian", "sos", "static"

# Keys of a Person 4 scenario file (kspace/pipeline.py, acquire); spec section 7.
ARRAY_KEYS = ("signal", "coords", "valid", "order", "times", "frame", "poses",
              "PD", "T1", "T2", "T2dash")
SCALAR_KEYS = ("scenario", "trajectory", "ordering", "motion", "tissue", "n", "frames",
               "readouts_per_frame", "fov", "tr", "te", "dummies")
MOTION_KEYS = ("theta", "rot_axis", "formulation")


@dataclass(frozen=True)
class Acquisition:
    """One scenario in Person 4's layout (simulator axes x, y, z)."""
    signal: np.ndarray            # (R, S) complex, one row per readout in acquisition order
    coords: np.ndarray            # (R, S, 3) (kx, ky, kz), units of 1/FOV
    valid: np.ndarray             # (R, S) bool, False where MRzero returns no signal
    order: np.ndarray             # (R, 2) int: (ky, kz) or (spoke, kz)
    frame: np.ndarray             # (R,) motion frame of every readout
    poses: np.ndarray             # (R, 6) pose of every readout
    pd: np.ndarray                # (n, n, n) proton density of the simulated object
    meta: dict                    # scenario, trajectory, ordering, motion, tissue, n, ...
    pipeline: str                 # "bloch" | "original" | "mock"
    kspace: np.ndarray = None     # (n, n, n) Cartesian k-space (kx, ky, kz); None for SoS
    source: str = ""              # where the data came from
    extra: dict = field(default_factory=dict)   # provenance added later (e.g. baseline)

    @property
    def n(self):
        return int(self.meta["n"])

    @property
    def trajectory(self):
        return self.meta["trajectory"]

    @property
    def ordering(self):
        return self.meta["ordering"]

    @property
    def motion(self):
        return self.meta["motion"]

    @property
    def scenario(self):
        return self.meta["scenario"]

    def with_signal(self, signal, kspace, pipeline, **extra):
        """A copy with new data and pipeline label; coordinates and poses are kept."""
        return replace(self, signal=signal, kspace=kspace, pipeline=pipeline,
                       extra={**self.extra, **extra})


def check(acq):
    """Raise ValueError unless the acquisition is consistent (spec section 7)."""
    if acq.pipeline not in PIPELINES:
        raise ValueError(f"pipeline must be one of {PIPELINES}, got {acq.pipeline!r}")
    missing = [k for k in ("scenario", "trajectory", "ordering", "motion", "tissue", "n", "frames")
               if k not in acq.meta]
    if acq.meta.get("motion") not in (None, STATIC):
        missing += [k for k in ("theta", "rot_axis") if k not in acq.meta]
    if missing:
        raise ValueError(f"metadata is missing {missing}")
    n, kind = acq.n, acq.trajectory
    if kind not in (CARTESIAN, SOS):
        raise ValueError(f"unknown trajectory {kind!r}")

    signal, coords, valid = np.asarray(acq.signal), np.asarray(acq.coords), np.asarray(acq.valid)
    R, S = signal.shape if signal.ndim == 2 else (None, None)
    if R is None or not np.iscomplexobj(signal):
        raise ValueError(f"signal must be complex (readouts, samples), got {signal.dtype} {signal.shape}")
    if not np.isfinite(signal).all():
        raise ValueError("signal contains NaN or Inf")
    for name, array, shape in (("coords", coords, (R, S, 3)), ("valid", valid, (R, S)),
                               ("order", acq.order, (R, 2)), ("frame", acq.frame, (R,)),
                               ("poses", acq.poses, (R, 6)), ("pd", acq.pd, (n, n, n))):
        if np.shape(array) != shape:
            raise ValueError(f"{name} has shape {np.shape(array)}, expected {shape}")
    if valid.dtype != bool:
        raise ValueError("valid must be boolean")
    if not np.issubdtype(np.asarray(acq.order).dtype, np.integer):
        raise ValueError("order must hold integers")
    if acq.motion == STATIC and np.any(acq.poses):
        raise ValueError("a static scenario has non-zero poses")

    if kind == CARTESIAN:
        if (R, S) != (n * n, n):
            raise ValueError(f"Cartesian data must be ({n * n}, {n}), got {(R, S)}")
        if not valid.all():
            raise ValueError("Cartesian data cannot have invalid samples")
        if acq.kspace is None or np.shape(acq.kspace) != (n, n, n):
            raise ValueError(f"Cartesian data needs kspace of shape {(n, n, n)}")
        from kspace import place_cartesian
        if not np.array_equal(place_cartesian(signal, acq.order, n), acq.kspace):
            raise ValueError("kspace does not match signal placed by order")
    else:
        if S != int(np.sqrt(2) * n * 2):
            raise ValueError(f"Stack-of-Stars spokes must have {int(np.sqrt(2) * n * 2)} samples")
        layout.check_sos_order(acq.order, n)
        layout.spoke_coords(coords, n)                  # raises if kz partitions differ
        layout.spoke_valid(valid, n)
        rule = np.abs(coords[..., :2]).max(axis=-1) <= n / 2 + 1e-4   # Person 4's valid rule
        if not np.array_equal(rule, valid):
            raise ValueError("valid does not match |kx|, |ky| <= n/2")
        per_spoke = layout._per_spoke(acq.poses, n, "poses")
        if not (per_spoke == per_spoke[:, :1]).all():
            raise ValueError("the pose changes within a spoke")
    return acq


def from_dict(data, pipeline, source=""):
    """Acquisition from a Person 4 scenario dict (kspace.acquire or kspace.load)."""
    missing = [k for k in ARRAY_KEYS + SCALAR_KEYS if k not in data]
    if data.get("motion", STATIC) != STATIC:
        missing += [k for k in MOTION_KEYS if k not in data]
    if data.get("trajectory") == CARTESIAN and "kspace" not in data:
        missing.append("kspace")
    if missing:
        raise ValueError(f"{source or 'data'} has no {missing}")
    arrays = set(ARRAY_KEYS) | {"kspace"}
    meta = {k: _plain(v) for k, v in data.items() if k not in arrays}
    acq = Acquisition(signal=np.asarray(data["signal"]), coords=np.asarray(data["coords"]),
                      valid=np.asarray(data["valid"]), order=np.asarray(data["order"]),
                      frame=np.asarray(data["frame"]), poses=np.asarray(data["poses"], float),
                      pd=np.asarray(data["PD"]), meta=meta, pipeline=pipeline,
                      kspace=None if data.get("kspace") is None else np.asarray(data["kspace"]),
                      source=_relative(source))
    return check(acq)


def load_acquisition(path, pipeline="bloch"):
    """Load a scenario file written by Person 4's kspace.pipeline.save."""
    from kspace import load
    return from_dict(load(path), pipeline, source=Path(path).as_posix())


def load_legacy_static(path, tissue=None):
    """Person 2's static Cartesian file (Bloch/outputs/static_<U|T>_<n>_ideal.npz).

    These files predate Person 4's pipeline: they have no coords, valid, frame or poses,
    so those are rebuilt here for a static Cartesian scan. Radial files are refused,
    because Person 2's radial trajectory is not the authors' Stack-of-Stars.
    """
    path = Path(path)
    with np.load(path) as file:
        if "kcoords" in file.files or np.asarray(file["order"]).dtype.kind == "f":
            raise ValueError(f"{path.name}: only Person 2's Cartesian static files are supported")
        data = {k: file[k] for k in file.files}
    n = data["kspace"].shape[0]
    if np.shape(data["signal"]) != (n * n, n):
        # run_static.py --trajectory sos writes static_*_sos.npz with spoke signals and an
        # FFT of the reconstructed image as "kspace"; it has no coords or valid mask.
        raise ValueError(f"{path.name}: looks like a Stack-of-Stars static file (signal shape "
                         f"{np.shape(data['signal'])}); only Cartesian static files are supported. "
                         "Use Person 4's S9_sos_* acquisition (python -m kspace.run) instead.")
    if tissue is None:
        parts = path.stem.split("_")             # static_U_32_ideal
        tissue = parts[1] if len(parts) > 2 and parts[1] in ("U", "T") else None
    if tissue is None:
        raise ValueError(f"cannot tell the tissue configuration from {path.name}; pass tissue=")
    order = data["order"].astype(np.int64)
    coords = np.empty((len(order), n, 3), dtype=np.float32)
    coords[..., 0] = np.arange(n) - n // 2
    coords[..., 1:] = order[:, None, :]
    R = len(order)
    meta = dict(scenario="S9_cartesian", trajectory=CARTESIAN, ordering="smooth",
                motion=STATIC, tissue=tissue, n=n, frames=1, fov=float(data["fov"]),
                legacy="Person 2 static file, not a Person 4 acquisition")
    acq = Acquisition(signal=data["signal"], coords=coords, valid=np.ones((R, n), bool),
                      order=order, frame=np.zeros(R, np.int64), poses=np.zeros((R, 6)),
                      pd=data["PD"], meta=meta, pipeline="bloch", kspace=data["kspace"],
                      source=_relative(path))
    return check(acq)


def _relative(source):
    """Files inside the project by their path from its root, so no local path is saved."""
    root = Path(__file__).resolve().parents[1]
    path = Path(source)
    if path.is_absolute() and path.is_relative_to(root):
        return path.relative_to(root).as_posix()
    return str(source)


def _plain(value):
    """NumPy scalars and 0-d arrays as Python values."""
    if isinstance(value, np.ndarray) and value.ndim == 0:
        value = value.item()
    if isinstance(value, np.generic):
        value = value.item()
    return value


# ---- results ----
def environment():
    """Software versions to store with every result (None if a package is missing)."""
    versions = dict(python=platform.python_version())
    for name in ("numpy", "scipy", "sigpy", "numba", "skimage", "matplotlib"):
        try:
            versions[name] = __import__(name).__version__
        except ImportError:
            versions[name] = None
    return versions


def _check_target(path, overwrite):
    path = Path(path)
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists; pass overwrite=True to replace it")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def save_reconstruction(path, image, meta, overwrite=False):
    """Complex image and its metadata (protocol, parameters, versions) as .npz."""
    if "protocol" not in meta:
        raise ValueError("every saved reconstruction needs a protocol label")
    path = _check_target(path, overwrite)
    np.savez_compressed(path, image=np.asarray(image), meta=json.dumps(meta, default=_plain))
    return path


def load_reconstruction(path):
    """(image, meta) from save_reconstruction."""
    with np.load(path) as file:
        return file["image"], json.loads(str(file["meta"]))


def write_rows(path, rows, overwrite=False):
    """Rows (dicts) as CSV; columns in first-seen order. Every row needs a protocol."""
    rows = list(rows)
    if not rows:
        raise ValueError("no rows to write")
    if any("protocol" not in r for r in rows):
        raise ValueError("every result row needs a protocol label")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    path = _check_target(path, overwrite)
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: _plain(v) for k, v in r.items()} for r in rows)
    return path


def read_rows(path):
    with open(path, newline="") as file:
        return list(csv.DictReader(file))
