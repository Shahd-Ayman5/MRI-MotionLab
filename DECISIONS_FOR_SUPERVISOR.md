# Decisions that need supervisor approval

Each item below is a scientific choice that no project document fixes. To keep
work moving, the code uses a clearly labelled **provisional** value for
development. Every result produced with a provisional value says so in its
provenance record (`provisional` field) and in `EXPERIMENTS.md`. None of those
results is presented as final.

## Most important: what should Bloch add? (D0)

With the current settings (ideal spoiling, no B0 offset, uniform B1, one coil) the Bloch
signal **under motion** equals a plain Fourier model: each voxel's analytical
spoiled-GRE signal, moved as a point with the same poses. The difference is 0.1-0.3 % on all
33 small-N files tested (Config U at n = 16 and 32, Config T at n = 16; 8 frames;
`python -m experiments.bloch_vs_fourier`). At 64³ (100 frames) the five
Cartesian scans match to 0.17 %, checked on 128 readouts per scan. The 64³ Stack-of-Stars scans
are still to be checked.

So the Bloch-vs-Original differences seen under motion in these scans come from how motion is
applied (D7), not from spin physics. To study motion-*physics* interactions, the
simulation would need an effect that depends on position or history, for example B0
inhomogeneity, non-uniform B1 or coil sensitivities, or RF spoiling with echo pathways
(`spoiling="rf"`, much slower). **Decision needed:** keep the ideal model and report this as
the finding, or add one of these effects?

## Other decisions

| # | Decision | Provisional value used | Why that value | What the paper / proposal says | Effect if changed |
|---|---|---|---|---|---|
| D1 (spec Q2) | Pilot motion magnitude and axis | **10° about 'x' (pitch)** | Same as the earlier small-N validation and the reference default (`rot_angle = 10`); pitch is the most common real head motion | The paper simulated ±1.5°, ±5° and ±10° about x, y and z; its location-shift experiment used x ±10°; in vivo ±5° pitch. Person 3 suggested 5° about 'z' | All motion acquisitions must be re-simulated (estimated 15-20 h at 64³ on a 2-core laptop) |
| D2 (spec Q8) | Tissue configuration for the pilot | **Config U** (T1 = 1 s, T2 = 0.1 s, T2' = 0.1 s, uniform) | Closest to the paper's PD-only phantom, which makes Original-vs-Bloch comparisons meaningful | The paper has no relaxation (image-domain model) | Config T needs another set of acquisitions |
| D3 | Config U relaxation values | T1 = 1 s, T2 = 0.1 s, T2' = 0.1 s | Carried over from the first `config.py`; `phantom/README.md` lists them as open | Not specified | Uniform T1/T2 multiply the whole image by one constant, which the static calibration removes |
| D4 (spec Q3) | Stack-of-Stars spoke count | `ceil(π/2·n / F)·F`: 200 spokes at 64³, F = 100 | Person 3's `readouts_per_frame` contract, used by every module | The paper reports 205 spokes; the authors' code gives 200 or 300 | SoS motion acquisitions and SoS results |
| D5 | SC4 "not substantially lower than the static floor" | No number. Tables report `ssim − floor` and print "undefined threshold: team to judge" | Not defined in the proposal | Not defined | SC4 verdict only |
| D6 | Reconstruction for Stack-of-Stars | **Iterative least squares (CG, λ = 1e-6, 20 iterations)**, as the authors do. Density-compensated gridding is **not** used | Instruction: keep the authors' method | Authors: SigPy least squares | None (kept as is) |
| D7 | Motion-model difference between pipelines | Reported, not corrected. Both hold one pose per motion frame. The Original resamples the image (`affine_transform`, order 3); Bloch moves each voxel as a point, with no interpolation | Each pipeline is kept as its authors defined it | Not addressed | The Fourier mock, which has no Bloch physics, shows a similar gap at small N (`recon/VALIDATION.md`), so Bloch-vs-Original SSIM under motion must not be read as a relaxation or spin-history effect |
| D8 | SC3 near-tie, Cartesian instantaneous | Reported as a disagreement, with the tie shown. The Original's smooth and non-smooth NRMSE differ by < 1 % (n = 32: 0.5856 vs 0.5857) | No tie tolerance is defined | — | Whether SC3 counts this pair, and whether a tie tolerance should be added |
| D9 (spec Q1, Q4) | Readout clock for motion: dummy TRs map to readout 0 | As implemented by Person 4 (`ReadoutClock.readout_at`) | Proposal: motion follows the readout order | — | Persons 2 and 3 to confirm |
| D10 | Matrix size for the final experiments | 64³ (proposal) | Proposal and SC criteria (`CRITERION_N = 64`) | The paper used 130³ | 96³ / 128³ cost on the team laptop: see EXPERIMENTS.md benchmark |

Please answer D0, D1, D2, D3, D5 and D8 first: they decide whether the 64³
acquisitions produced now can be used as final results.
