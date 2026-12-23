"""V2-V7: our reconstruction against the verbatim authors' recon_image (needs SigPy).

    python -m pytest recon/tests/test_sos_validation.py

Original data come from the authors' own forward model (the copied generate_kspace
in kspace/tests/reference.py) and, for Person 4's layout, from
kspace/tests/helpers.reference_signal. Small sizes only: n = 16 and 32.
"""
import numpy as np
import pytest

sp = pytest.importorskip("sigpy")

from scipy.ndimage import affine_transform  # noqa: E402

from kspace import place_cartesian  # noqa: E402
from kspace.tests import reference  # noqa: E402
from kspace.tests.helpers import blobs, reference_signal  # noqa: E402
from kspace.tests.mocks import FourierBloch  # noqa: E402
from kspace.trajectory import cartesian, stack_of_stars  # noqa: E402
from motion import MotionEngine, drift, instantaneous, pose_to_matrix, readouts_per_frame, static  # noqa: E402
from phantom import core_size, paper_pd  # noqa: E402
from recon import layout, normalize, sos  # noqa: E402
from recon.cartesian import reconstruct_cartesian  # noqa: E402
from recon.reference import authors  # noqa: E402

FRAMES, THETA, AXIS = 8, 10, "x"          # test values only
PROFILES = {"static": lambda: static(FRAMES), "instantaneous": lambda: instantaneous(THETA, AXIS, F=FRAMES),
            "drift": lambda: drift(THETA, AXIS, F=FRAMES)}
AUTHORS_NAME = {"smooth": "Smooth", "non-smooth": "Non-Smooth"}


def moving_phantom(n, motion):
    """The authors' moving phantom (frames, z, y, x): paper PD, affine_transform (order 3)."""
    volume = paper_pd(core_size(n), n)
    poses = PROFILES[motion]().poses
    return np.array([affine_transform(volume, pose_to_matrix(p, volume.shape)) for p in poses])


def original(n, kind, ordering, motion):
    """(kdata in the authors' layout, Person 4 trajectory, engine) for one scenario."""
    smooth = ordering == "smooth"
    kdata = reference.generate_kspace(moving_phantom(n, motion), kind, smooth)
    if kind == "cartesian":
        trajectory = cartesian(n, ordering)
    else:
        trajectory = stack_of_stars(n, ordering, readouts_per_frame("sos", n, FRAMES) * FRAMES)
    return kdata, trajectory, MotionEngine(PROFILES[motion](), (n,) * 3)


def rel_max(a, b):
    return float(np.abs(a - b).max() / np.abs(b).max())


CASES = [(n, o, m) for n in (16, 32) for o in ("smooth", "non-smooth")
         for m in ("static", "instantaneous", "drift")]


# ---- V2: Cartesian ----
@pytest.mark.parametrize("n, ordering, motion", CASES)
def test_V2_cartesian_matches_authors(n, ordering, motion):
    kdata, trajectory, engine = original(n, "cartesian", ordering, motion)
    theirs = layout.image_from_authors(authors.recon_image(kdata, "Cartesian", AUTHORS_NAME[ordering]))
    # the authors' summed k-space, transposed to (kx, ky, kz)
    ours = reconstruct_cartesian(layout.kspace_from_authors(kdata.sum(axis=0)))
    assert rel_max(ours, theirs) <= 1e-6
    # the baseline path: reference_signal in Person 4's layout, placed by Person 4's function
    data = dict(n=n, ordering=ordering, trajectory="cartesian", order=trajectory.order,
                signal=np.empty((n * n, n)))
    placed = place_cartesian(reference_signal(paper_pd(core_size(n), n).transpose(2, 1, 0),
                                              data, engine), trajectory.order, n)
    assert rel_max(reconstruct_cartesian(placed), theirs) <= 1e-6


# ---- V3: Stack-of-Stars, every sample ----
# Rounding the coordinates alone (Person 4 stores float32; the authors' values are
# float32 * float64 = float64) changes 20 unpreconditioned CG iterations by up to
# 3.8e-4 of the image maximum - the authors' own recon_image changes by 2-4e-4 when its
# coordinates are rounded to float32 (measured at n = 16 and 32). So:
#   V3a  exact algorithm equivalence: the authors' coordinate values, identical result.
#   V3c  bounded numerical comparison with Person 4's float32 coordinates, threshold
#        1e-3 (largest measured gap 3.8e-4). NOT an exact match.
#   V3d  supporting evidence only: the authors' own loop with float32 coordinates
#        moves by a similar amount (the 3x factor is a heuristic).
# See recon/VALIDATION.md, "Coordinate precision".
P4_COORD_BOUND = 1e-3


def authors_coords_in_person4_layout(kdata, n, ordering, trajectory):
    """The authors' float64 (ky, kx) values, arranged like Person 4's coords (R, S, 3)."""
    c = authors.gen_radial_coords(kdata.shape[0] * kdata.shape[2], kdata.shape[3], is_3d=False,
                                  tiny_level=0 if ordering == "smooth" else 3) * n * np.sqrt(2)
    coords = np.repeat(np.concatenate([c[..., ::-1], np.zeros(c.shape[:2] + (1,))], -1), n, axis=0)
    coords[..., 2] = trajectory.coords[..., 2]
    return coords


@pytest.mark.parametrize("n, ordering, motion", CASES)
def test_V3_sos_matches_authors_all_samples(n, ordering, motion):
    kdata, trajectory, engine = original(n, "sos", ordering, motion)
    theirs = layout.image_from_authors(authors.recon_image(kdata, "Hybrid", AUTHORS_NAME[ordering]))
    # the baseline path gives exactly the authors' data in Person 4's layout
    data = dict(n=n, ordering=ordering, trajectory="sos", order=trajectory.order,
                signal=np.empty(trajectory.coords.shape[:2]))
    signal = reference_signal(paper_pd(core_size(n), n).transpose(2, 1, 0), data, engine)
    np.testing.assert_array_equal(signal, layout.from_authors_sos(kdata))

    # V3a: the same algorithm - identical result with the authors' coordinate values
    exact = authors_coords_in_person4_layout(kdata, n, ordering, trajectory)
    ours_exact = sos.reconstruct_sos(signal, exact, n, order=trajectory.order)
    assert ours_exact.shape == theirs.shape == (n, n, n)    # V6b: same axes after transposing
    np.testing.assert_array_equal(ours_exact, theirs)

    # V3c: Person 4's float32 coordinates - within the rounding bound
    ours = sos.reconstruct_sos(signal, trajectory.coords, n, order=trajectory.order)
    assert rel_max(ours, theirs) <= P4_COORD_BOUND
    # an all-True valid mask takes the same path
    np.testing.assert_array_equal(
        sos.reconstruct_sos(signal, trajectory.coords, n, np.ones(signal.shape, bool)), ours)


@pytest.mark.parametrize("n, ordering", [(16, "smooth"), (32, "non-smooth")])
def test_V3d_person4_gap_is_coordinate_rounding(n, ordering):
    """The authors' own algorithm, with float32-rounded coordinates, moves as much."""
    kdata, trajectory, _ = original(n, "sos", ordering, "static")
    theirs = layout.image_from_authors(authors.recon_image(kdata, "Hybrid", AUTHORS_NAME[ordering]))
    # recon_image's 'Hybrid' loop, unchanged except that SigPy gets float32 coordinates
    c32 = authors.gen_radial_coords(kdata.shape[0] * kdata.shape[2], kdata.shape[3], is_3d=False,
                                    tiny_level=0 if ordering == "smooth" else 3) * n * np.sqrt(2)
    A = sp.linop.NUFFT(ishape=[n, n], coord=c32.astype(np.float32))
    parts = np.zeros((n, n, n), np.complex64)
    for s in range(n):
        parts[s] = sp.app.LinearLeastSquares(A, np.reshape(kdata[:, s], (-1, kdata.shape[3])),
                                             lamda=1e-6, max_iter=20, show_pbar=False).run()
    floor = rel_max(layout.image_from_authors(sp.ifft(parts, axes=(0,))), theirs)
    gap = rel_max(sos.reconstruct_sos(layout.from_authors_sos(kdata), trajectory.coords, n), theirs)
    assert gap <= 3 * floor + 1e-6
    assert P4_COORD_BOUND >= 2.5 * floor                     # the bound sits above the floor


def test_V3b_flattened_coordinates_give_the_same_operator():
    n = 16
    kdata, trajectory, _ = original(n, "sos", "non-smooth", "instantaneous")
    coord, data = sos.prepare(layout.from_authors_sos(kdata), trajectory.coords, n)
    shaped = sp.app.LinearLeastSquares(sp.linop.NUFFT([n, n], coord), data[5], lamda=1e-6,
                                       max_iter=20, show_pbar=False).run()
    flat = sp.app.LinearLeastSquares(sp.linop.NUFFT([n, n], coord.reshape(-1, 2)),
                                     data[5].reshape(-1), lamda=1e-6, max_iter=20,
                                     show_pbar=False).run()
    assert rel_max(flat, shaped) <= 1e-6


# ---- V4: the valid mask ----
def sos_trajectory(n=16, ordering="smooth"):
    return stack_of_stars(n, ordering, readouts_per_frame("sos", n, FRAMES) * FRAMES)


def test_V4a_filter_keeps_coordinate_sample_correspondence():
    n = 16
    t = sos_trajectory(n, "non-smooth")
    spokes, samples = t.n_readouts // n, t.n_samples
    r = np.arange(t.n_readouts)
    tag = (r // n)[:, None] * 10_000 + (r % n)[:, None] * 100 + np.arange(samples)
    coord, data = sos.prepare(tag.astype(np.complex64), t.coords, n, t.valid)
    full = layout.coords_to_authors(t.coords, n)
    keep = t.valid[::n]
    assert coord.shape == (keep.sum(), 2) and data.shape == (n, keep.sum())
    for kz_index in range(n):
        decoded = data[kz_index].real.astype(np.int64)
        spoke, kz, sample = decoded // 10_000, decoded // 100 % 100, decoded % 100
        assert (kz == kz_index).all()                        # rows stay with their partition
        assert keep[spoke, sample].all()                     # only valid samples kept
        np.testing.assert_array_equal(coord, full[spoke, sample])   # coordinate of that sample
    assert len(np.unique(spoke * 100 + sample)) == keep.sum()       # each kept once


def test_V4c_invalid_samples_have_no_influence():
    n = 16
    t = sos_trajectory(n)
    signal = FourierBloch(blobs(n)).simulate(t, FourierBloch(blobs(n)).load_phantom("U", n))
    signal = signal.reshape(t.coords.shape[:2]).astype(np.complex64)
    junk = signal.copy()
    junk[~t.valid] = 1e3 * (1 + 1j)
    np.testing.assert_array_equal(sos.reconstruct_sos(junk, t.coords, n, t.valid),
                                  sos.reconstruct_sos(signal, t.coords, n, t.valid))


def test_V4d_valid_only_equals_a_hand_built_subset():
    n = 16
    kdata, t, _ = original(n, "sos", "smooth", "drift")
    signal = layout.from_authors_sos(kdata)
    ours = sos.reconstruct_sos(signal, t.coords, n, t.valid)
    keep = t.valid[::n]
    coord = layout.coords_to_authors(t.coords, n)[keep].astype(np.float64)   # as prepare() does
    A = sp.linop.NUFFT([n, n], coord)
    parts = np.array([sp.app.LinearLeastSquares(A, kdata[:, p].reshape(-1, kdata.shape[3])[keep],
                                                lamda=1e-6, max_iter=20, show_pbar=False).run()
                      for p in range(n)])
    by_hand = layout.image_from_authors(sp.ifft(parts.astype(np.complex64), axes=(0,)))
    np.testing.assert_array_equal(ours, by_hand)


# ---- V6: conventions ----
def centroid(image, threshold=0.1):
    image = np.abs(image)
    image = np.where(image < threshold * image.max(), 0, image)
    grid = np.stack(np.meshgrid(*[np.arange(len(image))] * 3, indexing="ij"), -1)
    return (image[..., None] * grid).sum((0, 1, 2)) / image.sum()


@pytest.mark.parametrize("valid", [False, True], ids=["all", "valid-only"])
def test_V6a_coordinate_order_puts_the_object_in_place(valid):
    """Off-centre blobs; Fourier data on Person 4's coordinates (MRzero's sign convention)."""
    n = 16
    pd = blobs(n, centres=((4, 1, -2, 1.0),))
    t = sos_trajectory(n, "non-smooth")
    bloch = FourierBloch(pd)
    signal = bloch.simulate(t, bloch.load_phantom("U", n)).reshape(t.coords.shape[:2])
    mask = t.valid if valid else None
    ours = sos.reconstruct_sos(signal, t.coords, n, mask)
    np.testing.assert_allclose(centroid(ours), centroid(pd), atol=0.1)
    swapped = t.coords[..., [1, 0, 2]]                     # kx and ky exchanged
    assert np.abs(centroid(sos.reconstruct_sos(signal, swapped, n, mask)) - centroid(pd)).max() > 0.5


def test_V6c_scaling():
    n = 32
    kdata_c, *_ = original(n, "cartesian", "smooth", "static")
    cart = np.abs(reconstruct_cartesian(layout.kspace_from_authors(kdata_c.sum(0))))
    np.testing.assert_allclose(cart, paper_pd(core_size(n), n).transpose(2, 1, 0), atol=1e-5)
    kdata_s, t, _ = original(n, "sos", "smooth", "static")
    signal = layout.from_authors_sos(kdata_s)
    head = paper_pd(core_size(n), n).transpose(2, 1, 0) > 0
    for mask in (None, t.valid):
        image = np.abs(sos.reconstruct_sos(signal, t.coords, n, mask))
        assert abs(normalize.ls_scale(image, cart, head) - 1) < 0.05   # no hidden scale factor


def test_V6d_kz_inverse_fft_puts_a_slab_at_its_z():
    n = 16
    t = sos_trajectory(n)
    for z0 in (3, -5):
        pd = np.zeros((n, n, n), np.float32)
        pd[5:11, 5:11, n // 2 + z0] = 1.0                  # thin slab at z = z0
        bloch = FourierBloch(pd)
        signal = bloch.simulate(t, bloch.load_phantom("U", n)).reshape(t.coords.shape[:2])
        profile = np.abs(sos.reconstruct_sos(signal, t.coords, n, t.valid)).sum((0, 1))
        assert profile.argmax() == n // 2 + z0
        flipped = signal.reshape(-1, n, signal.shape[1])[:, ::-1].reshape(signal.shape)
        wrong = np.abs(sos.reconstruct_sos(flipped, t.coords, n, t.valid)).sum((0, 1))
        assert wrong.argmax() != n // 2 + z0                # kz order matters (negative control)


# ---- V7 ----
def test_V7_settings_are_recorded():
    s = sos.settings()
    assert s["sigpy"] == "0.1.27" and {"numpy", "numba", "device", "lamda", "max_iter",
                                       "oversamp", "width"} <= set(s)
    assert (s["lamda"], s["max_iter"], s["oversamp"], s["width"]) == (1e-6, 20, 1.25, 4)
