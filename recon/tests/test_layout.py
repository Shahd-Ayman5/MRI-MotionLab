"""recon.layout against Person 4's trajectories and the authors' coordinates. NumPy only.

    python -m pytest recon/tests/test_layout.py
"""
import numpy as np
import pytest

from kspace.trajectory import stack_of_stars
from motion import readouts_per_frame
from recon import layout
from recon.reference import authors

TINY_LEVEL = {"smooth": 0, "non-smooth": 3}     # authors: 'Smooth' -> 0, 'Non-Smooth' -> 3
CASES = [(8, 4), (16, 8), (32, 100), (64, 100)]  # (n, frames); 64/100 is the pilot


def person4(n, frames, ordering):
    spokes = readouts_per_frame("sos", n, frames) * frames
    return stack_of_stars(n, ordering, spokes)


def authors_coord_2d(n, frames, ordering):
    """Exactly the authors' expression (generate_kspace and recon_image, 'Hybrid')."""
    spf = int(np.ceil((n * np.pi / 2) / frames))
    samples = int(np.sqrt(2) * n * 2)
    return authors.gen_radial_coords(spf * frames, samples, is_3d=False,
                                     tiny_level=TINY_LEVEL[ordering]) * n * np.sqrt(2)


# ---- the required test: coords_to_authors vs the authors' gen_radial_coords ----
@pytest.mark.parametrize("ordering", ["smooth", "non-smooth"])
@pytest.mark.parametrize("n, frames", CASES)
def test_coords_match_authors_gen_radial_coords(n, frames, ordering):
    ours = layout.coords_to_authors(person4(n, frames, ordering).coords, n)
    theirs = authors_coord_2d(n, frames, ordering)

    # Same number of spokes and samples
    assert ours.shape == theirs.shape == (readouts_per_frame("sos", n, frames) * frames,
                                          int(np.sqrt(2) * n * 2), 2)
    # Same value at every (spoke, sample, column): this fixes spoke order, sample order
    # and the (ky, kx) column order at once. 1e-4 of a k-space step is float32 rounding.
    np.testing.assert_allclose(ours, theirs, rtol=0, atol=1e-4)

    # Spoke order, stated explicitly: the angle of spoke i is the authors' formula for i
    i = np.arange(len(ours))
    expected = (i * 180.0 / len(ours) if ordering == "smooth"
                else (180.0 * (1.0 / (1.61803398875 + 3 - 1) * i)) % 180)
    tip = ours[:, -1]                                 # last sample, r > 0
    angle = np.rad2deg(np.arctan2(tip[:, 1], tip[:, 0])) % 180   # angle of (ky, kx) from ky
    wrapped = np.minimum(np.abs(angle - expected), 180 - np.abs(angle - expected))
    assert wrapped.max() < 1e-3

    # Sample order, stated explicitly: sample j sits at the authors' signed radius r[j],
    # running from -n/sqrt(2) to +n/sqrt(2) along every spoke's direction
    r = np.linspace(-0.5, 0.5, ours.shape[1]) * n * np.sqrt(2)
    direction = np.stack([np.cos(np.deg2rad(expected)), np.sin(np.deg2rad(expected))], -1)
    signed = np.einsum("ijk,ik->ij", ours, direction)
    np.testing.assert_allclose(signed, np.broadcast_to(r, signed.shape), atol=1e-4)
    if ours.shape[1] % 2:                             # odd: the middle sample is k = 0
        np.testing.assert_allclose(ours[:, ours.shape[1] // 2], 0, atol=1e-4)


@pytest.mark.parametrize("ordering", ["smooth", "non-smooth"])
def test_coordinate_comparison_detects_errors(ordering):
    """The comparison above must fail for swapped columns, reversed samples or moved spokes."""
    n, frames = 16, 8
    ours = layout.coords_to_authors(person4(n, frames, ordering).coords, n)
    theirs = authors_coord_2d(n, frames, ordering)
    wrong = {"columns swapped (kx, ky)": ours[..., ::-1],
             "samples reversed": ours[:, ::-1],
             "spokes rolled by one": np.roll(ours, 1, axis=0)}
    for name, bad in wrong.items():
        assert not np.allclose(bad, theirs, atol=1e-4), name


# ---- layout conversions ----
def tag_signal(n, spokes, samples):
    """Value of readout r, sample s = spoke*1e4 + (kz index)*1e2 + s, so it can be decoded."""
    r = np.arange(spokes * n)
    spoke, kz_index = r // n, r % n
    return (spoke[:, None] * 10_000 + kz_index[:, None] * 100
            + np.arange(samples)[None, :]).astype(np.int64)


@pytest.mark.parametrize("n, frames", [(8, 4), (16, 8)])
def test_to_authors_sos_places_every_sample(n, frames):
    t = person4(n, frames, "non-smooth")
    spokes, samples = t.n_readouts // n, t.n_samples
    signal = tag_signal(n, spokes, samples)
    kdata = layout.to_authors_sos(signal, n, frames)
    spf = spokes // frames
    assert kdata.shape == (frames, n, spf, samples)
    f, kz, j, s = np.meshgrid(*map(np.arange, kdata.shape), indexing="ij")
    np.testing.assert_array_equal(kdata, (f * spf + j) * 10_000 + kz * 100 + s)
    np.testing.assert_array_equal(layout.from_authors_sos(kdata), signal)


def test_from_authors_sos_is_reference_signal_reordering():
    """Same reordering as kspace/tests/helpers.reference_signal (copied expression)."""
    kdata = np.random.default_rng(1).normal(size=(4, 8, 4, 11))
    expected = kdata.transpose(0, 2, 1, 3).reshape(4 * 4 * 8, 11)
    np.testing.assert_array_equal(layout.from_authors_sos(kdata), expected)


def test_frames_must_divide_spokes():
    with pytest.raises(ValueError, match="frames"):
        layout.to_authors_sos(np.zeros((16 * 8, 45)), 8, 3)


def test_check_sos_order():
    n = 8
    t = person4(n, 4, "smooth")
    layout.check_sos_order(t.order, n)
    shuffled = t.order.copy()
    shuffled[[0, 1]] = shuffled[[1, 0]]
    with pytest.raises(ValueError, match="kz"):
        layout.check_sos_order(shuffled, n)
    with pytest.raises(ValueError, match="spokes"):
        layout.check_sos_order(np.roll(t.order, n, axis=0), n)


def test_spoke_coords_and_valid_are_shared_by_all_kz():
    n = 16
    t = person4(n, 8, "non-smooth")
    np.testing.assert_array_equal(layout.spoke_coords(t.coords, n), t.coords[::n, :, :2])
    np.testing.assert_array_equal(layout.spoke_valid(t.valid, n), t.valid[::n])
    bad = t.coords.copy()
    bad[1, 3, 0] += 0.01                              # kz partition 1 of spoke 0 moved
    with pytest.raises(ValueError, match="different"):
        layout.spoke_coords(bad, n)
    bad_valid = t.valid.copy()
    bad_valid[1, 0] = not bad_valid[1, 0]
    with pytest.raises(ValueError, match="differs"):
        layout.spoke_valid(bad_valid, n)


def test_axis_transposes():
    a = np.arange(2 * 3 * 4).reshape(2, 3, 4)
    np.testing.assert_array_equal(layout.kspace_to_authors(a), a.transpose(2, 1, 0))
    np.testing.assert_array_equal(layout.kspace_from_authors(layout.kspace_to_authors(a)), a)
    np.testing.assert_array_equal(layout.image_from_authors(layout.image_to_authors(a)), a)
    assert layout.image_from_authors(a)[3, 2, 1] == a[1, 2, 3]
