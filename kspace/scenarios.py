"""The pilot: motion scenarios S1-S8 and the static reference S9 (spec section 8)."""
from dataclasses import dataclass

from .trajectory import CARTESIAN, NON_SMOOTH, SMOOTH, SOS

INSTANTANEOUS, DRIFT, STATIC = "instantaneous", "drift", "static"


@dataclass(frozen=True)
class Scenario:
    name: str
    trajectory: str
    ordering: str
    motion: str


# S9 is one scenario stored as three files: each motion image is compared with a
# motion-free image from the same sampling.
SCENARIOS = {s.name: s for s in (
    Scenario("S1", CARTESIAN, SMOOTH, INSTANTANEOUS),
    Scenario("S2", CARTESIAN, SMOOTH, DRIFT),
    Scenario("S3", CARTESIAN, NON_SMOOTH, INSTANTANEOUS),
    Scenario("S4", CARTESIAN, NON_SMOOTH, DRIFT),
    Scenario("S5", SOS, SMOOTH, INSTANTANEOUS),
    Scenario("S6", SOS, SMOOTH, DRIFT),
    Scenario("S7", SOS, NON_SMOOTH, INSTANTANEOUS),
    Scenario("S8", SOS, NON_SMOOTH, DRIFT),
    Scenario("S9_cartesian", CARTESIAN, SMOOTH, STATIC),
    Scenario("S9_sos_smooth", SOS, SMOOTH, STATIC),
    Scenario("S9_sos_nonsmooth", SOS, NON_SMOOTH, STATIC),
)}


def select(names):
    """Scenarios by name. "S9" means its three files, "all" means everything."""
    chosen = {}
    for name in names:
        found = [s for key, s in SCENARIOS.items()
                 if name in ("all", key) or name == key.split("_")[0]]
        if not found:
            raise ValueError(f"unknown scenario {name!r}; choose from {', '.join(SCENARIOS)}")
        chosen.update((s.name, s) for s in found)
    return list(chosen.values())
