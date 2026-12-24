"""Run the Bloch simulation with the radial sequence and look at what it produced.

    python show_radial.py                     # configuration U, n=16
    python show_radial.py --n 32 --spokes 30  # bigger, slower

Uses kspace.stack_of_stars + bloch.build_sos + bloch.simulate (MRzero) on the
phantom and recon.sos.reconstruct_sos, then plots
  outputs/radial_sequence.png  the sequence the simulator ran (first TRs)
  outputs/radial_kspace.png    the simulated signal at its radial k-space positions
"""
import argparse
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import _project_path  # noqa: F401
from bloch import SOS_DWELL, build_radial_coords, build_sos, simulate
from kspace import stack_of_stars
from kspace.trajectory import spoke_angles
from motion import readouts_per_frame
from phantom import build, to_mrzero
from recon.sos import reconstruct_sos


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", choices=("U", "T"), default="U")
    parser.add_argument("--n", type=int, default=16)
    parser.add_argument("--spokes", type=int, default=None)
    parser.add_argument("--ordering", choices=("smooth", "non-smooth"), default="non-smooth",
                        help="smooth: uniform angles; non-smooth: tiny golden angle")
    args = parser.parse_args()
    n, folder = args.n, Path("outputs")
    folder.mkdir(exist_ok=True)

    # --- Bloch simulation with the radial sequence ---
    spokes = args.spokes or readouts_per_frame("sos", n, 100) * 100   # as kspace.run
    trajectory = stack_of_stars(n, args.ordering, spokes)
    order, k = trajectory.order, trajectory.coords    # order: (spoke, kz); k: (readouts, S, 3)
    seq = build_sos(trajectory, SOS_DWELL)
    phantom = to_mrzero(build(args.config, n))
    start = time.time()
    signal = simulate(seq, phantom)
    print(f"Simulated {trajectory.n_readouts} readouts in {time.time() - start:.0f} s")
    samples = np.asarray(signal).reshape(trajectory.n_readouts, trajectory.n_samples)

    # --- 1) Sequence diagram: 4 spokes at different angles (kz = 0) ---
    mid = order[:, 1] == 0                             # kz = 0 partition
    demo = np.flatnonzero(mid)[:4]
    demo_seq = build_radial_coords(k[demo], n, dwell=SOS_DWELL, dummies=0)
    demo_seq.plot(plot_now=False)
    angles = spoke_angles(spokes, args.ordering)[order[mid, 0]]   # degrees
    print("Diagram spoke angles (deg):", angles[:4].round(1))
    plt.gcf().savefig(folder / "radial_sequence.png", dpi=150)

    # --- 2) Simulated k-space ---
    mag = np.log10(np.abs(samples) / np.abs(samples).max() + 1e-6)
    sort = np.argsort(angles % 180)

    fig = plt.figure(figsize=(16, 5), layout="constrained")
    ax = fig.add_subplot(1, 4, 1)
    sc = ax.scatter(k[mid, :, 0], k[mid, :, 1], c=mag[mid], s=6, cmap="inferno")
    ax.set(aspect="equal", title="Simulated |S|, kz = 0 (log)", xlabel="kx", ylabel="ky")
    fig.colorbar(sc, ax=ax, shrink=0.8)

    ax = fig.add_subplot(1, 4, 2)
    ax.imshow(mag[mid][sort].T, aspect="auto", cmap="inferno", origin="lower",
              extent=[0, 180, k[0, 0, 1], k[0, -1, 1]])
    ax.set(title="Spokes sorted by angle (kz = 0)", xlabel="angle (deg, mod 180)",
           ylabel="k along spoke")

    ax = fig.add_subplot(1, 4, 3)
    centre = trajectory.n_samples // 2
    kz_profile = [np.abs(samples[order[:, 1] == z, centre]).mean()
                  for z in range(-n // 2, n - n // 2)]
    ax.semilogy(range(-n // 2, n - n // 2), kz_profile, "o-")
    ax.set(title="Spoke centre |S| vs kz", xlabel="kz")

    image = np.abs(reconstruct_sos(samples, k, n, valid=trajectory.valid, order=order))
    ax = fig.add_subplot(1, 4, 4)
    ax.imshow(image[:, :, n // 2].T, cmap="gray", origin="lower")
    ax.set(title="Reconstructed axial slice", xticks=[], yticks=[])
    fig.savefig(folder / "radial_kspace.png", dpi=150)

    np.savez_compressed(folder / f"radial_{args.config}_{n}.npz", signal=samples,
                        order=order, kcoords=k, image=image)
    print(f"Saved {folder}/radial_sequence.png, radial_kspace.png, radial_{args.config}_{n}.npz")
    plt.show()


if __name__ == "__main__":
    main()
