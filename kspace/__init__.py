"""kspace - acquisition and motion synchronization (Person 4). See kspace/README.md."""
from .pipeline import acquire, load, place_cartesian, save
from .scenarios import SCENARIOS, Scenario, select
from .sync import ReadoutClock, displacement_motion, echo_times, frames_and_poses, rotation_motion
from .trajectory import Trajectory, cartesian, load_trajectory, save_trajectory, stack_of_stars

__all__ = [
    "SCENARIOS", "ReadoutClock", "Scenario", "Trajectory", "acquire", "cartesian",
    "displacement_motion", "echo_times", "frames_and_poses", "load", "load_trajectory",
    "place_cartesian", "rotation_motion", "save", "save_trajectory", "select", "stack_of_stars",
]
