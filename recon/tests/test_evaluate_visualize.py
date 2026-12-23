"""recon.evaluate and recon.visualize on synthetic reconstructions (no SigPy)."""
import numpy as np
import pytest

from kspace import SCENARIOS
from recon import evaluate, metrics, normalize, visualize
from recon.protocols import Reconstruction

pytest.importorskip("skimage")
N = 12


def volume(seed=0):
    rng = np.random.default_rng(seed)
    v = np.zeros((N,) * 3, np.float32)
    v[3:9, 2:10, 4:8] = 1.0
    v[5:7, 5:7, 5:7] = 0.3
    return v + 0.01 * rng.random(v.shape, dtype=np.float32)


def rec(scenario, image, protocol="C", pipeline="original", tissue="U", n=N):
    s = SCENARIOS[scenario]
    meta = dict(scenario=scenario, trajectory=s.trajectory, ordering=s.ordering, motion=s.motion,
                tissue=tissue, n=n, protocol=protocol, pipeline=pipeline, method="synthetic",
                version_numpy=np.__version__)
    return Reconstruction(np.asarray(image, np.complex64), meta)


@pytest.fixture
def masks_():
    head = volume() > 0.5
    return head.copy(), head


def test_within_scales_by_the_static_image_and_keeps_provenance(masks_):
    mask, head = masks_
    static, moved = volume(0), np.roll(volume(0), 1, axis=0)
    row = evaluate.within(rec("S1", moved), rec("S9_cartesian", static), mask, head)
    s = normalize.static_scale(static, head)
    assert row["nrmse_mask"] == pytest.approx(metrics.nrmse(moved, static, mask))
    assert row["nrmse_fov"] == pytest.approx(metrics.nrmse(moved, static))
    assert row["ssim_mask"] == pytest.approx(metrics.ssim(s * moved, s * static, mask))
    assert row["scale_s"] == pytest.approx(s)
    assert (row["protocol"], row["pipeline"], row["reference"]) == ("C", "original", "S9_cartesian")
    assert row["method"] == "synthetic" and row["version_numpy"] == np.__version__


def test_within_refuses_mixed_inputs(masks_):
    mask, head = masks_
    v = volume()
    with pytest.raises(ValueError, match="mix protocols"):
        evaluate.within(rec("S1", v, "F"), rec("S9_cartesian", v, "C"), mask, head)
    with pytest.raises(ValueError, match="one pipeline"):
        evaluate.within(rec("S1", v, pipeline="bloch"), rec("S9_cartesian", v), mask, head)
    with pytest.raises(ValueError, match="S9_sos_nonsmooth"):
        evaluate.within(rec("S7", v), rec("S9_sos_smooth", v), mask, head)
    evaluate.within(rec("S3", v), rec("S9_cartesian", v), mask, head)   # Cartesian shares S9


def test_cross_fits_alpha_once_on_the_static_pair(masks_):
    mask, head = masks_
    o_static, o_motion = volume(0), np.roll(volume(0), 1, axis=1)
    b = lambda v: 2.0 * v                                                # noqa: E731
    row = evaluate.cross(rec("S5", b(o_motion), pipeline="bloch"), rec("S5", o_motion),
                         rec("S9_sos_smooth", b(o_static), pipeline="bloch"),
                         rec("S9_sos_smooth", o_static), mask, head)
    assert row["alpha_static"] == pytest.approx(0.5)
    assert row["nrmse_mask"] == pytest.approx(0.0, abs=1e-6)
    assert row["ssim_mask"] == pytest.approx(1.0, abs=1e-6)
    assert row["candidate_pipeline"] == "bloch" and "pipeline" not in row

    # the static fit is applied to the motion image, not refitted on it
    row = evaluate.cross(rec("S5", 3.0 * o_motion, pipeline="bloch"), rec("S5", o_motion),
                         rec("S9_sos_smooth", b(o_static), pipeline="bloch"),
                         rec("S9_sos_smooth", o_static), mask, head)
    assert row["alpha_static"] == pytest.approx(0.5)
    assert row["alpha_scenario_diagnostic"] == pytest.approx(1 / 3)
    assert row["nrmse_mask"] == pytest.approx(0.5, rel=1e-5)


def test_cross_is_protocol_C_only_and_checks_roles(masks_):
    mask, head = masks_
    v = volume()
    with pytest.raises(ValueError, match="Protocol C only"):
        evaluate.cross(rec("S5", v, "F", "bloch"), rec("S5", v, "F"),
                       rec("S9_sos_smooth", v, "F", "bloch"), rec("S9_sos_smooth", v, "F"),
                       mask, head)
    with pytest.raises(ValueError, match="mix protocols"):
        evaluate.cross(rec("S5", v, "C", "bloch"), rec("S5", v, "F"),
                       rec("S9_sos_smooth", v, "C", "bloch"), rec("S9_sos_smooth", v, "C"),
                       mask, head)
    with pytest.raises(ValueError, match="non-Original"):
        evaluate.cross(rec("S5", v), rec("S5", v), rec("S9_sos_smooth", v),
                       rec("S9_sos_smooth", v), mask, head)
    with pytest.raises(ValueError, match="scenarios differ"):
        evaluate.cross(rec("S6", v, pipeline="bloch"), rec("S5", v),
                       rec("S9_sos_smooth", v, pipeline="bloch"), rec("S9_sos_smooth", v),
                       mask, head)


def within_rows(pipeline, nrmse, protocol="C", n=64):
    """nrmse: {scenario: value} for S1-S8."""
    rows = []
    for name, value in nrmse.items():
        s = SCENARIOS[name]
        rows.append(dict(protocol=protocol, pipeline=pipeline, n=n, scenario=name,
                         trajectory=s.trajectory, ordering=s.ordering, motion=s.motion,
                         nrmse_mask=value))
    return rows


ORIG = {"S1": 0.5, "S3": 0.4, "S2": 0.3, "S4": 0.2, "S5": 0.6, "S7": 0.5, "S6": 0.4, "S8": 0.3}


def test_sc3_counts_agreeing_pairs():
    cand = dict(ORIG, S7=0.7)                          # SoS instantaneous: ranking flips
    rows, summary = evaluate.sc3_table(within_rows("original", ORIG), within_rows("bloch", cand))
    assert [(r["trajectory"], r["motion"], r["agree"]) for r in rows] == [
        ("cartesian", "instantaneous", True), ("cartesian", "drift", True),
        ("sos", "instantaneous", False), ("sos", "drift", True)]
    assert summary["pairs_compared"] == 4 and summary["pairs_agreeing"] == 3
    assert summary["criterion_applies"] is True and summary["sc3_met"] is False
    _, summary = evaluate.sc3_table(within_rows("original", ORIG), within_rows("bloch", ORIG))
    assert summary["sc3_met"] is True


def test_sc3_ties_and_scope():
    rows, _ = evaluate.sc3_table(within_rows("original", ORIG),
                                 within_rows("bloch", dict(ORIG, S3=0.5)))
    assert rows[0]["candidate_worse"] == "tie" and rows[0]["agree"] is None
    for pipeline, n in (("mock", 64), ("bloch", 32)):     # not what SC3 is defined for
        _, summary = evaluate.sc3_table(within_rows("original", ORIG, n=n),
                                        within_rows(pipeline, ORIG, n=n))
        assert summary["criterion_applies"] is False and summary["sc3_met"] is None
    with pytest.raises(ValueError, match="Protocol C"):
        evaluate.sc3_table(within_rows("original", ORIG, "F"), within_rows("bloch", ORIG))
    with pytest.raises(ValueError, match="one protocol"):
        evaluate.ranking(within_rows("original", ORIG, "F") + within_rows("original", ORIG, "C"))


def cross_row(scenario, ssim, tissue="U", n=64, pipeline="bloch", protocol="C"):
    s = SCENARIOS[scenario]
    return dict(protocol=protocol, scenario=scenario, trajectory=s.trajectory,
                ordering=s.ordering, motion=s.motion, tissue=tissue, n=n,
                candidate_pipeline=pipeline, ssim_mask=ssim)


def test_sc4_threshold_floor_and_scope():
    rows = [cross_row("S9_sos_smooth", 0.95), cross_row("S5", 0.90), cross_row("S6", 0.80),
            cross_row("S9_sos_smooth", 0.70, tissue="T"), cross_row("S5", 0.60, tissue="T")]
    out = {(r["scenario"], r["tissue"]): r for r in evaluate.sc4_table(rows)}
    assert out["S5", "U"]["ssim_at_least_085"] is True and out["S6", "U"]["ssim_at_least_085"] is False
    assert out["S5", "U"]["static_floor_ssim"] == 0.95
    assert out["S5", "U"]["ssim_minus_floor"] == pytest.approx(-0.05)
    assert out["S5", "T"]["ssim_at_least_085"] is None and out["S5", "T"]["role"].startswith("exploratory")
    assert out["S5", "T"]["static_floor_ssim"] == 0.70
    assert all("team" in r["not_substantially_lower"] for r in out.values())
    assert out["S5", "U"]["criterion_applies"] is True
    assert evaluate.sc4_table([cross_row("S5", 0.9, n=16)])[0]["criterion_applies"] is False
    assert evaluate.sc4_table([cross_row("S5", 0.9, pipeline="mock")])[0]["criterion_applies"] is False
    with pytest.raises(ValueError, match="Protocol C"):
        evaluate.sc4_table([cross_row("S5", 0.9, protocol="F")])


def test_central_slices_orientation():
    v = np.zeros((N,) * 3)
    v[N // 2, 2, 9] = 1          # on the sagittal plane at y=2, z=9
    planes = visualize.central_slices(v)
    assert planes["sagittal (x)"][2, 9] == 1
    assert planes["sagittal (x)"].shape == (N, N)
    with pytest.raises(ValueError):
        visualize.central_slices(v[0])


def test_compare_writes_a_figure_once(tmp_path):
    pytest.importorskip("matplotlib")
    a, b = volume(0), volume(1)
    path = visualize.compare({"static": a, "motion": b}, tmp_path / "f.png", reference="static",
                             title="test | Protocol C")
    assert path.exists() and path.stat().st_size > 1000
    with pytest.raises(FileExistsError):
        visualize.compare({"static": a}, path)
    with pytest.raises(ValueError, match="reference"):
        visualize.compare({"static": a}, tmp_path / "g.png", reference="other")
    assert "Protocol C" in visualize.label(rec("S5", a))
