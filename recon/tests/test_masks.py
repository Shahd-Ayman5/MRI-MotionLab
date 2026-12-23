"""recon.masks on Person 1's phantom, read from Person 2's saved 32^3 scan."""
from pathlib import Path

import numpy as np
import pytest
from scipy import ndimage
from scipy.ndimage import affine_transform

from motion import drift, instantaneous, pose_to_matrix
from recon import masks

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def pd():
    return np.load(ROOT / "Bloch/outputs/static_U_32_ideal.npz")["PD"].astype(float)


def test_head_contains_tissue_and_the_ventricles(pd):
    tissue, head = masks.tissue(pd), masks.head(pd)
    assert (head | tissue).sum() == head.sum()             # tissue inside head
    ventricles = head & ~tissue
    labels, count = ndimage.label(ventricles)
    assert count == 2 and ventricles.sum() == 214          # the two PD = 0 ellipsoids
    ring = ndimage.binary_dilation(ventricles) & ~ventricles
    assert set(np.round(np.unique(pd[ring]), 3)) <= {0.2, 0.3}   # surrounded by brain
    assert not tissue[~head].any()


def test_envelope_without_motion_is_the_dilated_head(pd):
    head = masks.head(pd)
    np.testing.assert_array_equal(masks.motion_envelope(head, np.zeros((5, 6)), margin=0), head)
    np.testing.assert_array_equal(masks.motion_envelope(head, np.zeros(6), margin=1),
                                  ndimage.binary_dilation(head))


def test_move_matches_the_reference_direction(pd):
    """Same transform as kspace/tests/helpers.reference_signal (there with order 3)."""
    pose = instantaneous(10, "x").poses[-1]
    zyx = pd.transpose(2, 1, 0)
    expected = affine_transform(zyx, pose_to_matrix(pose, zyx.shape), order=1).transpose(2, 1, 0)
    np.testing.assert_allclose(masks.move(pd, pose), expected)


@pytest.mark.parametrize("axis", ["x", "y", "z"])
def test_envelope_contains_the_moved_object(pd, axis):
    head = masks.head(pd)
    poses = drift(10, axis, F=10).poses
    envelope = masks.motion_envelope(head, poses, margin=1)
    assert envelope.sum() > head.sum()
    for pose in poses:
        assert not ((masks.move(head, pose) > 0.5) & ~envelope).any()
        assert not ((masks.move(pd, pose) > 0) & ~ndimage.binary_dilation(envelope)).any()


def test_evaluation_mask_is_union_over_scenarios(pd):
    sets = [instantaneous(5, "x").poses, drift(5, "z").poses]
    union = masks.evaluation_mask(pd, sets, margin=1)
    for poses in sets:
        assert not (masks.motion_envelope(masks.head(pd), poses, 1) & ~union).any()
