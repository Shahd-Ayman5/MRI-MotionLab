# kspace — acquisition and motion synchronization (Person 4)

Decides where each readout samples k-space, when, and in which pose, runs the Bloch
simulation with that motion, and saves the k-space data. Reconstruction is Person 5's.
Specification: `../kspace_acquisition_spec.md`.

## Run

From the project folder, with MRzeroCore, pypulseq, SigPy, SciPy and PyTorch installed:

```
python -m kspace.run S1 S2 S3 S4 S9_cartesian --tissue U --theta 10 --axis x --n 16 --frames 8
```

- `--tissue`, `--theta` and `--axis` have no defaults, because the team has not fixed them
  (spec Q2, Q8). The values above are only an example.
- Defaults are the pilot's 64³ and 100 frames. At a smaller `--n`, use fewer `--frames`, or
  some motion frames are never reached (a warning says so).
- Files go to `Output/acquisition/`, e.g. `S1_U_64_10deg_x.npz`. Existing files are kept
  unless you pass `--overwrite`.
- S5–S8 and the two SoS files of S9 use the radial GRE `bloch.build_sos` with dwell
  `bloch.SOS_DWELL` (10 µs: the spokes are 2x oversampled), passed in by `run.py`.

## Files

| File | Purpose |
|---|---|
| `trajectory.py` | Cartesian and Stack-of-Stars, smooth and non-smooth; save and load with checks |
| `sync.py` | Echo times, readout → frame and pose, MRzero clock, rotation and displacement adapters |
| `scenarios.py` | S1–S8 and the three S9 files |
| `providers.py` | Adapters to Person 1's, 2's and 3's modules; tests replace them with mocks |
| `pipeline.py` | `acquire`, k-space placement, `save`, `load` |
| `run.py` | Command line |

## Output for Person 5

`load(path)` returns a dict; the keys are listed in spec section 7. Two points matter most:

- Cartesian files have `kspace` (kx, ky, kz), centred, ready for the inverse FFT.
- Stack-of-Stars files have no `kspace`. Grid `signal` at `coords` (units of 1/FOV), and use
  `valid`: where it is False, MRzero returns no signal. Reconstruction leaves those samples
  out in both approaches (Q6, resolved: `recon/sos.py`, Protocol C).

## Adding the radial GRE sequence

```python
bloch = BlochProvider(build_radial=build_radial, sos_dwell=...)
```

`build_radial(trajectory, dwell, fov=, tr=, te=, dummies=)` returns a PyPulseq sequence with `dummies` dummy TRs,
then one readout per row of `trajectory.order`, sampled at `trajectory.coords` (1/FOV), with
the middle sample at TE. Nothing else in this package has to change. This signature is a
proposal: whoever writes the sequence should confirm it.

## Tests

```
python -m pytest kspace/tests/test_standalone.py     # T1-T7 on mocks, NumPy only
python -m pytest kspace/tests/test_integration.py    # I1-I9, real modules, about 40 s
```

Without MRzero, the real-Bloch tests are skipped. For Stack-of-Stars, both motion
formulations are compared with the reference (I8) on an exact Fourier mock instead of the
Bloch simulation, until the radial sequence exists.
