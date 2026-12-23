"""recon - reconstruction and evaluation (Person 5).

Two evaluation protocols are kept apart everywhere:

* Protocol F (faithful reproduction): the authors' Original Fourier data in their
  layout, reconstructed by the verbatim ``recon.reference.authors.recon_image``
  with every sample.
* Protocol C (fair comparison): Original and Bloch data in Person 4's layout,
  reconstructed by the same project functions, using only the samples that
  ``valid`` marks as measured.

Images use the simulator axes (x, y, z). Modules that need SigPy import it
themselves, so the NumPy-only modules work without it.
"""
