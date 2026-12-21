# Person 2: Bloch simulation and GRE sequence

Static (motion-free) 3D spoiled GRE scan of a Shepp-Logan phantom, simulated with MRzero.
TR = 8 ms, TE = 2 ms, flip angle = 15°.

## Files

| File | Purpose |
|---|---|
| `config.py` | Sequence, geometry and tissue parameters |
| `phantom.py` | Stand-in for Person 1: `load_phantom("U" or "T")`: Shepp-Logan from `mrtwin`, as an MRzero phantom |
| `bloch.py` | Person 2's module: GRE sequence, spoiling and signal simulation |
| `acquisition.py` | Stand-in for Person 4: Cartesian readout order and k-space sorting |
| `reconstruction.py` | Stand-in for Person 5: inverse FFT |
| `run_static.py` | Runs a static scan, saves the data and the images |
| `validation.py` | Compares MRzero with the analytical Bloch solutions, saves one figure |
| `test_bloch.py` | Automatic tests |
| `old/` | The previous files, unchanged. Nothing imports them; delete when no longer needed |

## How to run

```
.venv\Scripts\python run_static.py --n 32          # quick check
.venv\Scripts\python run_static.py --config T      # full 64³
.venv\Scripts\python run_static.py --config U
.venv\Scripts\python validation.py
.venv\Scripts\python -m unittest test_bloch
```

Everything is written to `outputs/`:

- `phantom_*.png`: PD, T1 and T2 maps
- `static_*.png`: simulated image, analytical image, difference and k-space, in three planes
- `static_*.npz`: the data for Persons 4 and 5
- `validation.png`: RF, T1, T2 and steady-state curves

## What changed

1. **Phantom instead of a single voxel.** `voxel.py` and `testVoxel.py` are replaced by
   `phantom.py`. The validation and the tests also run on the phantom.
2. **k-space grid fixed.** The old readout sampled kx half a step off the FFT grid
   (-7.5, -2.5, 2.5, ...). Samples now fall exactly on it, and kx = 0 is acquired at TE.
3. **Real spoiling.** The old sequence only cycled the RF phase. It now also rewinds the
   ky/kz gradients and plays a spoiler gradient at the end of every TR.
4. **Steady state.** 300 TRs without ADC run first. Without them, the first readouts are
   several times too bright.
5. **Free readout order.** `build_gre(order=...)` accepts any list of (ky, kz) lines.
6. **Simpler code.** `bloch.py` and the tests are shorter and have no repeated setup.
   `relaxation.py` only plotted formulas, so it is replaced by `validation.py`,
   which compares the simulation with those formulas.

## Spoiling: which mode to use

| Mode | What it does | Use |
|---|---|---|
| `"ideal"` (default) | Transverse magnetisation is zero before every pulse | All 64³ scans |
| `"rf"` | Also follows the echoes left after gradient and 117° RF spoiling | Small matrices only, very slow |

The two agree within about 5 % for all tissues except CSF. With RF spoiling, CSF is about
2.5 times brighter (0.024 instead of 0.010) because its T2 is 2 s. A separate extended phase
graph calculation gave the same value, so this is a physical effect and not a bug.

## Results

- **Physics checks on the phantom** (RF, T1, T2, steady state): largest error 2e-6 of the
  total PD, against the analytical solutions.
- **Static scan, configuration T, 32³:** 0.12 % NRMSE between the reconstructed image and the
  analytical spoiled-GRE image. It ran in about 30 s.
- **64³ scans: not completed yet.** The first attempts ran out of memory. `simulate` now works
  on groups of 8000 voxels to limit this, but no full 64³ run has finished since. Run one scan
  at a time, and lower `VOXELS_PER_GROUP` in `bloch.py` if memory still runs out.

## Integration

```python
from acquisition import cartesian_order, to_kspace   # Person 4 replaces this
from bloch import build_gre, simulate, readout_times
from phantom import load_phantom                     # Person 1 replaces this
from reconstruction import reconstruct               # Person 5 replaces this

phantom = load_phantom("T")
order = cartesian_order()
phantom.phantom_motion = motion                  # Person 3, optional
signal = simulate(build_gre(order), phantom)
image = reconstruct(to_kspace(signal, order))
```

**Person 1 (phantom).** Return an `mr0.VoxelGridPhantom` with axes (x, y, z), T1/T2/T2' in
seconds and the affine in millimetres. `load_phantom` shows the exact format.

**Person 3 (motion).** MRzero supports time-dependent rigid motion, so no custom simulator is
needed. Set `phantom.phantom_motion` to a function that takes a tensor of times (seconds) and
returns rotations of shape (times, 3, 3) and offsets of shape (times, 3) in metres.

- MRzero computes `new_position = position @ R`. For a usual rotation matrix, return its
  **transpose**, otherwise the phantom rotates the wrong way.
- Rotation is about the isocentre, which is voxel index `n // 2` on each axis.

**Person 4 (acquisition).**

- `order` is an integer array of shape (readouts, 2) with (ky, kz) from -n/2 to n/2 - 1.
- `readout_times(len(order))` gives the time of each echo, on the same clock as the motion
  function. The first readout is at 2.402 s because of the 300 dummy TRs.
- `build_gre` is Cartesian only. Stack-of-Stars needs its own sequence, but `simulate`
  accepts any PyPulseq sequence.

**Person 5 (reconstruction).** Load `outputs/static_*.npz`:

| Key | Shape | Meaning |
|---|---|---|
| `kspace` | (n, n, n), complex | Axes (kx, ky, kz), centre at index n // 2, steps of 1/FOV |
| `signal` | (readouts, n), complex | Raw samples in acquisition order |
| `order`, `times` | (readouts, 2), (readouts,) | (ky, kz) and echo time in seconds |
| `image` | (n, n, n) | Magnitude of the inverse FFT, axes (x, y, z) |
| `PD`, `T1`, `T2`, `T2dash` | (n, n, n) | Phantom maps, times in seconds |
| `fov` | scalar | 0.2 m |

## Open points for the team

- **Phantom.** The proposal asks for the same Shepp-Logan as the authors' code. The `mrtwin`
  version uses its own intensities (PD 0.77 to 1) and tissue classes, so check it against the
  authors' phantom before comparing the two approaches with NRMSE or SSIM.
- **Tissue values.** Configuration T uses the 3 T values from `mrtwin`, not Stanisz et al.
  It has six tissue classes, while the proposal mentions three or four.
- **Configuration U** uses T1 = 1 s, T2 = 0.1 s and T2' = 0.1 s from `config.py`. The team
  should confirm these.
