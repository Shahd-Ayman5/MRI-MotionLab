"""Figures of the phantom and its parameter maps (matplotlib).

Every function takes a :class:`~phantom.maps.Phantom`, draws on a figure and
returns it.  Pass ``path=`` to save.  Run the module to write all of them:

    python -m phantom.visualize --out phantom/outputs
"""
import numpy as np

from .maps import build
from .shepplogan import LABEL_NAMES
from .tissues import CONFIGS

__all__ = ["PLANES", "slice_of", "show", "plot_maps", "plot_labels",
           "plot_configs", "plot_histogram", "save_all"]

#: The three central planes, as the proposal asks for them.
PLANES = ("axial", "coronal", "sagittal")


def slice_of(volume, plane):
    """Central slice of an ``(x, y, z)`` volume, upright for `imshow`."""
    c = [s // 2 for s in volume.shape]
    image = {"axial": volume[:, :, c[2]], "coronal": volume[:, c[1], :],
             "sagittal": volume[c[0], :, :]}[plane]
    return image.T


def show(ax, volume, plane, vmin=0, vmax=None, cmap="gray"):
    """Draw the central `plane` of `volume` on `ax` and return the image."""
    ax.set(xticks=[], yticks=[])
    return ax.imshow(slice_of(volume, plane), origin="lower", cmap=cmap,
                     vmin=vmin, vmax=vmax)


def _figure(nrows, ncols, width=3.4, height=3.6):
    import matplotlib.pyplot as plt
    return plt.subplots(nrows, ncols, squeeze=False, layout="constrained",
                        figsize=(width * ncols, height * nrows))


def _save(fig, path):
    if path is not None:
        fig.savefig(path, dpi=150)
    return fig


def plot_maps(phantom, path=None):
    """PD, T1, T2 and T2' of one configuration, in all three planes."""
    panels = [("PD", phantom.PD, 1, "PD (a.u.)", "gray"),
              ("T1", phantom.T1, 1000, "T1 (ms)", "viridis"),
              ("T2", phantom.T2, 1000, "T2 (ms)", "magma"),
              ("T2dash", phantom.T2dash, 1000, "T2' (ms)", "cividis")]
    fig, axes = _figure(len(PLANES), len(panels))
    for col, (_, volume, scale, title, cmap) in enumerate(panels):
        scaled = volume * scale
        vmax = scaled.max() or 1.0
        for row, plane in enumerate(PLANES):
            image = show(axes[row][col], scaled, plane, vmax=vmax, cmap=cmap)
            if col == 0:
                axes[row][col].set_ylabel(plane)
        axes[0][col].set_title(title)
        fig.colorbar(image, ax=[axes[r][col] for r in range(len(PLANES))],
                     location="bottom", shrink=0.9)
    fig.suptitle(f"Shepp-Logan phantom, config {phantom.config}, "
                 f"{phantom.n}$^3$ (core {phantom.core})")
    return _save(fig, path)


def plot_labels(phantom, path=None):
    """The tissue label map, with one colour and a legend entry per class."""
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.patches import Patch

    labels = sorted(np.unique(phantom.labels).tolist())
    colours = ["#1b1b24", "#f4b942", "#3d7dca", "#e2614a", "#59c3a3"]
    cmap = ListedColormap([colours[i % len(colours)] for i in labels])
    norm = BoundaryNorm([*labels, labels[-1] + 1], cmap.N)

    fig, axes = _figure(1, len(PLANES), height=4.0)
    for ax, plane in zip(axes[0], PLANES):
        ax.set(xticks=[], yticks=[], title=plane)
        ax.imshow(slice_of(phantom.labels, plane), origin="lower", cmap=cmap,
                  norm=norm, interpolation="nearest")
    counts = {int(k): int(v) for k, v in
              zip(*np.unique(phantom.labels, return_counts=True))}
    fig.legend(handles=[Patch(facecolor=cmap(i),
                              label=f"{label} - {LABEL_NAMES[label]} "
                                    f"({counts[label]} voxels)")
                        for i, label in enumerate(labels)],
               loc="outside lower center", ncols=2, frameon=False)
    fig.suptitle(f"Tissue labels, {phantom.n}$^3$")
    return _save(fig, path)


def plot_configs(path=None, n=None, **kwargs):
    """Config U beside Config T: same PD, different T1 and T2."""
    phantoms = {c: build(c, **({} if n is None else {"n": n}), **kwargs)
                for c in sorted(CONFIGS)}
    rows = [("PD (a.u.)", "PD", 1, "gray"), ("T1 (ms)", "T1", 1000, "viridis"),
            ("T2 (ms)", "T2", 1000, "magma")]
    fig, axes = _figure(len(rows), len(phantoms), height=3.4)
    for row, (title, name, scale, cmap) in enumerate(rows):
        volumes = [getattr(p, name) * scale for p in phantoms.values()]
        vmax = max(v.max() for v in volumes) or 1.0
        for col, (config, volume) in enumerate(zip(phantoms, volumes)):
            image = show(axes[row][col], volume, "axial", vmax=vmax, cmap=cmap)
            if row == 0:
                axes[row][col].set_title(f"Config {config}")
        axes[row][0].set_ylabel(title)
        fig.colorbar(image, ax=[axes[row][c] for c in range(len(phantoms))],
                     shrink=0.9)
    first = next(iter(phantoms.values()))
    fig.suptitle(f"Config U and Config T share one PD map ({first.n}$^3$, axial)")
    return _save(fig, path)


def plot_histogram(phantom, path=None):
    """Voxel counts per tissue class, with the T1 and T2 of each."""
    rows = [r for r in phantom.summary() if r[2] and r[0] != 0]
    fig, axes = _figure(1, 1, width=7.5, height=4.0)
    ax = axes[0][0]
    names = [f"{r[1]}\nPD {r[3]:g}" for r in rows]
    bars = ax.bar(names, [r[2] for r in rows], color="#3d7dca", width=0.6)
    for bar, row in zip(bars, rows):
        ax.annotate(f"T1 {row[4]:.0f} ms\nT2 {row[5]:.0f} ms",
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=9)
    ax.set(ylabel="voxels", title=f"Tissue classes, config {phantom.config}, "
                                  f"{phantom.n}$^3$")
    ax.margins(y=0.18)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e7e7e7", lw=0.8)
    ax.set_axisbelow(True)
    return _save(fig, path)


def save_all(out="outputs", n=None, **kwargs):
    """Write every figure for both configurations into `out`."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from pathlib import Path

    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    size = {} if n is None else {"n": n}
    written = []
    for config in sorted(CONFIGS):
        phantom = build(config, **size, **kwargs)
        print(phantom, end="\n\n")
        for name, draw in (("maps", plot_maps), ("labels", plot_labels),
                           ("classes", plot_histogram)):
            path = folder / f"phantom_{config}_{phantom.n}_{name}.png"
            plt.close(draw(phantom, path))
            written.append(path)
    path = folder / "phantom_config_U_vs_T.png"
    plt.close(plot_configs(path, n=n, **kwargs))
    written.append(path)
    return written


if __name__ == "__main__":
    import argparse

    from .maps import DEFAULT_N

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="outputs", help="output folder")
    parser.add_argument("--n", type=int, default=DEFAULT_N, help="grid size")
    args = parser.parse_args()
    for written in save_all(args.out, args.n):
        print("wrote", written)
