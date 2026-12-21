"""Check the MRzero physics on the Shepp-Logan phantom against the Bloch solutions.

Each experiment returns (x, simulated, analytical): the signal of the whole
phantom divided by its total PD. Run this file to save outputs/validation.png.
"""
import math
from pathlib import Path

import numpy as np
import pypulseq as pp

import _project_path  # noqa: F401  (puts the project root on sys.path)
from bloch import build_gre, simulate
from config import FLIP_ANGLE, TE, TR
from phantom import load_phantom

N = 16
RF = 100e-6
ADC = 20e-6


def spoiled_gre_signal(pd, t1, t2, t2dash, flip_angle=FLIP_ANGLE, tr=TR, te=TE):
    """Analytical steady-state signal of an ideally spoiled GRE."""
    a, e1 = math.radians(flip_angle), np.exp(-tr / t1)
    return (pd * math.sin(a) * (1 - e1) / (1 - math.cos(a) * e1)
            * np.exp(-te * (1 / t2 + 1 / t2dash)))


def tissue_values(phantom):
    """PD, T1, T2, T2' of the non-empty voxels."""
    mask = phantom.PD > 0
    return [getattr(phantom, k)[mask].double().numpy() for k in ("PD", "T1", "T2", "T2dash")]


def pulse_signal(phantom, flip, te=TE, inversion_time=None):
    """Signal at `te` after one pulse, optionally preceded by a 180 degree pulse."""
    seq = pp.Sequence()

    def pulse(angle):
        seq.add_block(pp.make_block_pulse(math.radians(angle), duration=RF, use="excitation"))

    if inversion_time is not None:
        pulse(180)
        seq.add_block(pp.make_delay(round(inversion_time - RF, 6)))
    pulse(flip)
    seq.add_block(pp.make_delay(round(te - RF / 2 - ADC / 2, 6)))
    seq.add_block(pp.make_adc(1, duration=ADC))
    return simulate(seq, phantom, "rf")[0].real / float(phantom.PD.sum())


def rf_excitation(phantom):
    pd, _, t2, t2dash = tissue_values(phantom)
    flips = np.array([15, 30, 60, 90, 120, 150, 180])
    decay = (pd * np.exp(-TE * (1 / t2 + 1 / t2dash))).sum() / pd.sum()
    return flips, [pulse_signal(phantom, f) for f in flips], np.sin(np.radians(flips)) * decay


def t2_decay(phantom):
    pd, _, t2, t2dash = tissue_values(phantom)
    times = np.array([2, 10, 20, 40, 70, 100, 150, 200]) * 1e-3
    expected = [(pd * np.exp(-t * (1 / t2 + 1 / t2dash))).sum() / pd.sum() for t in times]
    return times, [pulse_signal(phantom, 90, te=t) for t in times], expected


def t1_recovery(phantom):
    pd, t1, t2, t2dash = tissue_values(phantom)
    times = np.array([0.01, 0.2, 0.4, 0.7, 1, 1.5, 2, 3, 4])
    weight = pd * np.exp(-TE * (1 / t2 + 1 / t2dash)) / pd.sum()
    expected = [(weight * (1 - 2 * np.exp(-t / t1))).sum() for t in times]
    return times, [pulse_signal(phantom, 90, inversion_time=t) for t in times], expected


def steady_state(phantom, n_tr=300):
    """Signal at the k-space centre from the first pulse on, without dummies."""
    n = phantom.PD.shape[0]
    seq = build_gre(order=np.zeros((n_tr, 2), int), n=n, dummies=0)
    simulated = np.abs(simulate(seq, phantom).reshape(n_tr, n)[:, n // 2])
    pd, t1, t2, t2dash = tissue_values(phantom)
    final = spoiled_gre_signal(pd, t1, t2, t2dash)
    start = pd * math.sin(math.radians(FLIP_ANGLE)) * np.exp(-TE * (1 / t2 + 1 / t2dash))
    factor = math.cos(math.radians(FLIP_ANGLE)) * np.exp(-TR / t1)
    pulses = np.arange(n_tr)
    expected = [(final + (start - final) * factor**i).sum() for i in pulses]
    return pulses, simulated / pd.sum(), np.array(expected) / pd.sum()


EXPERIMENTS = {
    "RF excitation": (rf_excitation, "Flip angle (degrees)"),
    "T1 recovery after inversion": (t1_recovery, "Inversion time (s)"),
    "Transverse decay (T2 and T2')": (t2_decay, "Echo time (s)"),
    "Approach to spoiled-GRE steady state": (steady_state, "Pulse number"),
}


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    phantom = load_phantom("T", N)
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
    for ax, (title, (experiment, xlabel)) in zip(axes.flat, EXPERIMENTS.items()):
        x, simulated, analytical = map(np.asarray, experiment(phantom))
        print(f"{title}: largest error {np.abs(simulated - analytical).max():.1e}")
        step = max(1, len(x) // 20)
        ax.plot(x, analytical, color="#257de0", lw=2, label="Analytical")
        ax.plot(x[::step], simulated[::step], "o", ms=7, color="#f47230", mec="white",
                label="MRzero")
        ax.set(title=title, xlabel=xlabel, ylabel="Signal / total PD")
        ax.grid(color="#e7e7e7", lw=0.8)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0, 0].legend(frameon=False)
    fig.suptitle(f"Shepp-Logan phantom, configuration T, {N}³ voxels")
    Path("outputs").mkdir(exist_ok=True)
    fig.savefig("outputs/validation.png", dpi=150)
