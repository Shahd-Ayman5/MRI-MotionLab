# Presentation assets: reconstruction and evaluation

Ten 16:9 PNG figures (about 3200 × 1800) made from the **saved 64³ results**. Nothing was simulated or reconstructed again, and the original files were not changed.

**Source folder:** `recon/results/runs/C_files_U_n64_10deg_x/`

**Setup:** Protocol C, Config U, ±10° rotation about x, 100 motion frames. The motion setting and the Config U values are marked provisional in the project.

## Charts

| File | Source | Columns used |
|---|---|---|
| `chart_A_bloch_vs_original_nrmse_ssim.png` | `cross.csv` | `nrmse_mask` (shown as %), `ssim_mask` |
| `chart_B_cartesian_vs_sos_nrmse.png` | `within.csv` | `nrmse_mask` |
| `chart_C_sc3_ordering_agreement.png` | `sc3.csv` | the four `*_nrmse_*` columns, `*_worse`, `agree` |
| `chart_D_sc4_ssim_threshold.png` | `sc4.csv` | `ssim`, `static_floor_ssim`, `ssim_at_least_085` |

**Transformations**
- Values are rounded for the labels only. Chart A multiplies NRMSE by 100.
- The gaps in Chart C are the difference between the two plotted values. "Nearly tied" is our wording for a gap below 0.01 in both pipelines; the project defines no tie limit.
- The SSIM axes (A, D) and the NRMSE axis in C do not start at zero. Each figure says so.

## Images

| File | Source volumes (`images/`) | Shows |
|---|---|---|
| `bloch_S3_motion_artifact_key_view.png` | `bloch_S9_cartesian`, `bloch_S3` | Sagittal, large |
| `bloch_S3_motion_artifact_three_planes.png` | same | All three planes |
| `bloch_S5_vs_S7_ordering_key_view.png` | `bloch_S5`, `bloch_S7`, `bloch_S9_sos_smooth`, `bloch_S9_sos_nonsmooth` | Sagittal and coronal |
| `bloch_S5_vs_S7_ordering_three_planes.png` | same | All three planes, with static images |
| `cross_S3_bloch_vs_original_key_view.png` | `original_S3`, `bloch_S3` | Sagittal, large |
| `cross_S3_bloch_vs_original_three_planes.png` | same | All three planes |

The metrics printed on them come from `within.csv` and `cross.csv`.

**Transformations**
- Magnitude of the saved complex image, central slices: the same slices as the original figures.
- Multiplied by the project's own saved scale factors: `scale_s` (within), `scale_s_original` and `alpha_static` (cross).
- No smoothing, filtering or interpolation. Each voxel is drawn as a flat square, and the full field of view is kept.
- **Display ranges differ from the original figures**, so that faint artifacts are visible on a projector. Clipping affects the display only.

| Panel | Here | Original figures |
|---|---|---|
| Image intensity | 0 to 0.6 | 0 to 1.2 |
| Motion − static | −0.5 to 0.5 | set per figure |
| Bloch − Original | −0.2 to 0.2 | set per figure |

The skull is brighter than 0.6, so it appears plain white. The two difference scales are not the same: do not compare their colours.

## Read before presenting

- **SC4 has no verdict.** All 8 scenarios pass 0.85, but "not substantially lower than the static floor" has no agreed limit.
- **SC3 is met, 4 of 4,** but the Cartesian instantaneous pair is nearly tied.
- **Cartesian drift depends on the metric.** Masked NRMSE says smooth is worse; SSIM and whole-image NRMSE say non-smooth is worse.
- **Differences under motion are not evidence of spin physics.** The project attributes them mainly to how each pipeline moves the phantom. The supporting check covers the smaller sizes and 64³ Cartesian; **no saved check exists for 64³ SoS**.
- **Chart B is not an equal-scan-time comparison:** SoS uses 12,800 readouts, Cartesian 4,096.
- No value needed for these figures was missing.

## Other files

- `plotted_values.csv`: values plotted or printed on the figures, with source file, row and column.
- `make_figures.py`: rebuilds everything (`python presentation_assets/make_figures.py`; needs NumPy and matplotlib).
