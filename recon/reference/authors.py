"""Authors' reconstruction, copied verbatim as the reference implementation.

Source
    Schauman S. et al., "An Exploration of Motion-Sampling Interactions in 3D MRI
    for Neuroimaging", MRM 2025, doi:10.1002/mrm.70132.
    https://gitlab.com/neuromr_karolinska/motion_sampling_plots
    commit cfa3baaaaaa99e8a8ac58c754b89a3337be6a7d9
    file   paper/motion_sampling_simulations.py
    lines  166-211 (gen_radial_coords) and 267-302 (recon_image)

Licence: MIT, Copyright 2025 Sophie Schauman (full text below).

Edits, and the only ones (checked by recon/tests/test_reference_copy.py):
  1. Every ``sp.Device(0)`` (the authors' GPU) is ``sp.Device(DEVICE)``; DEVICE
     defaults to -1, the CPU. The numerical steps are unchanged.
  2. ``import sigpy`` is optional at module level, so ``gen_radial_coords``
     (NumPy only) can be used without SigPy installed.
Nothing inside the two functions was changed otherwise, including the Kooshball
branch ('Non-Cartesian'), which this project does not test or use.

Layouts (authors): kdata 'Cartesian' (frames, kz, ky, kx); 'Hybrid'
(frames, kz, spokes_per_frame, samples). Images are complex, axes (z, y, x).
"""
# ---- LICENCE (verbatim from the authors' repository) ----
# Copyright 2025 Sophie Schauman
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
# ---- end of LICENCE ----
import numpy as np

try:
    import sigpy as sp
except ImportError:  # gen_radial_coords needs NumPy only
    sp = None

#: Device for the SigPy calls. -1 is the CPU; the authors used 0 (GPU, CuPy).
DEVICE = -1


# ===== verbatim: paper/motion_sampling_simulations.py, lines 166-211 =====
def gen_radial_coords(num_spokes, num_samples, is_3d, tiny_level=1):
    
    angles = np.zeros((num_spokes, 2), dtype=np.float32)
    if not is_3d : # 2D radial
        coords = np.zeros((num_spokes, num_samples, 2), dtype=np.float32)
        for ii in range(num_spokes):
            if tiny_level == 0:
                delta_phi = 180.0 / num_spokes
                phi = ii * delta_phi
            else:
                phi_step = 1.0 / (1.61803398875 + tiny_level - 1)
                phi = (180.0 * (phi_step * ii)) % 180
            theta = 0
            angles[ii] = (phi, theta)

    else:  # Kooshball
        coords = np.zeros((num_spokes, num_samples, 3), dtype=np.float32)
        for ii in range(num_spokes):
            if tiny_level == 0:
                zz = abs(ii - num_spokes ) / num_spokes
                xx = np.cos(np.sqrt(num_spokes * np.pi) * np.arcsin(zz)) * np.sqrt(1 - zz ** 2)
                yy = np.sin(np.sqrt(num_spokes * np.pi) * np.arcsin(zz)) * np.sqrt(1 - zz ** 2)

                theta = 90.0 - (np.arccos(zz) * 180.0 / np.pi)
                phi = np.arctan2(yy, xx)*180/np.pi
            else:
                phi_step = 1.0 / (0.4655712319**-1 + tiny_level - 1)
                phi = (360.0 * (phi_step * ii)) % 360
                theta_step = phi_step / (1 + 0.6823278038)
                theta = np.arcsin((theta_step * ii) % 1.0) * 180/np.pi


            angles[ii, :] = phi, theta
    r = np.linspace(-0.5, 0.5, num_samples)
    for ii in range(num_spokes):
        phi = angles[ii, 0] * np.pi / 180
        if is_3d:
            theta = angles[ii, 1] * np.pi / 180
            coords[ii, :, 2] = r * np.cos(phi) * np.cos(theta)
            coords[ii, :, 1] = r * np.sin(phi) * np.cos(theta)
            coords[ii, :, 0] = r * np.sin(theta)
        else:
            coords[ii, :, 0] = r * np.cos(phi)
            coords[ii, :, 1] = r * np.sin(phi)
    
    return coords


# ===== verbatim: paper/motion_sampling_simulations.py, lines 267-302 =====
def recon_image(kdata, sampling_type, sampling_smoothness):

    if sampling_type == 'Cartesian':
        image = sp.ifft(np.sum(kdata, axis=0), axes=(0, 1, 2))


    elif sampling_type == 'Hybrid':
        imsize = kdata.shape[1]
        if sampling_smoothness == 'Smooth':
            coord_2d = gen_radial_coords(kdata.shape[0]*kdata.shape[2], kdata.shape[3], is_3d=False, tiny_level=0 )*imsize*np.sqrt(2)
        elif sampling_smoothness == 'Non-Smooth':
            coord_2d = gen_radial_coords(kdata.shape[0]*kdata.shape[2], kdata.shape[3], is_3d=False, tiny_level=3 )*imsize*np.sqrt(2)
        image = np.zeros((imsize, imsize, imsize), dtype=np.complex64)

        with sp.Device(DEVICE):
            A = sp.linop.NUFFT(ishape=[imsize, imsize], coord=sp.to_device(coord_2d, sp.Device(DEVICE)))
            for slice in range(kdata.shape[1]):
                image[slice,:,:] = sp.to_device(sp.app.LinearLeastSquares(A, sp.to_device(np.reshape(kdata[:,slice,:,:], (-1, kdata.shape[3])), sp.Device(DEVICE)), lamda=1e-6, max_iter=20, show_pbar=True).run())
        image = sp.ifft(image, axes=(0,))
        


    elif sampling_type == 'Non-Cartesian':
        imsize = int(np.ceil(kdata.shape[2]/(np.sqrt(3)*2)))
        if sampling_smoothness == 'Smooth':
            coord_3d = gen_radial_coords(kdata.shape[0]*kdata.shape[1], kdata.shape[2], is_3d=True, tiny_level=0)*imsize*np.sqrt(3)
        elif sampling_smoothness == 'Non-Smooth':
            coord_3d = gen_radial_coords(kdata.shape[0]*kdata.shape[1], kdata.shape[2], is_3d=True, tiny_level=3)*imsize*np.sqrt(3)
        
        image = np.zeros([imsize, imsize, imsize], dtype=np.complex64)
        with sp.Device(DEVICE):
            A = sp.linop.NUFFT(ishape=[imsize, imsize, imsize], coord=sp.to_device(coord_3d, sp.Device(DEVICE)))
            image = sp.app.LinearLeastSquares(A, sp.to_device(np.reshape(kdata, (-1, kdata.shape[2])), sp.Device(DEVICE)), lamda=0.1, max_iter=800, show_pbar=True).run()
            
     
    return sp.to_device(image)
