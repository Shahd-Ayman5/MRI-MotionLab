"""Static Bloch validation: every static acquisition against the analytical image.

    python -m experiments.static_validation --n 16 32 64 --tissue U

For each S9_* file (real Bloch, Person 4's format) the image is reconstructed with
the Protocol C functions, divided by n^1.5 (orthonormal transforms -> voxel signal)
and compared with the analytical ideally-spoiled GRE signal of every voxel, computed
from the PD/T1/T2/T2' maps stored in the same file (Bloch/validation.py).
Writes Output/validation/static_bloch.csv and one figure per file.
"""
import argparse
import sys
import time

import numpy as np
import pandas as pd

from recon import masks
from recon.cartesian import reconstruct_cartesian
from recon.sos import reconstruct_sos

from .provenance import LABELS, ROOT, environment, git_state, relative

sys.path.insert(0, str(ROOT / "Bloch"))
from validation import spoiled_gre_signal   # noqa: E402

STATICS = ("S9_cartesian", "S9_sos_smooth", "S9_sos_nonsmooth")


def expected(data):
    pd_, t1, t2, t2d = (np.asarray(data[k], float) for k in ("PD", "T1", "T2", "T2dash"))
    image, inside = np.zeros_like(pd_), pd_ > 0
    image[inside] = spoiled_gre_signal(pd_[inside], t1[inside], t2[inside], t2d[inside])
    return image


def reconstruct(data, n):
    if str(data["trajectory"]) == "cartesian":
        return np.abs(reconstruct_cartesian(data["kspace"])) / n ** 1.5
    return np.abs(reconstruct_sos(data["signal"], data["coords"], n, valid=data["valid"],
                                  order=data["order"])) / n ** 1.5


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, nargs="+", default=[16, 32])
    parser.add_argument("--tissue", default="U")
    parser.add_argument("--acq", default="Output/acquisition")
    args = parser.parse_args(argv)
    out = ROOT / "Output" / "validation"
    out.mkdir(parents=True, exist_ok=True)
    rows, images = [], {}
    for n in args.n:
        for name in STATICS:
            path = ROOT / args.acq / f"{name}_{args.tissue}_{n}.npz"
            if not path.exists():
                print(f"{relative(path)} missing, skipped")
                continue
            with np.load(path) as file:
                data = {k: file[k] for k in file.files}
            start = time.perf_counter()
            image = reconstruct(data, n)
            ref = expected(data)
            head = masks.head(np.asarray(data["PD"]))
            diff = image - ref
            rows.append(dict(
                label=LABELS["bloch"], file=relative(path), scenario=name, n=n,
                tissue=args.tissue,
                nrmse_fov=np.linalg.norm(diff) / np.linalg.norm(ref),
                nrmse_head=np.linalg.norm(diff[head]) / np.linalg.norm(ref[head]),
                max_abs_error_rel=np.abs(diff).max() / ref.max(),
                mean_ratio_head=float(image[head].sum() / ref[head].sum()),
                recon_s=round(time.perf_counter() - start, 1)))
            images[(n, name)] = (image, ref)
            print({k: v for k, v in rows[-1].items() if k not in ("label",)}, flush=True)
    frame = pd.DataFrame(rows)
    frame["git_commit"] = git_state()["commit"]
    frame["torch"] = environment()["packages"]["torch"]
    frame.to_csv(out / "static_bloch.csv", index=False)
    figures(images, out)


def figures(images, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for (n, name), (image, ref) in images.items():
        c = n // 2
        fig, axes = plt.subplots(3, 3, figsize=(7.5, 7.5))
        vmax = ref.max()
        for r, (title, vol, cmap, lo, hi) in enumerate((
                ("Bloch (Protocol C recon)", image, "gray", 0, vmax),
                ("analytical spoiled GRE", ref, "gray", 0, vmax),
                ("Bloch - analytical", image - ref, "RdBu_r", -0.1 * vmax, 0.1 * vmax))):
            for col, (plane, sl) in enumerate((("sagittal (x)", vol[c]), ("coronal (y)", vol[:, c]),
                                               ("axial (z)", vol[:, :, c]))):
                ax = axes[r, col]
                shown = ax.imshow(sl.T, origin="lower", cmap=cmap, vmin=lo, vmax=hi)
                ax.set_xticks([]), ax.set_yticks([])
                if r == 0:
                    ax.set_title(plane, fontsize=9)
                if col == 0:
                    ax.set_ylabel(title, fontsize=8)
            fig.colorbar(shown, ax=axes[r, :].tolist(), fraction=0.03)
        fig.suptitle(f"{name}, n={n}: static real Bloch vs analytical (difference x10 scale)",
                     fontsize=10)
        fig.savefig(out / f"static_{name}_{n}.png", dpi=100)
        plt.close(fig)


if __name__ == "__main__":
    main()
