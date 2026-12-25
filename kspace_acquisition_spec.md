# K-space Acquisition & Motion Synchronization — Implementation Spec

**Project:** Bloch-Based MRI Simulation of Motion-Induced Artifacts (Team 08)
**Owner:** Person 4 (MRI Acquisition and Signal Integration)
**Reference:** Schauman et al., MRM 2025, doi:10.1002/mrm.70132
**Reference code:** gitlab.com/neuromr_karolinska/motion_sampling_plots, commit `cfa3baaa`, `paper/motion_sampling_simulations.py`

Tags: **[ref]** = read from the reference code. **[checked]** = confirmed by running Person 2's code with MRzeroCore 1.4.0. **[Qn]** = open question, see §11.

---

## 1. Goal

For every readout, decide **where** it samples k-space, **when** it is acquired, and **which pose** the phantom has at that moment. Run the Bloch simulation with that motion and store each sample at its k-space coordinate.

Out of scope: Bloch physics (Person 2), motion model (Person 3), reconstruction and metrics (Person 5), Kooshball, realistic motion.

## 2. Fixed parameters

| Parameter | Value | Source |
|---|---|---|
| Matrix `N`, FOV | 64, 0.2 m | `Bloch/config.py` |
| TR / TE / flip angle | 8 ms / 2 ms / 15° | proposal |
| Dummy TRs (no ADC) | 300 | `bloch.DUMMIES` |
| Motion frames `F` | 100 | [ref] |
| Spoiling | `"ideal"` | Person 2 (64³ default) |
| Non-smooth Cartesian seed | `np.random.default_rng(0)` | [ref] |
| Motion magnitude / axis | not fixed | [Q2] |

The pose is constant within a readout. Motion inside a readout is a known limitation (proposal).

## 3. Interfaces to use

**Person 2, `Bloch/bloch.py`**

| Call | Notes |
|---|---|
| `build_gre(order, n, ...)` | **Cartesian only.** `order`: integer `(readouts, 2)` array of `(ky, kz)`, from −N/2 to N/2−1 |
| `simulate(seq, phantom, spoiling="ideal")` | Accepts any PyPulseq sequence. Returns complex `(readouts*samples,)` in acquisition order |
| `readout_times(n_readouts)` | Nominal echo times: `(300 + r)*TR + TE` |
| `to_mrzero(seq)` | The imported sequence; needed for the clock in §6 |
| `phantom.phantom_motion` | Motion hook: `f(times) -> (rot (T,3,3), offset (T,3) in metres)`. MRzero computes `new_pos = pos @ rot` |

**Person 3, `motion/`**

| Call | Notes |
|---|---|
| `instantaneous(theta, rot_axis)`, `drift(theta, rot_axis)`, `static()` | Return a `MotionProfile` with 100 poses |
| `readouts_per_frame("cartesian" or "sos", N)` | Cartesian: **lines** per frame. SoS: **spokes** per frame, not readouts |
| `MotionEngine(profile, (N,N,N))` | `.frame_of_readout(acq_position, rpf)`, `.pose_per_readout(acq_position, rpf)`, `.to_table(acq_position, rpf)` |
| `rotation_matrix(rx, ry, rz)` | Degrees |

**Person 1:** `phantom.load_phantom("U" or "T", n)`, axes `(x, y, z)`.
**Replaced by this module:** the stand-in `Bloch/acquisition.py` (`cartesian_order`, `to_kspace`).

Two things Person 3's module does not do, so Person 4 must:
- It gives a pose **per readout**. It has no function of time, so Person 4 writes the `phantom_motion` adapter (§6).
- `run_motion_from_bloch.py` applies motion **after** the simulation, by mixing Fourier transforms of moved images. It is not motion during acquisition, so do not use it to produce S1–S8.

## 4. Trajectories and ordering

**Axes.** The reference stores volumes as `(z, y, x)`; our simulator uses `(x, y, z)`. So reference array axis 0/1/2 = simulator z/y/x. All formulas below are already in simulator axes. K-space units are 1/FOV.

`p` = acquisition position (0, 1, 2, …).

### Cartesian: N² = 4096 readouts along kx, 64 samples each

| Ordering | Line acquired at position `p` [ref] |
|---|---|
| Smooth | `ky = p // N − N/2`, `kz = p % N − N/2` (kz fastest). Same as `cartesian_order(N)` |
| Non-smooth | `q = default_rng(0).permutation(N*N)[p]`, then `ky = q % N − N/2`, `kz = q // N − N/2` |

**Watch out:** ky and kz swap roles between the two, because the reference transposes only the smooth mask. Shuffling `cartesian_order` directly gives the wrong lines; swap its two columns after shuffling.

### Stack-of-Stars: 200 spokes × 64 kz = 12,800 readouts, 181 samples each

- All kz partitions of a spoke are acquired before the next spoke, kz from −N/2 to N/2−1.
- Samples: `r = linspace(−0.5, 0.5, int(2*sqrt(2)*N)) * sqrt(2)*N`. This is 2× oversampled and reaches the grid corner.
- Position: `kx = r*sin(phi)`, `ky = r*cos(phi)`. The angle is measured **from ky**, following the reference axis order.

| Ordering | Angle of spoke `s` (degrees) [ref] |
|---|---|
| Smooth | `s * 180 / n_spokes` |
| Non-smooth | `(180 * s / (1.61803398875 + 2)) % 180` (tiny golden angle, level 3) |

**Spoke count [Q3].** `n_spokes = ceil((N*pi/2)/F) * F` = 200 at N = 64. This follows the reference k-space code and Person 3's module. The Nyquist count is only about 101.

### Loading instead of generating

A loader may read exported coordinates, but must check shape, range and readout count. Do not take the readout order from the reference `Sampling_pattern_*.npy` files:
- Cartesian points are sorted within each frame, so the acquisition order is lost.
- Their SoS spoke count is rounded differently (100 instead of 200 at N = 64), and their kz values are not on the integer grid.

## 5. Timing and motion frames

`frame = unit // rpf`, where `unit` is the **line** index for Cartesian and the **spoke** index for SoS (`readout // N`). Passing SoS readout indices to `MotionEngine` raises an error or gives wrong frames.

| At N = 64 | Cartesian | Stack-of-Stars |
|---|---|---|
| Units per frame (`rpf`) | 41 lines | 2 spokes (128 readouts) |
| Readouts in last frame | 37 | 128 |
| First echo | 2.402 s | 2.402 s |
| Last echo | 35.162 s | 104.794 s |
| Instantaneous jump (frame 50) | before readout 2050, echo 18.802 s | before spoke 100 = readout 6400, echo 53.602 s |

- Readout `r` owns the whole TR that starts with its RF pulse. The pose changes only between TRs, never between the pulse and the last sample.
- The proposal does not define the pose during the 300 dummy TRs [Q4].

## 6. Synchronization with the Bloch simulation

Person 4 writes one adapter that turns the pose table into `phantom.phantom_motion`.

**1. Time → readout: use MRzero's own clock.** MRzero adds up TR durations in 32-bit floats, so its clock drifts from `readout_times` [checked]:

| | Clock error at end of scan | TRs identified wrongly by `floor(t / TR)` |
|---|---|---|
| Cartesian | 1.1 ms | 0 of 4,396 |
| Stack-of-Stars | **13.3 ms (more than one TR)** | **4,657 of 13,100** |

So do not compute the readout from `t / TR`. Instead:
- Import the sequence with `to_mrzero(seq)`.
- Build the TR start times by adding `rep.event_time.sum()` in float32, as MRzero does.
- Look up each time in that list. Then `readout = TR index − 300`.

Keep `readout_times` as the nominal time saved with the data.

**2. Pose → rotation.** With `R = rotation_matrix(rx, ry, rz)` and `P` the matrix that reverses the axis order (x↔z):

```
rot = P @ R @ P.T        offset = 0
```

- **Do not transpose `R` again.** Person 3 requires spins to move by M⁻¹ (= Rᵀ), and MRzero needs the transpose of that, which is `R`.
- `P` is the mapping `{0: "z", 1: "y", 2: "x"}`, the same as `motion.ARRAY_TO_BLOCH`, so each `rot_axis` label rotates about the simulator axis of the same name [Q1].
- Checked with an off-centre blob rotated 20° about each axis: only the formula above put it at the position given by Person 3's `spin_transform` (within 0.05 voxel) [checked].
- `offset = 0` is valid because the pilot has rotation only, and both modules rotate about voxel N/2.

**3. Isolation.** Load a fresh phantom for each scenario, so motion from one run cannot leak into the next.

## 7. Acquisition pipeline and output

```
scenario → trajectory + order → frame and pose per readout → sequence
         → phantom + motion adapter → simulate → reshape and place samples → save .npz
```

**Placement**
- Cartesian: sample `i` of a readout goes to `kspace[i, ky + N/2, kz + N/2]`. Each cell is filled exactly once.
- SoS: keep the samples ungridded with their coordinates. Gridding belongs to Person 5.

**SoS edge effect.** MRzero returns zero signal where |kx| or |ky| exceeds N/2 [checked], but the reference NUFFT does not. The ends of many spokes will therefore be zero. Save a `valid` mask and do not treat these zeros as measured data [Q6].

**SoS sequence.** `build_gre` cannot produce spokes, so S5–S8 need a radial spoiled GRE with the same TR, TE, flip angle, RF phase cycling and spoiling. 181 samples at Person 2's 20 µs dwell do not fit TE = 2 ms, so a shorter dwell is needed [Q5].

**One `.npz` per scenario.** Existing keys keep the names Person 5 already uses.

| Key | Shape | Meaning |
|---|---|---|
| `signal` | (readouts, samples) | Raw samples in acquisition order |
| `coords` | (readouts, samples, 3) | (kx, ky, kz) in 1/FOV |
| `kspace` | (N, N, N) | Cartesian only, axes (kx, ky, kz), centre at N/2 |
| `order` | (readouts, 2) | (ky, kz) for Cartesian; (spoke, kz) for SoS |
| `times` | (readouts,) | Nominal echo time, seconds |
| `frame`, `poses` | (readouts,), (readouts, 6) | Motion frame and pose of each readout, in Person 3's convention |
| `valid` | (readouts, samples) | False where the SoS edge effect applies |
| `fov` + metadata | — | Scenario, tissue config, N, magnitude, axis, seed |

**Suggested location:** a new `kspace/` package. Avoid the name `acquisition`, which would clash with `Bloch/acquisition.py`.

## 8. Scenarios

The initial Bloch-based pilot is **8 motion scenarios (S1–S8) + 1 separate static reference (S9)**.

| Scenario | Trajectory | Ordering | Motion |
|---|---|---|---|
| S1 | Cartesian | Smooth | Instantaneous |
| S2 | Cartesian | Smooth | Drift |
| S3 | Cartesian | Non-smooth | Instantaneous |
| S4 | Cartesian | Non-smooth | Drift |
| S5 | Stack-of-Stars | Smooth | Instantaneous |
| S6 | Stack-of-Stars | Smooth | Drift |
| S7 | Stack-of-Stars | Non-smooth | Instantaneous |
| S8 | Stack-of-Stars | Non-smooth | Drift |
| S9 | Static reference | No motion | No motion |

- S9 is a motion-free baseline, not a motion scenario. Its trajectory is not defined yet [Q7].
- Kooshball and realistic motion are excluded from this pilot.
- The paper's 18 combinations belong to the separate reproduction with the authors' code.

**Run order:** all tests in §9 → S1–S4 and S9 at small N → S5–S8 at small N → all 9 at 64³.
**At small N,** choose `F` so that all frames are used. With N = 32 and F = 100, Cartesian reaches only frame 93, so the drift never finishes.
**Runtime at 64³:** measured on one laptop with S1 (Config U, ±10° about `x`; test settings, not a decision on Q2 or Q8): 5 min 39 s, 0.9 GB peak memory, 4.4 MB file. A full SoS scan has not been run. It has about 9× the samples of a Cartesian scan; extrapolating from short runs, expect about 70 minutes.

**Expected difference from the reference at 64³.** In the same S1 scan, the k-space signal differs from the reference method by about 16% (relative error after one overall scale). This is not a synchronization error. Compared with an exact Fourier transform of the rotated voxels:

| | Difference from exact |
|---|---|
| Our Bloch signal | 0.5% |
| Reference method | 16% |

The reference interpolates the rotated phantom onto the voxel grid, which changes its sharp edges; our simulation moves the voxels themselves. On a smooth test object the difference is below 1%. This was measured in k-space for S1 only. Person 5 should check early how it affects SSIM, because it could make SC4 (≥ 0.85) harder to reach.

## 9. Standalone testing

The pipeline should receive the sequence builder, simulator and motion engine as arguments, so mocks can replace them. T1–T7 need neither MRzero nor the completed modules.

**Mocks**

| Mock | Behaviour |
|---|---|
| Tag simulator | Same signature as `simulate`. Sample `i` of readout `r` returns `r + 1j*i`, so every value shows where it came from |
| Clock simulator | Calls `phantom.phantom_motion` at times accumulated in float32, and records the pose received in each TR |
| Mock motion engine | Same methods as `MotionEngine`, with F = 4 frames and `rx` below |

Mock poses for frames 0–3: instantaneous `rx = −5, −5, +5, +5`; drift `rx = −5, −1.667, +1.667, +5`.
Small case: N = 4, F = 4, 2 dummy TRs. Cartesian: 16 lines, 4 per frame. SoS: 8 spokes, 2 per frame, 32 readouts, 11 samples.

| # | Test | Expected output |
|---|---|---|
| T1 | Cartesian smooth order | (−2,−2), (−2,−1), (−2,0), (−2,1), (−1,−2), … (1,1) |
| T2 | Cartesian non-smooth order | Starts (0,−2), (1,0), (1,−2), (0,0), (−2,−2), (−2,−1). All 16 lines appear once; same result every run |
| T3 | SoS angles and samples | Smooth: 0, 22.5, 45, … 157.5°. Non-smooth: 0, 49.75, 99.50, 149.25, 19.00, 68.75, 118.50, 168.26°. `r` runs from −2.828 to 2.828 and is 0 at sample 5. At 0°, the spoke lies along ky |
| T4 | Timing | Echo of readout 0 = 18 ms, readout 15 = 138 ms, spacing 8 ms |
| T5 | Frames and poses | Cartesian frames 0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3; instantaneous jump at readout 8. SoS jump at spoke 4 = readout 16; all 4 kz of a spoke share one pose |
| T6 | Placement (tag simulator) | Smooth: `kspace[i, 0, 0] = 0 + 1j*i` and `kspace[i, 3, 3] = 15 + 1j*i`. Non-smooth: `kspace[i, 2, 0] = 0 + 1j*i`. No cell empty or written twice |
| T7 | Long-scan clock (clock simulator, 300 + 12,800 TRs) | Every readout gets its own pose: 0 mismatches. A `floor(t / TR)` lookup must fail this test |

**Integration tests** (real modules, small N)

| # | Test | Pass if |
|---|---|---|
| I1 | Smooth Cartesian without motion vs Person 2's `cartesian_order` + `to_kspace` | Identical k-space |
| I2 | All-zero motion profile vs no motion | Relative error < 1e-3 |
| I3 | Off-centre blob, fixed rotation about each axis | Centroid matches `spin_transform` in position and direction |
| I4 | Pose received by MRzero vs prescribed pose, per readout | < 0.05° (proposal T3) |
| I5 | Pose between RF pulse and last sample of a readout | Constant |
| I6 | Table values in §5 at N = 64 | Exact |
| I7 | Order and frames vs the reference `generate_kspace` logic, all 4 trajectory/order pairs | Exact |

## 10. Deliverables

- [ ] K-space trajectory generator/loader
- [ ] Smooth and non-smooth readout ordering
- [ ] Motion synchronization module (clock + adapter)
- [ ] Acquisition pipeline (Bloch + motion + sampling)
- [ ] K-space data for S1–S8 and the static reference S9
- [ ] Tests T1–T7 and I1–I7 passing

## 11. Open questions

| # | Question | Who | Blocks |
|---|---|---|---|
| Q1 | Axis mapping `{0: z, 1: y, 2: x}`: now used by `kspace`, `recon`, `motion.ARRAY_TO_BLOCH` and the `run_motion_*` scripts, and the `Output/` figures were regenerated with it. Persons 2 and 3 to confirm | Persons 2, 3 | S1–S8 |
| Q2 | Which motion magnitude and axis? The proposal gives no value. Person 3 suggests 5°, `'z'` | Team | S1–S8 |
| Q3 | Keep 200 SoS spokes (as the reference code does)? The paper reports 205 at N = 130, but its code gives 300. Any change must also change `rpf` | Persons 3, 5 | S5–S8 |
| Q4 | Pose during the dummy TRs. **Implemented as suggested:** `ReadoutClock.readout_at` maps dummy TRs to readout 0, so they hold the frame 0 pose. Persons 2 and 3 to confirm | Persons 2, 3 | S1–S8 |
| Q5 | **Resolved in code:** Person 2's `bloch.build_sos` with `bloch.SOS_DWELL` = 10 µs (the 2x-oversampled spokes keep the Cartesian gradient), wired in by `kspace/run.py` | Persons 2, 4 | — |
| Q6 | **Resolved (Person 5):** the invalid samples are left out of the least-squares problem in both pipelines (Protocol C, `recon/sos.py`). Protocol F keeps every sample, as the authors do. Effect measured in `recon/VALIDATION.md` (V5) | Person 5 | — |
| Q7 | **Resolved:** S9 is stored as three files, `S9_cartesian`, `S9_sos_smooth` and `S9_sos_nonsmooth`; every motion scenario is compared with the one of its own trajectory and ordering (`recon/evaluate.py`, `STATIC_OF`) | Team, Person 5 | — |
| Q8 | Run the scenarios with tissue Config U, Config T, or both? SC4 needs U; the exploratory comparison needs both | Team | Final runs |
