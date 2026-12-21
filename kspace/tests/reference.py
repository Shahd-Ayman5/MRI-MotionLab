"""Copies of the reference sampling functions, as ground truth for the tests.

Source: paper/motion_sampling_simulations.py, commit cfa3baaa, MIT licence,
Copyright 2025 Sophie Schauman. Changes: the Kooshball branches and the GPU context
(sp.Device(0)) are left out, and the Cartesian mask is returned by its own function.
Arrays are (z, y, x).
"""
import numpy as np
import sigpy as sp


def gen_radial_coords(num_spokes, num_samples, tiny_level):
    coords = np.zeros((num_spokes, num_samples, 2), dtype=np.float32)
    angles = np.zeros(num_spokes, dtype=np.float32)
    for ii in range(num_spokes):
        if tiny_level == 0:
            delta_phi = 180.0 / num_spokes
            phi = ii * delta_phi
        else:
            phi_step = 1.0 / (1.61803398875 + tiny_level - 1)
            phi = (180.0 * (phi_step * ii)) % 180
        angles[ii] = phi
    r = np.linspace(-0.5, 0.5, num_samples)
    for ii in range(num_spokes):
        phi = angles[ii] * np.pi / 180
        coords[ii, :, 0] = r * np.cos(phi)
        coords[ii, :, 1] = r * np.sin(phi)
    return coords


def sos_coords(im_size, num_frames, smooth):
    spokes_per_frame = int(np.ceil((im_size * np.pi / 2) / num_frames))
    return spokes_per_frame, gen_radial_coords(
        spokes_per_frame * num_frames, int(np.sqrt(2) * im_size * 2),
        tiny_level=0 if smooth else 3) * im_size * np.sqrt(2)


def cartesian_mask(im_size, num_frames, smooth):
    shape = (num_frames, im_size, im_size, im_size)
    readouts_per_frame = int(np.ceil(im_size * im_size / num_frames))
    mask = np.zeros((num_frames, im_size * im_size, im_size), dtype=np.float32)
    if smooth:
        for frame in range(num_frames):
            mask[frame, frame * readouts_per_frame:(frame + 1) * readouts_per_frame, :] = 1
        return np.transpose(np.reshape(mask, shape), (0, 2, 1, 3))
    readout_order = np.random.default_rng(0).permutation(im_size * im_size)
    for frame in range(num_frames):
        mask[frame, readout_order[frame * readouts_per_frame:(frame + 1) * readouts_per_frame], :] = 1
    return np.reshape(mask, shape)


def generate_kspace(phantom, sampling_type, smooth):
    im_size = phantom.shape[1]
    if sampling_type == "cartesian":
        return sp.fft(phantom, axes=(1, 2, 3)) * cartesian_mask(im_size, len(phantom), smooth)
    spokes_per_frame, coord_2d = sos_coords(im_size, len(phantom), smooth)
    phantom = sp.fft(phantom, axes=(1,))
    kspace = np.zeros((phantom.shape[0], phantom.shape[1], spokes_per_frame, coord_2d.shape[1]),
                      dtype=np.complex64)
    for frame in range(phantom.shape[0]):
        coord_2d_frame = coord_2d[frame * spokes_per_frame:(frame + 1) * spokes_per_frame, :, :]
        for slice in range(phantom.shape[1]):
            kspace[frame, slice] = sp.nufft(phantom[frame, slice], coord=coord_2d_frame, oversamp=2)
    return kspace
