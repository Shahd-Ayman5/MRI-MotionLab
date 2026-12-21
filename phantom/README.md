# phantom — the project's 3D Shepp-Logan phantom (Team 08)

One phantom for the whole project. The proton density is the reference paper's
phantom, built with the paper's own SigPy calls, so the Bloch pipeline and the
authors' code image the same object. On top of it sit the two tissue
configurations of the proposal.

Needs NumPy and SigPy. Matplotlib only for `visualize`, PyTorch and MRzeroCore
only for `load_phantom`.

```python
from phantom import build, load_phantom

maps = build("T")             # NumPy PD/T1/T2/T2' maps, axes (x, y, z)
print(maps)                   # voxel counts and values per tissue class
sim = load_phantom("T")       # the same phantom as an mr0.VoxelGridPhantom
```

```
python -m pytest phantom                           # 26 tests
python -m phantom.visualize --out phantom/outputs  # all figures, both configs
```

## Where the phantom comes from

`paper/motion_sampling_simulations.py` of the authors' repository
(`gitlab.com/neuromr_karolinska/motion_sampling_plots`) builds it in one line,
in `generate_phantom`:

```python
phantom = sp.resize(np.abs(sp.shepp_logan((s, s, s))), (int(s * 1.3), ) * 3)
```

with `s = 100`, giving the paper's 130³. `shepplogan.paper_pd` calls exactly
that; nothing here re-implements it. The 1.3 zero-padding is what gives the
object room to rotate without wrapping around the edge of the grid.

**Grid size.** The paper's formula cannot produce 64 (core 49 gives 63, core 50
gives 65), but the proposal fixes the Bloch pilot at 64³. We keep the grid at
64³ and take the core closest to the paper's ratio: **core 49 → 64³**, a ratio
of 1.306. This settles the open question in `motion_module_spec.md` §12.
`build("T", n=130, core=100)` rebuilds the paper's own phantom.

## The three structures

SigPy adds the amplitudes of ten ellipsoids, so a voxel's intensity says which
structure it is in. `shepplogan.label_map` recovers that by evaluating the same
ten ellipsoids separately, and `check_labels` asserts the two agree — it comes
out exactly equal (max difference 0.0), so the labels are not a guess.

| Label | Structure | PD | Voxels at 64³ |
|---|---|---:|---:|
| 0 | background | 0.0 | 230473 |
| 1 | skull / scalp (outer shell) | 1.0 | 3851 |
| 2 | white matter (brain interior) | 0.2 | 24871 |
| 3 | gray matter (central blob, small dots) | 0.3 | 1355 |
| 4 | ventricle | 0.0 | 1594 |

Two things worth knowing about the paper's phantom:

- **It has only three structures with signal**, which is why Config T has three
  tissue classes and not the "three or four" the proposal left open.
- **The ventricles are invisible.** The two −0.2 ellipsoids cancel the brain's
  +1 − 0.8 exactly, so those 1594 voxels have PD = 0 and never produce signal.
  They are labelled anyway, so the team can see them. Floating point leaves
  5.6e-17 rather than a clean 0 there; `build` rounds it away, otherwise
  `PD > 0` would call them tissue and then divide by their zero T1.

## The two configurations

Both share one PD map, voxel for voxel. Only T1 and T2 differ.

**Config U** — uniform, so contrast follows PD alone and the phantom is as
close as it gets to the paper's relaxation-free model.

| | T1 | T2 |
|---|---:|---:|
| every tissue voxel | 1000 ms | 100 ms |

**Config T** — Stanisz et al. 2005, *T1, T2 relaxation and magnetization
transfer in tissue at 3T*, MRM 54(3):507–512, Table 1 ("This study", 3 T, 37 °C).
Reference [5] of the proposal.

| Structure | Stanisz row | T1 | T2 |
|---|---|---:|---:|
| skull / scalp | skeletal muscle | 1412 ms | 50 ms |
| white matter | white matter | 1084 ms | 69 ms |
| gray matter | gray matter | 1820 ms | 99 ms |

`tissues.STANISZ_3T` holds the paper's full table (liver, muscle, heart,
kidney, cartilage, white and gray matter, optic nerve, spinal cord, blood), so
the structures can be remapped without going back to the paper.

**T2′** is 100 ms everywhere, in both configurations. MRzero needs it
(1/T2\* = 1/T2 + 1/T2′), but it describes B0 dephasing rather than a tissue,
and the proposal assumes a uniform B0 with field imperfections out of scope —
so one value for all tissue is the consistent choice. Pass `t2dash=` to change
it.

## Open points for the team

- **Config U values** (T1 = 1 s, T2 = 100 ms) carry over from the sequence
  owner's original `Bloch/config.py` and have not been agreed on.
- **The outer shell.** Stanisz measured no fat, bone marrow or scalp at 3 T, so
  the bright rim uses their skeletal muscle values rather than a number from
  another paper. Swap in a fat T1/T2 from a second reference if the team
  prefers that, by editing `CONFIG_T` in `tissues.py`.
- **T2′ per tissue.** If B0 effects are ever brought into scope, replace the
  single `T2DASH` with per-class values derived from literature T2\*.

## Files

| File | Purpose |
|---|---|
| `shepplogan.py` | The paper's phantom via SigPy, plus the tissue label map |
| `tissues.py` | Config U and Config T tables, and the full Stanisz 3 T table |
| `maps.py` | `build()`: PD/T1/T2/T2′ maps as a `Phantom`, with voxel-wise checks |
| `mrzero.py` | `load_phantom()`: the same phantom as an `mr0.VoxelGridPhantom` |
| `visualize.py` | Maps, label map, class counts, Config U vs T |
| `tests/test_phantom.py` | 26 tests |
| `outputs/` | Figures written by `python -m phantom.visualize` |

## Conventions

- Axes `(x, y, z)`; SigPy and the paper use `(z, y, x)`, and `maps.build`
  transposes. The head's long axis is `y`.
- T1, T2, T2′ in **seconds**, zero wherever PD is zero.
- The object is centred on voxel `n // 2`, which is the isocentre of the
  MRzero affine and the point `motion` rotates about.
- `build` verifies every phantom it returns: the PD map still matches the
  paper's, labels and the `PD > 0` mask agree, relaxation times are positive in
  tissue and zero outside, and the object is centred and clear of the edge.
