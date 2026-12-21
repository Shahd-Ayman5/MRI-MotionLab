"""Inverse FFT reconstruction. Stand-in for Person 5's module."""
import numpy as np


def reconstruct(kspace):
    """Inverse FFT of a centred k-space; complex image with axes (x, y, z)."""
    return np.fft.fftshift(np.fft.ifftn(np.fft.ifftshift(kspace)))
