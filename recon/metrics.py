"""Image metrics on magnitude volumes. NumPy (and scikit-image for SSIM)."""
import numpy as np


def _pair(x, ref):
    x, ref = np.abs(np.asarray(x)).astype(float), np.abs(np.asarray(ref)).astype(float)
    if x.shape != ref.shape:
        raise ValueError(f"shapes differ: {x.shape} vs {ref.shape}")
    return x, ref


def nrmse(x, ref, mask=None):
    """||mask * (x - ref)|| / ||mask * ref||; the whole volume without a mask."""
    x, ref = _pair(x, ref)
    if mask is not None:
        m = np.asarray(mask, dtype=bool)
        x, ref = x[m], ref[m]
    denominator = np.linalg.norm(ref)
    if denominator == 0:
        raise ValueError("the reference is zero inside the mask")
    return float(np.linalg.norm(x - ref) / denominator)


def ssim(x, ref, mask, data_range=1.0):
    """Mean of the 3D SSIM map inside `mask`.

    Gaussian window, sigma 1.5, population covariance (Wang et al. 2004 settings).
    `data_range` must be fixed by the caller after a common scaling; images are not
    clipped.
    """
    from skimage.metrics import structural_similarity
    x, ref = _pair(x, ref)
    _, ssim_map = structural_similarity(x, ref, data_range=data_range, gaussian_weights=True,
                                        sigma=1.5, use_sample_covariance=False, full=True)
    m = np.asarray(mask, dtype=bool)
    if not m.any():
        raise ValueError("the mask is empty")
    return float(ssim_map[m].mean())


def difference(x, ref):
    """(signed, absolute) difference of the magnitudes, x - ref."""
    x, ref = _pair(x, ref)
    signed = x - ref
    return signed, np.abs(signed)
