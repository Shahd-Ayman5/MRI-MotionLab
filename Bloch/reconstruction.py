"""Inverse FFT reconstruction. Stand-in for Person 5's module."""
import numpy as np


def reconstruct(kspace):
    """Inverse FFT of a centred k-space; complex image with axes (x, y, z)."""
    return np.fft.fftshift(np.fft.ifftn(np.fft.ifftshift(kspace)))


def reconstruct_radial(signal, order, n):
    """Stack-of-stars reconstruction: FFT along kz, then a density-compensated
    adjoint 2D NUFFT (direct sum) of each partition. Complex image (x, y, z).

    signal: (readouts*n,) samples; order: (readouts, 2) of (angle, kz) as in
    acquisition.radial_order.
    """
    order = np.asarray(order, dtype=float)
    signal = np.asarray(signal).reshape(len(order), n)
    kz = np.round(order[:, 1]).astype(int)
    angles = order[:, 0]
    r = np.arange(n) - n // 2
    # Ramp density compensation; the centre sample gets a quarter-step share
    weight = np.maximum(np.abs(r), 0.25).astype(float)
    x = np.arange(n) - n // 2
    gx, gy = np.meshgrid(x, x, indexing="ij")

    hybrid = np.zeros((n, n, n), dtype=np.complex128)   # (x, y, kz)
    for p in np.unique(kz):
        rows = kz == p
        a = angles[rows][:, None]
        kx = (np.cos(a) * r).ravel() / n
        ky = (np.sin(a) * r).ravel() / n
        w = np.broadcast_to(weight, signal[rows].shape)
        # Each sample stands for its share of the disk area pi (n/2)^2
        data = (signal[rows] * w).ravel() * (np.pi * n * n / 4 / w.sum())
        phase = np.exp(2j * np.pi * (np.outer(gx.ravel(), kx) + np.outer(gy.ravel(), ky)))
        hybrid[:, :, p + n // 2] = (phase @ data).reshape(n, n) / n**2
    image = np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(hybrid, axes=2), axis=2), axes=2)
    return image.astype(np.complex64)
