# Motion configuration

All motion is rigid: the head moves as one solid object. Angles are in degrees and translations in voxels.

**Main 64³ runs: ±10° about x, instantaneous and drift, 100 motion frames, plus static references.**
The 10° size and x axis are provisional until the supervisor approves them (D1 in `DECISIONS_FOR_SUPERVISOR.md`).

## 1. Motion modes

| Mode | Description | Main 64³ runs |
|---|---|---|
| Static | No motion; the reference image | Yes (S9) |
| Instantaneous | Holds -θ, then jumps to +θ (total change 2θ) | Yes (S1, S3, S5, S7) |
| Drift | Rotates steadily from -θ to +θ | Yes (S2, S4, S6, S8) |
| Realistic | Rotations and translations read from a JSON motion file | No |

The code can also load a custom motion table (`.npy` or `.csv`). The Bloch scan pipeline accepts rotation only, not translation.

## 2. Parameters

| Parameter | Description | Options | Main 64³ runs |
|---|---|---|---|
| `theta` (θ) | Rotation size | Any angle; presets: Small 1.5°, Medium 5°, Large 10° | 10° |
| `rot_axis` | Axis the head rotates about | x (nodding), y, z | x |
| `F` / `--frames` | Number of motion steps; the head is still within each one | Any; default 100 | 100 |
| `inst_fraction` | When the jump happens, as a fraction of the frames (instantaneous only) | Default 0.5; sweep: 0.1, 0.5 | 0.5 |
| `circshift` | Shifts the motion in time, wrapping around (instantaneous only) | Default 0; sweep: 0, 0.25, 0.40 | 0 |
| `formulation` | How motion is given to Bloch: `rotation` rotates the phantom, `displacement` moves each point. Designed to be equivalent | `rotation` (default), `displacement` | `rotation` |
| `trans_scale` | Scales the translations (realistic only); units unverified | Default 0.5 | Not used |
| `per_readout` | One pose per readout instead of per frame (realistic only) | Default off | Not used |

## 3. Pose format

| Item | Value |
|---|---|
| Pose | `(tx, ty, tz, rx, ry, rz)`: 3 translations, then 3 rotations |
| Rotation centre | Volume centre (`shape / 2`) |
| Rotation order | `R = Rz · Ry · Rx` |
| Axis labels | `z` is stored in `rx`, `y` in `ry`, `x` in `rz` (array order is z, y, x) |

## 4. Motion timing

Each motion frame covers a fixed number of Cartesian lines or Stack-of-Stars spokes.

| Matrix size | Frames | Cartesian lines per frame | Spokes per frame | Total spokes |
|---|---|---|---|---|
| 16³ | 8 | 32 | 4 | 32 |
| 32³ | 8 | 128 | 7 | 56 |
| **64³** | **100** | **41** | **2** | **200** |

The 16³ and 32³ scenario runs are small tests, also at ±10° about x.

## 5. Trajectories, ordering and scan scenarios

These are not types of motion, but they change how the same motion appears in the image.

**Trajectory: the pattern used to cover k-space**

| Trajectory | Description | Readouts at 64³ |
|---|---|---|
| Cartesian | Straight parallel lines on a regular grid | 4096 lines (64 × 64) |
| Stack-of-Stars | Lines through the centre (spokes), like a star, stacked along z | 12800 (200 spokes × 64 levels) |

**Ordering: the sequence in time in which the lines are collected**

| Ordering | Cartesian | Stack-of-Stars | Effect of motion |
|---|---|---|---|
| Smooth | Neighbouring lines one after another | Spoke angle increases in small equal steps (0.9° at 64³) | Each head position affects one connected region of k-space |
| Non-smooth | Random order (fixed seed, so repeatable) | Spoke angle jumps by about 49.8° each time (tiny golden angle) | Head positions are mixed across k-space |

In the 64³ Cartesian images, smooth ordering gives blur and ripples, and non-smooth gives a noise-like artifact.

**Scenarios**

| Scan | Sampling | Ordering | Motion | Static reference |
|---|---|---|---|---|
| S1 | Cartesian | Smooth | Instantaneous | `S9_cartesian` |
| S2 | Cartesian | Smooth | Drift | `S9_cartesian` |
| S3 | Cartesian | Non-smooth | Instantaneous | `S9_cartesian` |
| S4 | Cartesian | Non-smooth | Drift | `S9_cartesian` |
| S5 | Stack-of-Stars | Smooth | Instantaneous | `S9_sos_smooth` |
| S6 | Stack-of-Stars | Smooth | Drift | `S9_sos_smooth` |
| S7 | Stack-of-Stars | Non-smooth | Instantaneous | `S9_sos_nonsmooth` |
| S8 | Stack-of-Stars | Non-smooth | Drift | `S9_sos_nonsmooth` |

## 6. How motion is applied

A **line** (readout) is one row of k-space data, recorded in one go.

**The three methods**

| | Original | Bloch (main results) | Sweep (extra test) |
|---|---|---|---|
| Starts from | Phantom image (proton density only) | Phantom with T1 and T2 | Finished Bloch image of a still head |
| Bloch simulation | None | Yes, with a moving head | Once, with a still head |
| When motion is added | No Bloch simulation; added while building k-space | During the simulation | After the simulation |
| What is rotated | The phantom image | The tissue points | The Bloch image |
| Where a line's signal comes from | Fourier transform of a rotated image | Bloch, with the head at that angle | Fourier transform of a rotated image |
| Order of steps | Rotate image → Fourier transform → pick each line from the matching copy | Move head → calculate signal → next line | Calculate all signals → rotate image → swap lines |
| Interpolation when rotating | Yes | No | Yes |
| Trajectories | Cartesian and Stack-of-Stars | Cartesian and Stack-of-Stars | Cartesian only |

Original is the reference paper's method and serves as the baseline.

**During the simulation (Bloch, `bloch_*` images)**

The simulator plays the scan as a timeline: send a pulse, apply gradients, record one line, repeat. For each line, it:

1. Works out the current time in the scan.
2. Asks our function for the head angle at that time.
3. Uses the tissue points at their rotated positions.
4. Calculates the signal from those positions and records the line.

Example: S1 at 64³ (4096 lines, 8 ms each, about 33 s in total). Times start at the first recorded line, after 2.4 s of warm-up pulses.

| Lines | Time | Head angle |
|---|---|---|
| First 2050 | About 0-16 s | -10° |
| Remaining 2046 | About 16-33 s | +10° |

The recorded signal already contains the motion, so it only needs to be reconstructed.

## 7. Motion sweep (extra test, not part of the main runs)

`run_motion_sweep.py` applies motion to a finished static Bloch image (32³, tissue T, Cartesian, smooth ordering). It does not re-run the Bloch simulation with a moving head. Results are in `Output/sweep/`.

The values are NRMSE against no motion (0 = identical, lower is better).

| Motion | Axis | Small 1.5° | Medium 5° | Large 10° |
|---|---|---|---|---|
| Instantaneous | x | 0.193 | 0.475 | 0.526 |
| Instantaneous | y | 0.174 | 0.462 | 0.578 |
| Instantaneous | z | 0.190 | 0.490 | 0.589 |
| Drift | x | 0.133 | 0.343 | 0.441 |
| Drift | y | 0.092 | 0.271 | 0.433 |
| Drift | z | 0.127 | 0.341 | 0.485 |

Time-shift test (instantaneous, 10° about x):

| Jump time (`inst_fraction`) | Shift 0 | Shift 0.25 | Shift 0.40 |
|---|---|---|---|
| 0.1 | 0.558 | 0.550 | 0.557 |
| 0.5 | 0.526 | 0.558 | 0.533 |

## 8. Where to change settings

| What | Where |
|---|---|
| Motion modes and size presets | `motion/profiles.py` |
| Scenarios S1-S9 | `kspace/scenarios.py` |
| Trajectories and ordering | `kspace/trajectory.py` |
| Size, axis, frames, formulation | `--theta`, `--axis`, `--frames`, `--formulation` in `python -m kspace.run` |
| How motion is applied | Bloch: `kspace/pipeline.py`, `kspace/sync.py`; Original: `recon/baseline.py`; Sweep: `run_motion_from_bloch.py` |
| Sweep values | `run_motion_sweep.py` |
