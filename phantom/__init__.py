"""phantom - the project's one 3D Shepp-Logan phantom (Team 08).

The proton density is the reference paper's phantom, built by the same SigPy
calls, so the Bloch pipeline and the authors' code image the same object.  On
top of it sit the two tissue configurations of the proposal:

* **Config U** - one T1 and one T2 everywhere, so contrast follows PD alone.
* **Config T** - the three Shepp-Logan structures get 3 T literature values.

    from phantom import build, load_phantom
    maps = build("T")            # NumPy PD/T1/T2/T2' maps, axes (x, y, z)
    sim  = load_phantom("T")     # the same thing as an mr0.VoxelGridPhantom

See ``phantom/README.md``.
"""
from .maps import DEFAULT_FOV, DEFAULT_N, Phantom, build
from .mrzero import load_phantom, to_mrzero
from .shepplogan import (BACKGROUND, GRAY_MATTER, LABEL_NAMES, PAD_RATIO,
                         PAPER_CORE, PAPER_GRID, SKULL, VENTRICLE,
                         WHITE_MATTER, check_labels, core_size, label_map,
                         paper_pd)
from .tissues import (CONFIG_T, CONFIG_U, CONFIGS, FIELD_STRENGTH, STANISZ_3T,
                      T2DASH, UNIFORM_T1, UNIFORM_T2, Tissue, table)

__all__ = [
    "Phantom", "build", "load_phantom", "to_mrzero",
    "DEFAULT_N", "DEFAULT_FOV", "PAD_RATIO", "PAPER_CORE", "PAPER_GRID",
    "core_size", "paper_pd", "label_map", "check_labels",
    "BACKGROUND", "SKULL", "WHITE_MATTER", "GRAY_MATTER", "VENTRICLE",
    "LABEL_NAMES",
    "Tissue", "CONFIGS", "CONFIG_U", "CONFIG_T", "STANISZ_3T", "table",
    "UNIFORM_T1", "UNIFORM_T2", "T2DASH", "FIELD_STRENGTH",
]
