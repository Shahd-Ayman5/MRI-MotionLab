"""Paper experiments applied to the Bloch output (spec sections 3 and App. A.1).

1. Magnitudes (Large 10, Medium 5, Small 1.5 deg) x axes (x, y, z), instantaneous and drift.
2. Circular time shift: instantaneous, axis x, Large, inst_fraction {0.1, 0.5} x circshift {0, 0.25, 0.40}.

    python run_motion_sweep.py [--bloch path.npz]
Results go to Output/sweep/.
"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from motion import MAGNITUDES, drift, instantaneous, static
from run_motion_from_bloch import corrupt_kspace, ifft3

ROOT = Path(__file__).parent
AXES = ("x", "y", "z")
# rot_axis label -> array axis it rotates about (README axis quirk): z->0, y->1, x->2
ARRAY_AXIS = {"z": 0, "y": 1, "x": 2}


def plane(vol, label):
    """Central slice perpendicular to the rotation axis, so the rotation is in-plane."""
    c = vol.shape[0] // 2
    return {0: vol[c], 1: vol[:, c, :], 2: vol[:, :, c]}[ARRAY_AXIS[label]]


def run(kspace, order, profile):
    k, *_ = corrupt_kspace(kspace, order, profile)
    return np.abs(ifft3(k))


def nrmse(img, ref):
    return float(np.linalg.norm(img - ref) / np.linalg.norm(ref))


def imshow(ax, img, vmax):
    ax.imshow(img.T, origin="lower", cmap="gray", vmin=0, vmax=vmax)
    ax.set(xticks=[], yticks=[])


def magnitude_axis_sweep(kspace, order, ref, vmax, out, tag, rows):
    for kind, make in (("instantaneous", instantaneous), ("drift", drift)):
        fig, axes = plt.subplots(3, 4, figsize=(11, 8.5), layout="constrained")
        for r, ax_label in enumerate(AXES):
            imshow(axes[r, 0], plane(ref, ax_label), vmax)
            axes[r, 0].set_ylabel(f"rotation about {ax_label}")
            for c, (mag, theta) in enumerate(MAGNITUDES.items(), start=1):
                img = run(kspace, order, make(theta, ax_label))
                imshow(axes[r, c], plane(img, ax_label), vmax)
                err = nrmse(img, ref)
                axes[r, c].set_xlabel(f"NRMSE {err:.1%}")
                rows.append([kind, ax_label, mag, theta, "", "", f"{err:.5f}"])
        axes[0, 0].set_title("no motion")
        for c, (mag, theta) in enumerate(MAGNITUDES.items(), start=1):
            axes[0, c].set_title(f"{mag} ({theta:g}°)")
        fig.suptitle(f"{kind.capitalize()} motion on the Bloch image: magnitude x axis "
                     "(slice perpendicular to the rotation axis)")
        fig.savefig(out / f"sweep_{kind}_{tag}.png", dpi=150)
        plt.close(fig)


def circshift_sweep(kspace, order, ref, vmax, out, tag, rows):
    theta, ax_label = MAGNITUDES["Large"], "x"
    fracs, shifts = (0.1, 0.5), (0.0, 0.25, 0.40)
    fig, axes = plt.subplots(2, 3, figsize=(9, 6.5), layout="constrained")
    fig2, axes2 = plt.subplots(2, 3, figsize=(9, 5), sharey=True, layout="constrained")
    for r, frac in enumerate(fracs):
        for c, shift in enumerate(shifts):
            prof = instantaneous(theta, ax_label, inst_fraction=frac, circshift=shift)
            img = run(kspace, order, prof)
            imshow(axes[r, c], plane(img, ax_label), vmax)
            err = nrmse(img, ref)
            axes[r, c].set_xlabel(f"NRMSE {err:.1%}")
            axes[r, c].set_title(f"inst_fraction={frac}, circshift={shift}", fontsize=9)
            axes2[r, c].plot(prof.poses[:, 5])  # 'x' label -> pose column 5 (rz)
            axes2[r, c].set_title(f"inst_fraction={frac}, circshift={shift}", fontsize=9)
            axes2[r, c].grid(alpha=.3)
            rows.append(["instantaneous_circshift", ax_label, "Large", theta, frac, shift, f"{err:.5f}"])
    fig.suptitle("Circular time shift, instantaneous 10° about x")
    fig.savefig(out / f"circshift_{tag}.png", dpi=150)
    fig2.supxlabel("motion frame")
    fig2.supylabel("rotation (deg)")
    fig2.suptitle("Motion profiles for the circular time shift")
    fig2.savefig(out / f"circshift_profiles_{tag}.png", dpi=150)
    plt.close(fig)
    plt.close(fig2)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bloch", default=str(ROOT / "Bloch/outputs/static_T_32_ideal.npz"))
    p.add_argument("--out", default=str(ROOT / "Output" / "sweep"))
    args = p.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = np.load(args.bloch)
    kspace, order = data["kspace"], data["order"]
    tag = Path(args.bloch).stem
    ref = run(kspace, order, static())
    vmax = np.percentile(ref[ref > 0], 99.5)

    rows = []
    magnitude_axis_sweep(kspace, order, ref, vmax, out, tag, rows)
    circshift_sweep(kspace, order, ref, vmax, out, tag, rows)
    with open(out / f"nrmse_{tag}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["motion", "axis", "magnitude", "theta_deg", "inst_fraction", "circshift",
                    "nrmse_vs_no_motion"])
        w.writerows(rows)
    print(f"{len(rows)} experiments, saved to {out}")


if __name__ == "__main__":
    main()
