"""Static (motion-free) scan of the Shepp-Logan phantom: simulate, save, plot.

    python run_static.py                       # configuration T, 64^3
    python run_static.py --config U --n 32     # quick run
"""
import argparse
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from acquisition import cartesian_order, to_kspace
from bloch import build_gre, readout_times, simulate
from config import FOV, MATRIX
from phantom import load_phantom
from reconstruction import reconstruct
from validation import spoiled_gre_signal


def expected_image(phantom):
    """Analytical spoiled-GRE signal of every voxel."""
    maps = [getattr(phantom, k).numpy() for k in ("PD", "T1", "T2", "T2dash")]
    mask = maps[0] > 0
    image = np.zeros(mask.shape)
    image[mask] = spoiled_gre_signal(*(m[mask] for m in maps))
    return image


def show(ax, volume, plane, vmax=None, cmap="gray"):
    """Central slice of an (x, y, z) volume with the head upright."""
    c = volume.shape[0] // 2
    image = {"axial": volume[:, :, c], "coronal": volume[:, c, :],
             "sagittal": volume[c, :, :]}[plane]
    ax.set(xticks=[], yticks=[])
    return ax.imshow(image.T, origin="lower", cmap=cmap, vmin=0, vmax=vmax)


def plot_phantom(phantom, path):
    panels = [("PD", 1, "PD (a.u.)"), ("T1", 1000, "T1 (ms)"),
              ("T2", 1000, "T2 (ms), clipped at 250")]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), layout="constrained")
    for ax, (name, scale, title) in zip(axes, panels):
        volume = getattr(phantom, name).numpy() * scale
        im = show(ax, volume, "axial", vmax=250 if name == "T2" else None)
        ax.set_title(title)
        fig.colorbar(im, ax=ax, shrink=0.85)
    fig.savefig(path, dpi=150)


def plot_result(image, expected, kspace, title, path):
    fig, axes = plt.subplots(3, 4, figsize=(12, 9.2), layout="constrained")
    log_kspace = np.log10(np.abs(kspace) / np.abs(kspace).max() + 1e-6) + 6
    # Clip the brightest 0.5 % of tissue so the brain contrast stays visible
    vmax = np.percentile(expected[expected > 0], 99.5)
    error = np.abs(image - expected)
    columns = [("Simulated MRI", image, vmax), ("Analytical signal", expected, vmax),
               ("Absolute difference", error, max(error.max(), 1e-12)),
               ("k-space, log10(|S| / max)", log_kspace, 6)]
    for col, (name, volume, limit) in enumerate(columns):
        for row, plane in enumerate(("axial", "coronal", "sagittal")):
            im = show(axes[row, col], volume, plane, limit)
            if col == 0:
                axes[row, 0].set_ylabel(plane)
        axes[0, col].set_title(name)
        bar = fig.colorbar(im, ax=axes[:, col], location="bottom", shrink=0.9)
        if volume is log_kspace:
            bar.set_ticks([0, 2, 4, 6], labels=["-6", "-4", "-2", "0"])
    fig.suptitle(title)
    fig.savefig(path, dpi=150)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", choices=("U", "T"), default="T")
    parser.add_argument("--n", type=int, default=MATRIX, help="matrix size (n^3)")
    parser.add_argument("--spoiling", choices=("ideal", "rf"), default="ideal")
    args = parser.parse_args()

    n = args.n
    folder = Path("outputs")
    folder.mkdir(exist_ok=True)
    name = f"{args.config}_{n}_{args.spoiling}"

    phantom = load_phantom(args.config, n)
    plot_phantom(phantom, folder / f"phantom_{args.config}_{n}.png")

    start = time.time()
    order = cartesian_order(n)
    signal = simulate(build_gre(order, n), phantom, args.spoiling)
    print(f"Simulated {len(order)} readouts in {time.time() - start:.0f} s")

    kspace = to_kspace(signal, order, n)
    image = np.abs(reconstruct(kspace))
    expected = expected_image(phantom)
    nrmse = np.linalg.norm(image - expected) / np.linalg.norm(expected)
    print(f"NRMSE against the analytical spoiled-GRE image: {nrmse:.2%}")

    np.savez_compressed(
        folder / f"static_{name}.npz", signal=signal.reshape(len(order), n), kspace=kspace,
        image=image, order=order, times=readout_times(len(order)), fov=FOV,
        PD=phantom.PD, T1=phantom.T1, T2=phantom.T2, T2dash=phantom.T2dash,
    )
    plot_result(image, expected, kspace,
                f"Static 3D spoiled GRE, configuration {args.config}, {n}³, "
                f"{args.spoiling} spoiling", folder / f"static_{name}.png")


if __name__ == "__main__":
    main()
