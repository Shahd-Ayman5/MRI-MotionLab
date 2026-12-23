"""recon.metrics and recon.normalize on synthetic volumes with known answers."""
import numpy as np
import pytest

from recon import metrics, normalize


@pytest.fixture
def volume():
    rng = np.random.default_rng(0)
    v = np.zeros((32, 32, 32))
    v[8:24, 8:24, 8:24] = 1.0 + 0.1 * rng.random((16, 16, 16))
    return v


# ---- NRMSE ----
def test_nrmse_known_values(volume):
    assert metrics.nrmse(volume, volume) == 0
    assert np.isclose(metrics.nrmse(1.1 * volume, volume), 0.1)


def test_nrmse_ignores_common_scale_and_outside_mask(volume):
    noisy = volume + 0.05 * np.random.default_rng(1).normal(size=volume.shape)
    mask = volume > 0
    assert np.isclose(metrics.nrmse(3 * noisy, 3 * volume, mask), metrics.nrmse(noisy, volume, mask))
    changed = noisy.copy()
    changed[~mask] = 100.0
    assert metrics.nrmse(changed, volume, mask) == metrics.nrmse(noisy, volume, mask)
    assert metrics.nrmse(changed, volume) > metrics.nrmse(noisy, volume)   # whole FOV sees it


def test_nrmse_uses_magnitudes_and_rejects_zero_reference(volume):
    assert metrics.nrmse(-volume * 1j, volume) == 0
    with pytest.raises(ValueError):
        metrics.nrmse(volume, np.zeros_like(volume))


# ---- SSIM ----
def test_ssim_identical_is_one_and_noise_lowers_it(volume):
    mask = volume > 0
    assert np.isclose(metrics.ssim(volume, volume, mask), 1.0)
    rng = np.random.default_rng(2)
    small = metrics.ssim(volume + 0.02 * rng.normal(size=volume.shape), volume, mask)
    large = metrics.ssim(volume + 0.2 * rng.normal(size=volume.shape), volume, mask)
    assert 1 > small > large


def test_ssim_ignores_changes_far_outside_the_mask(volume):
    mask = np.zeros(volume.shape, bool)
    mask[10:14, 10:14, 10:14] = True
    changed = volume.copy()
    changed[28:, 28:, 28:] = 5.0                     # more than one window away from the mask
    assert metrics.ssim(changed, volume, mask) == metrics.ssim(volume, volume, mask)


def test_difference_signs(volume):
    signed, absolute = metrics.difference(volume, 2 * volume)
    np.testing.assert_allclose(signed, -volume)
    np.testing.assert_allclose(absolute, volume)


# ---- normalisation ----
def test_static_scale_maps_the_percentile_to_one(volume):
    mask = volume > 0
    s = normalize.static_scale(volume, mask, q=99)
    assert np.isclose(np.percentile(s * volume[mask], 99), 1.0)
    with pytest.raises(ValueError):
        normalize.static_scale(volume, np.zeros_like(mask))


def test_ls_scale_recovers_a_known_factor(volume):
    mask = volume > 0
    assert np.isclose(normalize.ls_scale(volume, 0.37 * volume, mask), 0.37)
    noisy = 0.37 * volume + 0.01 * np.random.default_rng(3).normal(size=volume.shape)
    assert abs(normalize.ls_scale(volume, noisy, mask) - 0.37) < 0.005
    assert normalize.ls_scale(volume, np.zeros_like(volume), mask) == 0.0
    with pytest.raises(ValueError):
        normalize.ls_scale(np.zeros_like(volume), volume, mask)
