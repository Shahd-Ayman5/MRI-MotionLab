# Extra k-space figures

These figures show the k-space data we already saved, in more ways than the usual log-magnitude picture. The script only reads the saved files. It does not simulate, reconstruct or change anything.

```
python visualization_analysis/visualize_kspace.py              # Config U, 64³ (the figures here)
python visualization_analysis/visualize_kspace.py --tissue T   # Config T, 64³
```

It needs NumPy and Matplotlib. Running it again overwrites only the figures of that configuration in `figures/`.

## Data

Files: `Output/acquisition/S*_U_64*.npz` (real Bloch simulation, 64³, rotation of ±10° about x). Config U and the 10° motion about x are still marked provisional in the files' records.

| | Cartesian (S1–S4, S9) | Stack-of-Stars (S5–S8, two S9 files) |
|---|---|---|
| Gridded `kspace` in the file | Yes, `(64, 64, 64)`, complex64, axes `(kx, ky, kz)`, centre at index 32 | **No** |
| Raw `signal` | `(4096, 64)`, complex64 | `(12800, 181)`, complex64: 200 spokes × 64 kz levels |
| Slice shown | kx = 0: one sample from every readout | kz = 0: all 200 spokes of one level |
| How it is drawn | One pixel per grid sample | One cell per measured sample, at its saved `(kx, ky)` |

- **No gridding was used.** Each Stack-of-Stars cell reaches halfway to the neighbouring samples and has the colour of one sample. Nothing is averaged or interpolated.
- About 21 % of the Stack-of-Stars samples have `valid = False` (outside the ±32 square). They are left out.
- k is in units of 1/FOV. Signal values are in the simulator's own units and are not normalized.
- Each quantity has one fixed colour scale for all scenarios and both trajectories.

## Figures

Names end in `_cartesian_U_64` or `_sos_U_64`. A, B and C show the static scan S9 (for Stack-of-Stars, the smooth order).

| Figure | Shows | What to notice |
|---|---|---|
| `A_linear_vs_log` | \|S\| on a linear and a log scale | On the linear scale only the centre is visible: it is about 438, while the median is about 2 (Cartesian) or 3 (Stack-of-Stars). The log scale shows the rest |
| `B_phase` | `np.angle(S)`, −π to +π, cyclic colours | Rings that alternate between about 0 and ±π, where the signal changes sign |
| `C_real_imag` | Real and imaginary parts: linear (top), signed log (bottom) | The real part is much larger near the centre. White means zero |
| `D1_motion_magnitude` | Top: \|S\|. Bottom: \|S − S9\| | The top row looks almost the same in every scenario. The bottom row shows the change |
| `D2_motion_phase` | Top: phase. Bottom: phase change, `np.angle(S · conj(S9))` | Dark means no phase change. The change is mostly in the outer k-space |
| `D3_motion_real_imag` | Real (top) and imaginary (bottom), signed log | The rings break up in S3, S4 and S8, where neighbouring samples were measured at different head angles |

Each moving scan is compared with its own static scan: S1–S4 with `S9_cartesian`, S5–S6 with `S9_sos_smooth`, S7–S8 with `S9_sos_nonsmooth`.

Patterns in the change maps:

- **S2 and S6** (smooth order, drift) have a band with little change. Those samples were measured in the middle of the scan, when the head was near 0°.
- **S8** (non-smooth order, drift) has the same effect as separate light spokes, because the spokes measured near 0° are spread over all angles.
- **S5–S8** change very little along ky = 0. The head turns about x, and that rotation leaves the kx axis in place.

## Size of the change

`figures/change_from_S9_U_64.csv` gives ‖S − S9‖ / ‖S9‖, for the slice and for all measured samples. The "magnitude only" columns ignore the phase.

| All samples | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 |
|---|---|---|---|---|---|---|---|---|
| Complex change | 0.574 | 0.459 | 0.573 | 0.466 | 0.166 | 0.135 | 0.167 | 0.130 |
| Magnitude only | 0.388 | 0.305 | 0.388 | 0.320 | 0.119 | 0.097 | 0.119 | 0.094 |

**Do not use these numbers to say Stack-of-Stars is less sensitive to motion than Cartesian.** Every spoke measures the bright centre again, so the centre, which changes little, weighs more in the Stack-of-Stars sum. Compare trajectories with the reconstructed images instead.

## Limits

- Each figure is one slice of a 3D data set. The Cartesian and Stack-of-Stars slices are different planes, so do not compare them point by point.
- Phase means little where the magnitude is very small: a tiny change can turn it by a large angle. Read `D2` together with `D1`.
- In the \|S − S9\| maps, values below 0.01 all have the lightest colour.
- There is no non-smooth static Cartesian file. S3 and S4 use the smooth `S9_cartesian`.
