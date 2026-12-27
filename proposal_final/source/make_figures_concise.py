"""Extra figures of the concise proposal, following the team presentation (read only).

    python proposal_final/source/make_figures_concise.py
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from make_figures import (C, FancyArrowPatch, FancyBboxPatch, ROOT, ndimage, np, plt, save, sl)  # noqa: E402


def acq(s, t="U"):
    return np.load(ROOT / f"Output/acquisition/{s}_{t}_64_10deg_x.npz")


def phantom_maps():
    a = acq("S1", "T")
    fig, axes = plt.subplots(1, 5, figsize=(6.9, 1.85))
    items = [("PD, sagittal", "PD", "sagittal", "gray", 1), ("PD, coronal", "PD", "coronal", "gray", 1),
             ("PD, axial", "PD", "axial", "gray", 1), ("T1, Config T (ms)", "T1", "axial", "viridis", 1820),
             ("T2, Config T (ms)", "T2", "axial", "magma", 100)]
    for ax, (h, k, p, cm, vm) in zip(axes, items):
        im = ax.imshow(sl(np.where(a["PD"] > 0, a[k], 0) * (1 if k == "PD" else 1000), p), origin="lower", cmap=cm, vmin=0, vmax=vm, interpolation="nearest")
        ax.set_xticks([]), ax.set_yticks([]), ax.set_title(h, fontsize=8)
        cb = fig.colorbar(im, ax=ax, orientation="horizontal", pad=.04, fraction=.06)
        cb.set_ticks([0, vm / 2, vm]), cb.ax.tick_params(labelsize=6.5), cb.outline.set_linewidth(.4)
    fig.subplots_adjust(left=0, right=1, top=.9, bottom=.08, wspace=.2)
    save(fig, "fig_phantom_maps.png")


def acquisition_order():
    """Readout order and head angle at each k-space position, from the saved acquisition files."""
    fig, axes = plt.subplots(3, 4, figsize=(6.7, 5.4), gridspec_kw=dict(hspace=.42, wspace=.3))
    cols = [("Cartesian, smooth", "S1", "S2"), ("Cartesian, non-smooth", "S3", "S4"),
            ("SoS, smooth", "S5", "S6"), ("SoS, non-smooth", "S7", "S8")]
    for c, (h, inst, drift) in enumerate(cols):
        for r, s in enumerate((inst, inst, drift)):
            a, ax = acq(s), axes[r, c]
            xyz, n = a["coords"].astype(float), len(a["frame"])
            ang = np.abs(a["poses"]).max(1) * np.sign(a["poses"].sum(1))
            val = np.arange(n) / (n - 1) * 100 if r == 0 else ang
            assert np.isclose(np.abs(ang).max(), 10)
            kw = dict(cmap="viridis", vmin=0, vmax=100) if r == 0 else dict(cmap="RdBu_r", vmin=-10, vmax=10)
            if c < 2:
                m = np.full((64, 64), np.nan)
                ky, kz = np.rint(xyz[:, 0, 1]).astype(int) + 32, np.rint(xyz[:, 0, 2]).astype(int) + 32
                m[kz, ky] = val
                assert not np.isnan(m).any()
                im = ax.imshow(m, origin="lower", extent=(-32, 32, -32, 32), interpolation="nearest", **kw)
                ax.set_xlabel("ky", fontsize=7, labelpad=0), ax.set_ylabel("kz", fontsize=7, labelpad=-6)
            else:
                k = np.abs(xyz[:, 0, 2]) < .5
                assert k.sum() == 200
                q, v = xyz[k], a["valid"][k]
                mix = np.random.default_rng(0).permutation(v.sum())   # so no spoke is always drawn on top
                im = ax.scatter(q[..., 0][v][mix], q[..., 1][v][mix], c=np.broadcast_to(val[k][:, None], v.shape)[v][mix], s=.35, lw=0, **kw)
                ax.set_xlim(-32, 32), ax.set_ylim(-32, 32), ax.set_aspect("equal")
                ax.set_xlabel("kx", fontsize=7, labelpad=0), ax.set_ylabel("ky", fontsize=7, labelpad=-6)
            ax.set_xticks([-32, 0, 32]), ax.set_yticks([-32, 0, 32]), ax.tick_params(labelsize=6, length=2, pad=1)
            ax.set_title(h if r == 0 else s, fontsize=8, pad=3)
    for r, (lab, vm) in enumerate((("Readout order (% of scan)", (0, 100)), ("Head angle (°), instantaneous", (-10, 10)),
                                   ("Head angle (°), drift", (-10, 10)))):
        im = axes[r, 0].images[0]
        cb = fig.colorbar(im, ax=axes[r, :], fraction=.02, pad=.015)
        cb.set_label(lab, fontsize=7), cb.ax.tick_params(labelsize=6.5), cb.outline.set_linewidth(.4)
    save(fig, "fig_acquisition_order.png")


def _box(ax, x, y, w, h, text, col, fill="white", fs=7.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1", fc=fill, ec=col, lw=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.2, color="#222222")


def _arrow(ax, a, b):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8, lw=.9, color="#555555"))


def _chain(ax, y, h, steps, col, x0=0, x1=100, gap=2.6):
    w = (x1 - x0 - gap * (len(steps) - 1)) / len(steps)
    for i, s in enumerate(steps):
        x = x0 + i * (w + gap)
        _box(ax, x, y, w, h, s, col)
        if i:
            _arrow(ax, (x - gap, y + h / 2), (x + .2, y + h / 2))
    return w


def motion_application():
    """Schematic on a coarse 16 x 16 slice with an exaggerated 20 degree rotation."""
    pd = sl(acq("S1")["PD"], "axial").astype(float)
    small = pd[8:56, 8:56].reshape(16, 3, 16, 3).mean((1, 3))
    small = np.minimum(small / .5, 1)
    fig = plt.figure(figsize=(6.9, 2.55))
    th = np.radians(20)
    R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    c = np.array([7.5, 7.5])
    rot = ndimage.affine_transform(small, R.T, offset=c - R.T @ c, order=3)
    for k, y in enumerate((.52, 0)):
        ax = fig.add_axes([0, y, .17, .46])
        ax.set_xlim(-3.5, 18.5), ax.set_ylim(-3.5, 18.5), ax.set_aspect("equal"), ax.axis("off")
        for i in range(16):
            for j in range(16):
                val = np.clip(rot[i, j] if k == 0 else small[i, j], 0, 1)
                if k == 1 and val < .02:
                    continue
                p = np.array([i, j], float)
                ang = 0
                if k == 1:
                    p, ang = R @ (p - c) + c, -20
                t = plt.matplotlib.transforms.Affine2D().rotate_deg_around(p[1], p[0], ang) + ax.transData
                ax.add_patch(plt.Rectangle((p[1] - .5, p[0] - .5), 1, 1, fc=str(1 - val), ec="#b9c4de", lw=.35, transform=t))
    ax = fig.add_axes([.185, 0, .815, 1])
    ax.set_xlim(0, 100), ax.set_ylim(0, 50), ax.axis("off")
    for y, h, steps, col, note in (
            (29, "Original", ["PD image", "Rotate the image\n(interpolation)", "FFT / NUFFT", "Keep the samples\nof this frame", "k-space"], C["original"], "values change, grid stays"),
            (3, "Bloch", ["PD, T1, T2\nvoxels", "Rotate the voxel\npositions", "Simulate the signal\nreadout by readout", "k-space"], C["U"], "values stay, voxels move")):
        ax.text(0, y + 15.5, h, weight="bold", fontsize=9), ax.text(14, y + 15.5, note, fontsize=8, color="#555555")
        _chain(ax, y, 12, steps, col)
    save(fig, "fig_motion_application.png")


def reconstruction_flow():
    fig, ax = plt.subplots(figsize=(6.9, 3.0))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, 100), ax.set_ylim(0, 62), ax.axis("off")
    teal, g = "#1f7f86", "#8c8c8c"
    for y, h in ((57.5, "Cartesian: direct, one 3D inverse Fourier transform"),
                 (36.5, "Stack-of-Stars: iterative, NUFFT and least squares in each kz partition"),
                 (15.5, "Evaluation: same preparation for all images")):
        ax.text(0, y, h, weight="bold", fontsize=8.4)
    _chain(ax, 43, 12, ["Cartesian\nk-space", "Place on\n3D grid", "ifftshift", "3D IFFT", "fftshift", "3D image"], C["U"])
    _chain(ax, 22, 12, ["SoS\nk-space", "Separate kz\npartitions", "2D radial\ncoordinates", "2D NUFFT\noperator",
                        "Regularized\nleast squares", "Combine\npartitions", "1D IFFT\nalong kz", "3D image"], teal, gap=2)
    _chain(ax, 1, 12, ["Reconstructed\nimages", "One evaluation mask\n(head in all poses\n+ 1 voxel)", "Intensity scale from\nthe static images,\nreused for motion",
                       "NRMSE and SSIM", "SC3: ordering\nSC4: similarity"], g)
    save(fig, "fig_reconstruction_flow.png")


if __name__ == "__main__":
    phantom_maps(), acquisition_order(), motion_application(), reconstruction_flow()
