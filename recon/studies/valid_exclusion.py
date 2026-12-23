"""V5: how much does leaving out the invalid Stack-of-Stars samples change the image?

Original (authors' Fourier) data only, small sizes. For every scenario:
  F = authors' recon_image, every sample            (Protocol F, faithful)
  C = recon.sos.reconstruct_sos, valid samples only (Protocol C, fair comparison)
and reports C vs F, plus each protocol's own artifact level (motion vs its static).

    python -m recon.studies.valid_exclusion            # writes recon/results/v5_valid_exclusion_small_n.csv
"""
import csv
from pathlib import Path

import numpy as np
from scipy.ndimage import affine_transform

from kspace.tests import reference
from kspace.trajectory import stack_of_stars
from motion import drift, instantaneous, pose_to_matrix, readouts_per_frame, static
from phantom import core_size, paper_pd
from recon import layout, masks, metrics, normalize, sos
from recon.reference import authors

SIZES, FRAMES, THETA, AXIS = (16, 32), 8, 10, "x"   # small-N validation values only
ORDERINGS = {"smooth": "Smooth", "non-smooth": "Non-Smooth"}
OUT = Path(__file__).resolve().parents[1] / "results" / "v5_valid_exclusion_small_n.csv"


def profiles():
    return {"static": static(FRAMES), "instantaneous": instantaneous(THETA, AXIS, F=FRAMES),
            "drift": drift(THETA, AXIS, F=FRAMES)}


def images(n, ordering, profile):
    volume = paper_pd(core_size(n), n)                                    # (z, y, x)
    moving = np.array([affine_transform(volume, pose_to_matrix(p, volume.shape))
                       for p in profile.poses])
    kdata = reference.generate_kspace(moving, "sos", ordering == "smooth")
    t = stack_of_stars(n, ordering, readouts_per_frame("sos", n, FRAMES) * FRAMES)
    f = layout.image_from_authors(authors.recon_image(kdata, "Hybrid", ORDERINGS[ordering]))
    c = sos.reconstruct_sos(layout.from_authors_sos(kdata), t.coords, n, t.valid, order=t.order)
    return np.abs(f), np.abs(c), float(1 - t.valid.mean())


def main():
    rows, settings = [], sos.settings()
    for n in SIZES:
        pd = paper_pd(core_size(n), n).transpose(2, 1, 0)                 # (x, y, z)
        all_profiles = profiles()
        mask = masks.evaluation_mask(pd, [p.poses for p in all_profiles.values()], margin=1)
        head = masks.head(pd)
        for ordering in ORDERINGS:
            results = {m: images(n, ordering, p) for m, p in all_profiles.items()}
            f_static, c_static, _ = results["static"]
            s = normalize.static_scale(f_static, head)                    # one scale for F and C
            for motion, (f, c, dropped) in results.items():
                row = dict(n=n, ordering=ordering, motion=motion, theta=THETA, axis=AXIS,
                           frames=FRAMES, invalid_fraction=round(dropped, 4),
                           nrmse_C_vs_F_mask=metrics.nrmse(c, f, mask),
                           nrmse_C_vs_F_fov=metrics.nrmse(c, f),
                           ssim_C_vs_F_mask=metrics.ssim(s * c, s * f, mask),
                           nrmse_F_vs_PD_mask=metrics.nrmse(f, pd, mask),
                           nrmse_C_vs_PD_mask=metrics.nrmse(c, pd, mask))
                if motion != "static":                                    # artifact level per protocol
                    row["artifact_nrmse_F"] = metrics.nrmse(f, f_static, mask)
                    row["artifact_nrmse_C"] = metrics.nrmse(c, c_static, mask)
                rows.append({**row, **settings})
                print({k: (round(v, 5) if isinstance(v, float) else v) for k, v in row.items()},
                      flush=True)
    OUT.parent.mkdir(exist_ok=True)
    fields = sorted({k for r in rows for k in r}, key=lambda k: list(rows[-1]).index(k)
                    if k in rows[-1] else 99)
    with open(OUT, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print("saved", OUT)


if __name__ == "__main__":
    main()
