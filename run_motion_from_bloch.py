"""Bloch simulation output -> motion artifacts.

Takes the static scan saved by Bloch/run_static.py (complex k-space + readout order),
moves the object with a motion profile, and rebuilds k-space readout by readout:
every readout (ky, kz row) is taken from the object in the pose of its motion frame.

    python run_motion_from_bloch.py                      # Bloch/outputs/static_T_32_ideal.npz
    python run_motion_from_bloch.py --bloch path.npz --theta 5 --axis z
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

from motion import MotionEngine, drift, instantaneous, static, readouts_per_frame
from motion.transforms import pose_to_matrix
from motion.visualize import plot_pose_vs_readout, plot_profile

ROOT = Path(__file__).parent


def ifft3(k):
    return np.fft.fftshift(np.fft.ifftn(np.fft.ifftshift(k)))


def fft3(x):
    return np.fft.fftshift(np.fft.fftn(np.fft.ifftshift(x)))


def move(volume, pose):
    """Complex volume (x, y, z) moved by M^-1 (see motion/README.md).

    Poses act on (z, y, x) arrays, so transpose, move and transpose back, as kspace and
    recon do. Real and imaginary parts are interpolated separately.
    """
    zyx = volume.transpose(2, 1, 0)
    M = pose_to_matrix(pose, zyx.shape)
    moved = (ndimage.affine_transform(zyx.real, M, order=1)
             + 1j * ndimage.affine_transform(zyx.imag, M, order=1))
    return moved.transpose(2, 1, 0)


def corrupt_kspace(kspace, order, profile):
    """Motion-corrupted k-space from the Bloch k-space. Readout r is acquired at position r."""
    n = kspace.shape[0]
    obj = ifft3(kspace)                       # complex object, straight from the Bloch signal
    acq = np.arange(len(order))
    rpf = readouts_per_frame("cartesian", n, profile.F)
    engine = MotionEngine(profile, kspace.shape)
    frames = engine.frame_of_readout(acq, rpf)
    poses = engine.pose_per_readout(acq, rpf)

    out = np.zeros_like(kspace)
    iy, iz = order[:, 0] + n // 2, order[:, 1] + n // 2
    for f in np.unique(frames):
        sel = frames == f
        k_f = fft3(move(obj, poses[sel][0]))  # k-space of the object in this frame's pose
        out[:, iy[sel], iz[sel]] = k_f[:, iy[sel], iz[sel]]
    return out, engine, acq, rpf


def show(ax, vol, vmax=None):
    c = vol.shape[2] // 2
    ax.imshow(vol[:, :, c].T, origin="lower", cmap="gray", vmin=0, vmax=vmax)
    ax.set(xticks=[], yticks=[])


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bloch", default=str(ROOT / "Bloch/outputs/static_T_32_ideal.npz"))
    p.add_argument("--theta", type=float, default=5.0, help="rotation magnitude (deg)")
    p.add_argument("--axis", choices=("x", "y", "z"), default="z")
    p.add_argument("--out", default=str(ROOT / "Output"))
    args = p.parse_args()

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    data = np.load(args.bloch)
    kspace, order = data["kspace"], data["order"]
    n = kspace.shape[0]
    tag = Path(args.bloch).stem

    profiles = {"no_motion": static(), "instantaneous": instantaneous(args.theta, args.axis),
                "drift": drift(args.theta, args.axis)}
    images, kspaces = {}, {}
    for name, prof in profiles.items():
        k, engine, acq, rpf = corrupt_kspace(kspace, order, prof)
        images[name], kspaces[name] = np.abs(ifft3(k)), k
        plot_profile(prof, out / f"profile_{name}.png")
        if name != "no_motion":
            plot_pose_vs_readout(engine, acq, rpf, out / f"pose_per_readout_{name}.png")
        np.savez_compressed(out / f"{tag}_{name}.npz", kspace=k, image=images[name],
                            poses=prof.poses, order=order)

    ref = images["no_motion"]
    print(f"sanity: static pass vs Bloch image max diff = "
          f"{np.abs(ref - np.abs(ifft3(kspace))).max():.2e}")

    vmax = np.percentile(ref[ref > 0], 99.5)
    fig, axes = plt.subplots(3, 3, figsize=(10, 10), layout="constrained")
    for col, name in enumerate(profiles):
        img = images[name]
        err = np.abs(img - ref)
        lk = np.log10(np.abs(kspaces[name]) / np.abs(kspaces[name]).max() + 1e-6)
        show(axes[0, col], img, vmax)
        axes[0, col].set_title(name.replace("_", " "))
        show(axes[1, col], err, max(err.max(), 1e-12) if name != "no_motion" else vmax)
        axes[2, col].imshow(lk[:, :, n // 2].T, origin="lower", cmap="gray", vmin=-6, vmax=0)
        axes[2, col].set(xticks=[], yticks=[])
    for row, label in enumerate(("image", "|diff| vs no motion", "log10 k-space")):
        axes[row, 0].set_ylabel(label)
    fig.suptitle(f"Motion artifacts from Bloch output ({tag}), ±{args.theta:g}° about '{args.axis}'")
    fig.savefig(out / f"motion_artifacts_{tag}.png", dpi=150)
    plt.close(fig)

    # Bloch static image and both motion images, all three planes, in one figure
    c = n // 2
    rows = (("Bloch static", ref), ("instantaneous", images["instantaneous"]),
            ("drift", images["drift"]))
    fig, axes = plt.subplots(3, 3, figsize=(9, 9), layout="constrained")
    for row, (name, vol) in enumerate(rows):
        for col, sl in enumerate((vol[:, :, c], vol[:, c, :], vol[c, :, :])):
            axes[row, col].imshow(sl.T, origin="lower", cmap="gray", vmin=0, vmax=vmax)
            axes[row, col].set(xticks=[], yticks=[])
        axes[row, 0].set_ylabel(name)
    for col, t in enumerate(("axial", "coronal", "sagittal")):
        axes[0, col].set_title(t)
    fig.savefig(out / f"planes_{tag}.png", dpi=150)
    plt.close(fig)
    print("saved to", out)


if __name__ == "__main__":
    main()
