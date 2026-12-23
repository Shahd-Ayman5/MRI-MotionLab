"""Within-pipeline and cross-pipeline evaluation, and the SC3 / SC4 tables.

Decisions (approved earlier; not changed here):
* Mask: head + motion envelope + 1-voxel margin (masks.evaluation_mask), one per motion
  magnitude and axis, shared by every scenario, both pipelines and the static image.
  Whole-FOV NRMSE is reported as a secondary metric.
* Within one pipeline: s = 1 / P99(|static|) inside the head, applied to both images.
  Each motion image is compared with the static image of its own trajectory and ordering.
* Across pipelines: alpha = sum(B O) / sum(B^2) inside the mask, fitted once on the
  static pair and applied to every scenario; then the Original static's s for both.
  The per-scenario alpha is recorded as a diagnostic only.
* SSIM: data_range 1 after scaling by s; motion images are not clipped.

Protocols are never mixed: every function checks the protocol labels of its inputs,
and every row carries the protocol, the pipeline(s), the reconstruction parameters and
the software versions of the reconstructions it was computed from.

SC3 and SC4 are defined for Bloch vs Original at 64^3 (proposal section 6). Rows from
other sizes or from mock data are computed the same way but flagged
criterion_applies=False.
"""
import numpy as np

from . import io, metrics, normalize
from .protocols import PROTOCOL_C

STATIC_OF = {("cartesian", "smooth"): "S9_cartesian", ("cartesian", "non-smooth"): "S9_cartesian",
             ("sos", "smooth"): "S9_sos_smooth", ("sos", "non-smooth"): "S9_sos_nonsmooth"}
SC4_SSIM = 0.85          # provisional threshold, proposal section 6
CRITERION_N = 64         # the pilot size the criteria are defined at
TRAJECTORIES, MOTIONS = ("cartesian", "sos"), ("instantaneous", "drift")


def _check_static(motion, static):
    expected = STATIC_OF[(motion.meta["trajectory"], motion.meta["ordering"])]
    if static.meta["motion"] != io.STATIC or static.scenario != expected:
        raise ValueError(f"{motion.scenario} must be compared with {expected}, "
                         f"not {static.scenario}")
    if static.meta["n"] != motion.meta["n"]:
        raise ValueError("different matrix sizes")


def _same_protocol(*recons):
    protocols = {r.protocol for r in recons}
    if len(protocols) != 1:
        raise ValueError(f"cannot mix protocols {sorted(protocols)}")
    return protocols.pop()


def within(motion, static, mask, head):
    """Artifact severity: a motion image against its own pipeline's static image."""
    protocol = _same_protocol(motion, static)
    if motion.pipeline != static.pipeline:
        raise ValueError(f"within-pipeline needs one pipeline, got {motion.pipeline} "
                         f"and {static.pipeline}")
    _check_static(motion, static)
    m, r = motion.magnitude(), static.magnitude()
    s = normalize.static_scale(r, head)
    return {**motion.meta, "protocol": protocol, "comparison": "within",
            "reference": static.scenario,
            "nrmse_mask": metrics.nrmse(m, r, mask), "nrmse_fov": metrics.nrmse(m, r),
            "ssim_mask": metrics.ssim(s * m, s * r, mask, data_range=1.0),
            "scale_s": s, "mask_voxels": int(mask.sum())}


def cross(candidate, original, candidate_static, original_static, mask, head):
    """Cross-pipeline agreement (Protocol C only): Bloch (or mock) vs Original."""
    protocol = _same_protocol(candidate, original, candidate_static, original_static)
    if protocol != PROTOCOL_C:
        raise ValueError("the cross-pipeline comparison is defined for Protocol C only")
    if original.pipeline != "original" or original_static.pipeline != "original":
        raise ValueError("the reference images must be Original")
    if candidate.pipeline == "original" or candidate_static.pipeline != candidate.pipeline:
        raise ValueError("the candidate images must come from one non-Original pipeline")
    if candidate.scenario != original.scenario:
        raise ValueError(f"scenarios differ: {candidate.scenario} vs {original.scenario}")
    if candidate_static.scenario != original_static.scenario:
        raise ValueError("static scenarios differ")
    _check_static(candidate, candidate_static)
    b, o = candidate.magnitude(), original.magnitude()
    alpha = normalize.ls_scale(candidate_static.magnitude(), original_static.magnitude(), mask)
    s = normalize.static_scale(original_static.magnitude(), head)
    row = {**candidate.meta, "protocol": protocol, "comparison": "cross",
           "candidate_pipeline": candidate.pipeline, "reference_pipeline": "original",
           "original_source": original.meta.get("source"),
           "nrmse_mask": metrics.nrmse(alpha * b, o, mask),
           "nrmse_fov": metrics.nrmse(alpha * b, o),
           "ssim_mask": metrics.ssim(s * alpha * b, s * o, mask, data_range=1.0),
           "alpha_static": alpha,
           "alpha_scenario_diagnostic": normalize.ls_scale(b, o, mask),
           "scale_s_original": s, "mask_voxels": int(mask.sum())}
    row.pop("pipeline", None)       # replaced by candidate_pipeline / reference_pipeline
    return row


def _applies(pipeline, n):
    return pipeline == "bloch" and int(n) == CRITERION_N


def ranking(rows):
    """Smooth vs non-smooth artifact severity per (trajectory, motion), one pipeline.

    rows: within() rows of one protocol and one pipeline. 'worse' is the ordering with
    the higher masked NRMSE; 'tie' if they are exactly equal.
    """
    keys = {(r["protocol"], r["pipeline"], r["n"]) for r in rows}
    if len(keys) != 1:
        raise ValueError(f"ranking needs rows of one protocol, pipeline and size, got {sorted(keys)}")
    table = {}
    for t in TRAJECTORIES:
        for m in MOTIONS:
            found = {r["ordering"]: float(r["nrmse_mask"]) for r in rows
                     if r["trajectory"] == t and r["motion"] == m}
            if set(found) != {"smooth", "non-smooth"}:
                continue
            a, b = found["smooth"], found["non-smooth"]
            table[(t, m)] = dict(nrmse_smooth=a, nrmse_nonsmooth=b,
                                 worse="smooth" if a > b else "non-smooth" if b > a else "tie")
    return table


def sc3_table(original_rows, candidate_rows):
    """SC3: the smooth vs non-smooth ordering of artifact NRMSE agrees in both pipelines.

    Both inputs are within() rows of Protocol C. Returns (rows, summary).
    """
    for rows in (original_rows, candidate_rows):
        if any(r["protocol"] != PROTOCOL_C for r in rows):
            raise ValueError("SC3 uses Protocol C rows only")
    orig, cand = ranking(original_rows), ranking(candidate_rows)
    pipeline = candidate_rows[0]["pipeline"]
    if original_rows[0]["pipeline"] != "original" or pipeline == "original":
        raise ValueError("need Original rows first, then Bloch (or mock) rows")
    n = candidate_rows[0]["n"]
    out = []
    for key in orig.keys() & cand.keys():
        o, c = orig[key], cand[key]
        agree = None if "tie" in (o["worse"], c["worse"]) else o["worse"] == c["worse"]
        out.append(dict(protocol=PROTOCOL_C, trajectory=key[0], motion=key[1], n=n,
                        candidate_pipeline=pipeline,
                        original_nrmse_smooth=o["nrmse_smooth"],
                        original_nrmse_nonsmooth=o["nrmse_nonsmooth"], original_worse=o["worse"],
                        candidate_nrmse_smooth=c["nrmse_smooth"],
                        candidate_nrmse_nonsmooth=c["nrmse_nonsmooth"], candidate_worse=c["worse"],
                        agree=agree))
    out.sort(key=lambda r: (TRAJECTORIES.index(r["trajectory"]), MOTIONS.index(r["motion"])))
    agreed = sum(r["agree"] is True for r in out)
    summary = dict(protocol=PROTOCOL_C, candidate_pipeline=pipeline, n=n, pairs_compared=len(out),
                   pairs_agreeing=agreed, criterion_applies=_applies(pipeline, n),
                   sc3_met=(agreed == 4 and len(out) == 4) if _applies(pipeline, n) else None)
    return out, summary


def sc4_table(cross_rows):
    """SC4: cross-pipeline SSIM (Config U) >= 0.85 and not substantially below the static floor.

    "Substantially lower" has no number in the proposal, so the gap to the floor is
    reported and that half of the criterion is left for the team to judge.
    """
    if any(r["protocol"] != PROTOCOL_C for r in cross_rows):
        raise ValueError("SC4 uses Protocol C rows only")
    out = []
    for r in cross_rows:
        if r["motion"] == io.STATIC:
            continue
        static = STATIC_OF[(r["trajectory"], r["ordering"])]
        floor = next((float(f["ssim_mask"]) for f in cross_rows
                      if f["scenario"] == static and f["tissue"] == r["tissue"]), None)
        tissue_u = r["tissue"] == "U"
        applies = _applies(r["candidate_pipeline"], r["n"]) and tissue_u
        ssim = float(r["ssim_mask"])
        out.append(dict(protocol=PROTOCOL_C, scenario=r["scenario"], trajectory=r["trajectory"],
                        ordering=r["ordering"], motion=r["motion"], tissue=r["tissue"], n=r["n"],
                        candidate_pipeline=r["candidate_pipeline"], ssim=ssim,
                        static_floor_ssim=floor,
                        ssim_minus_floor=None if floor is None else ssim - floor,
                        ssim_at_least_085=ssim >= SC4_SSIM if tissue_u else None,
                        not_substantially_lower="undefined threshold: team to judge",
                        role="SC4" if tissue_u else "exploratory (Config T)",
                        criterion_applies=applies))
    return out
