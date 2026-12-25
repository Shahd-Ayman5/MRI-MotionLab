# recon/ — validation record

Person 5 (reconstruction and evaluation). Everything here was run at n = 16 and 32. For 64³ see [EXPERIMENTS.md](../EXPERIMENTS.md).

## Two protocols, kept separate

| | Protocol F (faithful reproduction) | Protocol C (fair Original-vs-Bloch comparison) |
|---|---|---|
| Question | Do we reproduce the authors' pipeline? | How does Bloch physics change the artifacts? |
| Data | Original only | Original and Bloch, same scenario |
| Reconstruction | `reference/authors.py::recon_image`, verbatim (commit `cfa3baaa`) | `cartesian.reconstruct_cartesian` and `sos.reconstruct_sos`: the same function for both pipelines |
| Stack-of-Stars samples | All, including spoke ends beyond N/2 | Valid samples only (`valid` from Person 4), in both pipelines |
| SoS coordinates | Regenerated inside `recon_image` (float64 values) | Person 4's stored coordinates (float32), cast to float64 |
| Entry point | `protocols.run_faithful` (refuses non-Original data) | `protocols.run_fair`, `protocols.run_fair_pair` |

Every reconstruction and every result row carries `protocol`, `pipeline`, the method, which samples were used, λ, `max_iter`, `oversamp`, `width`, the device and the software versions. The evaluation functions refuse to mix protocols. The cross-pipeline comparison and the SC3/SC4 tables accept Protocol C only.

## Environment

- Environment: at first a recon-only venv (SigPy, no MRzero); now the unified one in [ENVIRONMENT.md](../ENVIRONMENT.md)
- Versions: Python 3.12, SigPy 0.1.27, NumPy 2.5.5, Numba 0.68.1, PyWavelets 1.10.0, SciPy 1.18.1, scikit-image 0.26.0, matplotlib 3.11.2, pytest 9.2.0
- SigPy 0.1.23, the version the authors pinned, cannot be imported with NumPy ≥ 1.24 (it uses `np.float`, `np.complex` and `np.long`).
- On every function the reconstruction uses, 0.1.27 is the same code as 0.1.23 (AST comparison).
- One difference: `sp.fft` and `sp.ifft` turn real input into complex64 in 0.1.27, against complex128 in 0.1.23. Complex input is unaffected.

## V1–V7: our reconstruction against the authors' `recon_image`

| Test | Meaning | Result |
|---|---|---|
| V1 | `authors.py` is verbatim (AST), except `sp.Device(0)` → `sp.Device(DEVICE)` | Identical |
| V2 | Cartesian vs the authors | ≤ 1e-6 relative maximum |
| **V3a** | **Exact algorithm equivalence.** SoS with the authors' own coordinate values in Person 4's layout | **Identical, bit for bit** (12 cases) |
| **V3c** | **Bounded numerical comparison.** SoS with Person 4's float32 coordinates | ≤ 1e-3; largest measured 3.8e-4. **Not an exact match** |
| V3d | Supporting evidence only. The authors' own loop, given float32 coordinates, moves by a similar amount | Gap ≤ 3 × floor (the factor 3 is a heuristic) |
| V3b | Flattened vs shaped coordinates | ≤ 1e-6 |
| V4a/c/d | The valid filter keeps each sample with its coordinate; junk in invalid samples has no effect; the result equals a hand-built subset | Exact |
| V6a–d | Object position, axes, scaling, inverse FFT along kz | Pass |
| V7 | Versions and parameters stored with results | Pass |

### Coordinate precision

- **Person 4 stores Stack-of-Stars coordinates as float32.** The authors compute them as float32 × float64, i.e. float64 values. The two differ by 2–5e-6 grid units.
- **20 CG iterations amplify that.** Unpreconditioned, λ = 1e-6, they turn the 2–5e-6 difference into up to 3.8e-4 of the image maximum. The authors' own `recon_image` moves by 2–4e-4 when its coordinates are rounded to float32.
- **So V3a is the equivalence test.** Given the same coordinate values, our function reproduces the authors' exactly.
- **V3c only bounds the precision effect.** Protocol C uses Person 4's coordinates for both pipelines, because the Bloch data were simulated at those coordinates.
- **Protocol F uses the coordinates `recon_image` regenerates.** `run_faithful` checks that they agree with Person 4's to within 1e-3 (measured 2.7e-6) and records the gap.

## V5: effect of excluding invalid samples (Original data)

Settings: 10° about 'x', 8 frames. Full table: [results/v5_valid_exclusion_small_n.csv](results/v5_valid_exclusion_small_n.csv).

F = authors' `recon_image`, all samples; C = `reconstruct_sos`, valid only.

| n | Ordering | Motion | Invalid | C vs F NRMSE (mask) | C vs F NRMSE (FOV) | C vs F SSIM | F vs PD | C vs PD | Artifact NRMSE F | Artifact NRMSE C |
|---|---|---|---|---|---|---|---|---|---|---|
| 16 | smooth | static | 22.5 % | 0.0006 | 0.0010 | 1.000 | 0.0008 | 0.0007 | — | — |
| 16 | smooth | instantaneous | 22.5 % | 0.164 | 0.212 | 0.969 | — | — | 0.644 | 0.668 |
| 16 | smooth | drift | 22.5 % | 0.130 | 0.166 | 0.982 | — | — | 0.397 | 0.418 |
| 16 | non-smooth | static | 22.4 % | 0.0010 | 0.0019 | 1.000 | 0.0004 | 0.0011 | — | — |
| 16 | non-smooth | instantaneous | 22.4 % | 0.109 | 0.171 | 0.984 | — | — | 0.632 | 0.637 |
| 16 | non-smooth | drift | 22.4 % | 0.105 | 0.172 | 0.987 | — | — | 0.316 | 0.314 |
| 32 | smooth | static | 21.4 % | 0.020 | 0.041 | 0.999 | 0.0006 | 0.020 | — | — |
| 32 | smooth | instantaneous | 21.4 % | 0.149 | 0.189 | 0.962 | — | — | 0.599 | 0.619 |
| 32 | smooth | drift | 21.4 % | 0.141 | 0.176 | 0.964 | — | — | 0.502 | 0.527 |
| 32 | non-smooth | static | 21.6 % | 0.037 | 0.060 | 0.996 | 0.0057 | 0.039 | — | — |
| 32 | non-smooth | instantaneous | 21.6 % | 0.095 | 0.170 | 0.977 | — | — | 0.574 | 0.573 |
| 32 | non-smooth | drift | 21.6 % | 0.115 | 0.197 | 0.968 | — | — | 0.400 | 0.394 |

**What it shows:**

- **Static images change little:** NRMSE 0.06–3.7 % inside the mask, SSIM ≥ 0.996.
- **Motion images change by 9.5–16 %.** In the authors' model, the spoke ends beyond N/2 carry motion-inconsistent data that MRzero cannot measure. This is why the two protocols are kept apart.
- **The smooth vs non-smooth ranking of artifact NRMSE is the same under F and C** for both SoS motion types at both sizes, 4 comparisons in all. (V5 covers Stack-of-Stars only; Cartesian has no invalid samples.) Exclusion shifts artifact NRMSE by at most 0.026.
- **Limits:** n ≤ 32, 8 frames, one magnitude (10°) and one axis (x). The ranking is not yet confirmed at 64³ or at other magnitudes and axes.

## End-to-end run at small N (n = 16, 32)

- **Script:** `python -m recon.studies.end_to_end_small_n`. Output: [results/e2e_small_n/](results/e2e_small_n/), with every row labelled by protocol and pipeline and carrying the reconstruction parameters and versions.
- **Settings:** the same as V5 (10° about 'x', 8 frames).
- **Original:** the authors' model in Person 4's layout, made by `baseline.original_scenario`: Person 4's `acquire()` plus Person 3's motion package, with the signal from `reference_signal`.
- **Mock:** Person 4's `FourierBloch` through `acquire()` on the authors' phantom. It is the exact Fourier signal of voxels moved as points, with **no Bloch physics**. It stands in for Bloch data only to exercise the chain. **It is not a Bloch result.**
- **Legacy:** Person 2's real Bloch static Cartesian files. **They are not Person 4 acquisitions.**
- **No real Person 4 acquisition files exist yet,** so integration with them is untested.

### Checks

- **Protocol F equals the authors' own run, bit for bit,** on Original data passing through Person 4's layout (S3, S6, S7 at n = 16, `test_end_to_end.py`).
- **Both baseline paths give identical data:** `original_acquisition(mock)` and `original_scenario`.
- **Protocol C ranks like Protocol F:** the smooth vs non-smooth ranking of artifact NRMSE (Original data) is the same in all 4 (trajectory, motion) pairs at both sizes (`ranking_F_vs_C.csv`). Cartesian F and C numbers are identical.
- **Static calibration on mock data:** α = n^−1.5 to within 5e-5 (unnormalised vs orthonormal DFT). The static cross-NRMSE is 0 for Cartesian and ≤ 4e-4 for SoS (the NUFFT forward step in the authors' model).

### Observations (not success-criterion results)

**The motion model alone costs SSIM.** Mock vs Original under motion, inside the mask:

| n | NRMSE | SSIM |
|---|---|---|
| 16 | 0.14–0.28 | 0.92–0.98 |
| 32 | 0.12–0.19 | 0.94–0.97 |

The only difference between the two is how motion is applied: voxels moved as points (mock, like MRzero) versus the authors' interpolated rotation (`affine_transform`, order 3). Person 4's spec flagged this as a risk to SC4. Here SSIM stays ≥ 0.85, but the gap to the static floor (SSIM 1.000) is 0.02–0.08.

**The Cartesian-instantaneous ranking is nearly tied.** In Original, smooth vs non-smooth NRMSE is 0.6410 vs 0.6453 at n = 16 and 0.58558 vs 0.58570 at n = 32. The mock ranks it the other way, so 3 of 4 pairs agree at both sizes. A pair separated by about 1e-4 can flip on small modelling differences, so the SC3 count at 64³ should be read together with the NRMSE gaps.

**Legacy real Bloch statics vs Original static (Cartesian, Protocol C):**

| File | NRMSE (mask) | SSIM |
|---|---|---|
| `static_U_16_ideal` | 0.0011 | 1.000 |
| `static_U_32_ideal` | 0.0018 | 1.000 |
| `static_T_32_ideal` (exploratory) | 0.106 | 0.974 |

For Config U, the static calibration floor is essentially perfect.

**SC3/SC4 flags.** These rows are flagged `criterion_applies = False`, because the candidate is the mock rather than Bloch, and the size is not 64³.

## Command line (`python -m recon.run`)

- **What it is:** a thin layer over `baseline`, `io`, `protocols`, `evaluate` and `visualize`. See `python -m recon.run --help`.
- **Protocols:** `--protocol F` accepts only `--source original`. `--protocol C` takes `original`, `mock` or `files`; `files` means Person 4's scenario files.
- **Static references** are added automatically.
- **Mask:** built from the instantaneous and drift profiles for `--theta`, `--axis` and the frame count, so it is the same whichever scenarios are selected.
- **Output:** `recon/results/runs/<name>/`. `run.json` records the versions, the reconstruction parameters, the metric definitions (`nrmse_mask` PRIMARY, `nrmse_fov` SECONDARY, whole FOV), the normalisation (s = 1/P99 of the static image inside the head mask; α fitted once on the static pair) and the data provenance.
- **Overwriting:** off by default. `--overwrite` replaces only a folder that `recon.run` wrote.
- **Tests** (`tests/test_run.py`): the command line reproduces, to 1e-9 relative, an oracle the test computes itself from the modules (`protocols` + `evaluate`) for Protocol F, Protocol C on Original, and Protocol C mock-vs-Original, at N = 16 with 8 frames. The test no longer reads the stored CSVs: those were never committed, so a fresh clone could not run it. Mock data written as Person 4 files give the same numbers as the in-memory mock.
- **`--source files`:** tested with mock data in Person 4's file format, and run on real Bloch files at n = 16 and 32 ([EXPERIMENTS.md](../EXPERIMENTS.md)).
