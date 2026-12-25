"""Three-plane comparison figures and difference images (matplotlib, Agg backend).

Volumes have axes (x, y, z). The central slices are shown as
    sagittal: x = n/2, horizontal y, vertical z
    coronal:  y = n/2, horizontal x, vertical z
    axial:    z = n/2, horizontal x, vertical y
with origin='lower', so +axis points right / up in every panel.

The caller scales the magnitudes (normally by the static image's s, see evaluate.py);
this module only draws them: one grey scale for every magnitude panel, and one
symmetric scale for every difference panel. Figures are never overwritten unless
overwrite=True.
"""
from pathlib import Path

import numpy as np

PLANES = ("sagittal (x)", "coronal (y)", "axial (z)")


def central_slices(volume):
    """The three central planes of an (x, y, z) volume, each as (horizontal, vertical)."""
    v = np.asarray(volume)
    if v.ndim != 3:
        raise ValueError(f"expected a 3D volume, got shape {v.shape}")
    i, j, k = (s // 2 for s in v.shape)
    return {PLANES[0]: v[i, :, :], PLANES[1]: v[:, j, :], PLANES[2]: v[:, :, k]}


def label(recon):
    """Panel title from a Reconstruction: always shows protocol and pipeline."""
    m = recon.meta
    return f"{m['scenario']} | {m['pipeline']} | Protocol {m['protocol']}"


def compare(volumes, path, reference=None, title="", vmax=None, diff_max=None,
            overwrite=False):
    """Save a figure: one row per volume, then one difference row per non-reference volume.

    volumes:   {title: (n, n, n) magnitude}, already scaled
    reference: key of the volume the differences are taken against (signed: volume - ref)
    vmax:      top of the grey scale (default: the largest 99.9th percentile)
    diff_max:  half-range of the difference scale (default: largest |difference|)
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path = Path(path)
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists; pass overwrite=True to replace it")
    volumes = {k: np.asarray(v, dtype=np.float32) for k, v in volumes.items()}
    if reference is not None and reference not in volumes:
        raise ValueError(f"reference {reference!r} is not one of the volumes")
    diffs = {f"{k} − {reference}": v - volumes[reference]
             for k, v in volumes.items() if reference is not None and k != reference}
    if vmax is None:
        vmax = max(float(np.percentile(v, 99.9)) for v in volumes.values()) or 1.0
    if diff_max is None:
        diff_max = max((float(np.abs(d).max()) for d in diffs.values()), default=1.0) or 1.0

    rows = [(k, v, "gray", 0.0, vmax) for k, v in volumes.items()]
    rows += [(k, d, "RdBu_r", -diff_max, diff_max) for k, d in diffs.items()]
    fig, axes = plt.subplots(len(rows), 3, figsize=(7.5, 2.4 * len(rows)), squeeze=False)
    for r, (name, vol, cmap, lo, hi) in enumerate(rows):
        for c, (plane, image) in enumerate(central_slices(vol).items()):
            ax = axes[r, c]
            shown = ax.imshow(image.T, origin="lower", cmap=cmap, vmin=lo, vmax=hi)
            ax.set_xticks([])
            ax.set_yticks([])
            if r == 0:
                ax.set_title(plane, fontsize=9)
            if c == 0:
                # one line per part, so long labels do not run into the next row
                ax.set_ylabel(name.replace(" − ", "\n− ").replace(" | ", "\n")
                              .replace(", ", ",\n"), fontsize=7)
        fig.colorbar(shown, ax=axes[r, :].tolist(), fraction=0.03, pad=0.02)
    if title:
        fig.suptitle(title, fontsize=10)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100)
    plt.close(fig)
    return path
