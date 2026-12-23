"""recon.cartesian. NumPy only; uses Person 2's saved static scans read-only."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from recon.cartesian import centred_ifft, reconstruct_cartesian

ROOT = Path(__file__).resolve().parents[2]
STATIC = {n: ROOT / f"Bloch/outputs/static_U_{n}_ideal.npz" for n in (16, 32)}
STATIC_T32 = ROOT / "Bloch/outputs/static_T_32_ideal.npz"


def person2_reconstruct():
    """Bloch/reconstruction.reconstruct, loaded from its file without changing sys.path."""
    spec = importlib.util.spec_from_file_location("person2_reconstruction",
                                                  ROOT / "Bloch/reconstruction.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.reconstruct


def centred_fft(volume):
    return np.fft.fftshift(np.fft.fftn(np.fft.ifftshift(volume), norm="ortho"))


def spoiled_gre(pd, t1, t2, t2dash, flip=15.0, tr=8e-3, te=2e-3):
    """Analytical ideally spoiled GRE signal (same formula as Bloch/validation.py)."""
    a = np.deg2rad(flip)
    out = np.zeros_like(pd, dtype=float)
    m = pd > 0
    e1 = np.exp(-tr / t1[m])
    out[m] = (pd[m] * np.sin(a) * (1 - e1) / (1 - np.cos(a) * e1)
              * np.exp(-te * (1 / t2[m] + 1 / t2dash[m])))
    return out


@pytest.mark.parametrize("n", [16, 32])
def test_equals_person2_reconstruct_times_n_to_1_5(n):
    kspace = np.load(STATIC[n])["kspace"]
    ours = reconstruct_cartesian(kspace)
    np.testing.assert_allclose(ours, person2_reconstruct()(kspace) * n ** 1.5,
                               rtol=1e-5, atol=1e-6 * np.abs(ours).max())


@pytest.mark.parametrize("path", [STATIC[32], STATIC_T32], ids=["U32", "T32"])
def test_static_image_matches_analytical_signal(path):
    """Same check as Person 2's T1 test: NRMSE against the analytical image < 2 %."""
    d = np.load(path)
    n = d["kspace"].shape[0]
    image = np.abs(reconstruct_cartesian(d["kspace"])) / n ** 1.5   # back to signal units
    expected = spoiled_gre(*(d[k].astype(float) for k in ("PD", "T1", "T2", "T2dash")))
    assert np.linalg.norm(image - expected) / np.linalg.norm(expected) < 0.02


def test_inverts_centred_orthonormal_fft_and_keeps_energy():
    volume = np.random.default_rng(0).normal(size=(8, 8, 8)) + 0j
    kspace = centred_fft(volume)
    np.testing.assert_allclose(reconstruct_cartesian(kspace), volume, atol=1e-10)
    assert np.isclose(np.linalg.norm(reconstruct_cartesian(kspace)), np.linalg.norm(kspace))


@pytest.mark.parametrize("axis", [0, 1, 2])
def test_point_lands_on_its_voxel(axis):
    """A point at +3 voxels from the centre along each axis comes back there."""
    n = 16
    volume = np.zeros((n, n, n), complex)
    where = [n // 2] * 3
    where[axis] += 3
    volume[tuple(where)] = 1
    image = np.abs(reconstruct_cartesian(centred_fft(volume)))
    assert np.unravel_index(image.argmax(), image.shape) == tuple(where)


def test_dtype_and_shape_checks():
    k = np.zeros((4, 4, 4), np.complex64)
    assert reconstruct_cartesian(k).dtype == np.complex64
    assert centred_ifft(np.zeros((4, 4)), axes=(0, 1)).dtype == np.complex64
    with pytest.raises(ValueError):
        reconstruct_cartesian(np.zeros((4, 4, 8)))
