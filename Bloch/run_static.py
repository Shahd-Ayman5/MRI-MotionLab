"""Static (motion-free) scan of the Shepp-Logan phantom: simulate, save, plot.

    python run_static.py                       # configuration T, 64^3
    python run_static.py --config U --n 32     # quick run
    python run_static.py --trajectory sos      # stack-of-stars (kspace.stack_of_stars)
"""
import argparse
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import _project_path  # noqa: F401  (puts the project root on sys.path)
from bloch import SOS_DWELL, build_gre, build_sos, readout_times, simulate
from config import FOV, MATRIX
from phantom import build, to_mrzero
from phantom.visualize import plot_maps
from motion import readouts_per_frame
from kspace import cartesian, place_cartesian, stack_of_stars
from recon.cartesian import reconstruct_cartesian
from recon.sos import reconstruct_sos
from validation import spoiled_gre_signal

FRAMES = 100   # kspace.run's default; sets the spoke count, as in kspace.pipeline.acquire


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
    parser.add_argument("--trajectory", choices=("cartesian", "sos"), default="cartesian")
    parser.add_argument("--ordering", choices=("smooth", "non-smooth"), default="smooth")
    parser.add_argument("--spokes", type=int, default=None,
                        help="stack-of-stars spokes (default: as kspace.run, 200 for n=64)")
    args = parser.parse_args()

    n = args.n
    folder = Path("outputs")
    folder.mkdir(exist_ok=True)
    name = f"{args.config}_{n}_{args.spoiling}"
    if args.trajectory == "sos":
        name += "_sos"
    if args.ordering == "non-smooth":
        name += "_nonsmooth"
    if args.trajectory == "sos" and args.spokes:
        name += f"_{args.spokes}spokes"

    maps = build(args.config, n)
    print(maps)
    phantom = to_mrzero(maps)
    plot_maps(maps, folder / f"phantom_{args.config}_{n}.png")

    start = time.time()
    if args.trajectory == "sos":
        spokes = args.spokes or readouts_per_frame("sos", n, FRAMES) * FRAMES
        trajectory = stack_of_stars(n, args.ordering, spokes)
        seq = build_sos(trajectory, SOS_DWELL)
    else:
        trajectory = cartesian(n, args.ordering)
        seq = build_gre(trajectory.order, n)
    order = trajectory.order
    signal = simulate(seq, phantom, args.spoiling)
    print(f"Simulated {len(order)} readouts in {time.time() - start:.0f} s")
    signal = np.asarray(signal).reshape(trajectory.n_readouts, trajectory.n_samples)

    # recon uses orthonormal transforms: divide by n**1.5 to get the voxel signal
    if args.trajectory == "sos":
        image = np.abs(reconstruct_sos(signal, trajectory.coords, n, valid=trajectory.valid,
                                       order=order)) / n ** 1.5
        # Cartesian view of the image, for the k-space panel only
        kspace = np.fft.fftshift(np.fft.fftn(np.fft.ifftshift(image)))
    else:
        kspace = place_cartesian(signal, order, n)
        image = np.abs(reconstruct_cartesian(kspace)) / n ** 1.5
    expected = expected_image(phantom)
    nrmse = np.linalg.norm(image - expected) / np.linalg.norm(expected)
    print(f"NRMSE against the analytical spoiled-GRE image: {nrmse:.2%}")

    np.savez_compressed(
        folder / f"static_{name}.npz", signal=signal, kspace=kspace,
        image=image, order=order, times=readout_times(len(order)), fov=FOV,
        PD=phantom.PD, T1=phantom.T1, T2=phantom.T2, T2dash=phantom.T2dash,
    )
    plot_result(image, expected, kspace,
                f"Static 3D spoiled GRE ({args.trajectory}), configuration {args.config}, {n}³, "
                f"{args.spoiling} spoiling", folder / f"static_{name}.png")


if __name__ == "__main__":
    main()
