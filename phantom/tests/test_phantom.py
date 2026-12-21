"""Tests for the phantom package. Run from the project folder:

    python -m pytest phantom

The ones that matter most are in :class:`TestAgainstPaper` (the PD map is the
reference paper's, voxel for voxel) and :class:`TestVoxelAssignment` (every
voxel carries the properties of its tissue class).
"""
import numpy as np
import pytest
import sigpy as sp

from phantom import (BACKGROUND, CONFIGS, GRAY_MATTER, PAD_RATIO, PAPER_CORE,
                     PAPER_GRID, SKULL, VENTRICLE, WHITE_MATTER, build,
                     check_labels, core_size, label_map, paper_pd)
from phantom.shepplogan import ZERO_TOL
from phantom.tissues import NO_SIGNAL, STANISZ_3T, T2DASH, UNIFORM_T1, UNIFORM_T2

N = 32  # small grid, so the suite stays quick
TISSUES = (SKULL, WHITE_MATTER, GRAY_MATTER)


@pytest.fixture(scope="module")
def phantoms():
    return {config: build(config, n=N) for config in CONFIGS}


class TestAgainstPaper:
    """The phantom must be the one the authors' code builds."""

    def test_pd_is_the_papers_one_liner(self):
        # Exactly generate_phantom() of paper/motion_sampling_simulations.py
        core = core_size(N)
        expected = np.abs(sp.resize(np.abs(sp.shepp_logan((core,) * 3)), (N,) * 3))
        got = build("T", n=N).PD.transpose(2, 1, 0)  # (x,y,z) back to (z,y,x)
        assert np.abs(got - expected).max() <= ZERO_TOL

    def test_paper_resolution_is_reproducible(self):
        assert PAPER_GRID == 130
        assert paper_pd(PAPER_CORE).shape == (130, 130, 130)
        assert build("T", n=PAPER_GRID, core=PAPER_CORE).PD.shape == (130,) * 3

    def test_core_follows_the_paper_ratio(self):
        assert core_size(64) == 49           # the team's open question, settled
        assert core_size(PAPER_GRID) == PAPER_CORE
        assert 64 / core_size(64) == pytest.approx(PAD_RATIO, abs=0.01)

    def test_label_map_reproduces_sigpy_exactly(self):
        assert check_labels(core_size(N), N) == 0.0

    def test_pd_takes_only_the_shepp_logan_levels(self):
        values = np.unique(build("U", n=N).PD)
        assert np.allclose(values, [0.0, 0.2, 0.3, 1.0], atol=ZERO_TOL)


class TestVoxelAssignment:
    """Every voxel must get the properties of the class it belongs to."""

    def test_each_label_has_one_t1_and_one_t2(self, phantoms):
        for config, phantom in phantoms.items():
            for label in TISSUES:
                where = phantom.labels == label
                tissue = CONFIGS[config][label]
                assert np.unique(phantom.T1[where]) == pytest.approx(tissue.T1)
                assert np.unique(phantom.T2[where]) == pytest.approx(tissue.T2)
                assert np.unique(phantom.T2dash[where]) == pytest.approx(T2DASH)

    def test_relaxation_is_zero_outside_the_phantom(self, phantoms):
        for phantom in phantoms.values():
            outside = ~phantom.mask
            for m in (phantom.T1, phantom.T2, phantom.T2dash):
                assert not m[outside].any()

    def test_mask_and_labels_agree(self, phantoms):
        for phantom in phantoms.values():
            assert np.array_equal(phantom.mask, ~np.isin(phantom.labels, NO_SIGNAL))

    def test_relaxation_is_positive_wherever_there_is_signal(self, phantoms):
        for phantom in phantoms.values():
            for m in (phantom.T1, phantom.T2, phantom.T2dash):
                assert (m[phantom.mask] > 0).all()

    def test_every_class_is_present_and_disjoint(self, phantoms):
        labels = phantoms["T"].labels
        assert set(np.unique(labels).tolist()) == {
            BACKGROUND, SKULL, WHITE_MATTER, GRAY_MATTER, VENTRICLE}
        assert sum((labels == k).sum() for k in np.unique(labels)) == labels.size

    def test_pd_of_each_class(self, phantoms):
        phantom = phantoms["T"]
        for label, expected in ((SKULL, 1.0), (WHITE_MATTER, 0.2),
                                (GRAY_MATTER, 0.3), (VENTRICLE, 0.0)):
            assert np.unique(phantom.PD[phantom.labels == label]) \
                == pytest.approx(expected, abs=ZERO_TOL)

    def test_cancelled_ellipsoids_carry_no_signal(self, phantoms):
        """The two -0.2 ellipsoids cancel the brain exactly; they must read 0."""
        for phantom in phantoms.values():
            where = phantom.labels == VENTRICLE
            assert where.sum() > 0
            assert not phantom.PD[where].any()


class TestConfigurations:
    def test_config_u_is_uniform(self, phantoms):
        phantom = phantoms["U"]
        assert np.unique(phantom.T1[phantom.mask]) == pytest.approx(UNIFORM_T1)
        assert np.unique(phantom.T2[phantom.mask]) == pytest.approx(UNIFORM_T2)

    def test_config_t_has_three_distinct_tissue_classes(self, phantoms):
        phantom = phantoms["T"]
        assert len(np.unique(phantom.T1[phantom.mask])) == 3
        assert len(np.unique(phantom.T2[phantom.mask])) == 3

    def test_config_t_uses_the_stanisz_values(self, phantoms):
        phantom = phantoms["T"]
        for label, key in ((WHITE_MATTER, "white matter"),
                           (GRAY_MATTER, "gray matter"),
                           (SKULL, "skeletal muscle")):
            where = phantom.labels == label
            assert np.unique(phantom.T1[where]) == pytest.approx(STANISZ_3T[key].T1)
            assert np.unique(phantom.T2[where]) == pytest.approx(STANISZ_3T[key].T2)

    def test_both_configs_share_one_pd_map(self, phantoms):
        assert np.array_equal(phantoms["U"].PD, phantoms["T"].PD)
        assert np.array_equal(phantoms["U"].labels, phantoms["T"].labels)

    def test_unknown_config_is_rejected(self):
        with pytest.raises(ValueError, match="config must be one of"):
            build("X", n=8)


class TestGeometry:
    def test_default_grid_is_the_pilot_size(self):
        phantom = build("U")
        assert phantom.PD.shape == (64, 64, 64)
        assert phantom.core == 49
        assert phantom.voxel_size == pytest.approx(0.2 / 64)

    def test_object_sits_on_the_rotation_centre(self, phantoms):
        """Motion rotates about voxel n // 2, so the object must be centred."""
        phantom = phantoms["T"]
        centre = np.array(np.nonzero(phantom.mask)).mean(axis=1)
        assert np.abs(centre - N // 2).max() < 1.0

    def test_object_keeps_the_papers_margin(self, phantoms):
        """1.3x padding leaves room to rotate without wrapping around."""
        phantom = phantoms["T"]
        occupied = np.argwhere(phantom.mask)
        extent = occupied.max(axis=0) - occupied.min(axis=0) + 1
        assert (extent < N).all()
        assert max(extent) / N == pytest.approx(1 / PAD_RATIO, abs=0.08)

    def test_long_axis_is_y(self, phantoms):
        """Axes are (x, y, z) with the head's long axis along y, as in SigPy."""
        occupied = np.argwhere(phantoms["T"].mask)
        extent = occupied.max(axis=0) - occupied.min(axis=0)
        assert extent[1] == max(extent)

    def test_odd_and_even_grids_build(self):
        for n in (16, 17, 31, 40):
            assert build("T", n=n).PD.shape == (n, n, n)


class TestPlotting:
    def test_every_figure_draws(self, phantoms, tmp_path):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        from phantom import visualize as viz

        for name, draw in (("maps", viz.plot_maps), ("labels", viz.plot_labels),
                           ("classes", viz.plot_histogram)):
            path = tmp_path / f"{name}.png"
            plt.close(draw(phantoms["T"], path))
            assert path.stat().st_size > 0
        path = tmp_path / "configs.png"
        plt.close(viz.plot_configs(path, n=16))
        assert path.stat().st_size > 0

    def test_slices_are_square_and_central(self, phantoms):
        from phantom.visualize import PLANES, slice_of

        for plane in PLANES:
            assert slice_of(phantoms["U"].PD, plane).shape == (N, N)


class TestMRzero:
    def test_load_phantom_matches_the_maps(self):
        mr0 = pytest.importorskip("MRzeroCore")  # noqa: F841
        from phantom import load_phantom

        maps, sim = build("T", n=16), load_phantom("T", 16)
        for name in ("PD", "T1", "T2", "T2dash"):
            assert np.allclose(getattr(sim, name).numpy(), getattr(maps, name))
        assert sim.PD.shape == (16, 16, 16)

    def test_isocentre_is_voxel_n_over_2(self):
        pytest.importorskip("MRzeroCore")
        from phantom import load_phantom

        n, fov = 16, 0.2
        sim = load_phantom("U", n, fov)
        affine = sim.affine.numpy()
        assert affine[0, 0] == pytest.approx(fov / n * 1000)
        assert affine[0, 3] == pytest.approx(-(n // 2) * fov / n * 1000)
