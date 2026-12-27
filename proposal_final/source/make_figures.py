"""Figures drawn for the final proposal from the saved 64^3 results (read only).

    python proposal_final/source/make_figures.py

Needs NumPy, SciPy and Matplotlib. Nothing is simulated or reconstructed. Images are
magnitudes with the project's own scale factors, drawn one flat square per voxel.
"""
import csv
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from motion.transforms import pose_to_matrix  # noqa: E402

RUNS = ROOT / "recon/results/runs"
OUT = ROOT / "proposal_final/figures"
RUN = {t: RUNS / f"C_files_{t}_n64_10deg_x" for t in "UT"}
C = dict(original="#f47230", U="#257de0", T="#12357a", grey="#6b6b6b")
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#999999"})
SCEN = [("S1", "Cartesian\nsmooth", "instantaneous"), ("S2", "Cartesian\nsmooth", "drift"),
        ("S3", "Cartesian\nnon-smooth", "instantaneous"), ("S4", "Cartesian\nnon-smooth", "drift"),
        ("S5", "Stack-of-Stars\nsmooth", "instantaneous"), ("S6", "Stack-of-Stars\nsmooth", "drift"),
        ("S7", "Stack-of-Stars\nnon-smooth", "instantaneous"),
        ("S8", "Stack-of-Stars\nnon-smooth", "drift")]


def rows(tissue, name):
    with open(RUN[tissue] / f"{name}.csv", encoding="utf8") as f:
        return list(csv.DictReader(f))


def static_of(s):
    i = int(s[1])
    return "S9_cartesian" if i < 5 else "S9_sos_smooth" if i < 7 else "S9_sos_nonsmooth"


CROSS = {t: {r["scenario"]: r for r in rows(t, "cross")} for t in "UT"}
WITHIN = {t: {(r["pipeline"], r["scenario"]): r for r in rows(t, "within")} for t in "UT"}


def vol(tissue, pipe, s):
    return np.abs(np.load(RUN[tissue] / "images" / f"{pipe}_{s}.npz")["image"]).astype(float)


def common(tissue, pipe, s):
    """Magnitude on the common intensity scale of the cross-pipeline comparison."""
    r = CROSS[tissue][s]
    a = float(r["alpha_static"]) if pipe == "bloch" else 1.0
    return vol(tissue, pipe, s) * a * float(r["scale_s_original"])


def sl(v, plane):
    return {"sagittal": v[32], "coronal": v[:, 32], "axial": v[:, :, 32]}[plane].T


def show(ax, img, kind):
    kw = (dict(cmap="gray", vmin=0, vmax=0.6) if kind == "mag"
          else dict(cmap="RdBu_r", vmin=-kind, vmax=kind))
    im = ax.imshow(img, origin="lower", interpolation="nearest", **kw)
    ax.set_xticks([]), ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True), sp.set_color("#aaaaaa"), sp.set_linewidth(.5)
    return im


def save(fig, name):
    fig.savefig(OUT / name, dpi=260, facecolor="white", bbox_inches="tight", pad_inches=.05)
    plt.close(fig)


def bar(fig, im, box, label):
    cax = fig.add_axes(box)
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", extend="both")
    cb.set_label(label, fontsize=8), cb.ax.tick_params(labelsize=8), cb.outline.set_linewidth(.4)


def workflow():
    fig, ax = plt.subplots(figsize=(6.9, 4.5))
    ax.set_xlim(0, 100), ax.set_ylim(0, 66), ax.axis("off")

    def box(x, y, w, h, head, text, col):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc="white", ec=col, lw=1.4))
        ax.text(x + w / 2, y + h - 2.6, head, ha="center", va="center", weight="bold", fontsize=8.6)
        ax.text(x + w / 2, y + (h - 4) / 2, text, ha="center", va="center", fontsize=7.6,
                color="#333333", linespacing=1.25)

    def arrow(a, b):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, lw=1, color="#555555"))
    g = "#8c8c8c"
    box(1, 53, 30, 12, "Phantom", "3D Shepp-Logan, 64³\nPD map (T1, T2: Config U or T)", g)
    box(35, 53, 30, 12, "Trajectory and ordering", "Cartesian or Stack-of-Stars\nsmooth or non-smooth", g)
    box(69, 53, 30, 12, "Motion profile", "±10° about x, 100 frames\ninstantaneous or drift", g)
    box(4, 33, 42, 14, "Original pipeline", "Rotate the PD image (cubic spline)\nFourier transform / NUFFT per frame\n"
        "Keep the samples of each frame", C["original"])
    box(54, 33, 42, 14, "Bloch pipeline", "Spoiled GRE sequence (PyPulseq)\nVoxels moved as points during the scan\n"
        "MRzero signal simulation", C["U"])
    box(4, 18, 27, 10, "Protocol F", "Original data only\nauthors' code, all samples", C["original"])
    box(36, 18, 60, 10, "Protocol C", "Original and Bloch data, same project reconstruction\n"
        "IFFT, or NUFFT least squares on valid samples only", "#6a4ce2")
    box(4, 2, 27, 11, "Within pipeline", "Motion vs own static\nNRMSE, SSIM", g)
    box(36, 2, 27, 11, "Within pipeline", "Motion vs own static\nNRMSE, SSIM; SC3 ranking", g)
    box(69, 2, 27, 11, "Across pipelines", "Bloch vs Original\nNRMSE, SSIM; SC4", g)
    for x in (16, 50, 84):
        arrow((x, 53), (x, 50))
    ax.plot([16, 84], [50, 50], color="#555555", lw=1)
    arrow((25, 50), (25, 47.2)), arrow((75, 50), (75, 47.2))
    arrow((17, 33), (17, 28.2)), arrow((41, 33), (41, 28.2)), arrow((75, 33), (75, 28.2))
    arrow((17, 18), (17, 13.2)), arrow((49, 18), (49, 13.2)), arrow((82, 18), (82, 13.2))
    save(fig, "fig_workflow.png")


def masks():
    acq = [np.load(ROOT / f"Output/acquisition/{s}_U_64_10deg_x.npz") for s in ("S1", "S2")]
    pd = acq[0]["PD"]
    tissue = pd > 0
    head = ndimage.binary_fill_holes(tissue)
    zyx, env = head.astype(float).transpose(2, 1, 0), head.copy()
    for pose in np.unique(np.concatenate([a["poses"] for a in acq]), axis=0):
        env |= ndimage.affine_transform(zyx, pose_to_matrix(pose, zyx.shape), order=1).transpose(2, 1, 0) > .5
    mask = ndimage.binary_dilation(env, iterations=1)
    assert mask.sum() == int(CROSS["U"]["S1"]["mask_voxels"])
    fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.5))
    for ax, p in zip(axes, ("sagittal", "coronal", "axial")):
        show(ax, sl(pd, p), "mag")
        ax.contour(sl(head, p).astype(float), [.5], colors="#ffb000", linewidths=1.2)
        ax.contour(sl(mask, p).astype(float), [.5], colors="#00d0ff", linewidths=1.2)
        ax.set_title(p.capitalize(), fontsize=9)
    fig.legend([plt.Line2D([], [], color=c, lw=2) for c in ("#ffb000", "#00d0ff")],
               [f"Head mask ({head.sum():,} voxels)", f"Evaluation mask ({mask.sum():,} voxels)"],
               loc="lower center", ncol=2, frameon=False, fontsize=8.5)
    fig.subplots_adjust(left=0, right=1, top=.92, bottom=.12, wspace=.04)
    save(fig, "fig_masks.png")


def statics():
    s = "S9_cartesian"
    o, u, t = common("U", "original", s), common("U", "bloch", s), common("T", "bloch", s)
    fig, axes = plt.subplots(3, 5, figsize=(6.9, 4.7))
    for r, p in enumerate(("sagittal", "coronal", "axial")):
        for c, (v, k) in enumerate(((o, "mag"), (u, "mag"), (t, "mag"), (u - o, .2), (t - o, .2))):
            im = show(axes[r, c], sl(v, p), k)
            if c == 0:
                mag = im
        axes[r, 0].set_ylabel(p.capitalize(), fontsize=9)
    for ax, h in zip(axes[0], ("Original", "Bloch, Config U", "Bloch, Config T", "U − Original", "T − Original")):
        ax.set_title(h, fontsize=9)
    fig.subplots_adjust(left=.03, right=1, top=.95, bottom=.11, wspace=.04, hspace=.04)
    bar(fig, mag, [.13, .07, .36, .02], "Scaled intensity"), bar(fig, im, [.63, .07, .34, .02], "Scaled difference")
    save(fig, "fig_static.png")


def grid_header(axes):
    for ax, (s, samp, mot) in zip(axes[0], SCEN):
        ax.set_title(f"{s}\n{samp}\n{mot}", fontsize=6.6, linespacing=1.15)


def grid():
    fig, axes = plt.subplots(3, 8, figsize=(6.9, 3.35))
    for c, (s, *_x) in enumerate(SCEN):
        for r, (t, p) in enumerate((("U", "original"), ("U", "bloch"), ("T", "bloch"))):
            im = show(axes[r, c], sl(common(t, p, s), "sagittal"), "mag")
    grid_header(axes)
    for ax, h in zip(axes[:, 0], ("Original", "Bloch U", "Bloch T")):
        ax.set_ylabel(h, fontsize=8)
    fig.subplots_adjust(left=.03, right=1, top=.84, bottom=.12, wspace=.03, hspace=.03)
    bar(fig, im, [.33, .08, .36, .022], "Scaled intensity")
    save(fig, "fig_all_scenarios.png")


def motion_difference():
    fig, axes = plt.subplots(3, 8, figsize=(6.9, 3.35))
    for c, (s, *_x) in enumerate(SCEN):
        k = float(WITHIN["U"][("bloch", s)]["scale_s"])
        d = k * (vol("U", "bloch", s) - vol("U", "bloch", static_of(s)))
        for r, p in enumerate(("sagittal", "coronal", "axial")):
            im = show(axes[r, c], sl(d, p), .5)
            axes[r, 0].set_ylabel(p.capitalize(), fontsize=8)
    grid_header(axes)
    fig.subplots_adjust(left=.03, right=1, top=.84, bottom=.12, wspace=.03, hspace=.03)
    bar(fig, im, [.33, .08, .36, .022], "Scaled difference, motion − static")
    save(fig, "fig_motion_minus_static.png")


def detail():
    """Static, motion and difference for three contrasting Config U scenarios."""
    fig, axes = plt.subplots(3, 6, figsize=(6.9, 4.05))
    for r, s in enumerate(("S3", "S5", "S7")):
        k = float(WITHIN["U"][("bloch", s)]["scale_s"])
        m, st = k * vol("U", "bloch", s), k * vol("U", "bloch", static_of(s))
        for c, p in enumerate(("sagittal", "coronal")):
            mag = show(axes[r, 3 * c], sl(st, p), "mag")
            show(axes[r, 3 * c + 1], sl(m, p), "mag")
            im = show(axes[r, 3 * c + 2], sl(m - st, p), .5)
        samp, mot = {n: (a.replace("\n", ", "), b) for n, a, b in SCEN}[s]
        axes[r, 0].set_ylabel(f"{s}\n{samp}", fontsize=6.8)
    for ax, h in zip(axes[0], ("Sagittal, static", "Sagittal, motion", "Difference",
                               "Coronal, static", "Coronal, motion", "Difference")):
        ax.set_title(h, fontsize=8)
    fig.subplots_adjust(left=.06, right=1, top=.94, bottom=.11, wspace=.03, hspace=.04)
    bar(fig, mag, [.12, .07, .34, .02], "Scaled intensity")
    bar(fig, im, [.6, .07, .34, .02], "Scaled difference, motion − static")
    save(fig, "fig_detail.png")


def cross_difference():
    fig, axes = plt.subplots(2, 8, figsize=(6.9, 2.55))
    for c, (s, *_x) in enumerate(SCEN):
        o = common("U", "original", s)
        for r, t in enumerate("UT"):
            im = show(axes[r, c], sl(common(t, "bloch", s) - o, "sagittal"), .2)
    grid_header(axes)
    for ax, h in zip(axes[:, 0], ("U − Original", "T − Original")):
        ax.set_ylabel(h, fontsize=8)
    fig.subplots_adjust(left=.03, right=1, top=.79, bottom=.16, wspace=.03, hspace=.03)
    bar(fig, im, [.33, .11, .36, .028], "Scaled difference, Bloch − Original")
    save(fig, "fig_bloch_minus_original.png")


def severity_chart():
    fig, ax = plt.subplots(figsize=(6.7, 2.9))
    x, w = np.arange(8), .27
    series = (("Original", C["original"], "U", "original"), ("Bloch, Config U", C["U"], "U", "bloch"),
              ("Bloch, Config T", C["T"], "T", "bloch"))
    for i, (name, col, t, p) in enumerate(series):
        v = [float(WITHIN[t][(p, s)]["nrmse_mask"]) for s, *_ in SCEN]
        ax.bar(x + (i - 1) * w, v, w * .93, color=col, label=name)
        for a, b in zip(x + (i - 1) * w, v):
            ax.text(a, b + .008, f"{b:.2f}", ha="center", fontsize=6.6)
    ax.set_xticks(x, [f"{s}\n{a}\n{m}" for s, a, m in SCEN], fontsize=7)
    ax.set_ylim(0, .63), ax.set_ylabel("NRMSE against own static image")
    ax.grid(axis="y", color="#e6e6e6", lw=.7), ax.set_axisbelow(True), ax.tick_params(length=0)
    ax.legend(ncol=3, frameon=False, loc="upper center", fontsize=8, bbox_to_anchor=(.5, 1.12))
    save(fig, "fig_severity.png")


def agreement_chart():
    fig, ax = plt.subplots(figsize=(6.7, 2.9))
    x = np.arange(8)
    for t, mk, dx in (("U", "o", -.12), ("T", "s", .12)):
        v = [float(CROSS[t][s]["ssim_mask"]) for s, *_ in SCEN]
        f = [float(CROSS[t][static_of(s)]["ssim_mask"]) for s, *_ in SCEN]
        for a, b, g in zip(x + dx, v, f):
            ax.plot([a, a], [b, g], color=C[t], lw=1, alpha=.45)
            ax.plot([a - .1, a + .1], [g, g], color=C[t], lw=2)
            y = b + .006 if abs(b - g) < .004 else b    # keep the label off the floor bar
            ax.text(a + (-.09 if t == "U" else .09), y, f"{b:.3f}", fontsize=6.8, va="center",
                    ha="right" if t == "U" else "left")
        ax.plot(x + dx, v, mk, color=C[t], ms=6, label=f"Config {t}, motion")
        ax.plot([], [], color=C[t], lw=2, label=f"Config {t}, static floor")
    ax.axhline(.85, color=C["grey"], lw=1, ls="--")
    ax.text(7.62, .8525, "0.85 (provisional, Config U only)", fontsize=7, color="#444444", ha="right")
    ax.set_xlim(-.6, 7.65), ax.set_ylim(.84, 1.01)
    ax.set_xticks(x, [f"{s}\n{a}\n{m}" for s, a, m in SCEN], fontsize=7)
    ax.set_ylabel("SSIM, Bloch vs Original"), ax.grid(axis="y", color="#e6e6e6", lw=.7)
    ax.set_axisbelow(True), ax.tick_params(length=0)
    ax.legend(ncol=4, frameon=False, loc="upper center", fontsize=8, bbox_to_anchor=(.5, 1.13))
    save(fig, "fig_agreement.png")


COPIES = {  # existing project figures, copied unchanged
    "phantom/outputs/phantom_config_U_vs_T.png": "copy_phantom_U_vs_T.png",
    "Bloch/outputs/sequence_schematic.png": "copy_sequence_schematic.png",
    "Bloch/outputs/validation.png": "copy_mrzero_validation.png",
    "Output/presentation/motion_profiles_64_10deg_x.png": "copy_motion_profiles.png",
    "Output/presentation/kspace_difference_U_64.png": "copy_kspace_difference.png",
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (workflow, masks, statics, grid, motion_difference, detail, cross_difference, severity_chart,
              agreement_chart):
        f()
        print(f.__name__)
    for src, dst in COPIES.items():
        shutil.copyfile(ROOT / src, OUT / dst)
