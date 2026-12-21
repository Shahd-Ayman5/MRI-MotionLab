"""T1/T2 tables for the two tissue configurations of the proposal.

Config U: one T1 and one T2 everywhere there is signal, so image contrast comes
          from proton density alone.  This is the configuration closest to the
          paper's Fourier-domain model, which has no relaxation at all.

Config T: the phantom's three structures get literature values at 3 T.

All times are in **seconds**.
"""
from dataclasses import dataclass

from .shepplogan import (BACKGROUND, GRAY_MATTER, LABEL_NAMES, SKULL,
                         VENTRICLE, WHITE_MATTER)

__all__ = ["Tissue", "CONFIGS", "CONFIG_U", "CONFIG_T", "STANISZ_3T",
           "UNIFORM_T1", "UNIFORM_T2", "T2DASH", "FIELD_STRENGTH",
           "NO_SIGNAL", "table", "check_config"]

#: The field strength the Config T values are quoted at.
FIELD_STRENGTH = 3.0  # tesla


@dataclass(frozen=True)
class Tissue:
    """Relaxation times of one tissue class, in seconds."""
    name: str
    T1: float
    T2: float
    source: str = ""


# Stanisz GJ et al., "T1, T2 relaxation and magnetization transfer in tissue at
# 3T", Magn Reson Med 2005;54(3):507-512, Table 1 ("This study", 3 T, 37 C).
# Reference [5] of the proposal.  Listed in full so the team can remap the
# phantom's structures without hunting the paper down again.
STANISZ_3T = {
    "liver":           Tissue("Liver", 0.812, 0.042),
    "skeletal muscle": Tissue("Skeletal muscle", 1.412, 0.050),
    "heart":           Tissue("Heart", 1.471, 0.047),
    "kidney":          Tissue("Kidney", 1.194, 0.056),
    "cartilage 0":     Tissue("Cartilage, 0 deg", 1.168, 0.027),
    "cartilage 55":    Tissue("Cartilage, 55 deg", 1.156, 0.043),
    "white matter":    Tissue("White matter", 1.084, 0.069),
    "gray matter":     Tissue("Gray matter", 1.820, 0.099),
    "optic nerve":     Tissue("Optic nerve", 1.083, 0.078),
    "spinal cord":     Tissue("Spinal cord", 0.993, 0.078),
    "blood":           Tissue("Blood", 1.932, 0.275),
}
for _key, _tissue in STANISZ_3T.items():
    STANISZ_3T[_key] = Tissue(_tissue.name, _tissue.T1, _tissue.T2,
                              "Stanisz et al. 2005, Table 1, 3 T")
del _key, _tissue

#: Config U, used wherever PD > 0.  Carried over from the sequence owner's
#: original `Bloch/config.py`; roughly brain-like, still to be confirmed by the
#: team (see phantom/README.md).
UNIFORM_T1 = 1.0
UNIFORM_T2 = 0.1

#: T2' (T2-dash), the extra reversible dephasing: 1/T2* = 1/T2 + 1/T2'.
#: The proposal assumes a uniform B0 and puts field imperfections out of scope,
#: so one value is used for every tissue in both configurations.  MRzero needs
#: it; set `t2dash` when building a phantom to override.
T2DASH = 0.1

_SOURCE_U = "Config U: uniform, contrast follows PD only"

CONFIG_U = {
    SKULL:        Tissue(LABEL_NAMES[SKULL], UNIFORM_T1, UNIFORM_T2, _SOURCE_U),
    WHITE_MATTER: Tissue(LABEL_NAMES[WHITE_MATTER], UNIFORM_T1, UNIFORM_T2, _SOURCE_U),
    GRAY_MATTER:  Tissue(LABEL_NAMES[GRAY_MATTER], UNIFORM_T1, UNIFORM_T2, _SOURCE_U),
}

# Config T.  Stanisz et al. measured no fat, bone marrow or scalp at 3 T, so the
# bright outer shell - skull and scalp in the Shepp-Logan picture - is given
# their skeletal muscle values rather than a number from another paper.
CONFIG_T = {
    SKULL:        STANISZ_3T["skeletal muscle"],
    WHITE_MATTER: STANISZ_3T["white matter"],
    GRAY_MATTER:  STANISZ_3T["gray matter"],
}

#: The two configurations of proposal section "Phantom and tissue properties".
CONFIGS = {"U": CONFIG_U, "T": CONFIG_T}

# The two cancelled ellipsoids have PD = 0 and so produce no signal whatever
# their relaxation times; they are left at zero, like the background.
NO_SIGNAL = (BACKGROUND, VENTRICLE)


def table(config="T"):
    """The configuration as rows of (label, name, T1 ms, T2 ms, source)."""
    tissues = CONFIGS[check_config(config)]
    return [(label, t.name, t.T1 * 1000, t.T2 * 1000, t.source)
            for label, t in sorted(tissues.items())]


def check_config(config):
    """Return `config` if it names a configuration, else raise ValueError."""
    if config not in CONFIGS:
        raise ValueError(f"config must be one of {sorted(CONFIGS)}, got {config!r}")
    return config
