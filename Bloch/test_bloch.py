"""Run with: python -m unittest -v test_bloch"""
import unittest

import numpy as np
import torch

import _project_path  # noqa: F401  (puts the project root on sys.path)
import validation
from bloch import build_gre, readout_times, simulate, to_mrzero
from config import FOV, TE, TR
from phantom import load_phantom
from kspace import cartesian, place_cartesian
from recon.cartesian import reconstruct_cartesian
from validation import spoiled_gre_signal

N = 8


def cartesian_order(n):
    return cartesian(n, "smooth").order


def expected_image(phantom):
    """Analytical spoiled-GRE signal of every voxel."""
    maps = [getattr(phantom, k).numpy() for k in ("PD", "T1", "T2", "T2dash")]
    mask = maps[0] > 0
    image = np.zeros(mask.shape)
    image[mask] = spoiled_gre_signal(*(m[mask] for m in maps))
    return image


def scan(phantom, order=None, **kwargs):
    order = cartesian_order(N) if order is None else order
    signal = simulate(build_gre(order, N), phantom, **kwargs)
    kspace = place_cartesian(np.asarray(signal).reshape(len(order), N), order, N)
    # recon uses the orthonormal FFT: divide by N**1.5 to get the voxel signal
    return np.abs(reconstruct_cartesian(kspace)) / N ** 1.5


def error(a, b):
    return np.linalg.norm(a - b) / np.linalg.norm(b)


class Physics(unittest.TestCase):
    def test_phantom_signal_matches_bloch_solutions(self):
        phantom = load_phantom("T", N)
        for title, (experiment, _) in validation.EXPERIMENTS.items():
            with self.subTest(title):
                _, simulated, analytical = experiment(phantom)
                np.testing.assert_allclose(simulated, analytical, atol=1e-3)


class Sequence(unittest.TestCase):
    def test_timing_and_kspace_positions(self):
        seq = build_gre(cartesian_order(N), N, dummies=2)
        self.assertAlmostEqual(seq.duration()[0], (N * N + 2) * TR)
        k = to_mrzero(seq).get_kspace().numpy().reshape(N * N, N, 4)
        grid = (np.arange(N) - N // 2) / FOV
        order = cartesian_order(N)
        np.testing.assert_allclose(k[:, :, 0], np.tile(grid, (N * N, 1)), atol=1e-2)
        np.testing.assert_allclose(k[:, 0, 1:3], order / FOV, atol=1e-2)
        np.testing.assert_allclose(k[:, N // 2, 3], TE, atol=1e-6)

    def test_rejects_te_that_does_not_fit(self):
        with self.assertRaisesRegex(ValueError, "TE is too short"):
            build_gre(cartesian_order(N), N, te=0.2e-3)


class StaticImage(unittest.TestCase):
    def test_image_matches_phantom(self):
        for configuration in "UT":
            with self.subTest(configuration):
                phantom = load_phantom(configuration, N)
                self.assertLess(error(scan(phantom), expected_image(phantom)), 0.02)

    def test_readout_order_does_not_change_static_image(self):
        phantom = load_phantom("U", N)
        shuffled = np.random.default_rng(0).permutation(cartesian_order(N))
        self.assertLess(error(scan(phantom, shuffled), scan(phantom)), 1e-3)

    def test_rf_spoiling_is_close_to_ideal(self):
        phantom = load_phantom("U", N)
        self.assertLess(error(scan(phantom, spoiling="rf"), scan(phantom)), 0.08)


class Motion(unittest.TestCase):
    def test_mrzero_moves_the_phantom_on_the_readout_clock(self):
        """A shift after the last echo changes nothing; a shift from t=0 moves the image."""
        phantom = load_phantom("U", N)
        still = scan(phantom)

        def shift_from(start):
            def motion(time):
                offset = torch.zeros(len(time), 3)
                offset[time >= start, 0] = FOV / N  # one voxel along +x
                return torch.eye(3).expand(len(time), 3, 3), offset
            return motion

        phantom.phantom_motion = shift_from(0.0)
        self.assertLess(error(scan(phantom), np.roll(still, 1, axis=0)), 1e-3)
        phantom.phantom_motion = shift_from(readout_times(N * N)[-1] + 1e-3)
        self.assertLess(error(scan(phantom), still), 1e-3)


if __name__ == "__main__":
    unittest.main()
