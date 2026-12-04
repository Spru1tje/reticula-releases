"""v2.25.2: the anisotropic ADP path in StructureModel.f2 (mfs/structmodel.py) and mfs/adp.py.
Exact validations, no external data:
(1) an isotropic U = u·I through the ADP path gives |F|^2 identical to the isotropic B = 8π²u path (tolerance 1e-10 relative);
(2) without Ustar, f2 is unchanged (the default path is the old isotropic one, exact);
(3) an anisotropic U changes |F|^2 (the path is active)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pytest
from mfs.structmodel import StructureModel
from mfs import adp as AD

CIF = """data_nacl
_cell_length_a 5.64
_cell_length_b 5.64
_cell_length_c 5.64
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_symmetry_space_group_name_H-M 'F m -3 m'
_symmetry_Int_Tables_number 225
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_occupancy
Na1 Na 0 0 0 1
Cl1 Cl 0.5 0.5 0.5 1
"""


@pytest.fixture
def model(tmp_path):
    from pymatgen.core import Structure
    p = tmp_path / "nacl.cif"
    p.write_text(CIF, encoding="utf-8")
    s = Structure.from_file(str(p))
    return StructureModel(s, 0.01)


def _hk(n=20):
    rng = np.random.default_rng(1)
    hkl = rng.integers(-3, 4, size=(n, 3)).astype(float)
    hkl = hkl[np.any(hkl != 0, axis=1)]
    return hkl


def test_isotropic_u_through_adp_path_equals_isotropic_b(model):
    u = 0.02
    hkl = _hk()
    s2 = np.einsum("ni,ij,nj->n", hkl, np.linalg.inv(np.diag([5.64**2]*3)), hkl) / 4.0
    n_atoms = model.atom_positions().shape[0]
    B = np.full(n_atoms, 8 * np.pi ** 2 * u)
    ref = model.f2(hkl, s2, None, B)
    Ustar = np.stack([AD.reciprocal_u(u * np.eye(3), (5.64, 5.64, 5.64, 90, 90, 90))] * n_atoms)
    got = model.f2(hkl, s2, None, B, Ustar=Ustar)
    assert np.allclose(got, ref, rtol=1e-10, atol=1e-12)


def test_default_path_without_ustar_is_unchanged(model):
    hkl = _hk()
    s2 = np.einsum("ni,ij,nj->n", hkl, np.linalg.inv(np.diag([5.64**2]*3)), hkl) / 4.0
    n_atoms = model.atom_positions().shape[0]
    B = np.full(n_atoms, 1.2)
    a = model.f2(hkl, s2, None, B)
    b = model.f2(hkl, s2, None, B, Ustar=None)
    assert np.array_equal(a, b)


def test_anisotropic_u_changes_the_intensities(model):
    hkl = _hk()
    s2 = np.einsum("ni,ij,nj->n", hkl, np.linalg.inv(np.diag([5.64**2]*3)), hkl) / 4.0
    n_atoms = model.atom_positions().shape[0]
    B = np.full(n_atoms, 1.2)
    U = np.array([[0.03, 0.0, 0.0], [0.0, 0.01, 0.0], [0.0, 0.0, 0.02]])
    Ustar = np.stack([AD.reciprocal_u(U, (5.64, 5.64, 5.64, 90, 90, 90))] * n_atoms)
    iso = model.f2(hkl, s2, None, B)
    aniso = model.f2(hkl, s2, None, B, Ustar=Ustar)
    assert not np.allclose(iso, aniso, rtol=1e-6)
