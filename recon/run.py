"""Command line for reconstruction and evaluation. A thin layer over the recon modules.

    # Protocol F: the authors' recon_image on Original data
    python -m recon.run --protocol F --source original --scenarios S5 S7 --n 16 --frames 8 --theta 10 --axis x

    # Protocol C on Original data only (within-pipeline metrics)
    python -m recon.run --protocol C --source original --scenarios all --n 16 --frames 8 --theta 10 --axis x

    # Protocol C, Bloch vs Original: Person 4's files (kspace.run output) + the matching Original
    python -m recon.run --protocol C --source files --acq Output/acquisition --tissue U --scenarios all --n 64 --theta 10 --axis x

    # Protocol C with Person 4's FourierBloch mock (no Bloch physics; for testing the chain)
    python -m recon.run --protocol C --source mock --scenarios S5 --n 16 --frames 8 --theta 10 --axis x

Sources
    original  baseline.original_scenario: the authors' Fourier model in Person 4's layout
    mock      Person 4's acquire() with FourierBloch on the authors' phantom, labelled "mock"
    files     Person 4's scenario files, labelled "bloch" (or "mock" with --file-pipeline mock,
              for tests); the matching Original data are made from each file's own sampling

The static reference of every motion scenario (evaluate.STATIC_OF) is added automatically.
The evaluation mask is the head plus the envelope of the instantaneous and drift profiles
for --theta/--axis/frames, plus a 1-voxel margin: the same mask whichever scenarios are
selected.

Output folder (default recon/results/runs/<name>/, never overwritten without --overwrite):
    within.csv          artifact severity, motion vs own static (per protocol and pipeline)
    cross.csv           Protocol C, candidate vs Original (sources mock/files only)
    sc3.csv, sc3_summary.csv, sc4.csv   flagged criterion_applies=False unless Bloch at 64^3
    images/*.npz        complex images with their metadata
    figures/*.png       three-plane comparisons
    run.json            arguments, versions, reconstruction parameters, normalisation,
                        metric definitions, data provenance

Metrics: nrmse_mask is the PRIMARY metric (head + motion envelope mask); nrmse_fov is
the SECONDARY metric (whole field of view); ssim_mask is SSIM inside the mask.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from kspace import SCENARIOS, acquire, select
from kspace.pipeline import file_name
from recon import baseline, evaluate, io, masks, protocols, sos, visualize

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "recon" / "results" / "runs"
SOURCES = ("original", "mock", "files")

METRICS = {
    "nrmse_mask": "PRIMARY. ||M(x - ref)|| / ||M ref|| on magnitudes, M = evaluation mask",
    "nrmse_fov": "SECONDARY. The same NRMSE over the whole field of view (no mask)",
    "ssim_mask": "Mean of the 3D SSIM map (Gaussian sigma 1.5) inside the mask, data_range 1 "
                 "after scaling by s",
}
NORMALIZATION = {
    "within": "s = 1 / P99(|static|) inside the head mask (normalize.static_scale, q=99), "
              "computed from the static image only and applied to both images; motion images "
              "are not clipped. NRMSE does not depend on s; SSIM and figures do.",
    "cross": "alpha = sum(B O) / sum(B^2) inside the evaluation mask (normalize.ls_scale), "
             "fitted once on the static pair and applied to every scenario; then the Original "
             "static's s for both. alpha_scenario_diagnostic is recorded, never applied.",
    "static_scale_quantile": 99.0,
}
MASK = ("head = binary_fill_holes(PD > 0); envelope of the head under every pose of the "
        "instantaneous and drift profiles (theta, axis, frames); 1-voxel dilation")


def parse(argv):
    parser = argparse.ArgumentParser(prog="python -m recon.run", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--protocol", choices=("F", "C"), required=True)
    parser.add_argument("--source", choices=SOURCES, default="original")
    parser.add_argument("--scenarios", nargs="+", required=True,
                        help="S1 ... S8, S9_cartesian, S9_sos_smooth, S9_sos_nonsmooth, S9 or all")
    parser.add_argument("--n", type=int, required=True, help="matrix size")
    parser.add_argument("--frames", type=int, default=100,
                        help="motion frames (sources original/mock; files carry their own)")
    parser.add_argument("--theta", type=float, help="rotation magnitude in degrees")
    parser.add_argument("--axis", choices=("x", "y", "z"), help="Person 3's rot_axis label")
    parser.add_argument("--acq", type=Path, help="folder of Person 4's files (source files)")
    parser.add_argument("--tissue", choices=("U", "T"), help="tissue configuration (source files)")
    parser.add_argument("--formulation", choices=("rotation", "displacement"), default="rotation",
                        help="motion formulation in Person 4's file names (source files)")
    parser.add_argument("--file-pipeline", choices=("bloch", "mock"), default="bloch",
                        help="label for files; 'mock' only for files made with a mock simulator")
    parser.add_argument("--out", type=Path, help="output folder (default recon/results/runs/<name>)")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)

    try:
        chosen = select(args.scenarios)
    except ValueError as error:
        parser.error(str(error))
    moving = [s.name for s in chosen if s.motion != io.STATIC]
    if moving and None in (args.theta, args.axis):
        parser.error("motion scenarios need --theta and --axis")
    if args.protocol == "F" and args.source != "original":
        parser.error("Protocol F reconstructs Original data only: use --source original")
    if args.source == "files" and (args.acq is None or args.tissue is None):
        parser.error("--source files needs --acq and --tissue")
    statics = {evaluate.STATIC_OF[(s.trajectory, s.ordering)] for s in chosen}
    names = [k for k in SCENARIOS if k in {s.name for s in chosen} | statics]
    args.names, args.added_statics = names, sorted(statics - {s.name for s in chosen})
    if args.out is None:
        tissue = f"_{args.tissue}" if args.source == "files" else ""
        motion = f"_{args.theta:g}deg_{args.axis}" if args.theta is not None else ""
        frames = f"_F{args.frames}" if args.source != "files" else ""
        args.out = RESULTS / f"{args.protocol}_{args.source}{tissue}_n{args.n}{motion}{frames}"
    if args.out.exists():
        if not args.overwrite:
            parser.error(f"{args.out} exists; use --overwrite to replace it")
        if any(args.out.iterdir()) and not (args.out / "run.json").exists():
            parser.error(f"{args.out} is not a recon.run output folder (no run.json); "
                         "refusing to replace it")
    return args


def acquisitions(args):
    """{name: candidate acquisition or None} and {name: Original acquisition}."""
    candidate, original = {}, {}
    pd = baseline.authors_pd(args.n) if args.source == "mock" else None
    for name in args.names:
        moving = SCENARIOS[name].motion != io.STATIC
        theta, axis = (args.theta, args.axis) if moving else (None, None)
        if args.source == "original":
            original[name] = baseline.original_scenario(name, args.n, args.frames, theta, axis)
            continue
        if args.source == "mock":
            from kspace.tests.mocks import FourierBloch
            data = acquire(SCENARIOS[name], FourierBloch(pd), n=args.n, tissue="U", theta=theta,
                           rot_axis=axis, frames=args.frames)
            acq = io.from_dict(data, "mock", source="kspace.acquire(FourierBloch)")
        else:
            pose = (theta, axis, args.formulation) if moving else ()
            acq = io.load_acquisition(args.acq / file_name(name, args.tissue, args.n, *pose),
                                      pipeline=args.file_pipeline)
        candidate[name], original[name] = acq, baseline.original_acquisition(acq)
    return candidate, original


def evaluation_mask(args, pd):
    if args.theta is None:
        return masks.evaluation_mask(pd, [])
    frames = int(args.frames_used)
    meta = dict(frames=frames, theta=args.theta, rot_axis=args.axis)
    poses = [baseline.profile_of(dict(meta, motion=m)).poses for m in ("instantaneous", "drift")]
    return masks.evaluation_mask(pd, poses)


def label_rows(rows):
    """Metric definitions and the normalisation rule on every row."""
    return [dict(r, primary_metric="nrmse_mask", secondary_metric="nrmse_fov (whole FOV)",
                 scale_rule="s = 1/P99(|static|) in head mask") for r in rows]


def main(argv=None):
    args = parse(argv)
    start = time.time()
    candidate, original = acquisitions(args)
    frames = {int(a.meta["frames"]) for a in original.values() if a.motion != io.STATIC}
    if len(frames) > 1:
        raise SystemExit(f"the acquisitions use different frame counts: {sorted(frames)}")
    args.frames_used = frames.pop() if frames else args.frames
    pd = next(iter(original.values())).pd
    mask, head = evaluation_mask(args, pd), masks.head(pd)

    # Reconstruct: Protocol F only through run_faithful, Protocol C only through run_fair
    recon = {}
    for name in args.names:
        if args.protocol == "F":
            recon[("original", name)] = protocols.run_faithful(original[name])
        elif name in candidate:
            recon[(candidate[name].pipeline, name)], recon[("original", name)] = \
                protocols.run_fair_pair(candidate[name], original[name])
        else:
            recon[("original", name)] = protocols.run_fair(original[name])

    # Evaluate with the existing functions
    pipelines = sorted({p for p, _ in recon})
    motions = [k for k in args.names if SCENARIOS[k].motion != io.STATIC]
    ref = {k: evaluate.STATIC_OF[(SCENARIOS[k].trajectory, SCENARIOS[k].ordering)] for k in motions}
    within = {p: [evaluate.within(recon[p, k], recon[p, ref[k]], mask, head) for k in motions]
              for p in pipelines}
    cross, sc3_rows, sc3_summary, sc4 = [], [], [], []
    cand = next((p for p in pipelines if p != "original"), None)
    if cand is not None:
        for k in args.names:
            r = ref.get(k, k)
            cross.append(evaluate.cross(recon[cand, k], recon["original", k],
                                        recon[cand, r], recon["original", r], mask, head))
        if motions:
            sc3_rows, summary = evaluate.sc3_table(within["original"], within[cand])
            sc3_summary = [summary]
        sc4 = evaluate.sc4_table(cross)

    # Save
    out = args.out
    if out.exists():
        import shutil
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True)
    written = []
    for (p, k), r in recon.items():
        written.append(io.save_reconstruction(out / "images" / f"{p}_{k}.npz", r.image, r.meta))
    tables = {"within": label_rows([r for p in pipelines for r in within[p]]),
              "cross": label_rows(cross), "sc3": sc3_rows, "sc3_summary": sc3_summary, "sc4": sc4}
    for key, rows in tables.items():
        if rows:
            written.append(io.write_rows(out / f"{key}.csv", rows))
    if not args.no_figures:
        written += figures(recon, within, cross, ref, head, out / "figures", args.n)

    info = dict(
        command="python -m recon.run " + " ".join(sys.argv[1:] if argv is None else argv),
        protocol=args.protocol, source=args.source, scenarios=args.names,
        added_statics=args.added_statics, n=args.n, frames=args.frames_used, theta=args.theta,
        rot_axis=args.axis, tissue=args.tissue, acq=None if args.acq is None else str(args.acq),
        pipelines=pipelines, environment=io.environment(),
        reconstruction=dict(
            protocol_F="authors.recon_image (verbatim, commit cfa3baaa); SoS: every sample, "
                       "coordinates regenerated by recon_image",
            protocol_C="cartesian.reconstruct_cartesian / sos.reconstruct_sos; SoS: valid "
                       "samples only, Person 4's coordinates",
            lamda=sos.LAMDA, max_iter=sos.MAX_ITER, oversamp=sos.OVERSAMP, width=sos.WIDTH,
            device=-1),
        metrics=METRICS, normalization=NORMALIZATION, mask=MASK, mask_voxels=int(mask.sum()),
        provenance={k: a.source for k, a in {**original, **candidate}.items()},
        notes=([] if args.source != "mock" and args.file_pipeline != "mock" else
               ["mock data: Person 4's FourierBloch, no Bloch physics; not a Bloch result"])
        + ["SC3/SC4 rows apply only to Bloch data at 64^3 (criterion_applies)"],
        outputs=[Path(p).relative_to(out).as_posix() for p in written],
        seconds=round(time.time() - start, 1))
    (out / "run.json").write_text(json.dumps(info, indent=1, default=io._plain))
    print(f"saved {out}")
    return out


def figures(recon, within, cross, ref, head, folder, n):
    """Motion vs own static per pipeline, and candidate vs Original (Protocol C)."""
    paths = []
    for p, rows in within.items():
        for row in rows:
            k = row["scenario"]
            s = row["scale_s"]
            static, motion = recon[p, ref[k]], recon[p, k]
            paths.append(visualize.compare(
                {visualize.label(static): s * static.magnitude(),
                 visualize.label(motion): s * motion.magnitude()},
                folder / f"{p}_{k}.png", reference=visualize.label(static), vmax=1.2,
                title=f"{k}, n={n}: within-pipeline (Protocol {row['protocol']})"))
    for row in cross:
        k = row["scenario"]
        if k not in ref:
            continue
        cand, orig = recon[row["candidate_pipeline"], k], recon["original", k]
        s, alpha = row["scale_s_original"], row["alpha_static"]
        paths.append(visualize.compare(
            {visualize.label(orig): s * orig.magnitude(),
             visualize.label(cand) + ", alpha-scaled": s * alpha * cand.magnitude()},
            folder / f"cross_{k}.png", reference=visualize.label(orig), vmax=1.2,
            title=f"{k}, n={n}: {row['candidate_pipeline']} vs Original (Protocol C)"))
    return paths


if __name__ == "__main__":
    main()
