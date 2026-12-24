# motion — rigid motion modelling (Team 08)

Only NumPy/SciPy required (pandas for `to_table`, matplotlib for `visualize`).
Run tests from the project folder: `python -m pytest motion`.

## Conventions
- Pose = `(tx, ty, tz, rx, ry, rz)`, rotations in **degrees**, translations in **voxels**; array axes 0/1/2.
- `R = Rz @ Ry @ Rx`; `M = T(center + t) · R · T(−center)`, **center = shape/2**.
- **Direction:** `scipy.ndimage.affine_transform(vol, M)` maps output → input coords, so the image
  at frame t is the phantom moved by **M⁻¹**. The Bloch simulator must move spins with
  `p' = M⁻¹ p` (`spin_transform`). `pose_to_matrix` = reference M.
- Pose is constant within a motion frame; `frame = acq_position // readouts_per_frame`.
- Realistic motion is a separate path (`apply_realistic_volume`, matrices not centred, translation ×0.5, units unverified).

## Axis quirk (copied from the reference)
| `rot_axis` | pose column | rotates about array axis |
|---|---|---|
| `'z'` | `rx` (3) | 0 |
| `'y'` | `ry` (4) | 1 |
| `'x'` | `rz` (5) | 2 |

Poses act on `(z, y, x)` arrays, so each label rotates about the simulator axis of the same name.
Bloch volumes are `(x, y, z)`: transpose them before applying a pose. `transforms.ARRAY_TO_BLOCH`
= `{0: "z", 1: "y", 2: "x"}` holds this mapping, the same as `kspace.sync.AXIS_FLIP`.

## Open items
- Ground truth for tests is `motion/tests/reference.py` (verbatim spec Appendix B). Not checked against the
  GitLab repo itself, only against the spec's copy.
- Interpolation: the reference calls `affine_transform` with scipy's default `order=3`; `apply_pose_volume`
  defaults to `order=1` (spec) - pass `order=3` to reproduce the reference images. `apply_realistic_volume`
  defaults to 3 and has `transpose=False` for the location-shift script's variant.
- Euler angles follow the reference `get_params_from_affine_matrix` exactly (no gimbal-lock handling).
- `circshift` = `np.roll(poses, int(circshift*F), axis=0)` (App. A.1).
- Spokes per frame use `ceil((N*pi/2)/F)` (App. A.3).
- Pilot size (n=49 vs 50 for 64³) and magnitude/axis defaults: team decision (spec §12).

## Example
```python
import numpy as np
from motion import MotionEngine, instantaneous, readouts_per_frame
prof = instantaneous(5, rot_axis="z")             # Medium, ±5° at mid-scan
eng = MotionEngine(prof, (64, 64, 64))
rpf = readouts_per_frame("cartesian", 64)         # 41
acq = np.random.default_rng(0).permutation(64*64) # acquisition position of each readout
table = eng.to_table(acq, rpf)                    # shared contract with Bloch / k-space
```
