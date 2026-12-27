"""Result tables of the proposal, read from the saved 64^3 files -> tables.json.

    python proposal_final/source/make_tables.py

Every value comes from a CSV of recon/results/runs or Output/validation. The one
exception is the Config T row of the analytic comparison: no saved table holds it, so it
is computed here from the saved static images, and the same calculation is checked
against the saved Config U table first.
"""
import csv
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "recon/results/runs"
S = [f"S{i}" for i in range(1, 9)]
STATICS = [("S9_cartesian", "S9 Cartesian"), ("S9_sos_smooth", "S9 SoS smooth"),
           ("S9_sos_nonsmooth", "S9 SoS non-smooth")]


def read(path):
    with open(path, encoding="utf8") as f:
        return list(csv.DictReader(f))


def f(v, d=3):
    return f"{float(v):.{d}f}"


def analytic(t, name):
    d = np.load(ROOT / f"Output/acquisition/{name}_{t}_64.npz")
    pd, t1, t2, t2d = (d[k].astype(float) for k in ("PD", "T1", "T2", "T2dash"))
    m, a, e = pd > 0, np.radians(15), np.zeros(pd.shape)
    e1 = np.exp(-8e-3 / t1[m])
    e[m] = pd[m] * np.sin(a) * (1 - e1) / (1 - np.cos(a) * e1) * np.exp(-2e-3 / t2[m] - 2e-3 / t2d[m])
    img = np.abs(np.load(RUNS / f"C_files_{t}_n64_10deg_x/images/bloch_{name}.npz")["image"]) / 64 ** 1.5
    head = ndimage.binary_fill_holes(m)
    return (np.linalg.norm(img - e) / np.linalg.norm(e),
            np.linalg.norm((img - e)[head]) / np.linalg.norm(e[head]))


within = {t: {(r["pipeline"], r["scenario"]): r for r in read(RUNS / f"C_files_{t}_n64_10deg_x/within.csv")} for t in "UT"}
cross = {t: {r["scenario"]: r for r in read(RUNS / f"C_files_{t}_n64_10deg_x/cross.csv")} for t in "UT"}
faithful = {r["scenario"]: r for r in read(RUNS / "F_original_n64_10deg_x_F100/within.csv")}
saved = {(r["scenario"]): r for r in read(ROOT / "Output/validation/static_bloch.csv") if r["n"] == "64"}
out = {}

rows = []
for name, label in STATICS:
    u, t = analytic("U", name), analytic("T", name)
    assert abs(u[0] - float(saved[name]["nrmse_fov"])) < 1e-4 and abs(u[1] - float(saved[name]["nrmse_head"])) < 1e-4
    u = (float(saved[name]["nrmse_fov"]), float(saved[name]["nrmse_head"]))
    rows.append([label] + [f"{100 * v:.2f}%" for v in (*u, *t)])
out["analytic"] = dict(widths=[2626, 1600, 1600, 1600, 1600], header=[
    "Static scan", "U, whole field", "U, head", "T, whole field", "T, head"], rows=rows,
    caption="NRMSE of static 64³ Bloch images against the analytical spoiled gradient-echo image. "
            "Config T values were computed from the saved images for this document.")

out["cross"] = dict(widths=[2226, 1700, 1700, 1700, 1700], header=[
    "Scan", "NRMSE, Config U", "SSIM, Config U", "NRMSE, Config T", "SSIM, Config T"],
    rows=[[lab] + [f(cross[t][k][m]) for t in "UT" for m in ("nrmse_mask", "ssim_mask")]
          for k, lab in STATICS + [(s, s) for s in S]],
    caption="Cross-pipeline agreement: Bloch against Original images inside the evaluation mask (Protocol C, 64³).")

groups = (("U", "original"), ("U", "bloch"), ("T", "bloch"))
out["severity"] = dict(widths=[1016] + [890] * 9, small=True, header=[
    "Scenario", *[f"{a} {b}" for a in ("NRMSE mask,", "NRMSE field,", "SSIM,") for b in ("Orig.", "U", "T")]],
    rows=[[s] + [f(within[t][(p, s)][m]) for m in ("nrmse_mask", "nrmse_fov", "ssim_mask") for t, p in groups]
          for s in S],
    caption="Artifact severity: each motion image against the static image of its own pipeline "
            "(Protocol C, 64³). Orig.: Original; U and T: Bloch Config U and T. Mask: evaluation mask; "
            "field: whole field of view. SSIM is averaged in the evaluation mask.")

rows = []
sc3 = {t: read(RUNS / f"C_files_{t}_n64_10deg_x/sc3.csv") for t in "UT"}
for u, t in zip(sc3["U"], sc3["T"]):
    assert (u["trajectory"], u["motion"]) == (t["trajectory"], t["motion"])
    assert u["agree"] == t["agree"] == "True"
    pair = lambda r, k: f"{f(r[k + '_nrmse_smooth'], 4)} / {f(r[k + '_nrmse_nonsmooth'], 4)}"  # noqa: E731
    traj = "Cartesian" if u["trajectory"] == "cartesian" else "Stack-of-Stars"
    rows.append([f"{traj}, {u['motion']}", pair(u, "original"), pair(u, "candidate"), pair(t, "candidate"),
                 u["original_worse"].capitalize(), "Yes"])
out["sc3"] = dict(widths=[2026, 1550, 1550, 1550, 1350, 1000], header=[
    "Pair", "Original", "Bloch Config U", "Bloch Config T", "Worse ordering", "All agree"], rows=rows,
    caption="SC3: masked NRMSE for smooth / non-smooth ordering (Protocol C, 64³). The criterion "
            "compares the Original with Bloch Config U; Config T is exploratory.")

rows = []
for s in S:
    a, b = float(faithful[s]["nrmse_mask"]), float(within["U"][("original", s)]["nrmse_mask"])
    rows.append([s, f(a, 4), f(b, 4), "0.0000" if abs(b - a) < 5e-5 else f"{b - a:+.4f}".replace("-", "−"),
                 f(faithful[s]["ssim_mask"]), f(within["U"][("original", s)]["ssim_mask"])])
out["protocolfc"] = dict(widths=[1526, 1500, 1500, 1500, 1500, 1500], header=[
    "Scenario", "NRMSE, F", "NRMSE, C", "C − F", "SSIM, F", "SSIM, C"], rows=rows,
    caption="Artifact severity of the Original data under Protocol F and Protocol C at 64³ (evaluation mask).")

path = Path(__file__).with_name("tables.json")
path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
print(path.name, {k: len(v["rows"]) for k, v in out.items()})
