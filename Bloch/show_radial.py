"""Run the Bloch simulation with the radial sequence and look at what it produced.

    python show_radial.py                     # configuration U, n=16
    python show_radial.py --n 32 --spokes 30  # bigger, slower

Uses bloch.build_radial + bloch.simulate (MRzero) on the phantom, then plots
  outputs/radial_sequence.png  the sequence the simulator ran (first TRs)
  outputs/radial_kspace.png    the simulated signal at its radial k-space positions
"""
import argparse
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import _project_path  # noqa: F401
from acquisition import radial_coords, radial_order
from bloch import build_radial, simulate
from phantom import build, to_mrzero
from reconstruction import reconstruct_radial


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", choices=("U", "T"), default="U")
    parser.add_argument("--n", type=int, default=16)
    parser.add_argument("--spokes", type=int, default=None)
    parser.add_argument("--uniform", action="store_true", help="uniform angles, not golden")
    args = parser.parse_args()
    n, folder = args.n, Path("outputs")
    folder.mkdir(exist_ok=True)

    # --- Bloch simulation with the radial sequence ---
    order = radial_order(n, args.spokes, golden=not args.uniform)
    seq = build_radial(order, n)
    phantom = to_mrzero(build(args.config, n))
    start = time.time()
    signal = simulate(seq, phantom)                    # complex, (spokes*n_kz*n,)
    print(f"Simulated {len(order)} spokes in {time.time() - start:.0f} s")
    samples = signal.reshape(len(order), n)            # one row per spoke

    # --- 1) Sequence diagram: 4 spokes at different angles (kz = 0) ---
    # Same builder as the simulation; kz runs fastest in `order`, so pick one
    # row per spoke to show the readout rotating between Gx and Gy.
    demo = order[np.round(order[:, 1]) == 0][:4]
    demo_seq = build_radial(demo, n, dummies=0)
    demo_seq.plot(plot_now=False)
    print("Diagram spoke angles (deg):", np.degrees(demo[:, 0]).round(1))
    plt.gcf().savefig(folder / "radial_sequence.png", dpi=150)

    # --- 2) Simulated k-space ---
    k = radial_coords(order, n)                        # (spokes, n, 3)
    mag = np.log10(np.abs(samples) / np.abs(samples).max() + 1e-6)
    mid = np.round(order[:, 1]) == 0                   # kz = 0 partition
    angles = order[mid, 0]
    sort = np.argsort(angles % np.pi)

    fig = plt.figure(figsize=(16, 5), layout="constrained")
    ax = fig.add_subplot(1, 4, 1)
    sc = ax.scatter(k[mid, :, 0], k[mid, :, 1], c=mag[mid], s=6, cmap="inferno")
    ax.set(aspect="equal", title="Simulated |S|, kz = 0 (log)", xlabel="kx", ylabel="ky")
    fig.colorbar(sc, ax=ax, shrink=0.8)

    ax = fig.add_subplot(1, 4, 2)
    ax.imshow(mag[mid][sort].T, aspect="auto", cmap="inferno", origin="lower",
              extent=[0, 180, -n // 2, n - n // 2])
    ax.set(title="Spokes sorted by angle (kz = 0)", xlabel="angle (deg, mod 180)",
           ylabel="k along spoke")

    ax = fig.add_subplot(1, 4, 3)
    kz_profile = [np.abs(samples[np.round(order[:, 1]) == z, n // 2]).mean()
                  for z in range(-n // 2, n - n // 2)]
    ax.semilogy(range(-n // 2, n - n // 2), kz_profile, "o-")
    ax.set(title="Spoke centre |S| vs kz", xlabel="kz")

    image = np.abs(reconstruct_radial(signal, order, n))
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
