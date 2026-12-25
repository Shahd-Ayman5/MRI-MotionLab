"""recon.run: the command line. Small sizes only (n = 16).

Argument checks need no SigPy. The runs need SigPy and are compared with an oracle
computed here directly from the recon modules (no command line, no stored files): the
command line must reproduce it exactly. The oracle builds its mask from the
acquisitions' own per-readout poses, the command line from the motion profiles, so the
comparison also checks that the two masks agree.
"""
import functools
import json
from importlib.util import find_spec

import numpy as np
import pytest

from recon import io, run

needs_sigpy = pytest.mark.skipif(find_spec("sigpy") is None, reason="needs SigPy")
SMALL = ["--n", "16", "--frames", "8", "--theta", "10", "--axis", "x"]
N, FRAMES, THETA, AXIS = 16, 8, 10.0, "x"


@functools.lru_cache(maxsize=None)
def _mask_and_head():
    from recon import baseline, masks
    pd = baseline.authors_pd(N)
    poses = [baseline.original_scenario(name, N, FRAMES, THETA, AXIS).poses for name in ("S1", "S2")]
    return masks.evaluation_mask(pd, poses), masks.head(pd)


def _acquisitions(name, source):
    from kspace import SCENARIOS, acquire
    from kspace.tests.mocks import FourierBloch
    from recon import baseline
    moving = SCENARIOS[name].motion != "static"
    theta, axis = (THETA, AXIS) if moving else (None, None)
    if source == "original":
        return None, baseline.original_scenario(name, N, FRAMES, theta, axis)
    mock = io.from_dict(acquire(SCENARIOS[name], FourierBloch(baseline.authors_pd(N)), n=N,
                                tissue="U", theta=theta, rot_axis=axis, frames=FRAMES), "mock")
    return mock, baseline.original_acquisition(mock)


@functools.lru_cache(maxsize=None)
def oracle(protocol, source, name):
    """{"within": {pipeline: row}, "cross": row or None} for one motion scenario."""
    from kspace import SCENARIOS
    from recon import evaluate, protocols
    mask, head = _mask_and_head()
    static = evaluate.STATIC_OF[(SCENARIOS[name].trajectory, SCENARIOS[name].ordering)]
    recon = {}
    for key in (name, static):
        cand, orig = _acquisitions(key, source)
        if protocol == "F":
            recon["original", key] = protocols.run_faithful(orig)
        elif cand is None:
            recon["original", key] = protocols.run_fair(orig)
        else:
            recon["mock", key], recon["original", key] = protocols.run_fair_pair(cand, orig)
    pipelines = sorted({p for p, _ in recon})
    within = {p: evaluate.within(recon[p, name], recon[p, static], mask, head) for p in pipelines}
    cross = None
    if "mock" in pipelines:
        cross = evaluate.cross(recon["mock", name], recon["original", name],
                               recon["mock", static], recon["original", static], mask, head)
    return {"within": within, "cross": cross}


# ---- argument checks (no SigPy) ----
@pytest.mark.parametrize("argv, message", [
    (["--protocol", "F", "--source", "mock", "--scenarios", "S5", *SMALL], "Original data only"),
    (["--protocol", "C", "--scenarios", "S5", "--n", "16"], "--theta and --axis"),
    (["--protocol", "C", "--source", "files", "--scenarios", "S5", *SMALL], "--acq and --tissue"),
    (["--protocol", "C", "--scenarios", "S10", *SMALL], "unknown scenario"),
    (["--protocol", "X", "--scenarios", "S5", *SMALL], "invalid choice"),
])
def test_bad_arguments_are_refused(argv, message, capsys):
    with pytest.raises(SystemExit):
        run.parse(argv)
    assert message in capsys.readouterr().err


def test_statics_are_added_and_output_is_named(tmp_path, monkeypatch):
    # an empty results folder: real runs with these names may exist in the repository
    monkeypatch.setattr(run, "RESULTS", tmp_path / "runs")
    args = run.parse(["--protocol", "F", "--scenarios", "S5", "S3", *SMALL])
    assert args.names == ["S3", "S5", "S9_cartesian", "S9_sos_smooth"]
    assert args.added_statics == ["S9_cartesian", "S9_sos_smooth"]
    assert args.out == run.RESULTS / "F_original_n16_10deg_x_F8"
    args = run.parse(["--protocol", "C", "--source", "files", "--acq", str(tmp_path),
                      "--tissue", "U", "--scenarios", "S9", "--n", "16"])
    assert args.out == run.RESULTS / "C_files_U_n16"


def test_existing_output_is_protected(tmp_path, capsys):
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(SystemExit):
        run.parse(["--protocol", "F", "--scenarios", "S9_cartesian", "--n", "16",
                   "--out", str(out)])
    (out / "unrelated.txt").write_text("keep me")
    with pytest.raises(SystemExit):
        run.parse(["--protocol", "F", "--scenarios", "S9_cartesian", "--n", "16",
                   "--out", str(out), "--overwrite"])
    assert "not a recon.run output folder" in capsys.readouterr().err
    assert (out / "unrelated.txt").exists()


# ---- runs (SigPy) ----
@needs_sigpy
def test_protocol_F_reproduces_the_module_oracle(tmp_path):
    out = run.main(["--protocol", "F", "--scenarios", "S5", "S2", *SMALL,
                    "--out", str(tmp_path / "F")])
    rows = io.read_rows(out / "within.csv")
    assert {r["protocol"] for r in rows} == {"F"} and {r["pipeline"] for r in rows} == {"original"}
    for r in rows:
        ref = oracle("F", "original", r["scenario"])["within"]["original"]
        for key in ("nrmse_mask", "nrmse_fov", "ssim_mask", "scale_s", "mask_voxels"):
            assert float(r[key]) == pytest.approx(float(ref[key]), rel=1e-9, abs=0), key
        assert r["primary_metric"] == "nrmse_mask" and "whole FOV" in r["secondary_metric"]
        assert "P99" in r["scale_rule"] and r["version_sigpy"] == "0.1.27"
    assert not (out / "cross.csv").exists() and not (out / "sc4.csv").exists()

    info = json.loads((out / "run.json").read_text())
    assert info["protocol"] == "F" and info["added_statics"] == ["S9_cartesian", "S9_sos_smooth"]
    assert info["environment"]["sigpy"] == "0.1.27"
    assert (info["reconstruction"]["lamda"], info["reconstruction"]["max_iter"],
            info["reconstruction"]["oversamp"], info["reconstruction"]["width"]) == (1e-6, 20, 1.25, 4)
    assert info["normalization"]["static_scale_quantile"] == 99.0
    assert info["metrics"]["nrmse_mask"].startswith("PRIMARY")
    assert info["metrics"]["nrmse_fov"].startswith("SECONDARY")
    for name in info["outputs"]:
        assert (out / name).exists()

    image, meta = io.load_reconstruction(out / "images" / "original_S5.npz")
    assert meta["protocol"] == "F" and meta["samples"] == "all" and image.shape == (16,) * 3
    assert (out / "figures" / "original_S5.png").exists()


@needs_sigpy
def test_protocol_C_original_only(tmp_path):
    out = run.main(["--protocol", "C", "--scenarios", "S7", "S1", *SMALL, "--no-figures",
                    "--out", str(tmp_path / "C")])
    rows = io.read_rows(out / "within.csv")
    assert {(r["protocol"], r["pipeline"]) for r in rows} == {("C", "original")}
    for r in rows:
        ref = oracle("C", "original", r["scenario"])["within"]["original"]
        assert float(r["nrmse_mask"]) == pytest.approx(float(ref["nrmse_mask"]), rel=1e-9, abs=0)
        assert float(r["ssim_mask"]) == pytest.approx(float(ref["ssim_mask"]), rel=1e-9, abs=0)
    _, meta = io.load_reconstruction(out / "images" / "original_S7.npz")
    assert meta["protocol"] == "C" and meta["samples"] == "valid only"
    assert not (out / "figures").exists()


@needs_sigpy
def test_protocol_C_mock_and_person4_files_give_the_same_results(tmp_path):
    """--source mock, and the same mock data written as Person 4 files (--source files)."""
    from kspace import SCENARIOS, acquire, save
    from kspace.tests.mocks import FourierBloch
    from recon import baseline

    out = run.main(["--protocol", "C", "--source", "mock", "--scenarios", "S5", *SMALL,
                    "--out", str(tmp_path / "mock")])
    cross = {r["scenario"]: r for r in io.read_rows(out / "cross.csv")}
    assert set(cross) == {"S5", "S9_sos_smooth"}
    ref = oracle("C", "mock", "S5")["cross"]
    for key in ("nrmse_mask", "nrmse_fov", "ssim_mask", "alpha_static", "scale_s_original"):
        assert float(cross["S5"][key]) == pytest.approx(float(ref[key]), rel=1e-9, abs=0), key
    sc4 = io.read_rows(out / "sc4.csv")
    assert len(sc4) == 1 and sc4[0]["criterion_applies"] == "False"
    assert {r["pipeline"] for r in io.read_rows(out / "within.csv")} == {"mock", "original"}
    info = json.loads((out / "run.json").read_text())
    assert any("not a Bloch result" in note for note in info["notes"])
    assert (out / "figures" / "cross_S5.png").exists()

    folder = tmp_path / "acquisition"
    pd = baseline.authors_pd(16)
    for name in ("S5", "S9_sos_smooth"):
        moving = name == "S5"
        save(acquire(SCENARIOS[name], FourierBloch(pd), n=16, tissue="U",
                     theta=10.0 if moving else None, rot_axis="x" if moving else None,
                     frames=8), folder)
    files = run.main(["--protocol", "C", "--source", "files", "--acq", str(folder),
                      "--tissue", "U", "--file-pipeline", "mock", "--scenarios", "S5",
                      "--n", "16", "--theta", "10", "--axis", "x", "--no-figures",
                      "--out", str(tmp_path / "files")])
    for table in ("within", "cross"):
        a, b = io.read_rows(out / f"{table}.csv"), io.read_rows(files / f"{table}.csv")
        assert len(a) == len(b)
        for ra, rb in zip(a, b):
            assert ra["nrmse_mask"] == rb["nrmse_mask"] and ra["ssim_mask"] == rb["ssim_mask"]
    info = json.loads((files / "run.json").read_text())
    assert info["provenance"]["S5"].endswith("S5_U_16_10deg_x.npz") and info["frames"] == 8


@needs_sigpy
def test_overwrite_replaces_a_previous_run(tmp_path):
    argv = ["--protocol", "C", "--scenarios", "S9_cartesian", "--n", "16", "--no-figures",
            "--out", str(tmp_path / "r")]
    out = run.main(argv)
    with pytest.raises(SystemExit):
        run.main(argv)
    assert run.main(argv + ["--overwrite"]) == out
    _, meta = io.load_reconstruction(out / "images" / "original_S9_cartesian.npz")
    assert np.isfinite(meta["n_samples_used"])
