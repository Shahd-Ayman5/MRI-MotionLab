"""Stack-of-Stars reconstruction for Person 4's data layout (needs SigPy).

Mirrors the authors' ``recon_image(kdata, 'Hybrid', ...)``
(paper/motion_sampling_simulations.py:267, commit cfa3baaa):

1. for every kz partition, an l2-regularised least-squares solve
       min_x 1/2 ||A x - y||^2 + lamda/2 ||x||^2,   A = sp.linop.NUFFT([n, n], coord)
   by conjugate gradient, x0 = 0, no preconditioner, no density compensation,
   lamda = 1e-6, 20 iterations, NUFFT oversamp 1.25 and width 4 (SigPy defaults);
2. a centred orthonormal inverse FFT along kz.

The 2D solve runs on the authors' (y, x) grid with coordinates (ky, kx); the result
is returned on the simulator axes (x, y, z).

Protocol F uses every sample (``valid=None``), as the authors do. Protocol C passes
Person 4's ``valid``: samples where MRzero returns no signal are left out of the
least-squares problem - for Original and Bloch data alike.
"""
import numpy as np

from . import layout
from .cartesian import centred_ifft

LAMDA, MAX_ITER, OVERSAMP, WIDTH = 1e-6, 20, 1.25, 4   # the authors' values


def prepare(signal, coords, n, valid=None):
    """Data and coordinates for the per-partition solves.

    Returns ``(coord, data)``:
    * all samples (``valid`` None or all True): coord (spokes, S, 2) and
      data (n_kz, spokes, S) - exactly the authors' shapes;
    * otherwise: coord (M, 2) and data (n_kz, M), the samples where ``valid`` is True,
      picked from both arrays with the same mask in the same (spoke, sample) order.
    """
    per = layout._per_spoke(np.asarray(signal), n, "signal")      # (spokes, kz, S)
    data = np.ascontiguousarray(per.transpose(1, 0, 2)).astype(np.complex64)
    coord = layout.coords_to_authors(coords, n).astype(np.float64)
    if coord.shape[:2] != data.shape[1:]:
        raise ValueError(f"coords {coord.shape[:2]} do not match the signal {data.shape[1:]}")
    if valid is None or np.all(valid):
        return coord, data
    keep = layout.spoke_valid(valid, n)                            # (spokes, S)
    return coord[keep], np.ascontiguousarray(data[:, keep])


def reconstruct_sos(signal, coords, n, valid=None, order=None, *, lamda=LAMDA,
                    max_iter=MAX_ITER, oversamp=OVERSAMP, width=WIDTH, device=-1):
    """Complex image (x, y, z) from Stack-of-Stars data in Person 4's layout.

    signal: (spokes * n, S) complex, readout r = spoke * n + (kz + n // 2)
    coords: (spokes * n, S, 3) (kx, ky, kz) in units of 1/FOV
    valid:  None (every sample, Protocol F) or (spokes * n, S) bool (Protocol C)
    order:  optional Person 4 ``order``; checked against the expected layout
    """
    import sigpy as sp

    if order is not None:
        layout.check_sos_order(order, n)
    coord, data = prepare(signal, coords, n, valid)
    partitions = np.zeros((n, n, n), dtype=np.complex64)           # (kz, y, x)
    with sp.Device(device):
        A = sp.linop.NUFFT(ishape=[n, n], coord=sp.to_device(coord, sp.Device(device)),
                           oversamp=oversamp, width=width)
        for p in range(n):
            y = sp.to_device(data[p], sp.Device(device))
            partitions[p] = sp.to_device(sp.app.LinearLeastSquares(
                A, y, lamda=lamda, max_iter=max_iter, show_pbar=False).run())
    image = centred_ifft(partitions, axes=(0,))                     # (z, y, x)
    return layout.image_from_authors(image)


def settings(lamda=LAMDA, max_iter=MAX_ITER, oversamp=OVERSAMP, width=WIDTH, device=-1):
    """Versions and parameters to store with every result."""
    import numba
    import sigpy
    return dict(sigpy=sigpy.__version__, numpy=np.__version__, numba=numba.__version__,
                device=device, lamda=lamda, max_iter=max_iter, oversamp=oversamp, width=width)
