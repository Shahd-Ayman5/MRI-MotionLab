# Motion Modeling Module — Implementation Spec

**Project:** Bloch-Based MRI Simulation of Motion-Induced Artifacts (Team 08)
**Owner:** Person 3 (Motion Modeling)
**Reference:** Schauman et al., MRM 2025, doi:10.1002/mrm.70132
**Reference code:** gitlab.com/neuromr_karolinska/motion_sampling_plots (folder `paper/`, commit `cfa3baaa`)
**Data (realistic profiles):** doi:10.5281/zenodo.15697609 → `data/motion_targets/motion_real_XX.json`

Values marked **[ref: file:function]** were read from the reference code.
Our implementation must give the **same poses** as the reference for the same inputs.

---

## 1. Goal

Build a Python module that describes rigid patient motion over time and gives the
**pose for each readout**. The Bloch simulator and the k-space module use it.

---

## 2. Scope

| In scope (pilot) | Later (extension) |
|---|---|
| Rotation only, about the phantom center | Translation (realistic motion) |
| Instantaneous and drift motion | Realistic motion from recorded profiles |
| 64³ phantom | 130³ (reference size) |

The pose is **constant within a motion frame**. Every readout in a frame uses that frame's pose.
Motion inside a readout is a known limitation.

---

## 3. Reference parameters (extracted)

All from `paper/motion_sampling_simulations.py` unless noted.

| Parameter | Reference value | Source |
|---|---|---|
| Number of motion frames `F` | **100** | `generate_phantom(num_frames=100)`, `save_motion_pattern(100, …)` |
| Motion magnitude `θ` | **Large = 10°, Medium = 5°, Small = 1.5°** | `main()` |
| Magnitudes / axes run in the paper | all 3 magnitudes × axes **x, y, z** | `generate_sim_data.sh` |
| Instantaneous | **−θ for frames `t < F·0.5`, +θ after** → total jump = **2θ**, at mid-scan | `create_motion_pattern`, `inst_fraction=0.5` |
| Drift | **`np.linspace(−θ, +θ, F)`** → total range 2θ, linear | `create_motion_pattern` |
| No-motion | all zeros | — |
| Translation (inst./drift) | **0** | — |
| Rotation matrix | `R = Rz @ Ry @ Rx`, right-handed, angles in degrees | `create_affine_transform_matrix` |
| Rotation center | **`center = shape / 2`** (not `(N−1)/2`) | `create_affine_transform_matrix` |
| Homogeneous matrix | `T(center + t) · R · T(−center)` | `create_affine_transform_matrix` |
| Applied with | `scipy.ndimage.affine_transform(vol, M)` — see §4 note on direction | `create_motion_pattern` |
| Phantom | `sp.resize(|sp.shepp_logan((n,n,n))|, (int(1.3n),)*3)`; paper `n = 100` → **130³**. SigPy `resize` enlarges by **centred zero-padding** (no interpolation), so the object stays n³ inside a 1.3n³ grid. Use `sp.resize` itself; don't re-implement it | `generate_phantom` |
| Saved pose columns | `[tx, ty, tz, rx, ry, rz]` per frame, shape `(F, 6)` → `Motion_<type><suffix>.npy` | `save_motion_pattern` |
| Pilot test pair (exploratory)| also inst. jump at fraction 0.1/0.5 with circular shift 0/0.25/0.40 | `motion_sampling_location_shift_sim.py` |

### Axis-naming quirk (important)
The `--rot_axis` label does **not** match the parameter slot of the same name:

| `rot_axis` | Angle placed in slot | Rotates about array axis |
|---|---|---|
| `'z'` | `rx` (column 3) | **axis 0** |
| `'y'` | `ry` (column 4) | axis 1 |
| `'x'` | `rz` (column 5) | **axis 2** |

So the reference treats array axis 0 as "z". Copy this mapping exactly and keep the
label `rot_axis` with the reference meaning. Unit test U2 fixes it.

**Alignment with the Bloch simulator:** write one explicit table in `transforms.py`,
`ARRAY_TO_BLOCH = {0: ?, 1: ?, 2: ?}`, which gives the array axis → simulator axis (x/y/z).
Fill it in with the Bloch/k-space owners, using the axis order the phantom has when it is loaded into the simulator.
Every conversion between the two systems must go through this table (test U14).

### Realistic motion (separate code path — do not reuse the synthetic path)
- Includes **both rotation and translation**.
- File: JSON, `data['MotionData'][0]` with keys `M11…M34` (3×4 rigid matrix per sample) and `TimeStamp`.
- Subsample to F frames: `step = len(M11) // F`; frame `t` uses sample `t·step`.
- Translation column used as **`0.5 · M14/M24/M34`**. The units and the reason for the 0.5 factor are **not stated** in the code. Keep the factor as a named parameter (`trans_scale=0.5`) and don't assume mm or voxels until it's checked (§11).
- The matrix is used **as is**: no `T(center)·R·T(−center)` wrapping. So its rotation is about the array origin of the transposed volume, unless the recorded matrix already includes the centring. Don't assume either; test it (U15).
- Applied in **reversed axis order**: `transpose(vol,(2,1,0))` → affine → transpose back.
- Implement it as its own function, `apply_realistic_volume(vol, M)`. Only treat it as equivalent to the synthetic path after U15 shows that it is.
- Saved params: `get_params_from_affine_matrix` → `(tx,ty,tz,rx,ry,rz)`, then columns reordered `[2,1,0,5,4,3]`.
- Paper uses `motion_real_00.json`.
- `make_motion_recordings.py` (in-vivo only) resamples the same JSON to one pose per readout
  with `step = len/num_readouts` and **no** halving. Not used for the simulation, but the loader should support both.

---

## 4. Conventions for our code

- **Units:** degrees in the public API. Translation in **voxels** (same as the reference).
  An optional `voxel_size_mm` converts to mm for the Bloch simulator.
- **Axes:** array axes (0, 1, 2), exactly as in the reference. No re-labelling.
- **Pose:** `(tx, ty, tz, rx, ry, rz)`. This is the reference column order.
- **Direction (must be documented and tested):** `scipy.ndimage.affine_transform(vol, M)`
  maps *output* coordinates to *input* coordinates. The image at frame t is therefore the
  phantom moved by **M⁻¹**. For spin positions, the Bloch simulator must use
  `p' = M⁻¹ · p` so it matches the reference images.
  Implement `pose_to_matrix(...)` (= reference M) and `spin_transform(...)` (= M⁻¹).
  Test U12 checks that both paths give the same image.
- **Center:** `shape/2`, the same as the reference. Changing it would shift results by half a voxel.

---

## 5. Frame → readout mapping (from `generate_kspace` / `save_sampling_pattern`)

`N` = image size (after padding), `F` = 100. Each frame gets one **contiguous block** of readouts
in acquisition order. The pose is constant within the block.

| Trajectory (ref name) | Readouts per frame | Order inside the scan |
|---|---|---|
| Cartesian (`Cartesian`) | `ceil(N² / F)` phase-encode lines (ky,kz) | **Smooth:** raster order of the N² lines (then axes 1↔2 swapped). **Non-smooth:** `np.random.default_rng(0).permutation(N²)` |
| Stack-of-Stars (`Hybrid`) | `ceil((N·π/2) / F)` spokes, **all kz partitions** of each spoke in the same frame | **Smooth:** `tiny_level=0` (uniform 180°/n). **Non-smooth:** tiny golden angle, `tiny_level=3` |
| Kooshball (`Non-Cartesian`) | `ceil(N²·π/2 / F)` spokes | **Smooth:** `tiny_level=0` spiral. **Non-smooth:** 3D golden, `tiny_level=3` |

Rule: `frame(readout) = acq_position // readouts_per_frame`.

**Unit of assignment = one readout, never one k-space sample.** All samples on a
Cartesian line or a radial spoke get the same frame. For Stack-of-Stars, every kz partition of a
spoke also gets the spoke's frame (the reference FFTs along kz inside the frame). Motion is never
interpolated along a readout.
The last frame may be partly empty because of `ceil`. This matches the reference.

The k-space module owns the trajectory and order. The motion module only needs
`readouts_per_frame` and the acquisition position of each readout.

---

## 6. Package layout

```
motion/
├── __init__.py
├── transforms.py      # rotation matrices, pose ↔ matrix, apply to points/volumes
├── profiles.py        # static, instantaneous, drift, realistic → MotionProfile
├── loader.py          # reference .npy, reference JSON, CSV; export
├── engine.py          # MotionEngine: profile + readout order → pose per readout
├── formulations.py    # rotation-angle vs per-spin displacement
├── visualize.py       # plots
└── tests/
```

Only NumPy and SciPy are required. Matplotlib is used only in `visualize.py`.
No dependency on MRzero or SigPy inside this module.

---

## 7. Data structure

```python
@dataclass
class MotionProfile:
    poses: np.ndarray   # (F, 6) [tx, ty, tz, rx, ry, rz]; deg, voxels
    kind: str           # "No-motion" | "Instantaneous" | "Drift" | "Realistic"
    meta: dict          # theta, rot_axis, inst_fraction, source file, ...
```

---

## 8. Functions

### `transforms.py`
| Function | What it does |
|---|---|
| `rotation_matrix(rx, ry, rz)` | `Rz @ Ry @ Rx`, degrees (same as the reference) |
| `pose_to_matrix(pose, shape)` | 4×4, identical to `create_affine_transform_matrix` |
| `matrix_to_pose(M, shape)` | Inverse of `pose_to_matrix`. Angles use the reference Euler formulas. The translation **cannot** be read from the last column, because the rotation is centred: with `b = M[:3,3]`, `c = shape/2`, the translation is **`t = b − c + R·c`** |
| `ref_params_from_matrix(M)` | Exact copy of the reference `get_params_from_affine_matrix` (reads the last column directly). Only for realistic matrices, which are not centred |
| `apply_pose_volume(vol, pose, order=1)` | `affine_transform(vol, pose_to_matrix(...))` (reference path) |
| `spin_transform(points, pose, shape)` | Applies M⁻¹ to the spin positions (Bloch path) |

### `profiles.py`
| Function | Default (reference) |
|---|---|
| `static(F=100)` | zeros |
| `instantaneous(theta, rot_axis='z', F=100, inst_fraction=0.5, circshift=0.0)` | −θ / +θ step, then `np.roll(…, int(circshift·F), axis=0)` (App. A) |
| `drift(theta, rot_axis='z', F=100)` | `linspace(−θ, θ, F)` |
| `realistic(json_path, F=100)` | reference subsampling and 0.5 translation scaling |
| `MAGNITUDES = {"Large": 10, "Medium": 5, "Small": 1.5}` | |

### `loader.py`
- `load_reference_npy(path)` → `MotionProfile` (reads `Motion_*.npy` (F,6) directly).
- `load_reference_json(path, F, per_readout=False)`.
- `load_csv` / `export(profile, path)` (`.npy` and `.csv`).
- Checks: shape `(F,6)`, no NaNs, angle units are degrees.

### `engine.py` — `MotionEngine`
```python
eng = MotionEngine(profile, shape)
eng.frame_of_readout(acq_position, readouts_per_frame) -> (R,)
eng.pose_per_readout(acq_position, readouts_per_frame) -> (R, 6)
eng.matrices_per_readout(...) -> (R, 4, 4)
eng.to_table() -> DataFrame[readout_idx, acq_pos, frame, tx, ty, tz, rx, ry, rz]
```
The pose table is the **shared contract** with the Bloch and k-space modules.

### `formulations.py`
1. **Rotation-angle:** pass `M⁻¹` per readout to the simulator.
2. **Per-spin displacement:** pass `Δp_i = M⁻¹·p_i − p_i` per spin.

`compare_formulations(points, engine)` → max and mean difference (< 1e-9 voxels).

### `visualize.py`
`plot_profile`, `plot_pose_vs_readout`, `plot_phantom_poses` (central slices). Saves PNG files.

---

## 9. Unit tests (pytest)

| # | Test | Pass if |
|---|---|---|
| U1 | `rotation_matrix` is orthonormal, det = +1 | < 1e-12 |
| U2 | Axis quirk: `rot_axis='z'` → only column 3 is non-zero and the rotation keeps array axis 0 fixed | exact |
| U3 | `pose_to_matrix` equals the reference `create_affine_transform_matrix` (copied into the test) | < 1e-12 |
| U4 | `matrix_to_pose(pose_to_matrix(p)) == p` | < 1e-9 |
| U5 | The center `shape/2` does not move | < 1e-12 |
| U6 | Instantaneous θ=5: frames 0–49 = −5°, 50–99 = +5° | exact |
| U7 | Drift θ=5: equals `linspace(−5, 5, 100)` | < 1e-12 |
| U8 | Our profiles equal the reference `save_motion_pattern` output (logic copied into the test) for all 3 magnitudes × 3 axes | exact |
| U9 | Pose per readout matches the prescribed profile | **< 0.05°** (proposal T3) |
| U10 | Frame mapping: Cartesian N=64 gives `ceil(4096/100)=41` lines per frame; the first block is frame 0 | exact |
| U11 | The two formulations agree | < 1e-9 voxels |
| U12 | Volume path (`affine_transform`) equals spin path (`spin_transform` + resampling) on a sphere phantom | NRMSE < 1% |
| U13 | Realistic JSON: subsampling and 0.5 translation scaling match the reference | < 1e-12 |
| U14 | **Rotation direction:** +5° about each axis moves a known off-centre point the expected way, in array coordinates *and* after `ARRAY_TO_BLOCH` | exact sign, < 1e-9 |
| U15 | **Realistic conversion:** `apply_realistic_volume` equals the reference transpose → affine → transpose on a test volume; also report whether its rotation centre is the origin or the centre | NRMSE < 1e-6 |
| U16 | **Translation:** a pure translation pose shifts a point by exactly `t`; `matrix_to_pose` recovers `t` with a non-zero rotation (`t = b − c + Rc`) | < 1e-9 |
| U17 | **Profile integrity:** shape `(F,6)`, finite, F = 100; instantaneous has exactly 2 distinct values; drift is monotonic; no-motion is all zeros | exact |
| U18 | **Readout coverage:** every readout gets exactly one frame; frames are non-decreasing in acquisition order; no frame index ≥ F; the number of readouts in each frame equals `readouts_per_frame` (except a shorter last frame) | exact |

---

## 10. Deliverables checklist

- [ ] Motion engine (`engine.py`)
- [ ] Motion profile loader (`loader.py`)
- [ ] Rotation and displacement functions (`transforms.py`, `formulations.py`)
- [ ] Motion visualization (`visualize.py`)
- [ ] Unit tests U1–U18 passing
- [ ] README: conventions (§4), axis quirk, usage example

---

## 11. Pilot deviations from the paper (project choices, not reproductions)

| Item | Paper | Our pilot | Why |
|---|---|---|---|
| Resolution | 130³ (n = 100) | ~64³ | Bloch runtime |
| Motion types | Instantaneous, drift, realistic | Instantaneous, drift | Realistic motion is an extension |
| Degrees of freedom | Rotation (inst./drift); rotation + translation (realistic) | Rotation only | Follows from leaving out realistic motion; inst./drift are pure rotation in the paper too |
| Signal model | Fourier, no spin history | Bloch, spoiled GRE | The point of the project |

Report these as deviations in the results. Don't call pilot results an exact reproduction.

## 12. Decisions for the team (not in the reference code)

1. **Pilot size at 64³ — settled.** The reference pads `n` to `1.3·n`, which cannot land on 64
   (`n = 49` → 63, `n = 50` → 65). The proposal fixes the Bloch pilot at 64³, so the `phantom`
   package keeps the grid at **64³ and uses core `n = 49`** (ratio 1.306, the closest to the
   reference's 1.3). See `phantom/README.md`; `phantom.core_size(64) == 49`.
2. **Pilot magnitude / axis.** The reference ran all of them. Suggested default: Medium (5°), `rot_axis='z'`.
   Confirm against the figures we reproduce.
3. **Realistic translation units.** The 0.5 factor is not explained in the code. Check it against the
   Zenodo data description before the extension.

---

## Appendix A — Extra details found in the reference code

1. **Circular time shift** (`motion_sampling_location_shift_sim.py`): the shifted instantaneous
   case is `np.roll(frames, shift=int(circshift*100), axis=0)`, applied to the motion frames.
   Paper runs: `rot_axis='x'`, Large (10°), `inst_fraction ∈ {0.1, 0.5}`, `circshift ∈ {0, 0.25, 0.40}`.
   → add `circshift` to `instantaneous()` as `np.roll(poses, int(circshift*F), axis=0)`.
2. **The two reference scripts disagree** (keep the main-script behaviour and note it):
   - Cartesian *Smooth* mask: the main script transposes `(0,2,1,3)`; the location-shift script does **not**.
     So the main script steps through lines along one phase axis, and the shift script steps along the other.
   - Realistic: the main script uses `transpose(2,1,0)`; the shift script applies the matrix **without** transposing.
3. **Spokes per frame differ by one `int()`**: `generate_kspace` uses `ceil((N·π/2)/F)`, while
   `save_sampling_pattern` uses `ceil(int(N·π/2)/F)`. The k-space data uses the first one, so the motion module uses it too.

## Appendix B — Reference functions (copy into tests as ground truth)

Source: `paper/motion_sampling_simulations.py`, MIT licence, © Schauman et al.
Copied exactly; only comments were shortened.

```python
import numpy as np

def create_affine_transform_matrix(tx, ty, tz, rx, ry, rz, shape):
    center = np.array(shape) / 2
    cx, sx = np.cos(np.deg2rad(rx)), np.sin(np.deg2rad(rx))
    cy, sy = np.cos(np.deg2rad(ry)), np.sin(np.deg2rad(ry))
    cz, sz = np.cos(np.deg2rad(rz)), np.sin(np.deg2rad(rz))
    R_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    R_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    R_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    R = np.dot(R_z, np.dot(R_y, R_x))
    T = np.array([tx, ty, tz])
    A = np.eye(4); A[:3, :3] = R
    to_c = np.eye(4); to_c[:3, 3] = -center
    back = np.eye(4); back[:3, 3] = center + T
    return back @ A @ to_c

def get_params_from_affine_matrix(m):
    tx, ty, tz = m[0][3], m[1][3], m[2][3]
    rx = np.arctan2(m[2][1], m[2][2])
    ry = np.arctan2(-m[2][0], np.sqrt(m[2][1]**2 + m[2][2]**2))
    rz = np.arctan2(m[1][0], m[0][0])
    return tx, ty, tz, np.rad2deg(rx), np.rad2deg(ry), np.rad2deg(rz)

_SLOT = {'z': 3, 'y': 4, 'x': 5}   # rot_axis label -> pose column (reference quirk)

def save_motion_pattern(num_frames, pattern, inst_fraction=0.5, rot_angle=10,
                        rot_axis='z', real_data=None):
    """Same logic as the reference; returns the array instead of np.save."""
    import json
    angles = np.linspace(-rot_angle, rot_angle, num_frames)
    if real_data is not None:
        with open(real_data) as f:
            d = json.load(f)['MotionData'][0]
        step = len(d['M11']) // num_frames
    motion = np.zeros((num_frames, 6))
    for t in range(num_frames):
        if pattern == 'Instantaneous':
            motion[t, _SLOT[rot_axis]] = -rot_angle if t < num_frames*inst_fraction else rot_angle
        elif pattern == 'Drift':
            motion[t, _SLOT[rot_axis]] = angles[t]
        elif pattern == 'Realistic':
            k = t*step
            M = [[d['M11'][k], d['M12'][k], d['M13'][k], 0.5*d['M14'][k]],
                 [d['M21'][k], d['M22'][k], d['M23'][k], 0.5*d['M24'][k]],
                 [d['M31'][k], d['M32'][k], d['M33'][k], 0.5*d['M34'][k]],
                 [0, 0, 0, 1]]
            motion[t] = get_params_from_affine_matrix(M)
            motion[t] = motion[t, [2, 1, 0, 5, 4, 3]]
    return motion

# Volume path used for the reference images (synthetic motion):
#   moving[t] = scipy.ndimage.affine_transform(phantom, create_affine_transform_matrix(*pose_t, phantom.shape))
# Realistic (main script):
#   moving[t] = np.transpose(affine_transform(np.transpose(phantom,(2,1,0)), M_t), (2,1,0))
# Phantom:
#   sp.resize(np.abs(sp.shepp_logan((n,n,n))), (int(1.3*n),)*3)   # n = 100 in the paper

# Readout-to-frame rules (generate_kspace):
#   Cartesian:      rpf = ceil(N*N / F); smooth = lines in order; non-smooth = np.random.default_rng(0).permutation(N*N)
#   Stack-of-Stars: spf = ceil((N*pi/2) / F); smooth tiny_level=0 (phi = ii*180/n_spokes); non-smooth tiny_level=3
#                   (phi = (180 * ii / (1.61803398875 + 2)) % 180); all kz partitions of a spoke in its frame
#   Kooshball:      spf = ceil((N*N*pi/2) / F); tiny_level 0 / 3
```

## Appendix C — Not extracted (not needed for the motion module)

- `gen_radial_coords` full coordinate formulas, `recon_image`, `reduce_points` → **k-space / recon owners**.
- Actual realistic motion data (`motion_real_00.json`) → download from Zenodo with `paper/zenodo_download.sh`.
- Paper figure/dashboard scripts (`figures.ipynb`, `dashboard_plotly.py`) → only if we copy the paper's plot style.
