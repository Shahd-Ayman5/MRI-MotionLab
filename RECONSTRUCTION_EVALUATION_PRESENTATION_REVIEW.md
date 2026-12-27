# Reconstruction and Evaluation: Presentation Evidence Review

Review date: 2026-12-27. Based on the saved CSV, JSON, NPZ and PNG files. No experiment was rerun, and no existing file was changed.

**Main result folder (called `N64/` below):** `recon/results/runs/C_files_U_n64_10deg_x/`

## Summary

- **The 64³ pilot is complete.** All 8 motion scenarios and 3 static references exist for real Bloch and Original data.
- **SC3 is met: 4 of 4 pairs agree.** One pair is nearly tied.
- **SC4 is only partly decided.** All 8 SSIM values (0.910–0.966) pass 0.85. The second half, "not substantially lower than the static floor", has no agreed threshold.
- **Do not attribute Bloch-vs-Original differences under motion to spin physics.** The project's own check points to how motion is applied (section 5, finding 6).
- **There are no NRMSE, SSIM, SC3 or SC4 plots.** Only tables exist.
- **`EXPERIMENTS.md` is out of date.** It still lists the 64³ Stack-of-Stars (SoS) scans as pending.

### Scenario key

| Scenario | Trajectory | Ordering | Motion | Static reference |
|---|---|---|---|---|
| S1 | Cartesian | smooth | instantaneous | S9_cartesian |
| S2 | Cartesian | smooth | drift | S9_cartesian |
| S3 | Cartesian | non-smooth | instantaneous | S9_cartesian |
| S4 | Cartesian | non-smooth | drift | S9_cartesian |
| S5 | SoS | smooth | instantaneous | S9_sos_smooth |
| S6 | SoS | smooth | drift | S9_sos_smooth |
| S7 | SoS | non-smooth | instantaneous | S9_sos_nonsmooth |
| S8 | SoS | non-smooth | drift | S9_sos_nonsmooth |

"10°" means −10° to +10°, a 20° total range: one jump (instantaneous) or a linear change (drift).

---

## 1. Available Experiments

### 1.1 Reconstruction runs

All runs use 10° about x. Every output listed in each `run.json` exists. All 208 saved volumes in the folders below load, have the expected size, and contain finite, non-zero data.

| Folder | Protocol | Pipelines | Size / frames | Scenarios | Volumes |
|---|---|---|---|---|---|
| **`recon/results/runs/C_files_U_n64_10deg_x/`** | C | **Bloch + Original** | **64³ / 100** | S1–S8 + 3 static | 22 |
| `recon/results/runs/C_files_U_n64_10deg_x_cartesian/` | C | Bloch + Original | 64³ / 100 | S1–S4 + S9_cartesian | 10 |
| `recon/results/runs/C_files_U_n32_10deg_x/` | C | Bloch + Original | 32³ / 8 | S1–S8 + 3 static | 22 |
| `recon/results/runs/C_files_U_n16_10deg_x/` | C | Bloch + Original | 16³ / 8 | S1–S8 + 3 static | 22 |
| `recon/results/runs/C_original_n64_10deg_x_F100/` | C | Original | 64³ / 100 | S1–S8 + 3 static | 11 |
| `recon/results/runs/C_original_n32_10deg_x_F8/` | C | Original | 32³ / 8 | S1–S8 + 3 static | 11 |
| `recon/results/runs/C_original_n16_10deg_x_F8/` | C | Original | 16³ / 8 | S1–S8 + 3 static | 11 |
| `recon/results/runs/F_original_n64_10deg_x_F100/` | F | Original | 64³ / 100 | S1–S8 + 3 static | 11 |
| `recon/results/runs/F_original_n32_10deg_x_F8/` | F | Original | 32³ / 8 | S1–S8 + 3 static | 11 |
| `recon/results/runs/F_original_n16_10deg_x_F8/` | F | Original | 16³ / 8 | S1–S8 + 3 static | 11 |
| `recon/results/e2e_small_n/` | F and C | Original + **mock** | 16³, 32³ / 8 | S1–S8 + 3 static | 66 |

- **The mock is not Bloch.** It is a Fourier stand-in used to test the pipeline. Never label it as a Bloch result.
- **The `_cartesian` folder is an earlier subset.** Its `sc3_summary.csv` says `sc3_met = False` only because it holds 2 of the 4 pairs. Use the full folder.

### 1.2 Combinations at 64³

| | Original, Protocol F | Original, Protocol C | Bloch, Protocol C | Bloch, Protocol F |
|---|---|---|---|---|
| Cartesian, static and motion | Yes | Yes | Yes | Not applicable |
| SoS, static and motion | Yes | Yes | Yes | Not applicable |

Protocol F is the authors' own reconstruction and accepts Original data only, by design.

### 1.3 Reconstruction methods

- **Cartesian:** centred 3D inverse FFT.
- **SoS:** for each kz, iterative least squares with a NUFFT (λ = 1e-6, 20 iterations), then an inverse FFT along kz.
- **SoS samples:** Protocol F uses all of them. Protocol C drops the 21% beyond the k-space edge, from both pipelines, because MRzero returns no signal there.
- **Difference from the proposal:** it suggested density-compensated gridding "e.g."; the project uses the authors' least-squares method instead.

---

## 2. Reconstructed Images

### 2.1 Where they are

| Content | Path |
|---|---|
| 64³ complex volumes, Bloch | `N64/images/bloch_<scenario>.npz` |
| 64³ complex volumes, Original | `N64/images/original_<scenario>.npz` |
| 64³ volumes, Protocol F | `recon/results/runs/F_original_n64_10deg_x_F100/images/original_<scenario>.npz` |
| Rendered figures | the `figures/` folder of each run |

Static images have no figure of their own. They are the **top row** of every `bloch_S*.png` and `original_S*.png`.

### 2.2 Useful 64³ images

All are Protocol C, Config U. Values are artifact severity (motion vs own static image) from `N64/within.csv`.

| Path | Pipeline | Method | NRMSE | SSIM | What is visible |
|---|---|---|---|---|---|
| `N64/figures/bloch_S1.png` | Bloch | Cartesian IFFT | 0.459 | 0.736 | Blurred skull edge, fine stripes |
| `N64/figures/bloch_S2.png` | Bloch | Cartesian IFFT | 0.377 | 0.791 | Edge smearing |
| **`N64/figures/bloch_S3.png`** | Bloch | Cartesian IFFT | 0.461 | **0.620** | **Clearest artifact:** noise-like background, hidden internal structures |
| `N64/figures/bloch_S4.png` | Bloch | Cartesian IFFT | 0.332 | 0.718 | Same pattern as S3, weaker |
| **`N64/figures/bloch_S5.png`** | Bloch | SoS NUFFT | **0.534** | 0.656 | **Highest NRMSE:** broken skull edge, streaks |
| `N64/figures/bloch_S6.png` | Bloch | SoS NUFFT | 0.438 | 0.741 | Edge distortion, streaks |
| `N64/figures/bloch_S7.png` | Bloch | SoS NUFFT | 0.440 | 0.728 | Blurred edge, internal structures still visible |
| **`N64/figures/bloch_S8.png`** | Bloch | SoS NUFFT | **0.307** | **0.815** | **Mildest artifact** |
| `N64/figures/original_S1.png` … `original_S8.png` | Original | same as above | section 3.1 | section 3.1 | Same patterns as Bloch, with less fine striping |

### 2.3 Images to avoid as main results

| Path | Why |
|---|---|
| `Output/motion_artifacts_static_T_32_ideal.png`, `Output/planes_static_T_32_ideal.png`, `Output/sweep/*.png` | Early 32³ prototypes. Motion was applied to a **static** Bloch image by interpolation, not simulated during the Bloch acquisition |
| `recon/results/e2e_small_n/figures/*_mock_*.png` and `*_cross_*.png` | Mock data, not Bloch |
| `Bloch/outputs/radial_kspace.png` | Its reconstructed slice is only about 8×8 pixels |

---

## 3. Evaluation Tables

- **Primary metric:** NRMSE inside the evaluation mask (head, its motion range and a 1-voxel margin).
- **NRMSE:** lower is better. **SSIM:** higher is better.

### 3.1 Artifact severity at 64³ (motion vs own static)

Source: `N64/within.csv`

| Scenario | Bloch NRMSE | Original NRMSE | Bloch SSIM | Original SSIM | Bloch NRMSE, whole FOV | Original NRMSE, whole FOV |
|---|---|---|---|---|---|---|
| S1 | 0.4595 | 0.4423 | 0.7363 | 0.8128 | 0.4730 | 0.4479 |
| S2 | 0.3769 | 0.3577 | 0.7911 | 0.8662 | 0.3992 | 0.3717 |
| S3 | 0.4605 | 0.4475 | 0.6199 | 0.6566 | 0.5548 | 0.5206 |
| S4 | 0.3323 | 0.3242 | 0.7178 | 0.7489 | 0.4466 | 0.4121 |
| S5 | 0.5341 | 0.5112 | 0.6558 | 0.7136 | 0.5577 | 0.5261 |
| S6 | 0.4381 | 0.4143 | 0.7408 | 0.8018 | 0.4681 | 0.4342 |
| S7 | 0.4399 | 0.4285 | 0.7281 | 0.7838 | 0.4612 | 0.4406 |
| S8 | 0.3065 | 0.3019 | 0.8145 | 0.8549 | 0.3486 | 0.3292 |

### 3.2 Bloch vs Original at 64³, with SC4

Sources: `N64/cross.csv`, `N64/sc4.csv`

| Scenario | NRMSE | SSIM | SSIM ≥ 0.85 | SSIM minus static floor |
|---|---|---|---|---|
| S1 | 0.1091 | 0.9102 | Yes | −0.090 |
| S2 | 0.0965 | 0.9227 | Yes | −0.077 |
| S3 | 0.1060 | 0.9550 | Yes | −0.045 |
| S4 | 0.0790 | 0.9659 | Yes | −0.034 |
| S5 | 0.1282 | 0.9299 | Yes | −0.070 |
| S6 | 0.1162 | 0.9339 | Yes | −0.066 |
| S7 | 0.1029 | 0.9345 | Yes | −0.066 |
| S8 | 0.0717 | 0.9603 | Yes | −0.040 |
| S9_cartesian | 0.0028 | 1.0000 | static floor | — |
| S9_sos_smooth | 0.0030 | 1.0000 | static floor | — |
| S9_sos_nonsmooth | 0.0029 | 1.0000 | static floor | — |

**SC4 status**
- Part 1, SSIM ≥ 0.85 (provisional): passed by 8 of 8.
- Part 2, not substantially below the static floor: **undecided**. The file says `undefined threshold: team to judge`.

### 3.3 SC3 at 64³: which ordering gives worse artifacts?

Sources: `N64/sc3.csv`, `N64/sc3_summary.csv` (`pairs_agreeing = 4`, `sc3_met = True`)

| Pair | Original smooth | Original non-smooth | Bloch smooth | Bloch non-smooth | Worse in both | Agree |
|---|---|---|---|---|---|---|
| Cartesian, instantaneous | 0.4423 | 0.4475 | 0.4595 | 0.4605 | non-smooth | Yes, **near tie** |
| Cartesian, drift | 0.3577 | 0.3242 | 0.3769 | 0.3323 | smooth | Yes |
| SoS, instantaneous | 0.5112 | 0.4285 | 0.5341 | 0.4399 | smooth | Yes |
| SoS, drift | 0.4143 | 0.3019 | 0.4381 | 0.3065 | smooth | Yes |

- **Near tie:** the first pair is separated by only 0.001 (Bloch) and 0.005 (Original).
- **The metric matters for Cartesian drift.** Masked NRMSE says smooth is worse. SSIM and whole-FOV NRMSE both say non-smooth is worse. The two pipelines still agree with each other on every metric.
- **SoS is consistent:** smooth is worse on all three metrics, in both pipelines.

### 3.4 Smaller sizes (supporting only; SC3 and SC4 do not apply)

| Size | SC3-type agreement | Bloch vs Original SSIM, motion | Bloch vs Original NRMSE, motion | Source |
|---|---|---|---|---|
| 32³ | 3 of 4 | 0.940–0.967 | 0.121–0.188 | `recon/results/runs/C_files_U_n32_10deg_x/` |
| 16³ | 3 of 4 | 0.918–0.976 | 0.143–0.276 | `recon/results/runs/C_files_U_n16_10deg_x/` |

The pair that disagrees is Cartesian instantaneous at both sizes. It is the near-tied pair at 64³.

### 3.5 Protocol F vs C, Original, 64³

Sources: `within.csv` in `F_original_n64_10deg_x_F100/` and `C_original_n64_10deg_x_F100/`

| Scenario | F NRMSE | C NRMSE | F SSIM | C SSIM |
|---|---|---|---|---|
| S5 | 0.4823 | 0.5112 | 0.7530 | 0.7136 |
| S6 | 0.3875 | 0.4143 | 0.8295 | 0.8018 |
| S7 | 0.4283 | 0.4285 | 0.7956 | 0.7838 |
| S8 | 0.3013 | 0.3019 | 0.8690 | 0.8549 |

S1–S4 are the same in both protocols to four decimals. The smooth vs non-smooth ranking is also the same in both.

### 3.6 Validation evidence

| Check | Result | Source |
|---|---|---|
| Static Bloch vs analytical image, Cartesian 64³ | 0.34% NRMSE, whole FOV | `Output/validation/static_bloch.csv` |
| Same, SoS 32³ | 4.2% smooth, 6.5% non-smooth | `Output/validation/static_bloch.csv` |
| Bloch signal vs moving-point Fourier model, 16³ and 32³ | 0.09–0.27% on all 33 files | `Output/validation/bloch_vs_fourier.csv` |
| Same, Cartesian 64³ | 0.16–0.17% on 5 scans, 128 readouts each | `Output/validation/bloch_vs_fourier_n64.csv` |
| SoS code vs authors' code, same coordinates | Identical bit for bit (recorded result, not rerun here) | `recon/VALIDATION.md`, test V3a |

### 3.7 Other tables

| Path | Content |
|---|---|
| `Output/summary.md` | All run tables in one file; includes complete 64³ results |
| `Output/sweep/nrmse_static_T_32_ideal.csv` | Prototype sweep: 1.5°, 5°, 10° about x, y, z (see section 2.3) |
| `recon/results/v5_valid_exclusion_small_n.csv` | Effect of dropping SoS edge samples, 16³ and 32³ |
| `recon/results/e2e_small_n/*.csv` | Mock pipeline tests |

---

## 4. Existing Figures

### 4.1 Main 64³ figures

Each has three planes (sagittal, coronal, axial) and three rows.

| Path | Rows | What it demonstrates |
|---|---|---|
| `N64/figures/bloch_S1.png` … `bloch_S8.png` | static, motion, difference | Motion artifacts in the Bloch pipeline |
| `N64/figures/original_S1.png` … `original_S8.png` | static, motion, difference | The same for Original |
| `N64/figures/cross_S1.png` … `cross_S8.png` | Original, Bloch, difference | Pipeline agreement under the same motion |

The comparison figures worth knowing:

| Path | What it shows |
|---|---|
| **`N64/figures/cross_S3.png`** | **The same strong, recognisable artifact in both pipelines** (SSIM 0.955) |
| `N64/figures/cross_S1.png` | The lowest SSIM (0.910); Bloch has extra fine stripes |
| `N64/figures/cross_S5.png` | The largest NRMSE between pipelines (0.128) |
| `N64/figures/cross_S8.png` | The smallest NRMSE between pipelines (0.072) |

### 4.2 Supporting figures

| Path | What it demonstrates |
|---|---|
| `Output/validation/static_S9_cartesian_64.png` | Static Bloch matches theory; the difference panel is almost blank |
| `Output/validation/static_S9_cartesian_16.png`, `static_S9_cartesian_32.png` | The same at smaller sizes |
| `Output/validation/static_S9_sos_smooth_16.png`, `static_S9_sos_smooth_32.png`, `static_S9_sos_nonsmooth_16.png`, `static_S9_sos_nonsmooth_32.png` | Static SoS vs theory; faint streaks at 32³ |
| `Bloch/outputs/validation.png` | MRzero matches analytical RF, T1, T2 and steady-state curves |
| `phantom/outputs/phantom_config_U_vs_T.png` | Phantom PD, T1 and T2 maps at 64³ |
| `Output/profile_instantaneous.png`, `Output/profile_drift.png` | Motion profile shapes, but at **5° about z**, not the pilot's 10° about x |
| `Output/sweep/sweep_instantaneous_static_T_32_ideal.png`, `sweep_drift_static_T_32_ideal.png` | Artifacts grow with angle. Prototype: label it clearly |
| `Output/sweep/circshift_static_T_32_ideal.png` | Effect of motion timing. Prototype |

### 4.3 Repeated figure sets

The `figures/` folder of every run in section 1.1 holds the same figure types:

- `C_files_U_n64_10deg_x_cartesian/`: `bloch_`, `original_` and `cross_S1`–`S4`
- `C_files_U_n32_10deg_x/`, `C_files_U_n16_10deg_x/`: `bloch_`, `original_` and `cross_S1`–`S8`
- `C_original_*/`, `F_original_*/`: `original_S1`–`S8`
- `recon/results/e2e_small_n/figures/`: `n16_` and `n32_` sets, including mock

I viewed all 24 figures in `N64/`, plus the supporting figures discussed above. I did not view every small-size repeat.

### 4.4 Slide warnings

- **Low resolution:** the 64³ figures are about 750 × 720 pixels with very small labels. Crop to one or two planes and add your own labels.
- **Difference colour scales vary between figures.** `bloch_S*` reaches about ±1, `cross_S*` about ±0.1 to ±0.25. Do not compare colours across figures.

---

## 5. Main Findings

### Confirmed for the tested setup

Setup: 64³, Config U, 10° about x, one run per scenario.

1. **Bloch and Original match without motion.** NRMSE is 0.28–0.30% and SSIM is 1.000 to three decimals, for Cartesian and SoS.
2. **Motion clearly damages the images.** Bloch NRMSE vs static is 0.307–0.534. Errors concentrate at the bright skull edge.
3. **The jump is worse than drift** in every matched pair, on every metric, in both pipelines.
4. **Bloch and Original stay similar under motion.** SSIM is 0.910–0.966 and NRMSE is 0.072–0.128.
5. **SC3 is met, 4 of 4.** For SoS, non-smooth ordering clearly reduces the error: 0.534 to 0.440 (instantaneous) and 0.438 to 0.307 (drift), Bloch.
6. **With the current ideal settings, Bloch behaves like a Fourier model with moving points.** It matches that model to within 0.3% on every file checked. `DECISIONS_FOR_SUPERVISOR.md` (D0, D7) therefore attributes the motion differences to interpolated vs point-based motion. **64³ SoS was not checked.**

### Cartesian vs SoS

- **Neither trajectory wins overall.** It depends on ordering (Bloch NRMSE):

| Ordering | Motion | Cartesian | SoS | Lower error |
|---|---|---|---|---|
| Smooth | instantaneous | 0.459 | 0.534 | Cartesian |
| Smooth | drift | 0.377 | 0.438 | Cartesian |
| Non-smooth | instantaneous | 0.461 | 0.440 | SoS |
| Non-smooth | drift | 0.332 | 0.307 | SoS |

- **The artifacts look different.** Non-smooth Cartesian spreads noise-like error across the image. SoS shows edge distortion and streaks.
- **This is not an equal-scan-time comparison.** SoS uses 12,800 readouts and Cartesian 4,096.

### Preliminary: present with caution

- **The Cartesian instantaneous ranking** is a near tie and flips at smaller sizes.
- **"Smooth is worse" for Cartesian drift** holds only for masked NRMSE.
- **Generalisation** to other angles, axes or tissues is untested in the main pipeline.
- **The cause of the fine stripes in Bloch motion images** is not proven. They are consistent with point-based motion.

### Do not claim

- That Bloch-vs-Original differences show relaxation or spin-history effects.
- That SC4 is fully met.
- That hypothesis H1 is confirmed. It requires SC2, SC3 and SC4, and no SC2 ratings were found.

---

## 6. Recommended Presentation Content

### Images (choose 2–4)

| Priority | Path | Message |
|---|---|---|
| 1 | `N64/figures/bloch_S3.png` | "This is what motion does": clearest artifact, with the static image above it |
| 2 | `N64/figures/bloch_S5.png` | SoS artifacts look different; highest NRMSE |
| 3 | `N64/figures/bloch_S8.png` | Same trajectory family with non-smooth ordering and drift: mildest artifact |
| 4 | `N64/figures/bloch_S7.png` | Pair with S5: only the ordering changes, and NRMSE drops from 0.534 to 0.440 |

S5 vs S8 changes both ordering and motion. To show the effect of ordering alone, use **S5 vs S7**.

### Best comparison figure

**`N64/figures/cross_S3.png`**. Both pipelines show the same recognisable artifact. Keep `N64/figures/cross_S1.png` as a backup, because it shows the weakest SSIM honestly.

### Best table

**The SC3 table (section 3.3).** It answers the project's main question: do the sampling trends survive in the Bloch simulation? Put SC4 on the next slide as one line: "8 of 8 above 0.85; static-floor condition still to be defined".

### Key numbers

| Number | Message |
|---|---|
| **0.3% NRMSE** | Bloch vs Original without motion |
| **4 of 4** | SC3 trend agreement (one near tie) |
| **0.910–0.966** | Bloch vs Original SSIM under motion |
| **0.534 → 0.440** | SoS error with non-smooth ordering, instantaneous motion |
| **≤ 0.3%** | Bloch vs moving-point Fourier model, where checked |

### Suggested slide order

1. Reconstruction methods: IFFT vs NUFFT least squares
2. Validation: `Output/validation/static_S9_cartesian_64.png`
3. Motion artifacts: `bloch_S3.png` and `bloch_S5.png`
4. Effect of ordering: `bloch_S5.png` vs `bloch_S7.png`
5. Bloch vs Original: `cross_S3.png`
6. SC3 table, then SC4
7. Limitations and next steps

---

## 7. Missing or Incomplete Results

### Not available

| Item | Status |
|---|---|
| NRMSE/SSIM charts, SC3/SC4 plots | None exist |
| Single figure showing Cartesian and SoS side by side | None exists |
| Bloch vs Original figure for static scenarios | None; only the numbers and separate static images exist |
| Reconstruction of Config T motion data | None. Raw 16³ acquisitions exist in `Output/acquisition/S*_T_16_10deg_x.npz` |
| Config T at 32³ | Static Cartesian only: `Bloch/outputs/static_T_32_ideal.npz` |
| Config T at 64³ | No acquisitions |
| Other angles or axes in the main pipeline | None; prototype sweep only |
| 64³ SoS in `static_bloch.csv` and `bloch_vs_fourier_n64.csv` | Not recorded |
| SC1: 18 scenarios at 130³ | No results found |
| SC2: blind visual ratings | No results found |
| Kooshball and realistic motion | No results found (optional extensions) |

### Failed runs

No recorded failures: every acquisition listed in `Output/summary.md` has status `ok`. `Bloch/PERSON2_SUMMARY.md` mentions earlier 64³ out-of-memory failures, which were later resolved.

### Open decisions

| Decision | Why it matters |
|---|---|
| SC4 static-floor threshold (D5) | SC4 cannot be concluded without it |
| Whether to add non-ideal physics (D0) | Sets the project's main message. The proposal lists field imperfections as out of scope |
| 10° about x (D1), Config U values (D2, D3) | Marked **provisional** in the run records |
| How to count near ties in SC3 (D8) | Affects the Cartesian instantaneous pair |

### Provenance notes

- **Mixed hardware:** the 64³ scans S6, S7, S8 and S9_sos_nonsmooth ran on a GPU, and the others on a CPU. I found no saved CPU-vs-GPU comparison. Both SoS static scans match Original equally well (0.3%).
- **Outdated documents:** `EXPERIMENTS.md` and `DECISIONS_FOR_SUPERVISOR.md` predate the finished 64³ SoS results. `recon/VALIDATION.md` still says in one place that no real acquisition files exist. Use the CSV files.
