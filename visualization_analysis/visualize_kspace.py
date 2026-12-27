"""Extra k-space figures from the saved acquisitions. Reads .npz files, simulates nothing.

    python visualization_analysis/visualize_kspace.py              # Config U, 64^3
    python visualization_analysis/visualize_kspace.py --tissue T   # Config T, 64^3

Needs only NumPy and Matplotlib; no project code is imported. Input files are opened
read-only, and everything is written to visualization_analysis/figures/.

Slices (coordinates in units of 1/FOV)
  Cartesian       kx = 0 plane of the saved `kspace` array, axes (kx, ky, kz), centre n//2.
  Stack-of-Stars  kz = 0 partition of the saved `signal`, at its saved `coords`.

Stack-of-Stars files hold no gridded k-space, and none is made here. Each measured sample
is drawn as one polar cell around its own (kx, ky); values are never averaged or
interpolated. Samples with valid=False (outside the |kx|, |ky| <= n/2 square) are left out.
"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm, Normalize, SymLogNorm

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "Output" / "acquisition"
OUT = HERE / "figures"

TITLES = {
    "S9_cartesian": "S9: static reference\n(smooth order)",
    "S1": "S1: smooth\ninstantaneous", "S2": "S2: smooth\ndrift",
    "S3": "S3: non-smooth\ninstantaneous", "S4": "S4: non-smooth\ndrift",
    "S9_sos_smooth": "S9: static reference\nsmooth", "S5": "S5: smooth\ninstantaneous",
    "S6": "S6: smooth\ndrift", "S9_sos_nonsmooth": "S9: static reference\nnon-smooth",
    "S7": "S7: non-smooth\ninstantaneous", "S8": "S8: non-smooth\ndrift",
}
REFERENCE = {**{s: "S9_cartesian" for s in ("S1", "S2", "S3", "S4")},
             "S5": "S9_sos_smooth", "S6": "S9_sos_smooth",
             "S7": "S9_sos_nonsmooth", "S8": "S9_sos_nonsmooth"}
CARTESIAN = ["S9_cartesian", "S1", "S2", "S3", "S4"]
SOS = ["S9_sos_smooth", "S5", "S6", "S9_sos_nonsmooth", "S7", "S8"]

# One fixed scale per quantity, shared by every scenario and both trajectories.
# Signal units are the simulator's; the largest |S| in Config U is about 438.
PEAK = 440
LOG = dict(cmap="gray", norm=LogNorm(1e-2, PEAK))
LINEAR = dict(cmap="gray", norm=Normalize(0, PEAK))
PHASE = dict(cmap="twilight", norm=Normalize(-np.pi, np.pi))
SIGNED = dict(cmap="RdBu_r", norm=Normalize(-PEAK, PEAK))
SIGNED_LOG = dict(cmap="RdBu_r", norm=SymLogNorm(linthresh=0.1, vmin=-PEAK, vmax=PEAK))
PI_TICKS = ([-np.pi, -np.pi / 2, 0, np.pi / 2, np.pi], ["−π", "−π/2", "0", "π/2", "π"])
SIGNED_TICKS = ([-100, -1, 0, 1, 100], ["−100", "−1", "0", "1", "100"])

plt.rcParams.update({"font.size": 10, "axes.titlesize": 10.5, "axes.titlelocation": "left",
                     "axes.edgecolor": "#999999", "axes.linewidth": 0.6, "savefig.dpi": 170})


def load(name, tissue, n):
    """The central slice, the full measured samples, and what is needed to place them."""
    motion = "" if name.startswith("S9") else "_10deg_x"
    path = DATA / f"{name}_{tissue}_{n}{motion}.npz"
    with np.load(path) as f:                       # np.load never writes
        signal, coords, valid, order = f["signal"], f["coords"], f["valid"], f["order"]
        kind = f["trajectory"].item()
        kspace = f["kspace"] if "kspace" in f.files else None
    assert np.iscomplexobj(signal) and np.isfinite(signal).all()
    if kind == "cartesian":
        # Check the axis convention of the saved grid against the saved raw readouts.
        i = np.rint(coords).astype(int) + n // 2
        assert np.array_equal(kspace[i[..., 0], i[..., 1], i[..., 2]], signal)
        edges = np.arange(n + 1) - n / 2 - 0.5
        ky, kz = np.meshgrid(edges, edges, indexing="ij")
        return dict(kind=kind, x=ky, y=kz, plane=kspace[n // 2], samples=kspace.ravel())

    assert kspace is None
    here = order[:, 1] == 0                        # the kz = 0 partition, one row per spoke
    s, c, ok = signal[here], coords[here], valid[here]
    assert np.all(c[..., 2] == 0)
    angle = np.arctan2(c[:, -1, 0], c[:, -1, 1])   # from the ky axis, as in the trajectory
    radius = np.linspace(-1, 1, s.shape[1]) * np.hypot(c[0, -1, 0], c[0, -1, 1])
    assert np.allclose(radius * np.sin(angle)[:, None], c[..., 0], atol=1e-3)
    assert np.allclose(radius * np.cos(angle)[:, None], c[..., 1], atol=1e-3)
    by_angle = np.argsort(angle)                   # drawing order only
    a = angle[by_angle]
    # Cell borders lie halfway to the neighbouring spoke / sample (spokes repeat after pi).
    a = np.concatenate([[a[-1] - np.pi], a, [a[0] + np.pi]])
    a = (a[1:] + a[:-1]) / 2
    step = radius[1] - radius[0]
    r = np.append(radius - step / 2, radius[-1] + step / 2)
    return dict(kind=kind, x=r * np.sin(a)[:, None], y=r * np.cos(a)[:, None],
                plane=np.ma.array(s, mask=~ok)[by_angle], samples=signal[valid],
                where=(coords, valid))


def draw(ax, d, values, n, title, **style):
    shown = ax.pcolormesh(d["x"], d["y"], values, rasterized=True, linewidth=0,
                          antialiased=False, **style)
    lo, hi = (-n / 2 - 0.5, n / 2 - 0.5) if d["kind"] == "cartesian" else (-n / 2, n / 2)
    ax.set(xlim=(lo, hi), ylim=(lo, hi), aspect="equal", title=title,
           xticks=[-n // 2, 0, n // 2 - 1], yticks=[-n // 2, 0, n // 2 - 1])
    x, y = ("ky", "kz") if d["kind"] == "cartesian" else ("kx", "ky")
    ax.set_xlabel(x, labelpad=2)
    ax.set_ylabel(y, labelpad=0)
    ax.tick_params(length=2, labelsize=8)
    return shown


def bar(fig, shown, axes, label, ticks=None):
    cb = fig.colorbar(shown, ax=axes, shrink=0.85, aspect=22, pad=0.015)
    cb.set_label(label)
    if ticks:
        cb.set_ticks(ticks[0], labels=ticks[1])
        cb.minorticks_off()


def finish(fig, name, heading, note):
    fig.suptitle(heading, x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.supxlabel(note, x=0.01, ha="left", fontsize=9, color="#444444")
    fig.savefig(OUT / name)
    plt.close(fig)
    print("wrote", name)


def where(d):
    return ("Cartesian, kx = 0 plane" if d["kind"] == "cartesian"
            else "Stack-of-Stars, kz = 0 partition")


PLACED = {"cartesian": "Each pixel is one saved grid sample.",
          "sos": "Each cell is one measured sample at its own (kx, ky); no gridding."}


def single_figures(d, n, tag, label):
    """A, B, C for one static reference."""
    k, kind, note = d["plane"], d["kind"], PLACED[d["kind"]]

    fig, ax = plt.subplots(1, 2, figsize=(11, 5.2), layout="constrained")
    bar(fig, draw(ax[0], d, np.abs(k), n, "Linear magnitude", **LINEAR), ax[0], "|S|")
    bar(fig, draw(ax[1], d, np.abs(k), n, "Log magnitude", **LOG), ax[1], "|S| (log scale)")
    finish(fig, f"A_linear_vs_log_{kind}_{tag}.png",
           f"The same samples on a linear and a log scale\n{where(d)}, {label}", note)

    fig, ax = plt.subplots(figsize=(6.6, 5.8), layout="constrained")
    bar(fig, draw(ax, d, np.angle(k), n, "np.angle(S)", **PHASE), ax, "phase (rad)", PI_TICKS)
    finish(fig, f"B_phase_{kind}_{tag}.png", f"Phase\n{where(d)}\n{label}",
           note + "\nCyclic colours: −π and +π are the same phase.")

    fig, ax = plt.subplots(2, 2, figsize=(11, 10), layout="constrained")
    for col, (part, name) in enumerate(((np.real, "Real"), (np.imag, "Imaginary"))):
        a = draw(ax[0, col], d, part(k), n, f"{name}, linear scale", **SIGNED)
        b = draw(ax[1, col], d, part(k), n, f"{name}, signed log scale", **SIGNED_LOG)
    bar(fig, a, ax[0], "signal, linear")
    bar(fig, b, ax[1], "signal, signed log (linear within ±0.1)", SIGNED_TICKS)
    finish(fig, f"C_real_imag_{kind}_{tag}.png",
           f"Real and imaginary parts\n{where(d)}, {label}",
           note + " Red is positive, blue is negative, white is zero.")


def row_of(fig, axes, data, names, n, value, label, ticks=None, **style):
    """One row, one colour scale. value(plane, reference plane) -> array."""
    for ax, name in zip(axes, names):
        ref = data[REFERENCE.get(name, name)]["plane"]
        shown = draw(ax, data[name], value(data[name]["plane"], ref), n, TITLES[name], **style)
    bar(fig, shown, axes, label, ticks)


def change_row(fig, axes, data, names, n, value, label, ticks=None, **style):
    """As row_of, but a static reference has no change to show, so its panel stays empty."""
    for ax, name in zip(axes, names):
        if name in REFERENCE:
            ref = data[REFERENCE[name]]["plane"]
            shown = draw(ax, data[name], value(data[name]["plane"], ref), n,
                         f"{name} vs S9", **style)
        else:
            ax.axis("off")
    bar(fig, shown, axes, label, ticks)


def motion_figures(data, names, n, tag, label):
    """D: every scenario next to its own S9 reference, on common scales."""
    d = data[names[0]]
    kind, note = d["kind"], PLACED[d["kind"]]
    size = dict(figsize=(3 * len(names) + 1.6, 7.6), layout="constrained")
    same = " Every panel in a row uses the same colour scale."

    fig, ax = plt.subplots(2, len(names), **size)
    row_of(fig, ax[0], data, names, n, lambda k, r: np.abs(k), "|S| (log scale)", **LOG)
    change_row(fig, ax[1], data, names, n, lambda k, r: np.abs(k - r),
               "|S − S9| (log scale)", cmap="Blues", norm=LOG["norm"])
    finish(fig, f"D1_motion_magnitude_{kind}_{tag}.png",
           f"Magnitude, and size of the complex change from S9\n{where(d)}, {label}", note + same)

    fig, ax = plt.subplots(2, len(names), **size)
    row_of(fig, ax[0], data, names, n, lambda k, r: np.angle(k), "phase (rad)", PI_TICKS, **PHASE)
    change_row(fig, ax[1], data, names, n, lambda k, r: np.angle(k * np.conj(r)),
               "phase change (rad)", PI_TICKS, **PHASE)
    finish(fig, f"D2_motion_phase_{kind}_{tag}.png",
           f"Phase, and phase change from S9\n{where(d)}, {label}",
           note + same + " Phase change = np.angle(S · conj(S9)).")

    fig, ax = plt.subplots(2, len(names), **size)
    for row, part, name in ((0, np.real, "real part"), (1, np.imag, "imaginary part")):
        row_of(fig, ax[row], data, names, n, lambda k, r: part(k),
               f"{name}\n(signed log, linear within ±0.1)", SIGNED_TICKS, **SIGNED_LOG)
    finish(fig, f"D3_motion_real_imag_{kind}_{tag}.png",
           f"Real part (top) and imaginary part (bottom)\n{where(d)}, {label}",
           note + same + " Red is positive, blue is negative.")


def write_numbers(data, tag):
    """Relative change from S9, over the drawn slice and over all measured samples."""
    def change(k, r):
        return np.linalg.norm(k - r) / np.linalg.norm(r)

    def magnitude_change(k, r):
        return np.linalg.norm(np.abs(k) - np.abs(r)) / np.linalg.norm(r)

    rows = []
    for name, ref in REFERENCE.items():
        flat = lambda s: np.ma.compressed(data[s]["plane"]).astype(np.complex128)
        full = lambda s: data[s]["samples"].astype(np.complex128)
        rows.append(dict(
            scenario=name, reference=ref,
            slice_complex_change=round(change(flat(name), flat(ref)), 4),
            slice_magnitude_only_change=round(magnitude_change(flat(name), flat(ref)), 4),
            full_3d_complex_change=round(change(full(name), full(ref)), 4),
            full_3d_magnitude_only_change=round(magnitude_change(full(name), full(ref)), 4)))
    with open(OUT / f"change_from_S9_{tag}.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(*row.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tissue", choices=("U", "T"), default="U")
    parser.add_argument("--n", type=int, default=64)
    args = parser.parse_args()
    n, tag = args.n, f"{args.tissue}_{args.n}"
    label = f"Config {args.tissue}, {n}³"
    OUT.mkdir(exist_ok=True)

    data = {name: load(name, args.tissue, n) for name in CARTESIAN + SOS}
    for name, ref in REFERENCE.items():            # S - S9 must compare equal positions
        if "where" in data[name]:
            assert all(np.array_equal(a, b)
                       for a, b in zip(data[name]["where"], data[ref]["where"]))
    for name, d in data.items():
        m = np.abs(np.ma.compressed(d["plane"]))
        assert m.max() <= PEAK, f"{name} exceeds the colour scale"
        print(f"{name:17s} slice |S| min {m.min():.2g}, median {np.median(m):.2g}, "
              f"max {m.max():.1f}, below log scale {np.mean(m < 1e-2):.2%}")

    single_figures(data["S9_cartesian"], n, tag, f"S9 static, {label}")
    single_figures(data["S9_sos_smooth"], n, tag, f"S9 static, smooth order, {label}")
    motion_figures(data, CARTESIAN, n, tag, label)
    motion_figures(data, SOS, n, tag, label)
    write_numbers(data, tag)


if __name__ == "__main__":
    main()
