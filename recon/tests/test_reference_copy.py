"""V1: recon/reference/authors.py is the authors' code, with only the documented edit.

Needs a local clone of the authors' repository:
    set AUTHORS_REPO=<path to motion_sampling_plots>      (commit cfa3baaa)
Skipped otherwise.
"""
import ast
import os
import subprocess
from pathlib import Path

import pytest

OURS = Path(__file__).resolve().parents[1] / "reference" / "authors.py"
FUNCTIONS = ("gen_radial_coords", "recon_image")
COMMIT = "cfa3baaaaaa99e8a8ac58c754b89a3337be6a7d9"


class _UndoDeviceEdit(ast.NodeTransformer):
    """sp.Device(DEVICE) -> sp.Device(0): the one documented edit."""

    def visit_Call(self, node):
        self.generic_visit(node)
        f = node.func
        if (isinstance(f, ast.Attribute) and f.attr == "Device"
                and len(node.args) == 1 and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "DEVICE"):
            node.args = [ast.Constant(0)]
        return node


def _functions(path, undo=False):
    tree = ast.parse(Path(path).read_text(encoding="utf8"))
    if undo:
        tree = _UndoDeviceEdit().visit(tree)
    return {n.name: ast.dump(n) for n in tree.body
            if isinstance(n, ast.FunctionDef) and n.name in FUNCTIONS}


@pytest.fixture(scope="module")
def authors_file():
    repo = os.environ.get("AUTHORS_REPO")
    if not repo:
        pytest.skip("set AUTHORS_REPO to a clone of motion_sampling_plots")
    head = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True,
                          text=True).stdout.strip()
    assert head == COMMIT, f"the clone is at {head}, not {COMMIT}"
    return Path(repo) / "paper" / "motion_sampling_simulations.py"


@pytest.mark.parametrize("name", FUNCTIONS)
def test_function_is_verbatim(authors_file, name):
    ours, theirs = _functions(OURS, undo=True), _functions(authors_file)
    assert ours[name] == theirs[name]


def test_only_the_device_edit_differs(authors_file):
    """Without undoing the edit, the copies differ - so the check above is not vacuous."""
    assert _functions(OURS)["recon_image"] != _functions(authors_file)["recon_image"]
    assert _functions(OURS)["gen_radial_coords"] == _functions(authors_file)["gen_radial_coords"]


def test_imports_without_sigpy_for_gen_radial_coords():
    from recon.reference import authors
    coords = authors.gen_radial_coords(4, 5, is_3d=False, tiny_level=0)
    assert coords.shape == (4, 5, 2)
