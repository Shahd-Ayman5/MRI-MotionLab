"""End-to-end run at small sizes (n = 16, 32): every scenario, both protocols.

Data, per size:
  original  the authors' Fourier model in Person 4's layout (baseline.original_scenario):
            Person 4's acquire() + Person 3's motion package lay out the scenario,
            reference_signal fills in the authors' data
  mock      Person 4's acquire() with Person 4's FourierBloch on the authors' phantom:
            exact Fourier signal of moving voxels, NO Bloch physics. It stands in for
            Bloch data to exercise the Protocol C chain; it is not a Bloch result.
  legacy    Person 2's real Bloch static Cartesian files (Bloch/outputs/static_*_ideal.npz),
            not Person 4 acquisitions: static calibration only.

Reconstructions:
  Protocol F  original, authors' recon_image, every sample
  Protocol C  original and mock (and legacy), project functions, valid samples only

Writes recon/results/e2e_small_n/ (CSV tables, images with metadata, figures,
run_info.json). Refuses to overwrite unless --overwrite.

    python -m recon.studies.end_to_end_small_n
"""
import argparse
import json
import shutil
import time
from pathlib import Path

from kspace import SCENARIOS, acquire
from kspace.tests.mocks import FourierBloch
from recon import baseline, evaluate, io, masks, normalize, protocols, visualize

SIZES, FRAMES, THETA, AXIS = (16, 32), 8, 10.0, "x"   # the small-N validation values (as V5)
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "recon" / "results" / "e2e_small_n"
LEGACY = {16: ["static_U_16_ideal.npz"], 32: ["static_U_32_ideal.npz", "static_T_32_ideal.npz"]}
MOTIONS = [k for k in SCENARIOS if not k.startswith("S9")]
STATICS = [k for k in SCENARIOS if k.startswith("S9")]


def reconstruct(n, log):
    pd = baseline.authors_pd(n)
    acq = {"original": {}, "mock": {}}
    rec = {"F": {}, "C_original": {}, "C_mock": {}}
    for name in SCENARIOS:
        t = time.time()
        original = baseline.original_scenario(name, n, FRAMES, THETA, AXIS)
        mock = io.from_dict(acquire(SCENARIOS[name], FourierBloch(pd), n=n, tissue="U",
                                    theta=THETA, rot_axis=AXIS, frames=FRAMES),
                            "mock", source="kspace.acquire(FourierBloch) in memory")
        protocols.check_pair(mock, original)                 # identical sampling and poses
        acq["original"][name], acq["mock"][name] = original, mock
        rec["F"][name] = protocols.run_faithful(original)
        rec["C_mock"][name], rec["C_original"][name] = protocols.run_fair_pair(mock, original)
        log(f"n={n} {name}: {time.time() - t:.1f} s")
    mask = masks.evaluation_mask(pd, [a.poses for a in acq["original"].values()])
    return pd, acq, rec, mask, masks.head(pd)


def tables(n, rec, mask, head):
    within, cross = [], []
    for key in ("F", "C_original", "C_mock"):
        for name in MOTIONS:
            ref = evaluate.STATIC_OF[(SCENARIOS[name].trajectory, SCENARIOS[name].ordering)]
            within.append(evaluate.within(rec[key][name], rec[key][ref], mask, head))
    for name in MOTIONS + STATICS:
        ref = name if name in STATICS else \
            evaluate.STATIC_OF[(SCENARIOS[name].trajectory, SCENARIOS[name].ordering)]
        cross.append(evaluate.cross(rec["C_mock"][name], rec["C_original"][name],
                                    rec["C_mock"][ref], rec["C_original"][ref], mask, head))
    pick = lambda p, pipe: [r for r in within if r["protocol"] == p and r["pipeline"] == pipe]  # noqa: E731
    sc3_rows, sc3 = evaluate.sc3_table(pick("C", "original"), pick("C", "mock"))
    sc4 = evaluate.sc4_table(cross)

    # Protocol consistency (not SC3): does Protocol C rank smooth vs non-smooth like F?
    f_rank, c_rank = evaluate.ranking(pick("F", "original")), evaluate.ranking(pick("C", "original"))
    consistency = [dict(protocol="F vs C (consistency check, Original only)", n=n,
                        trajectory=t, motion=m,
                        F_nrmse_smooth=f_rank[t, m]["nrmse_smooth"],
                        F_nrmse_nonsmooth=f_rank[t, m]["nrmse_nonsmooth"],
                        F_worse=f_rank[t, m]["worse"],
                        C_nrmse_smooth=c_rank[t, m]["nrmse_smooth"],
                        C_nrmse_nonsmooth=c_rank[t, m]["nrmse_nonsmooth"],
                        C_worse=c_rank[t, m]["worse"],
                        same_ranking=f_rank[t, m]["worse"] == c_rank[t, m]["worse"])
                   for (t, m) in f_rank]
    return within, cross, sc3_rows, [sc3], sc4, consistency


def legacy_rows(n, rec, mask, head):
    rows = []
    original = rec["C_original"]["S9_cartesian"]
    for name in LEGACY[n]:
        bloch = protocols.run_fair(io.load_legacy_static(ROOT / "Bloch" / "outputs" / name))
        row = evaluate.cross(bloch, original, bloch, original, mask, head)
        rows.append(dict(row, legacy_file=name))
    return rows


def figures(n, rec, cross, head, folder):
    paths = []
    for key, title in (("F", "Protocol F, Original"), ("C_original", "Protocol C, Original"),
                       ("C_mock", "Protocol C, mock (not Bloch)")):
        for name in MOTIONS:
            ref = evaluate.STATIC_OF[(SCENARIOS[name].trajectory, SCENARIOS[name].ordering)]
            static, motion = rec[key][ref].magnitude(), rec[key][name].magnitude()
            s = normalize.static_scale(static, head)
            paths.append(visualize.compare(
                {f"{ref} (static)": s * static, f"{name} (motion)": s * motion},
                folder / f"n{n}_{key}_{name}.png", reference=f"{ref} (static)", vmax=1.2,
                title=f"{name}, n={n}: {title}"))
    for row in cross:
        name = row["scenario"]
        if name in STATICS:
            continue
        s, alpha = row["scale_s_original"], row["alpha_static"]
        paths.append(visualize.compare(
            {"Original (C)": s * rec["C_original"][name].magnitude(),
             "mock (C), alpha-scaled": s * alpha * rec["C_mock"][name].magnitude()},
            folder / f"n{n}_cross_{name}.png", reference="Original (C)", vmax=1.2,
            title=f"{name}, n={n}: Protocol C, mock (not Bloch) vs Original"))
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if OUT.exists():
        if not args.overwrite:
            parser.error(f"{OUT} exists; use --overwrite to replace it")
        shutil.rmtree(OUT)
    (OUT / "figures").mkdir(parents=True)
    (OUT / "images").mkdir()
    start, lines = time.time(), []

    def log(text):
        print(text, flush=True)
        lines.append(text)

    collected = {k: [] for k in ("within", "cross", "sc3", "sc3_summary", "sc4",
                                 "ranking_F_vs_C", "legacy_static")}
    for n in SIZES:
        pd, acq, rec, mask, head = reconstruct(n, log)
        parts = tables(n, rec, mask, head)
        for key, rows in zip(("within", "cross", "sc3", "sc3_summary", "sc4", "ranking_F_vs_C"),
                             parts):
            collected[key] += rows
        collected["legacy_static"] += legacy_rows(n, rec, mask, head)
        for key, recs in rec.items():
            for name, r in recs.items():
                io.save_reconstruction(OUT / "images" / f"n{n}_{key}_{name}.npz", r.image, r.meta)
        figures(n, rec, parts[1], head, OUT / "figures")
        log(f"n={n} done, {time.time() - start:.0f} s")

    for key, rows in collected.items():
        io.write_rows(OUT / f"{key}.csv", rows)
    info = dict(sizes=SIZES, frames=FRAMES, theta=THETA, rot_axis=AXIS,
                environment=io.environment(), seconds=round(time.time() - start),
                notes=["mock = Person 4 FourierBloch through kspace.acquire: no Bloch physics",
                       "legacy = Person 2 static Cartesian Bloch files, not Person 4 acquisitions",
                       "SC3/SC4 rows are flagged criterion_applies=False: not Bloch, not 64^3",
                       "no 64^3 experiment was run"],
                log=lines)
    (OUT / "run_info.json").write_text(json.dumps(info, indent=1))
    log(f"saved {OUT}")


if __name__ == "__main__":
    main()
