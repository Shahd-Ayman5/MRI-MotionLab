"""End to end at n = 16 (needs SigPy): mock and Original data through both protocols.

"Mock" data: Person 4's acquire() with Person 4's FourierBloch (exact Fourier signal of
moving voxels, no Bloch physics) and Person 3's real motion package, on the authors'
phantom, saved with Person 4's save() and loaded by recon.io. It stands in for Bloch
data; every result from it is labelled pipeline "mock". No real Person 4 acquisition
files exist, so none are tested here.

    python -m pytest recon/tests/test_end_to_end.py
"""
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

sp = pytest.importorskip("sigpy")

from scipy.ndimage import affine_transform  # noqa: E402

from kspace import SCENARIOS, acquire, save  # noqa: E402
from kspace.tests import reference  # noqa: E402
from kspace.tests.mocks import FourierBloch  # noqa: E402
from motion import pose_to_matrix  # noqa: E402
from recon import baseline, evaluate, io, layout, masks, protocols, visualize  # noqa: E402
from recon.reference import authors  # noqa: E402

N, FRAMES, THETA, AXIS = 16, 8, 10.0, "x"        # small-N test values only
NAMES = list(SCENARIOS)                           # S1-S8 and the three S9 files
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    """Every scenario: mock file -> Acquisition -> Original -> Protocol C (both) and F."""
    folder = tmp_path_factory.mktemp("acquisition")
    pd = baseline.authors_pd(N)
    out = dict(mock={}, original={}, C={}, F={})
    for name in NAMES:
        data = acquire(SCENARIOS[name], FourierBloch(pd), n=N, tissue="U", theta=THETA,
                       rot_axis=AXIS, frames=FRAMES)
        mock = io.load_acquisition(save(data, folder), pipeline="mock")
        original = baseline.original_acquisition(mock)          # PD checked against the authors'
        out["mock"][name], out["original"][name] = mock, original
        out["C"][name] = protocols.run_fair_pair(mock, original)
        out["F"][name] = protocols.run_faithful(original)
    poses = [a.poses for a in out["mock"].values()]
    out["mask"], out["head"] = masks.evaluation_mask(pd, poses), masks.head(pd)
    return out


def test_mock_files_load_with_labels(run):
    for name, acq in run["mock"].items():
        assert acq.pipeline == "mock" and acq.scenario == name and acq.source.endswith(".npz")
        assert run["original"][name].pipeline == "original"
        assert run["original"][name].extra["layout_from"] == "mock"


@pytest.mark.parametrize("name", ["S1", "S5", "S8", "S9_sos_nonsmooth"])
def test_both_baseline_paths_give_the_same_original_data(run, name):
    direct = baseline.original_scenario(name, N, FRAMES, THETA, AXIS)
    np.testing.assert_array_equal(direct.signal, run["original"][name].signal)
    for key in ("coords", "valid", "order", "frame", "poses"):
        np.testing.assert_array_equal(getattr(direct, key), getattr(run["original"][name], key))


@pytest.mark.parametrize("name", ["S3", "S6", "S7"])
def test_protocol_F_is_the_authors_pipeline_bit_for_bit(run, name):
    """Original data in Person 4's layout -> Protocol F == the authors' own run."""
    s = SCENARIOS[name]
    volume = baseline.authors_pd(N).transpose(2, 1, 0)                  # (z, y, x)
    poses = baseline.profile_of(run["original"][name].meta).poses
    moving = np.array([affine_transform(volume, pose_to_matrix(p, volume.shape)) for p in poses])
    kdata = reference.generate_kspace(moving, s.trajectory, s.ordering == "smooth")
    kind = "Cartesian" if s.trajectory == "cartesian" else "Hybrid"
    theirs = layout.image_from_authors(
        authors.recon_image(kdata, kind, protocols.AUTHORS_NAME[s.ordering]))
    np.testing.assert_array_equal(run["F"][name].image, theirs)


def test_protocols_refuse_the_wrong_inputs(run):
    with pytest.raises(ValueError, match="Original data only"):
        protocols.run_faithful(run["mock"]["S5"])
    with pytest.raises(ValueError, match="scenario differs"):
        protocols.run_fair_pair(run["mock"]["S5"], run["original"]["S7"])
    with pytest.raises(ValueError, match="different coords"):     # same scenario, other trajectory
        mock = run["mock"]["S5"]
        coords = mock.coords.copy()
        coords[0, 0, 0] += 0.5
        protocols.run_fair_pair(replace(mock, coords=coords), run["original"]["S5"])
    with pytest.raises(ValueError, match="one Bloch"):
        protocols.run_fair_pair(run["original"]["S5"], run["original"]["S5"])


def test_every_reconstruction_records_protocol_parameters_and_versions(run):
    for name in NAMES:
        acq = run["mock"][name]
        recons = [*run["C"][name], run["F"][name]]
        for r in recons:
            assert r.meta["scenario"] == name and r.meta["method"]
            assert r.meta["version_sigpy"] == "0.1.27" and r.meta["version_numpy"] == np.__version__
            assert r.image.dtype == np.complex64 and r.image.shape == (N,) * 3
        assert [r.protocol for r in recons] == ["C", "C", "F"]
        assert [r.pipeline for r in recons] == ["mock", "original", "original"]
        if acq.trajectory == "sos":
            for r in recons:
                assert (r.meta["lamda"], r.meta["max_iter"], r.meta["oversamp"], r.meta["width"]) \
                    == (1e-6, 20, 1.25, 4)
            assert [r.meta["samples"] for r in recons] == ["valid only", "valid only", "all"]
            assert recons[0].meta["n_samples_used"] == acq.valid.sum() < acq.valid.size
            assert recons[2].meta["n_samples_used"] == acq.valid.size
            assert recons[2].meta["coord_gap_to_person4"] < 1e-5      # float32 rounding only


def test_static_calibration_on_mock_data(run):
    """FourierBloch is an unnormalised DFT, ours orthonormal: alpha must be n^-1.5.

    Cartesian: both are exact DFTs. Stack-of-Stars: the authors' forward model uses
    sp.nufft (oversamp 2, width 4) and the mock an exact sum, so the static pair differs
    by the NUFFT approximation (measured 5e-5 in alpha, 2e-4 in NRMSE at n = 16); the
    bound 1e-3 is about 5x that.
    """
    for static, tol in (("S9_cartesian", 1e-6), ("S9_sos_smooth", 1e-3), ("S9_sos_nonsmooth", 1e-3)):
        b, o = run["C"][static]
        row = evaluate.cross(b, o, b, o, run["mask"], run["head"])
        assert row["alpha_static"] * N ** 1.5 == pytest.approx(1, abs=tol)
        assert row["nrmse_mask"] <= tol


def test_full_chain_tables_and_figures(run, tmp_path):
    mask, head = run["mask"], run["head"]
    statics = {k: v for k, v in run["C"].items() if k.startswith("S9")}
    motions = [k for k in NAMES if not k.startswith("S9")]
    within = {"mock": [], "original": [], "F": []}
    cross = []
    for name in motions:
        ref = evaluate.STATIC_OF[(SCENARIOS[name].trajectory, SCENARIOS[name].ordering)]
        (bm, om), (bs, os_) = run["C"][name], statics[ref]
        within["mock"].append(evaluate.within(bm, bs, mask, head))
        within["original"].append(evaluate.within(om, os_, mask, head))
        within["F"].append(evaluate.within(run["F"][name], run["F"][ref], mask, head))
        cross.append(evaluate.cross(bm, om, bs, os_, mask, head))
    for ref, (bs, os_) in statics.items():
        cross.append(evaluate.cross(bs, os_, bs, os_, mask, head))

    sc3_rows, sc3 = evaluate.sc3_table(within["original"], within["mock"])
    assert sc3["pairs_compared"] == 4 and sc3["criterion_applies"] is False and sc3["sc3_met"] is None
    sc4 = evaluate.sc4_table(cross)
    assert len(sc4) == 8 and not any(r["criterion_applies"] for r in sc4)
    assert all(r["static_floor_ssim"] is not None for r in sc4)
    with pytest.raises(ValueError, match="one protocol"):
        evaluate.ranking(within["F"] + within["original"])

    for rows, name in ((within["mock"] + within["original"], "within_C"),
                       (within["F"], "within_F"), (cross, "cross_C"), (sc3_rows, "sc3"),
                       (sc4, "sc4")):
        back = io.read_rows(io.write_rows(tmp_path / f"{name}.csv", rows))
        assert len(back) == len(rows) and all(r["protocol"] for r in back)
    assert {r["protocol"] for r in io.read_rows(tmp_path / "within_F.csv")} == {"F"}
    assert all(r["version_sigpy"] == "0.1.27" for r in io.read_rows(tmp_path / "cross_C.csv"))

    (bm, om), (bs, os_) = run["C"]["S5"], statics["S9_sos_smooth"]
    s = cross[motions.index("S5")]["scale_s_original"]
    alpha = cross[motions.index("S5")]["alpha_static"]
    path = visualize.compare({visualize.label(om): s * om.magnitude(),
                              visualize.label(bm): s * alpha * bm.magnitude()},
                             tmp_path / "S5.png", reference=visualize.label(om), vmax=1.2)
    assert path.exists()


def test_person2_legacy_bloch_static_through_protocol_C(run):
    """A real Bloch image (Person 2's static file, not a Person 4 acquisition)."""
    bloch = protocols.run_fair(io.load_legacy_static(ROOT / "Bloch/outputs/static_U_16_ideal.npz"))
    original = run["C"]["S9_cartesian"][1]
    row = evaluate.cross(bloch, original, bloch, original, run["mask"], run["head"])
    assert row["candidate_pipeline"] == "bloch" and row["protocol"] == "C"
    assert "not a Person 4 acquisition" in row["legacy"]
    assert row["alpha_static"] > 0 and np.isfinite([row["nrmse_mask"], row["ssim_mask"]]).all()
