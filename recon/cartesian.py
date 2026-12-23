"""Cartesian 3D reconstruction. NumPy only.

The same operation as the authors' ``sp.ifft(np.sum(kdata, axis=0), axes=(0, 1, 2))``:
SigPy's centred, orthonormal inverse FFT is
``fftshift(ifftn(ifftshift(x), norm="ortho"))`` cast back to the input dtype
(sigpy/fourier.py, ``ifft`` and ``_ifftc``). Orthonormal scaling keeps the image in
the units of the authors' images (about the phantom's PD for Original data).

Person 2's stand-in ``Bloch/reconstruction.reconstruct`` uses NumPy's default
1/N^3 scaling instead; the two differ by exactly N^(3/2) (tested).
"""
import numpy as np


def centred_ifft(array, axes):
    """Centred orthonormal inverse FFT over `axes`, keeping complex64 as complex64."""
    array = np.asarray(array)
    if not np.iscomplexobj(array):
        array = array.astype(np.complex64)
    out = np.fft.fftshift(np.fft.ifftn(np.fft.ifftshift(array, axes=axes), axes=axes,
                                       norm="ortho"), axes=axes)
    return out.astype(array.dtype, copy=False)


def reconstruct_cartesian(kspace):
    """Complex image (x, y, z) from a centred Cartesian k-space with axes (kx, ky, kz).

    `kspace` is Person 4's ``kspace`` array: shape (n, n, n), centre at index n // 2,
    every cell measured once.
    """
    kspace = np.asarray(kspace)
    if kspace.ndim != 3 or len(set(kspace.shape)) != 1:
        raise ValueError(f"expected an (n, n, n) k-space, got {kspace.shape}")
    return centred_ifft(kspace, axes=(0, 1, 2))
