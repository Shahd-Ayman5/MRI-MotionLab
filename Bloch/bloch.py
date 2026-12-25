"""3D spoiled GRE sequences (Cartesian and radial stack-of-stars) and Bloch signal simulation with MRzero."""
import math
import os
import tempfile
from pathlib import Path

import MRzeroCore as mr0
import numpy as np
import pypulseq as pp
import torch

from config import FLIP_ANGLE, FOV, MATRIX, TE, TR

DUMMIES = 300          # TRs without ADC, to reach the steady state (2.4 s)
RF_DURATION = 100e-6
DWELL = 20e-6          # time per ADC sample (Cartesian)
# Stack-of-stars spokes are 2x oversampled: half the dwell keeps the gradient and
# the time per 1/FOV the same as the Cartesian readout
SOS_DWELL = DWELL / 2
RF_SPOILING = 117.0    # quadratic RF phase increment, degrees
# "cpu" or "cuda" (needs the CUDA build of torch, see ENVIRONMENT.md)
DEVICE = os.environ.get("BLOCH_DEVICE", "cpu")
# Simulated together; lower it if memory runs out
VOXELS_PER_GROUP = 8000 if DEVICE == "cpu" else 32000


def readout_times(n_readouts, tr=TR, te=TE, dummies=DUMMIES):
    """Echo time of every readout in seconds, on the clock MRzero uses for motion."""
    return (dummies + np.arange(n_readouts)) * tr + te


def build_gre(order, n=MATRIX, fov=FOV, flip_angle=FLIP_ANGLE, tr=TR, te=TE,
              dummies=DUMMIES):
    """Build the Cartesian 3D spoiled GRE: one readout along x per (ky, kz) row of `order`.

    `order` holds integers from -n//2 to n - n//2 - 1, shape (readouts, 2).

    Sample i of a readout is at kx = (i - n//2) / fov; kx = 0 is acquired at TE.
    """
    order = np.asarray(order)
    readouts = [(1.0, 0.0, ky, kz) for ky, kz in order]
    return _build_spoiled_gre(readouts, n, fov, flip_angle, tr, te, dummies)


def build_sos(trajectory, dwell, **kwargs):
    """Radial GRE for a kspace.trajectory Trajectory of kind "sos".

    The signature kspace.providers.BlochProvider expects (build_radial=build_sos).
    """
    return build_radial_coords(trajectory.coords, trajectory.n, dwell=dwell, **kwargs)


def build_radial_coords(coords, n=MATRIX, fov=FOV, flip_angle=FLIP_ANGLE, tr=TR, te=TE,
                        dummies=DUMMIES, dwell=DWELL):
    """Spoiled GRE with one straight readout per spoke of `coords`.

    coords: (readouts, samples, 3) k-space positions in units of 1/fov. Each spoke
    must be a straight line in kx-ky through the centre, evenly spaced, at one kz
    integer. k = 0 is crossed at TE (between two samples if the count is even).
    """
    coords = np.asarray(coords, dtype=float)
    first, last = coords[:, 0, :2], coords[:, -1, :2]
    span = np.linalg.norm(last - first, axis=1)
    m = coords.shape[1]
    step = span[0] / (m - 1)
    if not np.allclose(span, span[0], rtol=1e-4):
        raise ValueError("all spokes must have the same length")
    direction = (last - first) / span[:, None]
    r0 = np.einsum("ij,ij->i", first, direction)
    if not np.allclose(r0, r0[0], atol=1e-3 * step):
        raise ValueError("all spokes must start at the same radius")
    kz = np.round(coords[:, 0, 2])
    readouts = [(cx, cy, 0, int(z)) for (cx, cy), z in zip(direction, kz)]
    return _build_spoiled_gre(readouts, n, fov, flip_angle, tr, te, dummies,
                              samples=m, step=step, start=r0[0], dwell=dwell)


def _build_spoiled_gre(readouts, n, fov, flip_angle, tr, te, dummies,
                       samples=None, step=1.0, start=None, dwell=DWELL):
    """Spoiled GRE with one readout per (cx, cy, ky, kz) entry of `readouts`.

    The readout gradient points along (cx, cy) in the x-y plane (a unit vector);
    ky and kz are phase-encoding steps in units of 1/fov, rewound after the readout.
    Sample i of every readout is at k = start + i * step along (cx, cy), in 1/fov;
    the defaults give the Cartesian n samples from -n//2.
    """
    samples = n if samples is None else samples
    start = -(n // 2) if start is None else start
    system = pp.Opts()
    dk = 1 / fov

    def grad(channel, area, duration=None):
        extra = {} if duration is None else {"duration": duration}
        return pp.make_trapezoid(channel, area=area, system=system, **extra)

    flat_area = samples * step * dk
    readout = pp.make_trapezoid("x", flat_area=flat_area, flat_time=samples * dwell,
                                system=system)
    ramp_area = readout.amplitude * readout.rise_time / 2
    # Each sample sits at the centre of its dwell interval on the flat top
    prephase = (start - step / 2) * dk - ramp_area
    # Net moment of 2 readout lengths per TR: leftover signal stays outside k-space
    spoil = 2 * max(flat_area, n * dk) - (prephase + readout.area)
    encode_time = pp.calc_duration(grad("x", prephase))
    spoil_time = pp.calc_duration(grad("x", spoil))

    centre = (0.5 - start / step) * dwell   # time on the flat top when k = 0
    te_delay = te - RF_DURATION / 2 - encode_time - readout.rise_time - centre
    tr_delay = (tr - RF_DURATION - encode_time - te_delay
                - pp.calc_duration(readout) - spoil_time)
    if te_delay < -1e-9:
        raise ValueError("TE is too short for this readout (shorten dwell)")
    if tr_delay < -1e-9:
        raise ValueError("TR is too short for this readout and TE")
    raster = system.block_duration_raster
    te_delay = round(max(te_delay, 0) / raster) * raster
    tr_delay = (tr - RF_DURATION - encode_time - te_delay
                - pp.calc_duration(readout) - spoil_time)
    tr_delay = round(tr_delay / raster) * raster
    if tr_delay < 0:
        raise ValueError("TR is too short for this readout and TE")
    te_delay, tr_delay = pp.make_delay(te_delay), pp.make_delay(max(tr_delay, 0))

    def readout_along(channel, c):
        """The readout trapezoid scaled by c, on `channel` (same timing)."""
        return pp.make_trapezoid(channel, flat_area=c * flat_area, flat_time=readout.flat_time,
                                 rise_time=readout.rise_time, fall_time=readout.fall_time,
                                 system=system)

    seq = pp.Sequence(system)
    for i, (cx, cy, ky, kz) in enumerate([(1.0, 0.0, 0, 0)] * dummies + list(readouts)):
        phase = math.radians(RF_SPOILING * i * (i + 1) / 2 % 360)
        rf = pp.make_block_pulse(math.radians(flip_angle), duration=RF_DURATION,
                                 phase_offset=phase, use="excitation", system=system)
        adc = pp.make_adc(samples, dwell=dwell, delay=readout.rise_time,
                          phase_offset=phase, system=system)
        seq.add_block(rf)
        seq.add_block(grad("x", cx * prephase, encode_time),
                      grad("y", cy * prephase + ky * dk, encode_time),
                      grad("z", kz * dk, encode_time))
        seq.add_block(te_delay)
        gro = (readout_along("x", cx), readout_along("y", cy))
        seq.add_block(*gro, adc) if i >= dummies else seq.add_block(*gro)
        seq.add_block(grad("x", cx * spoil, spoil_time),
                      grad("y", cy * spoil - ky * dk, spoil_time),
                      grad("z", -kz * dk, spoil_time))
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
    if DEVICE != "cpu":
        data, mr0_seq = _to_gpu(data, mr0_seq)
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
    return signal.cpu().numpy()


def _to_gpu(data, mr0_seq):
    """Phantom and sequence on the GPU; the motion functions still run on the CPU."""
    gpu_seq = mr0_seq.cuda()
    # MRzero sums the TR durations on the device, and the motion lookup relies on that
    # clock (kspace.sync.ReadoutClock), so it must be the same as on the CPU
    cpu_clock, gpu_clock = (
        np.add.accumulate(torch.stack([rep.event_time.sum() for rep in s]).cpu().numpy(),
                          dtype=np.float32) for s in (mr0_seq, gpu_seq))
    if np.abs(cpu_clock - gpu_clock).max() > 1e-5:
        raise RuntimeError("the GPU and CPU sequence clocks differ")

    def on_cpu(motion):
        def moved(time):
            result = motion(time.cpu())
            if isinstance(result, tuple):
                return tuple(part.to(time.device) for part in result)
            return result.to(time.device)
        return motion and moved

    data = data.cuda()
    data.phantom_motion = on_cpu(data.phantom_motion)
    data.voxel_motion = on_cpu(data.voxel_motion)
    return data, gpu_seq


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
