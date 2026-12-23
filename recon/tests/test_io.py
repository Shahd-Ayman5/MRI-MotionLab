"""recon.io: Person 4 files, Person 2 legacy files, result files. NumPy only.

Person 4 files are written by Person 4's own kspace.save, from kspace.acquire with
Person 4's NumPy mocks (TagBloch, MockMotion: n = 4, 4 frames). No real acquisition
files exist yet.
"""
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from kspace import SCENARIOS, acquire, save
from kspace.tests.mocks import FRAMES, N, MockMotion, TagBloch
from recon import io

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "Bloch" / "outputs"


def mock_data(name):
    return acquire(SCENARIOS[name], TagBloch(), n=N, tissue="U", theta=5.0, rot_axis="x",
                   frames=FRAMES, motion=MockMotion())


@pytest.mark.parametrize("name", ["S1", "S4", "S5", "S8", "S9_cartesian", "S9_sos_smooth"])
def test_loads_a_file_written_by_person4_save(tmp_path, name):
    data = mock_data(name)
    acq = io.load_acquisition(save(data, tmp_path), pipeline="mock")
    for key, attr in (("signal", "signal"), ("coords", "coords"), ("valid", "valid"),
                      ("order", "order"), ("frame", "frame"), ("poses", "poses"), ("PD", "pd")):
        np.testing.assert_array_equal(getattr(acq, attr), data[key])
    if data["trajectory"] == "cartesian":
        np.testing.assert_array_equal(acq.kspace, data["kspace"])
    else:
        assert acq.kspace is None
    assert acq.pipeline == "mock" and acq.source.endswith(".npz")
    assert (acq.scenario, acq.trajectory, acq.ordering, acq.motion, acq.n) == (
        name, data["trajectory"], data["ordering"], data["motion"], N)
    assert isinstance(acq.meta["n"], int)                  # scalars come back as Python values


def test_unknown_pipeline_is_refused():
    with pytest.raises(ValueError, match="pipeline"):
        io.from_dict(mock_data("S5"), "simulated")


def test_missing_keys_are_refused():
    data = mock_data("S5")
    del data["valid"]
    with pytest.raises(ValueError, match="valid"):
        io.from_dict(data, "mock")
    data = mock_data("S1")
    del data["theta"]
    with pytest.raises(ValueError, match="theta"):
        io.from_dict(data, "mock")
    data = mock_data("S9_cartesian")
    del data["kspace"]
    with pytest.raises(ValueError, match="kspace"):
        io.from_dict(data, "mock")


def test_inconsistent_data_is_refused():
    data = mock_data("S5")
    data["coords"] = data["coords"][:, :-1]
    with pytest.raises(ValueError, match="coords"):
        io.from_dict(data, "mock")

    data = mock_data("S1")
    data["kspace"] = data["kspace"].copy()
    data["kspace"][0, 0, 0] += 1
    with pytest.raises(ValueError, match="kspace does not match"):
        io.from_dict(data, "mock")

    data = mock_data("S5")
    data["valid"] = data["valid"].copy()
    data["valid"][:, 0] = ~data["valid"][:, 0]             # same for every kz, wrong rule
    with pytest.raises(ValueError, match="valid does not match"):
        io.from_dict(data, "mock")

    data = mock_data("S5")
    data["poses"] = data["poses"].copy()
    data["poses"][1, 3] += 1                               # readout 1 is spoke 0, kz 1
    with pytest.raises(ValueError, match="within a spoke"):
        io.from_dict(data, "mock")

    data = mock_data("S9_sos_smooth")
    data["poses"] = data["poses"] + 1
    with pytest.raises(ValueError, match="static"):
        io.from_dict(data, "mock")

    data = mock_data("S5")
    data["order"] = data["order"][::-1].copy()
    with pytest.raises(ValueError):
        io.from_dict(data, "mock")


def test_nan_signal_is_refused():
    acq = io.from_dict(mock_data("S5"), "mock")
    signal = acq.signal.copy()
    signal[0, 0] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        io.check(replace(acq, signal=signal))


@pytest.mark.parametrize("name, n, tissue", [("static_U_16_ideal.npz", 16, "U"),
                                             ("static_U_32_ideal.npz", 32, "U"),
                                             ("static_T_32_ideal.npz", 32, "T")])
def test_person2_legacy_static_files(name, n, tissue):
    acq = io.load_legacy_static(LEGACY / name)
    with np.load(LEGACY / name) as file:
        np.testing.assert_array_equal(acq.kspace, file["kspace"])
        np.testing.assert_array_equal(acq.pd, file["PD"])
    assert (acq.n, acq.meta["tissue"], acq.trajectory, acq.motion) == (n, tissue, "cartesian", "static")
    assert acq.pipeline == "bloch" and "not a Person 4 acquisition" in acq.meta["legacy"]


def test_person2_radial_files_are_refused():
    with pytest.raises(ValueError, match="Cartesian"):
        io.load_legacy_static(LEGACY / "static_U_16_ideal_radial.npz")


def test_reconstruction_files(tmp_path):
    image = (np.arange(8, dtype=np.float32) + 1j).reshape(2, 2, 2).astype(np.complex64)
    with pytest.raises(ValueError, match="protocol"):
        io.save_reconstruction(tmp_path / "a.npz", image, {"pipeline": "original"})
    meta = {"protocol": "C", "pipeline": "original", "lamda": 1e-6, "n": np.int64(2)}
    path = io.save_reconstruction(tmp_path / "a.npz", image, meta)
    loaded, back = io.load_reconstruction(path)
    np.testing.assert_array_equal(loaded, image)
    assert back == {"protocol": "C", "pipeline": "original", "lamda": 1e-6, "n": 2}
    with pytest.raises(FileExistsError):
        io.save_reconstruction(path, image, meta)
    io.save_reconstruction(path, image, meta, overwrite=True)


def test_result_tables(tmp_path):
    with pytest.raises(ValueError, match="protocol"):
        io.write_rows(tmp_path / "t.csv", [{"nrmse": 0.1}])
    rows = [{"protocol": "F", "nrmse": 0.1}, {"protocol": "C", "nrmse": 0.2, "ssim": 0.9}]
    path = io.write_rows(tmp_path / "t.csv", rows)
    back = io.read_rows(path)
    assert [r["protocol"] for r in back] == ["F", "C"] and back[1]["ssim"] == "0.9"
    with pytest.raises(FileExistsError):
        io.write_rows(path, rows)


def test_environment_lists_versions():
    env = io.environment()
    assert set(env) == {"python", "numpy", "scipy", "sigpy", "numba", "skimage", "matplotlib"}
    assert env["numpy"] == np.__version__
