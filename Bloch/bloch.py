"""3D spoiled GRE sequence and Bloch signal simulation with MRzero."""
import math
import tempfile
from pathlib import Path

import MRzeroCore as mr0
import numpy as np
import pypulseq as pp
import torch

from config import FLIP_ANGLE, FOV, MATRIX, TE, TR

DUMMIES = 300          # TRs without ADC, to reach the steady state (2.4 s)
RF_DURATION = 100e-6
DWELL = 20e-6          # time per ADC sample
RF_SPOILING = 117.0    # quadratic RF phase increment, degrees
VOXELS_PER_GROUP = 8000  # simulated together; lower it if memory runs out


def cartesian_order(n=MATRIX):
    """Default readout order: (n*n, 2) integers (ky, kz), kz running fastest."""
    k = np.arange(n) - n // 2
    return np.stack(np.meshgrid(k, k, indexing="ij"), axis=-1).reshape(-1, 2)


def readout_times(n_readouts, tr=TR, te=TE, dummies=DUMMIES):
    """Echo time of every readout in seconds, on the clock MRzero uses for motion."""
    return (dummies + np.arange(n_readouts)) * tr + te


def build_gre(order=None, n=MATRIX, fov=FOV, flip_angle=FLIP_ANGLE, tr=TR, te=TE,
              dummies=DUMMIES):
    """Build the 3D spoiled GRE: one readout along x per (ky, kz) row of `order`.

    Sample i of a readout is at kx = (i - n//2) / fov; kx = 0 is acquired at TE.
    """
    order = cartesian_order(n) if order is None else np.asarray(order)
    system = pp.Opts()
    dk = 1 / fov

    def grad(channel, area, duration=None):
        extra = {} if duration is None else {"duration": duration}
        return pp.make_trapezoid(channel, area=area, system=system, **extra)

    readout = pp.make_trapezoid("x", flat_area=n * dk, flat_time=n * DWELL, system=system)
    ramp_area = readout.amplitude * readout.rise_time / 2
    prephase = -(n // 2 + 0.5) * dk - ramp_area
    # Net moment of 2n*dk per TR: leftover signal stays outside the sampled k-space
    spoil = 2 * n * dk - (prephase + readout.area)
    encode_time = pp.calc_duration(grad("x", prephase))
    spoil_time = pp.calc_duration(grad("x", spoil))

    te_delay = (te - RF_DURATION / 2 - encode_time - readout.rise_time
                - (n // 2 + 0.5) * DWELL)
    tr_delay = (tr - RF_DURATION - encode_time - te_delay
                - pp.calc_duration(readout) - spoil_time)
    if te_delay < -1e-9:
        raise ValueError("TE is too short for this matrix size")
    if tr_delay < -1e-9:
        raise ValueError("TR is too short for this matrix size and TE")
    te_delay, tr_delay = (pp.make_delay(round(max(d, 0), 6)) for d in (te_delay, tr_delay))
    gx_pre, gx_spoil = grad("x", prephase, encode_time), grad("x", spoil, spoil_time)

    seq = pp.Sequence(system)
    for i, (ky, kz) in enumerate([(0, 0)] * dummies + [tuple(k) for k in order]):
        phase = math.radians(RF_SPOILING * i * (i + 1) / 2 % 360)
        rf = pp.make_block_pulse(math.radians(flip_angle), duration=RF_DURATION,
                                 phase_offset=phase, use="excitation", system=system)
        adc = pp.make_adc(n, dwell=DWELL, delay=readout.rise_time,
                          phase_offset=phase, system=system)
        seq.add_block(rf)
        seq.add_block(gx_pre, grad("y", ky * dk, encode_time), grad("z", kz * dk, encode_time))
        seq.add_block(te_delay)
        seq.add_block(readout, adc) if i >= dummies else seq.add_block(readout)
        seq.add_block(gx_spoil, grad("y", -ky * dk, spoil_time), grad("z", -kz * dk, spoil_time))
        seq.add_block(tr_delay)

    ok, errors = seq.check_timing()
    if not ok:
        raise ValueError(f"Sequence timing errors: {errors[:3]}")
    return seq


def to_mrzero(seq):
    """Convert a PyPulseq sequence to an MRzero sequence."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "sequence.seq"
        seq.write(str(path))
        return mr0.Sequence.import_file(str(path))


def simulate(seq, phantom, spoiling="ideal"):
    """Simulate `seq` on an mr0.VoxelGridPhantom; return complex samples (readouts*n,).

    spoiling "ideal": transverse magnetisation is zero before every pulse.
    spoiling "rf":    also follows the echo pathways left over by gradient and RF
                      spoiling. Much slower, use it on small matrices only.

    If phantom.phantom_motion is set, MRzero moves the voxels during the scan.
    """
    if spoiling not in ("ideal", "rf"):
        raise ValueError("spoiling must be 'ideal' or 'rf'")
    data = phantom.build()
    mr0_seq = to_mrzero(seq)
    if spoiling == "ideal":
        graph = mr0.compute_graph(mr0_seq, data, max_state_count=20)
        _remove_echo_pathways(graph)
        threshold = 0
    else:
        graph = mr0.compute_graph(mr0_seq, data, tissues=_tissue_classes(data))
        threshold = 1e-3
    # The signal is a sum over voxels, so simulate them in groups to limit memory
    with torch.no_grad():
        signal = sum(
            mr0.execute_graph(
                graph, mr0_seq, _voxel_subset(data, voxels), min_emitted_signal=threshold,
                min_latent_signal=threshold, print_progress=False,
            )[:, 0]
            for voxels in torch.arange(len(data.PD)).split(VOXELS_PER_GROUP)
        )
    if not torch.isfinite(torch.view_as_real(signal)).all():
        raise ValueError("Simulation produced NaN or Inf")
    return signal.numpy()


def _voxel_subset(data, voxels):
    """The same MRzero phantom with only the given voxels."""
    motion = data.voxel_motion
    return mr0.SimData(
        data.PD[voxels], data.T1[voxels], data.T2[voxels], data.T2dash[voxels],
        data.D[voxels], data.B0[voxels], data.B1[:, voxels], data.coil_sens[:, voxels],
        data.size, data.affine, data.voxel_pos[voxels], data.nyquist, data.dephasing_func,
        phantom_motion=data.phantom_motion,
        voxel_motion=motion and (lambda time: motion(time)[:, voxels]),
    )


def _remove_echo_pathways(graph):
    """Keep only relaxed z0 magnetisation and the FID it produces at each pulse."""
    for i in range(1, len(graph)):
        kept = []
        for state in graph[i]:
            wanted = {"z0": "zz", "+": "z+"}.get(state.dist_type)
            state.ancestors = [a for a in state.ancestors
                               if a[0] == wanted and a[1].dist_type == "z0"]
            if state.ancestors:
                kept.append(state)
        if len(kept) != 2:
            raise RuntimeError(f"Expected z0 and one FID after pulse {i}, got {len(kept)}")
        graph[i] = kept


def _tissue_classes(data):
    """Distinct tissues of the phantom, so MRzero keeps the echoes of each one."""
    names = ("T1", "T2", "T2dash", "D")
    values = torch.stack([getattr(data, name) for name in names], dim=1).unique(dim=0)
    if len(values) > 20:
        raise ValueError("spoiling='rf' needs a phantom with at most 20 tissue classes")
    return {str(i): dict(zip(names, row.tolist())) for i, row in enumerate(values)}


def to_kspace(signal, order=None, n=MATRIX):
    """Sort samples into a centred k-space array with axes (kx, ky, kz)."""
    order = cartesian_order(n) if order is None else np.asarray(order)
    kspace = np.zeros((n, n, n), dtype=np.complex64)
    kspace[:, order[:, 0] + n // 2, order[:, 1] + n // 2] = signal.reshape(len(order), n).T
    return kspace


def reconstruct(kspace):
    """Inverse FFT of a centred k-space; complex image with axes (x, y, z)."""
    return np.fft.fftshift(np.fft.ifftn(np.fft.ifftshift(kspace)))


def spoiled_gre_signal(pd, t1, t2, t2dash, flip_angle=FLIP_ANGLE, tr=TR, te=TE):
    """Analytical steady-state signal of an ideally spoiled GRE."""
    a, e1 = math.radians(flip_angle), np.exp(-tr / t1)
    return (pd * math.sin(a) * (1 - e1) / (1 - math.cos(a) * e1)
            * np.exp(-te * (1 / t2 + 1 / t2dash)))
