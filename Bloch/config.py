"""Shared parameters. Units: seconds, metres, degrees."""

# Sequence (from the proposal)
FLIP_ANGLE = 15
TR = 8e-3
TE = 2e-3

# Geometry
MATRIX = 64            # phantom and k-space size, MATRIX^3
FOV = 0.2

# Phantom
FIELD_STRENGTH = 3.0   # tesla, selects the mrtwin tissue T1/T2* values
# Configuration U: the same relaxation times in every tissue
T1 = 1.0
T2 = 0.1
T2DASH = 0.1
