# Index of result figures

220 images in `recon/results`, 176 of them distinct. One table per folder.

Every figure shows the central sagittal, coronal and axial slices in three rows: reference, compared image, and signed difference (red = brighter than the reference, blue = darker). The difference colour scale is set per figure, so compare figures by the numbers, not by colour strength.

- **Motion vs static:** the reference is the static scan (S9) of the same pipeline and sampling. **X vs Original:** the reference is the Original image of the same motion scan.
- **NRMSE** (0 = identical) and **SSIM** (1 = identical) are measured inside the evaluation mask, from `within.csv` or `cross.csv` of the same run.
- **Original** is the authors' Fourier model, **Bloch** the Bloch simulation (Config U, uniform T1 and T2, unless Config T is stated), **Mock** a Fourier stand-in used to test the chain.
- **Protocol F** is the authors' own reconstruction, **Protocol C** the project's, applied identically to every pipeline.
- **Motion** is a rotation about x: instantaneous jumps from -10° to +10° halfway through the scan, drift moves steadily from -10° to +10°.

## `runs/C_files_U_n16_10deg_x/figures` (24 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [bloch_S1.png](runs/C_files_U_n16_10deg_x/figures/bloch_S1.png) | Bloch: motion vs static. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.686 | 0.613 |  |
| [bloch_S2.png](runs/C_files_U_n16_10deg_x/figures/bloch_S2.png) | Bloch: motion vs static. Cartesian, smooth ordering, drift motion. 16³, Protocol C. | 0.546 | 0.745 |  |
| [bloch_S3.png](runs/C_files_U_n16_10deg_x/figures/bloch_S3.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.683 | 0.559 |  |
| [bloch_S4.png](runs/C_files_U_n16_10deg_x/figures/bloch_S4.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, drift motion. 16³, Protocol C. | 0.385 | 0.829 |  |
| [bloch_S5.png](runs/C_files_U_n16_10deg_x/figures/bloch_S5.png) | Bloch: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.733 | 0.527 |  |
| [bloch_S6.png](runs/C_files_U_n16_10deg_x/figures/bloch_S6.png) | Bloch: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol C. | 0.495 | 0.770 |  |
| [bloch_S7.png](runs/C_files_U_n16_10deg_x/figures/bloch_S7.png) | Bloch: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.686 | 0.568 |  |
| [bloch_S8.png](runs/C_files_U_n16_10deg_x/figures/bloch_S8.png) | Bloch: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol C. | 0.348 | 0.869 |  |
| [cross_S1.png](runs/C_files_U_n16_10deg_x/figures/cross_S1.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.237 | 0.940 |  |
| [cross_S2.png](runs/C_files_U_n16_10deg_x/figures/cross_S2.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, drift motion. 16³, Protocol C. | 0.212 | 0.952 |  |
| [cross_S3.png](runs/C_files_U_n16_10deg_x/figures/cross_S3.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.215 | 0.940 |  |
| [cross_S4.png](runs/C_files_U_n16_10deg_x/figures/cross_S4.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, drift motion. 16³, Protocol C. | 0.158 | 0.968 |  |
| [cross_S5.png](runs/C_files_U_n16_10deg_x/figures/cross_S5.png) | Bloch vs Original, same motion scan. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.276 | 0.918 |  |
| [cross_S6.png](runs/C_files_U_n16_10deg_x/figures/cross_S6.png) | Bloch vs Original, same motion scan. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol C. | 0.243 | 0.937 |  |
| [cross_S7.png](runs/C_files_U_n16_10deg_x/figures/cross_S7.png) | Bloch vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.246 | 0.929 |  |
| [cross_S8.png](runs/C_files_U_n16_10deg_x/figures/cross_S8.png) | Bloch vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol C. | 0.143 | 0.975 |  |
| [original_S1.png](runs/C_files_U_n16_10deg_x/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.641 | 0.642 |  |
| [original_S2.png](runs/C_files_U_n16_10deg_x/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 16³, Protocol C. | 0.491 | 0.789 |  |
| [original_S3.png](runs/C_files_U_n16_10deg_x/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.645 | 0.604 |  |
| [original_S4.png](runs/C_files_U_n16_10deg_x/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 16³, Protocol C. | 0.339 | 0.873 |  |
| [original_S5.png](runs/C_files_U_n16_10deg_x/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.668 | 0.596 |  |
| [original_S6.png](runs/C_files_U_n16_10deg_x/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol C. | 0.418 | 0.839 |  |
| [original_S7.png](runs/C_files_U_n16_10deg_x/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.637 | 0.629 |  |
| [original_S8.png](runs/C_files_U_n16_10deg_x/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol C. | 0.314 | 0.904 |  |

## `runs/C_files_U_n32_10deg_x/figures` (24 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [bloch_S1.png](runs/C_files_U_n32_10deg_x/figures/bloch_S1.png) | Bloch: motion vs static. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.619 | 0.636 |  |
| [bloch_S2.png](runs/C_files_U_n32_10deg_x/figures/bloch_S2.png) | Bloch: motion vs static. Cartesian, smooth ordering, drift motion. 32³, Protocol C. | 0.509 | 0.735 |  |
| [bloch_S3.png](runs/C_files_U_n32_10deg_x/figures/bloch_S3.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.616 | 0.586 |  |
| [bloch_S4.png](runs/C_files_U_n32_10deg_x/figures/bloch_S4.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, drift motion. 32³, Protocol C. | 0.440 | 0.747 |  |
| [bloch_S5.png](runs/C_files_U_n32_10deg_x/figures/bloch_S5.png) | Bloch: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.662 | 0.575 |  |
| [bloch_S6.png](runs/C_files_U_n32_10deg_x/figures/bloch_S6.png) | Bloch: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol C. | 0.564 | 0.674 |  |
| [bloch_S7.png](runs/C_files_U_n32_10deg_x/figures/bloch_S7.png) | Bloch: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.608 | 0.608 |  |
| [bloch_S8.png](runs/C_files_U_n32_10deg_x/figures/bloch_S8.png) | Bloch: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol C. | 0.420 | 0.771 |  |
| [cross_S1.png](runs/C_files_U_n32_10deg_x/figures/cross_S1.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.162 | 0.946 |  |
| [cross_S2.png](runs/C_files_U_n32_10deg_x/figures/cross_S2.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, drift motion. 32³, Protocol C. | 0.150 | 0.952 |  |
| [cross_S3.png](runs/C_files_U_n32_10deg_x/figures/cross_S3.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.149 | 0.957 |  |
| [cross_S4.png](runs/C_files_U_n32_10deg_x/figures/cross_S4.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, drift motion. 32³, Protocol C. | 0.121 | 0.967 |  |
| [cross_S5.png](runs/C_files_U_n32_10deg_x/figures/cross_S5.png) | Bloch vs Original, same motion scan. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.188 | 0.940 |  |
| [cross_S6.png](runs/C_files_U_n32_10deg_x/figures/cross_S6.png) | Bloch vs Original, same motion scan. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol C. | 0.165 | 0.950 |  |
| [cross_S7.png](runs/C_files_U_n32_10deg_x/figures/cross_S7.png) | Bloch vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.165 | 0.950 |  |
| [cross_S8.png](runs/C_files_U_n32_10deg_x/figures/cross_S8.png) | Bloch vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol C. | 0.128 | 0.967 |  |
| [original_S1.png](runs/C_files_U_n32_10deg_x/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.586 | 0.677 |  |
| [original_S2.png](runs/C_files_U_n32_10deg_x/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 32³, Protocol C. | 0.474 | 0.781 |  |
| [original_S3.png](runs/C_files_U_n32_10deg_x/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.586 | 0.627 |  |
| [original_S4.png](runs/C_files_U_n32_10deg_x/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 32³, Protocol C. | 0.417 | 0.777 |  |
| [original_S5.png](runs/C_files_U_n32_10deg_x/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.619 | 0.626 |  |
| [original_S6.png](runs/C_files_U_n32_10deg_x/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol C. | 0.527 | 0.720 |  |
| [original_S7.png](runs/C_files_U_n32_10deg_x/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.573 | 0.655 |  |
| [original_S8.png](runs/C_files_U_n32_10deg_x/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol C. | 0.394 | 0.806 |  |

## `runs/C_files_U_n64_10deg_x/figures` (24 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [bloch_S1.png](runs/C_files_U_n64_10deg_x/figures/bloch_S1.png) | Bloch: motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.459 | 0.736 |  |
| [bloch_S2.png](runs/C_files_U_n64_10deg_x/figures/bloch_S2.png) | Bloch: motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.377 | 0.791 |  |
| [bloch_S3.png](runs/C_files_U_n64_10deg_x/figures/bloch_S3.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.461 | 0.620 |  |
| [bloch_S4.png](runs/C_files_U_n64_10deg_x/figures/bloch_S4.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.332 | 0.718 |  |
| [bloch_S5.png](runs/C_files_U_n64_10deg_x/figures/bloch_S5.png) | Bloch: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.534 | 0.656 |  |
| [bloch_S6.png](runs/C_files_U_n64_10deg_x/figures/bloch_S6.png) | Bloch: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol C. | 0.438 | 0.741 |  |
| [bloch_S7.png](runs/C_files_U_n64_10deg_x/figures/bloch_S7.png) | Bloch: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.440 | 0.728 |  |
| [bloch_S8.png](runs/C_files_U_n64_10deg_x/figures/bloch_S8.png) | Bloch: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol C. | 0.307 | 0.815 |  |
| [cross_S1.png](runs/C_files_U_n64_10deg_x/figures/cross_S1.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.109 | 0.910 |  |
| [cross_S2.png](runs/C_files_U_n64_10deg_x/figures/cross_S2.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.097 | 0.923 |  |
| [cross_S3.png](runs/C_files_U_n64_10deg_x/figures/cross_S3.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.106 | 0.955 |  |
| [cross_S4.png](runs/C_files_U_n64_10deg_x/figures/cross_S4.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.079 | 0.966 |  |
| [cross_S5.png](runs/C_files_U_n64_10deg_x/figures/cross_S5.png) | Bloch vs Original, same motion scan. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.128 | 0.930 |  |
| [cross_S6.png](runs/C_files_U_n64_10deg_x/figures/cross_S6.png) | Bloch vs Original, same motion scan. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol C. | 0.116 | 0.934 |  |
| [cross_S7.png](runs/C_files_U_n64_10deg_x/figures/cross_S7.png) | Bloch vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.103 | 0.934 |  |
| [cross_S8.png](runs/C_files_U_n64_10deg_x/figures/cross_S8.png) | Bloch vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol C. | 0.072 | 0.960 |  |
| [original_S1.png](runs/C_files_U_n64_10deg_x/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.442 | 0.813 |  |
| [original_S2.png](runs/C_files_U_n64_10deg_x/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.358 | 0.866 |  |
| [original_S3.png](runs/C_files_U_n64_10deg_x/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.447 | 0.657 |  |
| [original_S4.png](runs/C_files_U_n64_10deg_x/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.324 | 0.749 |  |
| [original_S5.png](runs/C_files_U_n64_10deg_x/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.511 | 0.714 |  |
| [original_S6.png](runs/C_files_U_n64_10deg_x/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol C. | 0.414 | 0.802 |  |
| [original_S7.png](runs/C_files_U_n64_10deg_x/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.429 | 0.784 |  |
| [original_S8.png](runs/C_files_U_n64_10deg_x/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol C. | 0.302 | 0.855 |  |

## `runs/C_files_T_n64_10deg_x/figures` (24 images)

Config T gives each tissue its own T1 and T2; Original has none. The `cross_*` images here therefore also show tissue contrast differences, not only motion.

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [bloch_S1.png](runs/C_files_T_n64_10deg_x/figures/bloch_S1.png) | Bloch (Config T): motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.427 | 0.740 |  |
| [bloch_S2.png](runs/C_files_T_n64_10deg_x/figures/bloch_S2.png) | Bloch (Config T): motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.350 | 0.785 |  |
| [bloch_S3.png](runs/C_files_T_n64_10deg_x/figures/bloch_S3.png) | Bloch (Config T): motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.427 | 0.622 |  |
| [bloch_S4.png](runs/C_files_T_n64_10deg_x/figures/bloch_S4.png) | Bloch (Config T): motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.308 | 0.715 |  |
| [bloch_S5.png](runs/C_files_T_n64_10deg_x/figures/bloch_S5.png) | Bloch (Config T): motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.497 | 0.656 |  |
| [bloch_S6.png](runs/C_files_T_n64_10deg_x/figures/bloch_S6.png) | Bloch (Config T): motion vs static. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol C. | 0.407 | 0.737 |  |
| [bloch_S7.png](runs/C_files_T_n64_10deg_x/figures/bloch_S7.png) | Bloch (Config T): motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.407 | 0.731 |  |
| [bloch_S8.png](runs/C_files_T_n64_10deg_x/figures/bloch_S8.png) | Bloch (Config T): motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol C. | 0.283 | 0.812 |  |
| [cross_S1.png](runs/C_files_T_n64_10deg_x/figures/cross_S1.png) | Bloch (Config T) vs Original, same motion scan. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.136 | 0.877 |  |
| [cross_S2.png](runs/C_files_T_n64_10deg_x/figures/cross_S2.png) | Bloch (Config T) vs Original, same motion scan. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.130 | 0.886 |  |
| [cross_S3.png](runs/C_files_T_n64_10deg_x/figures/cross_S3.png) | Bloch (Config T) vs Original, same motion scan. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.137 | 0.938 |  |
| [cross_S4.png](runs/C_files_T_n64_10deg_x/figures/cross_S4.png) | Bloch (Config T) vs Original, same motion scan. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.121 | 0.946 |  |
| [cross_S5.png](runs/C_files_T_n64_10deg_x/figures/cross_S5.png) | Bloch (Config T) vs Original, same motion scan. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.151 | 0.894 |  |
| [cross_S6.png](runs/C_files_T_n64_10deg_x/figures/cross_S6.png) | Bloch (Config T) vs Original, same motion scan. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol C. | 0.143 | 0.896 |  |
| [cross_S7.png](runs/C_files_T_n64_10deg_x/figures/cross_S7.png) | Bloch (Config T) vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.136 | 0.902 |  |
| [cross_S8.png](runs/C_files_T_n64_10deg_x/figures/cross_S8.png) | Bloch (Config T) vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol C. | 0.119 | 0.926 |  |
| [original_S1.png](runs/C_files_T_n64_10deg_x/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.442 | 0.813 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S1.png) |
| [original_S2.png](runs/C_files_T_n64_10deg_x/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.358 | 0.866 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S2.png) |
| [original_S3.png](runs/C_files_T_n64_10deg_x/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.447 | 0.657 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S3.png) |
| [original_S4.png](runs/C_files_T_n64_10deg_x/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.324 | 0.749 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S4.png) |
| [original_S5.png](runs/C_files_T_n64_10deg_x/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.511 | 0.714 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S5.png) |
| [original_S6.png](runs/C_files_T_n64_10deg_x/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol C. | 0.414 | 0.802 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S6.png) |
| [original_S7.png](runs/C_files_T_n64_10deg_x/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.429 | 0.784 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S7.png) |
| [original_S8.png](runs/C_files_T_n64_10deg_x/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol C. | 0.302 | 0.855 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S8.png) |

## `e2e_small_n/figures` (64 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [n16_C_mock_S1.png](e2e_small_n/figures/n16_C_mock_S1.png) | Mock (not real Bloch): motion vs static. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.686 | 0.613 |  |
| [n16_C_mock_S2.png](e2e_small_n/figures/n16_C_mock_S2.png) | Mock (not real Bloch): motion vs static. Cartesian, smooth ordering, drift motion. 16³, Protocol C. | 0.546 | 0.745 |  |
| [n16_C_mock_S3.png](e2e_small_n/figures/n16_C_mock_S3.png) | Mock (not real Bloch): motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.683 | 0.559 |  |
| [n16_C_mock_S4.png](e2e_small_n/figures/n16_C_mock_S4.png) | Mock (not real Bloch): motion vs static. Cartesian, non-smooth ordering, drift motion. 16³, Protocol C. | 0.386 | 0.829 |  |
| [n16_C_mock_S5.png](e2e_small_n/figures/n16_C_mock_S5.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.734 | 0.526 |  |
| [n16_C_mock_S6.png](e2e_small_n/figures/n16_C_mock_S6.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol C. | 0.496 | 0.770 |  |
| [n16_C_mock_S7.png](e2e_small_n/figures/n16_C_mock_S7.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.687 | 0.568 |  |
| [n16_C_mock_S8.png](e2e_small_n/figures/n16_C_mock_S8.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol C. | 0.349 | 0.869 |  |
| [n16_C_original_S1.png](e2e_small_n/figures/n16_C_original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.641 | 0.642 |  |
| [n16_C_original_S2.png](e2e_small_n/figures/n16_C_original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 16³, Protocol C. | 0.491 | 0.789 |  |
| [n16_C_original_S3.png](e2e_small_n/figures/n16_C_original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.645 | 0.604 |  |
| [n16_C_original_S4.png](e2e_small_n/figures/n16_C_original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 16³, Protocol C. | 0.339 | 0.873 |  |
| [n16_C_original_S5.png](e2e_small_n/figures/n16_C_original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.668 | 0.596 |  |
| [n16_C_original_S6.png](e2e_small_n/figures/n16_C_original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol C. | 0.418 | 0.839 |  |
| [n16_C_original_S7.png](e2e_small_n/figures/n16_C_original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.637 | 0.629 |  |
| [n16_C_original_S8.png](e2e_small_n/figures/n16_C_original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol C. | 0.314 | 0.904 |  |
| [n16_F_S1.png](e2e_small_n/figures/n16_F_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol F. | 0.641 | 0.642 |  |
| [n16_F_S2.png](e2e_small_n/figures/n16_F_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 16³, Protocol F. | 0.491 | 0.789 |  |
| [n16_F_S3.png](e2e_small_n/figures/n16_F_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol F. | 0.645 | 0.604 |  |
| [n16_F_S4.png](e2e_small_n/figures/n16_F_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 16³, Protocol F. | 0.339 | 0.873 |  |
| [n16_F_S5.png](e2e_small_n/figures/n16_F_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol F. | 0.644 | 0.628 |  |
| [n16_F_S6.png](e2e_small_n/figures/n16_F_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol F. | 0.397 | 0.859 |  |
| [n16_F_S7.png](e2e_small_n/figures/n16_F_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol F. | 0.632 | 0.639 |  |
| [n16_F_S8.png](e2e_small_n/figures/n16_F_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol F. | 0.316 | 0.906 |  |
| [n16_cross_S1.png](e2e_small_n/figures/n16_cross_S1.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.237 | 0.940 |  |
| [n16_cross_S2.png](e2e_small_n/figures/n16_cross_S2.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, smooth ordering, drift motion. 16³, Protocol C. | 0.212 | 0.952 |  |
| [n16_cross_S3.png](e2e_small_n/figures/n16_cross_S3.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.215 | 0.940 |  |
| [n16_cross_S4.png](e2e_small_n/figures/n16_cross_S4.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, non-smooth ordering, drift motion. 16³, Protocol C. | 0.158 | 0.968 |  |
| [n16_cross_S5.png](e2e_small_n/figures/n16_cross_S5.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.276 | 0.918 |  |
| [n16_cross_S6.png](e2e_small_n/figures/n16_cross_S6.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol C. | 0.243 | 0.937 |  |
| [n16_cross_S7.png](e2e_small_n/figures/n16_cross_S7.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.246 | 0.929 |  |
| [n16_cross_S8.png](e2e_small_n/figures/n16_cross_S8.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol C. | 0.143 | 0.975 |  |
| [n32_C_mock_S1.png](e2e_small_n/figures/n32_C_mock_S1.png) | Mock (not real Bloch): motion vs static. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.620 | 0.636 |  |
| [n32_C_mock_S2.png](e2e_small_n/figures/n32_C_mock_S2.png) | Mock (not real Bloch): motion vs static. Cartesian, smooth ordering, drift motion. 32³, Protocol C. | 0.510 | 0.735 |  |
| [n32_C_mock_S3.png](e2e_small_n/figures/n32_C_mock_S3.png) | Mock (not real Bloch): motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.616 | 0.586 |  |
| [n32_C_mock_S4.png](e2e_small_n/figures/n32_C_mock_S4.png) | Mock (not real Bloch): motion vs static. Cartesian, non-smooth ordering, drift motion. 32³, Protocol C. | 0.440 | 0.746 |  |
| [n32_C_mock_S5.png](e2e_small_n/figures/n32_C_mock_S5.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.663 | 0.575 |  |
| [n32_C_mock_S6.png](e2e_small_n/figures/n32_C_mock_S6.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol C. | 0.564 | 0.674 |  |
| [n32_C_mock_S7.png](e2e_small_n/figures/n32_C_mock_S7.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.608 | 0.608 |  |
| [n32_C_mock_S8.png](e2e_small_n/figures/n32_C_mock_S8.png) | Mock (not real Bloch): motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol C. | 0.420 | 0.771 |  |
| [n32_C_original_S1.png](e2e_small_n/figures/n32_C_original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.586 | 0.677 |  |
| [n32_C_original_S2.png](e2e_small_n/figures/n32_C_original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 32³, Protocol C. | 0.474 | 0.781 |  |
| [n32_C_original_S3.png](e2e_small_n/figures/n32_C_original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.586 | 0.627 |  |
| [n32_C_original_S4.png](e2e_small_n/figures/n32_C_original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 32³, Protocol C. | 0.417 | 0.777 |  |
| [n32_C_original_S5.png](e2e_small_n/figures/n32_C_original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.619 | 0.626 |  |
| [n32_C_original_S6.png](e2e_small_n/figures/n32_C_original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol C. | 0.527 | 0.720 |  |
| [n32_C_original_S7.png](e2e_small_n/figures/n32_C_original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.573 | 0.655 |  |
| [n32_C_original_S8.png](e2e_small_n/figures/n32_C_original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol C. | 0.394 | 0.806 |  |
| [n32_F_S1.png](e2e_small_n/figures/n32_F_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol F. | 0.586 | 0.677 |  |
| [n32_F_S2.png](e2e_small_n/figures/n32_F_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 32³, Protocol F. | 0.474 | 0.781 |  |
| [n32_F_S3.png](e2e_small_n/figures/n32_F_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol F. | 0.586 | 0.627 |  |
| [n32_F_S4.png](e2e_small_n/figures/n32_F_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 32³, Protocol F. | 0.417 | 0.777 |  |
| [n32_F_S5.png](e2e_small_n/figures/n32_F_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol F. | 0.599 | 0.651 |  |
| [n32_F_S6.png](e2e_small_n/figures/n32_F_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol F. | 0.502 | 0.750 |  |
| [n32_F_S7.png](e2e_small_n/figures/n32_F_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol F. | 0.574 | 0.665 |  |
| [n32_F_S8.png](e2e_small_n/figures/n32_F_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol F. | 0.400 | 0.816 |  |
| [n32_cross_S1.png](e2e_small_n/figures/n32_cross_S1.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.162 | 0.946 |  |
| [n32_cross_S2.png](e2e_small_n/figures/n32_cross_S2.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, smooth ordering, drift motion. 32³, Protocol C. | 0.150 | 0.952 |  |
| [n32_cross_S3.png](e2e_small_n/figures/n32_cross_S3.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.149 | 0.957 |  |
| [n32_cross_S4.png](e2e_small_n/figures/n32_cross_S4.png) | Mock (not real Bloch) vs Original, same motion scan. Cartesian, non-smooth ordering, drift motion. 32³, Protocol C. | 0.121 | 0.967 |  |
| [n32_cross_S5.png](e2e_small_n/figures/n32_cross_S5.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.188 | 0.940 |  |
| [n32_cross_S6.png](e2e_small_n/figures/n32_cross_S6.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol C. | 0.165 | 0.950 |  |
| [n32_cross_S7.png](e2e_small_n/figures/n32_cross_S7.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.165 | 0.950 |  |
| [n32_cross_S8.png](e2e_small_n/figures/n32_cross_S8.png) | Mock (not real Bloch) vs Original, same motion scan. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol C. | 0.128 | 0.967 |  |

## `runs/C_files_U_n64_10deg_x_cartesian/figures` (12 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [bloch_S1.png](runs/C_files_U_n64_10deg_x_cartesian/figures/bloch_S1.png) | Bloch: motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.459 | 0.736 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/bloch_S1.png) |
| [bloch_S2.png](runs/C_files_U_n64_10deg_x_cartesian/figures/bloch_S2.png) | Bloch: motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.377 | 0.791 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/bloch_S2.png) |
| [bloch_S3.png](runs/C_files_U_n64_10deg_x_cartesian/figures/bloch_S3.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.461 | 0.620 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/bloch_S3.png) |
| [bloch_S4.png](runs/C_files_U_n64_10deg_x_cartesian/figures/bloch_S4.png) | Bloch: motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.332 | 0.718 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/bloch_S4.png) |
| [cross_S1.png](runs/C_files_U_n64_10deg_x_cartesian/figures/cross_S1.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.109 | 0.910 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/cross_S1.png) |
| [cross_S2.png](runs/C_files_U_n64_10deg_x_cartesian/figures/cross_S2.png) | Bloch vs Original, same motion scan. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.097 | 0.923 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/cross_S2.png) |
| [cross_S3.png](runs/C_files_U_n64_10deg_x_cartesian/figures/cross_S3.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.106 | 0.955 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/cross_S3.png) |
| [cross_S4.png](runs/C_files_U_n64_10deg_x_cartesian/figures/cross_S4.png) | Bloch vs Original, same motion scan. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.079 | 0.966 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/cross_S4.png) |
| [original_S1.png](runs/C_files_U_n64_10deg_x_cartesian/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.442 | 0.813 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S1.png) |
| [original_S2.png](runs/C_files_U_n64_10deg_x_cartesian/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.358 | 0.866 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S2.png) |
| [original_S3.png](runs/C_files_U_n64_10deg_x_cartesian/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.447 | 0.657 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S3.png) |
| [original_S4.png](runs/C_files_U_n64_10deg_x_cartesian/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.324 | 0.749 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S4.png) |

## `runs/C_original_n16_10deg_x_F8/figures` (8 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [original_S1.png](runs/C_original_n16_10deg_x_F8/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.641 | 0.642 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S1.png) |
| [original_S2.png](runs/C_original_n16_10deg_x_F8/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 16³, Protocol C. | 0.491 | 0.789 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S2.png) |
| [original_S3.png](runs/C_original_n16_10deg_x_F8/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.645 | 0.604 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S3.png) |
| [original_S4.png](runs/C_original_n16_10deg_x_F8/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 16³, Protocol C. | 0.339 | 0.873 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S4.png) |
| [original_S5.png](runs/C_original_n16_10deg_x_F8/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol C. | 0.668 | 0.596 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S5.png) |
| [original_S6.png](runs/C_original_n16_10deg_x_F8/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol C. | 0.418 | 0.839 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S6.png) |
| [original_S7.png](runs/C_original_n16_10deg_x_F8/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol C. | 0.637 | 0.629 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S7.png) |
| [original_S8.png](runs/C_original_n16_10deg_x_F8/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol C. | 0.314 | 0.904 | [C_files_U_n16_10deg_x](runs/C_files_U_n16_10deg_x/figures/original_S8.png) |

## `runs/C_original_n32_10deg_x_F8/figures` (8 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [original_S1.png](runs/C_original_n32_10deg_x_F8/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.586 | 0.677 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S1.png) |
| [original_S2.png](runs/C_original_n32_10deg_x_F8/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 32³, Protocol C. | 0.474 | 0.781 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S2.png) |
| [original_S3.png](runs/C_original_n32_10deg_x_F8/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.586 | 0.627 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S3.png) |
| [original_S4.png](runs/C_original_n32_10deg_x_F8/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 32³, Protocol C. | 0.417 | 0.777 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S4.png) |
| [original_S5.png](runs/C_original_n32_10deg_x_F8/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol C. | 0.619 | 0.626 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S5.png) |
| [original_S6.png](runs/C_original_n32_10deg_x_F8/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol C. | 0.527 | 0.720 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S6.png) |
| [original_S7.png](runs/C_original_n32_10deg_x_F8/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol C. | 0.573 | 0.655 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S7.png) |
| [original_S8.png](runs/C_original_n32_10deg_x_F8/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol C. | 0.394 | 0.806 | [C_files_U_n32_10deg_x](runs/C_files_U_n32_10deg_x/figures/original_S8.png) |

## `runs/C_original_n64_10deg_x_F100/figures` (8 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [original_S1.png](runs/C_original_n64_10deg_x_F100/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.442 | 0.813 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S1.png) |
| [original_S2.png](runs/C_original_n64_10deg_x_F100/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol C. | 0.358 | 0.866 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S2.png) |
| [original_S3.png](runs/C_original_n64_10deg_x_F100/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.447 | 0.657 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S3.png) |
| [original_S4.png](runs/C_original_n64_10deg_x_F100/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol C. | 0.324 | 0.749 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S4.png) |
| [original_S5.png](runs/C_original_n64_10deg_x_F100/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol C. | 0.511 | 0.714 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S5.png) |
| [original_S6.png](runs/C_original_n64_10deg_x_F100/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol C. | 0.414 | 0.802 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S6.png) |
| [original_S7.png](runs/C_original_n64_10deg_x_F100/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol C. | 0.429 | 0.784 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S7.png) |
| [original_S8.png](runs/C_original_n64_10deg_x_F100/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol C. | 0.302 | 0.855 | [C_files_U_n64_10deg_x](runs/C_files_U_n64_10deg_x/figures/original_S8.png) |

## `runs/F_original_n16_10deg_x_F8/figures` (8 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [original_S1.png](runs/F_original_n16_10deg_x_F8/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 16³, Protocol F. | 0.641 | 0.642 |  |
| [original_S2.png](runs/F_original_n16_10deg_x_F8/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 16³, Protocol F. | 0.491 | 0.789 |  |
| [original_S3.png](runs/F_original_n16_10deg_x_F8/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 16³, Protocol F. | 0.645 | 0.604 |  |
| [original_S4.png](runs/F_original_n16_10deg_x_F8/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 16³, Protocol F. | 0.339 | 0.873 |  |
| [original_S5.png](runs/F_original_n16_10deg_x_F8/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 16³, Protocol F. | 0.644 | 0.628 |  |
| [original_S6.png](runs/F_original_n16_10deg_x_F8/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 16³, Protocol F. | 0.397 | 0.859 |  |
| [original_S7.png](runs/F_original_n16_10deg_x_F8/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 16³, Protocol F. | 0.632 | 0.639 |  |
| [original_S8.png](runs/F_original_n16_10deg_x_F8/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 16³, Protocol F. | 0.316 | 0.906 |  |

## `runs/F_original_n32_10deg_x_F8/figures` (8 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [original_S1.png](runs/F_original_n32_10deg_x_F8/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 32³, Protocol F. | 0.586 | 0.677 |  |
| [original_S2.png](runs/F_original_n32_10deg_x_F8/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 32³, Protocol F. | 0.474 | 0.781 |  |
| [original_S3.png](runs/F_original_n32_10deg_x_F8/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 32³, Protocol F. | 0.586 | 0.627 |  |
| [original_S4.png](runs/F_original_n32_10deg_x_F8/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 32³, Protocol F. | 0.417 | 0.777 |  |
| [original_S5.png](runs/F_original_n32_10deg_x_F8/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 32³, Protocol F. | 0.599 | 0.651 |  |
| [original_S6.png](runs/F_original_n32_10deg_x_F8/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 32³, Protocol F. | 0.502 | 0.750 |  |
| [original_S7.png](runs/F_original_n32_10deg_x_F8/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 32³, Protocol F. | 0.574 | 0.665 |  |
| [original_S8.png](runs/F_original_n32_10deg_x_F8/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 32³, Protocol F. | 0.400 | 0.816 |  |

## `runs/F_original_n64_10deg_x_F100/figures` (8 images)

| Image | Description | NRMSE | SSIM | Identical to |
|---|---|---|---|---|
| [original_S1.png](runs/F_original_n64_10deg_x_F100/figures/original_S1.png) | Original: motion vs static. Cartesian, smooth ordering, instantaneous motion. 64³, Protocol F. | 0.442 | 0.813 |  |
| [original_S2.png](runs/F_original_n64_10deg_x_F100/figures/original_S2.png) | Original: motion vs static. Cartesian, smooth ordering, drift motion. 64³, Protocol F. | 0.358 | 0.866 |  |
| [original_S3.png](runs/F_original_n64_10deg_x_F100/figures/original_S3.png) | Original: motion vs static. Cartesian, non-smooth ordering, instantaneous motion. 64³, Protocol F. | 0.447 | 0.657 |  |
| [original_S4.png](runs/F_original_n64_10deg_x_F100/figures/original_S4.png) | Original: motion vs static. Cartesian, non-smooth ordering, drift motion. 64³, Protocol F. | 0.324 | 0.749 |  |
| [original_S5.png](runs/F_original_n64_10deg_x_F100/figures/original_S5.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, instantaneous motion. 64³, Protocol F. | 0.482 | 0.753 |  |
| [original_S6.png](runs/F_original_n64_10deg_x_F100/figures/original_S6.png) | Original: motion vs static. Stack-of-Stars, smooth ordering, drift motion. 64³, Protocol F. | 0.388 | 0.829 |  |
| [original_S7.png](runs/F_original_n64_10deg_x_F100/figures/original_S7.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, instantaneous motion. 64³, Protocol F. | 0.428 | 0.796 |  |
| [original_S8.png](runs/F_original_n64_10deg_x_F100/figures/original_S8.png) | Original: motion vs static. Stack-of-Stars, non-smooth ordering, drift motion. 64³, Protocol F. | 0.301 | 0.869 |  |
