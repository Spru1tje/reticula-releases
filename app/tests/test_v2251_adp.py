"""v2.25.1: anisotropic ADP conversion (mfs/adp.py). Exact identities, no external data:
(1) an isotropic Cartesian U = u·I gives exp(-2π² u |h*|²) for every reflection in cubic, hexagonal and monoclinic cells (tolerance 1e-12);
(2) the conversion to U* keeps an anisotropic tensor positive definite.
The symmetry, B_eq and recovery tests are in tests/test_v2253_adp_symmetry.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pytest
from mfs import adp as AD

CELLS = {"cubic": (5.0, 5.0, 5.0, 90, 90, 90), "hexagonal": (4.76, 4.76, 12.99, 90, 90, 120), "monoclinic": (7.1, 8.3, 9.2, 90, 103.4, 90)}
HKL = np.array([[1, 0, 0], [0, 2, 1], [3, -1, 2], [2, 2, 0], [1, 1, 3]], float)


def _direct_metric(cell):
    a, b, c, al, be, ga = cell
    al, be, ga = np.radians([al, be, ga])
    return np.array([[a * a, a * b * np.cos(ga), a * c * np.cos(be)],
                     [a * b * np.cos(ga), b * b, b * c * np.cos(al)],
                     [a * c * np.cos(be), b * c * np.cos(al), c * c]])


@pytest.mark.parametrize("name", list(CELLS))
def test_isotropic_u_gives_the_isotropic_debye_waller_exactly(name):
    cell = CELLS[name]
    u = 0.02
    Gs = np.linalg.inv(_direct_metric(cell))
    ref = np.exp(-2 * np.pi ** 2 * u * np.einsum("ni,ij,nj->n", HKL, Gs, HKL))
    got = AD.dw_factor(HKL, AD.reciprocal_u(u * np.eye(3), cell))
    assert np.max(np.abs(got - ref)) <= 1e-12


def test_anisotropic_tensor_is_positive_definite():
    cell = CELLS["monoclinic"]
    U = np.array([[0.02, 0.003, -0.001], [0.003, 0.025, 0.002], [-0.001, 0.002, 0.03]])
    assert np.all(np.linalg.eigvalsh(AD.reciprocal_u(U, cell)) > 0)
