"""Shared parameters. Units: seconds, metres, degrees."""
import _project_path  # noqa: F401  (puts the project root on sys.path)
from phantom import DEFAULT_FOV, DEFAULT_N

# Sequence (from the proposal)
FLIP_ANGLE = 15
TR = 8e-3
TE = 2e-3

# Geometry. Owned by the phantom package (phantom/maps.py) so the simulated
# object and the k-space grid cannot drift apart.
MATRIX = DEFAULT_N     # phantom and k-space size, MATRIX^3
FOV = DEFAULT_FOV

# Tissue properties live in phantom/tissues.py: Config U (uniform T1/T2) and
# Config T (3 T values per tissue class). Nothing here duplicates them.
