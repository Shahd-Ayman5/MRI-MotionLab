"""Presentation versions of the saved 64^3 results. Reads only; nothing is simulated or reconstructed.

    python presentation_assets/make_figures.py        (needs NumPy and matplotlib)

Writes the PNGs and plotted_values.csv next to this file. See README.md.
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

OUT = Path(__file__).resolve().parent
RUN = OUT.parent / "recon" / "results" / "runs" / "C_files_U_n64_10deg_x"

BLOCH, ORIGINAL = "#257de0", "#f47230"          # pipelines
CART, SOS, STATIC = "#00b894", "#6a4ce2", "#8c8c8c"   # trajectories; grey = no motion
INK, INK2, GRID, AXIS = "#191919", "#595959", "#e7e7e7", "#c2c2c2"
GOOD, WARN = "#0aac23", "#fbb315"
GREY_MAX, DIFF_WITHIN, DIFF_CROSS = 0.6, 0.5, 0.2     # display ranges, the same in every figure
SETUP = "64³, Config U, ±10° rotation about x, 100 motion frames, Protocol C."

plt.rcParams.update({"font.family": ["Segoe UI", "Segoe UI Symbol", "DejaVu Sans"], "font.size": 15,
                     "text.color": INK, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.linewidth": 1})


def table(name):
    with open(RUN / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


WITHIN = {(r["pipeline"], r["scenario"]): r for r in table("within")}
CROSS = {r["scenario"]: r for r in table("cross")}
SC3, SC4 = table("sc3"), {r["scenario"]: r for r in table("sc4")}
MOTION = [f"S{i}" for i in range(1, 9)]
STATICS = ["S9_cartesian", "S9_sos_smooth", "S9_sos_nonsmooth"]
NAME = {"cartesian": "Cartesian", "sos": "Stack-of-Stars"}
SHORT = {"cartesian": "Cartesian", "sos": "SoS"}
PLOTTED = []


def record(figure, source, row, column, plotted, label=""):
    PLOTTED.append(dict(figure=figure, source=source, row=row, column=column,
                        plotted_value=repr(float(plotted)), printed_label=label))


def page(title, subtitle, caption):
    fig = plt.figure(figsize=(13.333, 7.5), facecolor="white")
    fig.text(0.04, 0.945, title, fontsize=27, fontweight="bold", va="center")
    fig.text(0.04, 0.888, subtitle, fontsize=16.5, color=INK2, va="center")
    fig.text(0.04, 0.022, caption, fontsize=12.5, color=INK2, va="bottom", linespacing=1.35)
    return fig


def save(fig, name):
    fig.canvas.draw()                                 # no text may leave the page
    for t in fig.findobj(matplotlib.text.Text):
        if t.get_text().strip() and t.get_visible():
            b = t.get_window_extent()
            if b.x0 < 0 or b.y0 < 0 or b.x1 > fig.bbox.x1 or b.y1 > fig.bbox.y1:
                raise RuntimeError(f"{name}: text outside the page: {t.get_text()!r}")
    fig.savefig(OUT / name, dpi=240, facecolor="white")
    plt.close(fig)
    print(name)


def clean(ax, grid):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis=grid, color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def describe(r):
    return f"{SHORT[r['trajectory']]}, {r['ordering']}, {r['motion']}"


# ---------------------------------------------------------------- charts

def rows_layout():
    y = {k: 11.6 - i for i, k in enumerate(MOTION)}
    y.update({k: 2.4 - i for i, k in enumerate(STATICS)})
    return y


def chart_a():
    name = "chart_A_bloch_vs_original_nrmse_ssim.png"
    fig = page("Bloch and Original match without motion, and stay close with it",
               "Difference between the Bloch and Original images of the same scenario",
               "0.3% NRMSE means the typical error is about 3 parts in 1,000 of the image signal. The differences under motion "
               "mainly reflect how each pipeline\nmoves the phantom, not spin physics. "
               f"{SETUP} Metrics inside the evaluation mask. Source: cross.csv.")
    y = rows_layout()
    left, right = fig.add_axes([0.335, 0.185, 0.30, 0.625]), fig.add_axes([0.68, 0.185, 0.28, 0.625])
    for k, pos in y.items():
        r = CROSS[k]
        color = STATIC if k in STATICS else CART if r["trajectory"] == "cartesian" else SOS
        bar = left.barh(pos, 100 * float(r["nrmse_mask"]), height=0.56, color=color)[0]
        text = f"{bar.get_width():.2f}%" if k in STATICS else f"{bar.get_width():.1f}%"
        left.text(bar.get_width() + 0.2, pos, text, va="center", fontsize=15)
        record(name, "cross.csv", k, "nrmse_mask", bar.get_width() / 100, text)
        dot, = right.plot(float(r["ssim_mask"]), pos, "o", ms=12, color=color, mec="white", mew=1.5)
        text = f"{dot.get_xdata()[0]:.3f}"
        right.text(dot.get_xdata()[0] - 0.005, pos, text, va="center", ha="right", fontsize=15)
        record(name, "cross.csv", k, "ssim_mask", dot.get_xdata()[0], text)
        label = (f"{SHORT[r['trajectory']]}" + ("" if r["trajectory"] == "cartesian" else f", {r['ordering']}")
                 if k in STATICS else f"{k}   {describe(r)}")
        left.text(-0.25, pos, label, va="center", ha="right", fontsize=14.5)
    for ax, title in ((left, "NRMSE (lower is better)"), (right, "SSIM (higher is better)")):
        clean(ax, "x")
        ax.set_ylim(-0.2, 13.3)
        ax.set_yticks([])
        ax.axhspan(-0.2, 3.65, color="#f5f5f5", zorder=-5)
        ax.set_title(title, fontsize=17, fontweight="bold", loc="left", pad=8)
    left.set_xlim(0, 16)
    left.set_xticks([0, 5, 10, 15], ["0%", "5%", "10%", "15%"])
    right.set_xlim(0.85, 1.005)
    right.set_xticks([0.85, 0.90, 0.95, 1.00], ["0.85", "0.90", "0.95", "1.00"])
    right.set_xlabel("axis starts at 0.85", fontsize=13)
    left.text(-0.25, 12.6, "WITH MOTION", ha="right", va="center", fontsize=14, fontweight="bold", color=INK2)
    left.text(-0.25, 3.2, "NO MOTION (static reference)", ha="right", va="center", fontsize=14,
              fontweight="bold", color=INK2)
    fig.legend(handles=[Patch(color=CART, label="Cartesian, motion"), Patch(color=SOS, label="SoS, motion"),
                        Patch(color=STATIC, label="Static")], loc="upper right", bbox_to_anchor=(0.965, 0.915),
               ncols=3, frameon=False, fontsize=14, handlelength=1, columnspacing=1.4)
    save(fig, name)


def chart_b():
    name = "chart_B_cartesian_vs_sos_nrmse.png"
    fig = page("No overall winner: the better trajectory depends on ordering",
               "Motion artifact severity: NRMSE of each motion image against its own static image (lower is better)",
               "“Ordering” is the order in which k-space is sampled. Not an equal-scan-time comparison: SoS uses 12,800 readouts, "
               f"Cartesian 4,096.\n{SETUP} NRMSE inside the evaluation mask. Source: within.csv.")
    pairs = [("S1", "S5"), ("S2", "S6"), ("S3", "S7"), ("S4", "S8")]
    x = [0, 1.12, 2.42, 3.54]
    for i, (pipe, title) in enumerate((("bloch", "Bloch"), ("original", "Original"))):
        ax = fig.add_axes([0.075 + 0.465 * i, 0.265, 0.425, 0.475])
        clean(ax, "y")
        for xx, pair in zip(x, pairs):
            values = [float(WITHIN[pipe, k]["nrmse_mask"]) for k in pair]
            for side, k, v, color in zip((-1, 1), pair, values, (CART, SOS)):
                bar = ax.bar(xx + side * 0.235, v, width=0.42, color=color)[0]
                text = f"{bar.get_height():.3f}"
                best = v == min(values)
                ax.text(xx + side * 0.235, v + 0.01, text, ha="center", va="bottom", fontsize=13.5,
                        fontweight="bold" if best else "normal")
                record(name, "within.csv", f"{pipe}/{k}", "nrmse_mask", bar.get_height(), text)
            ax.text(xx, -0.025, WITHIN[pipe, pair[0]]["motion"], ha="center", va="top", fontsize=14)
        for centre, order, winner in ((0.56, "Smooth ordering", "Cartesian lower"),
                                      (2.98, "Non-smooth ordering", "SoS lower")):
            ax.text(centre, -0.078, order, ha="center", va="top", fontsize=15.5, fontweight="bold")
            ax.text(centre, -0.128, winner, ha="center", va="top", fontsize=15, color=INK2)
        ax.axvline(1.77, color=AXIS, lw=1)
        ax.set_xlim(-0.55, 4.1)
        ax.set_ylim(0, 0.62)
        ax.set_yticks([0, 0.2, 0.4, 0.6])
        ax.set_xticks([])
        ax.set_title(f"{title} pipeline", fontsize=17, fontweight="bold", loc="left", pad=8)
    fig.legend(handles=[Patch(color=CART, label="Cartesian"), Patch(color=SOS, label="Stack-of-Stars (SoS)")],
               loc="upper left", bbox_to_anchor=(0.034, 0.868), ncols=2, frameon=False, fontsize=15, handlelength=1)
    fig.text(0.96, 0.843, "Bold value = lower error in the pair", ha="right", va="center", fontsize=14, color=INK2)
    save(fig, name)


def chart_c():
    name = "chart_C_sc3_ordering_agreement.png"
    fig = page("SC3 met: both pipelines agree on the worse ordering in 4 of 4 pairs",
               "Artifact NRMSE for smooth and non-smooth ordering. Same slope direction = agreement.",
               "The Cartesian drift ranking depends on the metric: SSIM and whole-image NRMSE rate non-smooth as worse, "
               "in both pipelines. SC3 is defined on NRMSE;\nthe project uses the masked version. "
               f"{SETUP} Axis does not start at zero. Source: sc3.csv.")
    for i, r in enumerate(SC3):
        ax = fig.add_axes([0.075 + 0.2265 * i, 0.325, 0.2, 0.44])
        clean(ax, "y")
        row = f"{r['trajectory']}/{r['motion']}"
        gaps = {}
        for prefix, color, up in (("candidate", BLOCH, 1), ("original", ORIGINAL, -1)):
            columns = [f"{prefix}_nrmse_smooth", f"{prefix}_nrmse_nonsmooth"]
            line, = ax.plot([0, 1], [float(r[c]) for c in columns], "-o", color=color, lw=3, ms=11,
                            mec="white", mew=1.5, solid_capstyle="round", zorder=3 + up)
            v = line.get_ydata()
            gaps[prefix] = abs(v[1] - v[0])
            for xx, value, column in zip((0, 1), v, columns):
                text = f"{value:.3f}"
                ax.text(xx + (0.13 if xx else -0.13), value + up * 0.0095, text, ha="left" if xx else "right",
                        va="center", fontsize=14)
                record(name, "sc3.csv", row, column, value, text)
        ax.set_xlim(-0.72, 1.72)
        ax.set_ylim(0.25, 0.6)
        ax.set_yticks([0.3, 0.4, 0.5, 0.6])
        if i:
            ax.tick_params(labelleft=False)
        else:
            ax.set_ylabel("NRMSE vs own static image", fontsize=14)
        ax.set_xticks([0, 1], ["Smooth", "Non-smooth"], fontsize=14.5, color=INK)
        ax.set_title(f"{NAME[r['trajectory']]}\n{r['motion']}", fontsize=16, fontweight="bold", pad=8)
        assert r["agree"] == "True" and r["original_worse"] == r["candidate_worse"]
        near = gaps["candidate"] < 0.01 and gaps["original"] < 0.01
        mid = 0.075 + 0.2265 * i + 0.1
        fig.text(mid, 0.235, "✓ Agree" + (", but nearly tied" if near else ""), ha="center", va="center", fontsize=15.5,
                 fontweight="bold", bbox=dict(boxstyle="round,pad=0.4", fc="#fff3d6" if near else "#e6f6e8",
                                              ec=WARN if near else GOOD, lw=1.5))
        fig.text(mid, 0.178, f"Both: {r['original_worse']} is worse", ha="center", va="center", fontsize=14)
        fig.text(mid, 0.14, f"Gap: Bloch {gaps['candidate']:.3f}, Original {gaps['original']:.3f}", ha="center",
                 va="center", fontsize=13, color=INK2)
    fig.legend(handles=[Line2D([], [], color=c, marker="o", lw=3, ms=10, label=t)
                        for c, t in ((BLOCH, "Bloch"), (ORIGINAL, "Original"))],
               loc="upper right", bbox_to_anchor=(0.965, 0.915), ncols=2, frameon=False, fontsize=15)
    save(fig, name)


def chart_d():
    name = "chart_D_sc4_ssim_threshold.png"
    fig = page("SC4 is partly decided: all 8 scenarios pass 0.85, one condition is open",
               "SSIM between the Bloch and Original images of the same motion scenario",
               "Grey lines show the drop from each scenario’s static floor. Both SC4 conditions must hold. The 0.85 threshold is "
               f"provisional (project proposal).\n{SETUP} Axis starts at 0.80. Source: sc4.csv.")
    ax = fig.add_axes([0.325, 0.185, 0.35, 0.6])
    clean(ax, "x")
    for i, k in enumerate(MOTION):
        r, pos = SC4[k], 7 - i
        assert r["ssim_at_least_085"] == "True"
        color = CART if r["trajectory"] == "cartesian" else SOS
        gap, = ax.plot([float(r["ssim"]), float(r["static_floor_ssim"])], [pos, pos], color="#b8b8b8", lw=2.5, zorder=2)
        ax.plot(gap.get_xdata()[1], pos, "D", ms=9, color=STATIC, mec="white", mew=1.2, zorder=3)
        dot, = ax.plot(float(r["ssim"]), pos, "o", ms=13, color=color, mec="white", mew=1.5, zorder=4)
        text = f"{dot.get_xdata()[0]:.3f}"
        ax.text(dot.get_xdata()[0] - 0.007, pos, text, ha="right", va="center", fontsize=15)
        record(name, "sc4.csv", k, "ssim", dot.get_xdata()[0], text)
        record(name, "sc4.csv", k, "static_floor_ssim", gap.get_xdata()[1])
        ax.text(0.797, pos, f"{k}   {describe(r)}", ha="right", va="center", fontsize=14.5)
    ax.axvline(0.85, color=INK2, lw=2, ls=(0, (6, 4)), zorder=1)
    ax.text(0.85, 7.62, "Threshold 0.85", ha="center", va="bottom", fontsize=14)
    ax.text(1.0, 7.62, "Static floor 1.000", ha="center", va="bottom", fontsize=14)
    ax.set_xlim(0.80, 1.008)
    ax.set_ylim(-0.6, 7.6)
    ax.set_yticks([])
    ax.set_xticks([0.80, 0.85, 0.90, 0.95, 1.00], ["0.80", "0.85", "0.90", "0.95", "1.00"])
    for top, icon, edge, face, head, state, body in (
            (0.785, "✓", GOOD, "#e6f6e8", "Condition 1", "Passed, 8 of 8", "SSIM is at least 0.85"),
            (0.575, "?", WARN, "#fff3d6", "Condition 2", "Undecided", "“Not substantially lower than the\n"
             "static floor”: the team has not\nset a limit yet")):
        height = 0.17 if icon == "✓" else 0.235
        box = fig.add_axes([0.72, top - height, 0.245, height])
        box.set(xticks=[], yticks=[], facecolor=face)
        for s in box.spines.values():
            s.set(color=edge, linewidth=1.5)
        inch = height * 7.5
        box.text(0.06, 1 - 0.27 / inch, f"{icon}  {head}", transform=box.transAxes, fontsize=14.5, color=INK2, va="center")
        box.text(0.06, 1 - 0.6 / inch, state, transform=box.transAxes, fontsize=18, fontweight="bold", va="center")
        box.text(0.06, 1 - 0.83 / inch, body, transform=box.transAxes, fontsize=14, va="top", linespacing=1.25)
    fig.text(0.72, 0.30, "Overall: no SC4 verdict yet", fontsize=16.5, fontweight="bold", va="center")
    fig.legend(handles=[Line2D([], [], color=c, marker=m, ls="", ms=11, label=t) for c, m, t in (
        (CART, "o", "Cartesian"), (SOS, "o", "Stack-of-Stars"), (STATIC, "D", "Static floor"))],
        loc="upper left", bbox_to_anchor=(0.71, 0.275), frameon=False, fontsize=14, handletextpad=0.4)
    save(fig, name)


# ---------------------------------------------------------------- images

PLANES = ("Sagittal", "Coronal", "Axial")


def magnitude(pipeline, scenario, scale):
    with np.load(RUN / "images" / f"{pipeline}_{scenario}.npz") as f:
        return scale * np.abs(f["image"]).astype(np.float32)


def central(volume, plane):
    """The slices recon/visualize.py shows: voxel n/2 of each axis, origin at the lower left."""
    n = volume.shape[0] // 2
    return {"Sagittal": volume[n], "Coronal": volume[:, n], "Axial": volume[:, :, n]}[plane].T


def within_set(k):
    r = WITHIN["bloch", k]
    s = float(r["scale_s"])
    static, motion = magnitude("bloch", r["reference"], s), magnitude("bloch", k, s)
    return static, motion, motion - static


def cross_set(k):
    r = CROSS[k]
    s, alpha = float(r["scale_s_original"]), float(r["alpha_static"])
    o, b = magnitude("original", k, s), magnitude("bloch", k, s * alpha)
    return o, b, b - o


def panel(fig, x, y, size, volume, plane, diff=None):
    """One square panel; x, y, size in inches. Nearest-neighbour display: every voxel is a flat square."""
    ax = fig.add_axes([x / 13.333, y / 7.5, size / 13.333, size / 7.5])
    lo, hi, cmap = (0, GREY_MAX, "gray") if diff is None else (-diff, diff, "RdBu_r")
    shown = ax.imshow(central(volume, plane), origin="lower", cmap=cmap, vmin=lo, vmax=hi, interpolation="nearest")
    ax.set(xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set(color=AXIS, linewidth=1)
    return shown


def colourbar(fig, shown, x, y, width, label, diff=None):
    ax = fig.add_axes([x / 13.333, y / 7.5, width / 13.333, 0.14 / 7.5])
    ticks = [0, 0.2, 0.4, 0.6] if diff is None else [-diff, 0, diff]
    bar = fig.colorbar(shown, cax=ax, orientation="horizontal", extend="max" if diff is None else "both", ticks=ticks)
    bar.ax.tick_params(labelsize=12.5, length=0)
    bar.outline.set_edgecolor(AXIS)
    ax.set_title(label, fontsize=13, color=INK2, pad=4)


def text(fig, x, y, s, **kw):
    fig.text(x / 13.333, y / 7.5, s, **{"va": "center", "ha": "center", "fontsize": 16, **kw})


GREY_LABEL = "Image intensity (scaled)"


def key_view(name, title, subtitle, caption, volumes, heads, diff, diff_label):
    fig = page(title, subtitle, caption)
    size, xs = 3.95, (0.53, 4.69, 8.85)
    for x, v, head, d in zip(xs, volumes, heads, (None, None, diff)):
        shown = panel(fig, x, 1.78, size, v, "Sagittal", d)
        text(fig, x + size / 2, 5.99, head, fontsize=18, fontweight="bold")
        if d is None:
            grey = shown
    colourbar(fig, grey, 2.6, 1.17, 4, GREY_LABEL)
    colourbar(fig, shown, 9.3, 1.17, 3.05, diff_label, diff)
    save(fig, name)


def three_planes(name, title, subtitle, caption, volumes, heads, diff, diff_label):
    fig = page(title, subtitle, caption)
    size, xs, ys = 1.7, (3.1, 4.95, 6.8), (4.42, 2.64, 0.86)
    for y, v, head, d in zip(ys, volumes, heads, (None, None, diff)):
        for x, plane in zip(xs, PLANES):
            shown = panel(fig, x, y, size, v, plane, d)
            if y == ys[0]:
                text(fig, x + size / 2, y + size + 0.14, plane, fontsize=15)
        text(fig, 2.85, y + size / 2, head, fontsize=16, fontweight="bold", ha="right")
        if d is None:
            grey = shown
    colourbar(fig, grey, 9.3, 4.4, 3.2, GREY_LABEL)
    colourbar(fig, shown, 9.3, 1.6, 3.2, diff_label, diff)
    save(fig, name)


def ordering_figures():
    s5, s7 = within_set("S5"), within_set("S7")
    e5, e7 = (float(WITHIN["bloch", k]["nrmse_mask"]) for k in ("S5", "S7"))
    title = "Stack-of-Stars: non-smooth ordering reduces the motion error"
    subtitle = f"Bloch, same instantaneous motion, only the spoke ordering differs. NRMSE falls from {e5:.3f} to {e7:.3f}."
    caption = (f"Difference = motion − static of the same ordering. {SETUP}\nBoth halves use the same display ranges; "
               "values beyond them are clipped in the display only. Source: bloch_S5, bloch_S7, bloch_S9_sos_*.npz.")
    label = "Difference (scaled)"
    for k in ("S5", "S7"):
        for n in ("bloch_S5_vs_S7_ordering_key_view.png", "bloch_S5_vs_S7_ordering_three_planes.png"):
            record(n, "within.csv", f"bloch/{k}", "nrmse_mask", WITHIN["bloch", k]["nrmse_mask"],
                   f"{float(WITHIN['bloch', k]['nrmse_mask']):.3f}")

    fig = page(title, subtitle, caption)
    size, starts = 2.2, (1.55, 7.35)
    for x0, vols, head, e in zip(starts, (s5, s7), ("S5: smooth ordering", "S7: non-smooth ordering"), (e5, e7)):
        text(fig, x0 + size + 0.06, 6.27, f"{head}  (NRMSE {e:.3f})", fontsize=17.5, fontweight="bold")
        for j, (v, h, d) in enumerate(((vols[1], "With motion", None), (vols[2], "Difference from static", DIFF_WITHIN))):
            x = x0 + j * (size + 0.12)
            text(fig, x + size / 2, 5.98, h, fontsize=14.5, color=INK2)
            for y, plane in ((3.6, "Sagittal"), (1.3, "Coronal")):
                shown = panel(fig, x, y, size, v, plane, d)
                if x == starts[0]:
                    text(fig, x - 0.15, y + size / 2, plane, fontsize=15, ha="right")
            if d is None:
                grey = shown
    for x, s, lab, d in ((12.25, grey, GREY_LABEL, None), (12.25, shown, label, DIFF_WITHIN)):
        y = 3.75 if d is None else 1.45
        cax = fig.add_axes([x / 13.333, y / 7.5, 0.16 / 13.333, 1.9 / 7.5])
        bar = fig.colorbar(s, cax=cax, extend="max" if d is None else "both",
                           ticks=[0, 0.2, 0.4, 0.6] if d is None else [-d, 0, d])
        bar.ax.tick_params(labelsize=12.5, length=0)
        bar.outline.set_edgecolor(AXIS)
        bar.set_label("Intensity (scaled)" if d is None else label, fontsize=12.5)
    save(fig, "bloch_S5_vs_S7_ordering_key_view.png")

    fig = page(title, subtitle, caption)
    size = 1.62
    for x0, vols, head in zip((1.65, 7.0), (s5, s7), ("S5: smooth", "S7: non-smooth")):
        text(fig, x0 + 1.5 * size + 0.08, 6.32, head, fontsize=17, fontweight="bold")
        for j, plane in enumerate(PLANES):
            x = x0 + j * (size + 0.08)
            text(fig, x + size / 2, 6.03, plane, fontsize=14, color=INK2)
            for y, v, h, d in zip((4.24, 2.55, 0.86), vols, ("Static", "Motion", "Difference"),
                                  (None, None, DIFF_WITHIN)):
                shown = panel(fig, x, y, size, v, plane, d)
                if x == 1.65:
                    text(fig, 1.52, y + size / 2, h, fontsize=15, fontweight="bold", ha="right")
                if d is None:
                    grey = shown
    for s, lab, d, y, h in ((grey, "Intensity (scaled)", None, 2.75, 2.9), (shown, label, DIFF_WITHIN, 0.95, 1.45)):
        cax = fig.add_axes([12.3 / 13.333, y / 7.5, 0.16 / 13.333, h / 7.5])
        bar = fig.colorbar(s, cax=cax, extend="max" if d is None else "both",
                           ticks=[0, 0.2, 0.4, 0.6] if d is None else [-d, 0, d])
        bar.ax.tick_params(labelsize=12.5, length=0)
        bar.outline.set_edgecolor(AXIS)
        bar.set_label(lab, fontsize=12.5)
    save(fig, "bloch_S5_vs_S7_ordering_three_planes.png")


def image_figures():
    clip = "Values beyond the display range are clipped in the display only."
    r = WITHIN["bloch", "S3"]
    e, q = f"{float(r['nrmse_mask']):.3f}", f"{float(r['ssim_mask']):.3f}"
    names = ("bloch_S3_motion_artifact_key_view.png", "bloch_S3_motion_artifact_three_planes.png")
    a = ("Motion spreads noise-like artifacts across the image",
         f"Bloch, scenario S3: Cartesian, non-smooth ordering, instantaneous motion. NRMSE {e}, SSIM {q} against static.",
         f"{SETUP} {clip}\nCentral slices. Source: bloch_S9_cartesian.npz, bloch_S3.npz, within.csv.", within_set("S3"))
    for n, f, heads in zip(names, (key_view, three_planes),
                           (("Static reference", "With motion (S3)", "Difference (motion − static)"),
                            ("Static reference", "With motion (S3)", "Difference\n(motion − static)"))):
        record(n, "within.csv", "bloch/S3", "nrmse_mask", r["nrmse_mask"], e)
        record(n, "within.csv", "bloch/S3", "ssim_mask", r["ssim_mask"], q)
        f(n, *a, heads, DIFF_WITHIN, "Difference (scaled)")
    r = CROSS["S3"]
    e, q = f"{float(r['nrmse_mask']):.3f}", f"{float(r['ssim_mask']):.3f}"
    names = ("cross_S3_bloch_vs_original_key_view.png", "cross_S3_bloch_vs_original_three_planes.png")
    a = ("Bloch and Original show the same motion artifact",
         f"Scenario S3: Cartesian, non-smooth ordering, instantaneous motion. SSIM {q}, NRMSE {e} between pipelines.",
         f"{SETUP} The difference scale is 2.5× finer than in the motion − static figures.\n"
         "The remaining difference mainly reflects how each pipeline moves the phantom, not spin physics. "
         "Source: original_S3.npz, bloch_S3.npz, cross.csv.", cross_set("S3"))
    for n, f, heads in zip(names, (key_view, three_planes),
                           (("Original", "Bloch", "Difference (Bloch − Original)"),
                            ("Original", "Bloch", "Difference\n(Bloch − Original)"))):
        record(n, "cross.csv", "S3", "nrmse_mask", r["nrmse_mask"], e)
        record(n, "cross.csv", "S3", "ssim_mask", r["ssim_mask"], q)
        f(n, *a, heads, DIFF_CROSS, "Difference (scaled)")


if __name__ == "__main__":
    chart_a(), chart_b(), chart_c(), chart_d()
    image_figures()
    ordering_figures()
    with open(OUT / "plotted_values.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, PLOTTED[0])
        writer.writeheader()
        writer.writerows(PLOTTED)
