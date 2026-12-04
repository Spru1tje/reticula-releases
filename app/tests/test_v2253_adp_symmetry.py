"""v2.25.x: symmetry-correct anisotropic ADP (Phase.aniso_adp, mfs/adp.py). Tolerance fixed in advance: 0.001 Å² per U component.
(1) the allowed ADP subspace has the textbook dimension (m-3m: 1, mmm: 3, 1: 6);
(2) with an anisotropic U, symmetry-equivalent reflections get identical |F|² (U is rotated to every equivalent atom);
(3) recovery from the isotropic start (B = 1 Å²) on synthetic patterns with known U:
    rutile (repo reference CIF, anisotropic U allowed) noise-free -> bias test; rutile with 2·10⁵ peak counts; NaCl (U isotropic by symmetry).
The U values are synthetic test values, not literature values. pymatgen and gemmi are required (no importorskip)."""
import itertools, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pytest
from mfs import adp as AD
from mfs import rietveld as RV

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTILE = os.path.join(APP, "references", "library", "rutile_TiO2.cif")
TOL = 0.001
U_TI = np.array([[0.0065, -0.0010, 0.0], [-0.0010, 0.0065, 0.0], [0.0, 0.0, 0.0045]])
U_O = np.array([[0.0075, -0.0030, 0.0], [-0.0030, 0.0075, 0.0], [0.0, 0.0, 0.0050]])
NACL = """data_nacl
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


def _m3m():
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product([1, -1], repeat=3):
            R = np.zeros((3, 3))
            for i, p in enumerate(perm):
                R[i, p] = signs[i]
            out.append(R)
    return out


def test_allowed_adp_dimensions():
    assert len(AD.allowed_fractional_basis(_m3m())) == 1
    assert len(AD.allowed_fractional_basis([np.diag(s) for s in itertools.product([1, -1], repeat=3)])) == 3
    assert len(AD.allowed_fractional_basis([np.eye(3)])) == 6


def _phase(path):
    ph = RV.Phase.from_cif(path)
    ph.enable_structure()
    ph.aniso_adp = True
    return ph


def _set_truth(R, truth):
    ph = R.phases[0]
    labs = ph.model.labels()
    for r in ph.model.reps:
        U = truth[labs[r]]
        Bc = ph.adp_basis[r]
        c = [float(np.sum(U * E)) for E in Bc]
        assert np.max(np.abs(U - sum(ck * E for ck, E in zip(c, Bc)))) < 1e-12   # truth respects the site symmetry
        for k, ck in enumerate(c):
            R.P[f"sU0.{r}.{k}"].value = ck


def test_equivalent_reflections_have_equal_intensity_with_anisotropic_u():
    x = np.arange(15.0, 120.0, 0.05)
    R = RV.Refinement(x, np.ones_like(x) * 1000.0, [_phase(RUTILE)], "Cu Kα1", 6, "rietveld", counts=True)
    _set_truth(R, {"Ti1": U_TI, "O1": U_O})
    ph, v = R.phases[0], R._values()
    cell = R.cell(0, v)
    Ustar = R._Ustar_atoms(0, v, cell)
    h = np.array([[2.0, 1.0, 1.0]])
    eq = np.array([Rr.T @ h[0] for Rr in ph.model.rotations])        # h·R: all symmetry-equivalent reflections
    Gs = np.linalg.inv(RV._cell_metric(cell))
    s2 = np.einsum("ki,ij,kj->k", eq, Gs, eq) / 4.0
    F2 = ph.model.f2(eq, s2, None, np.zeros(ph.model.n_atoms), Ustar=Ustar)
    assert np.max(F2) - np.min(F2) <= 1e-9 * np.max(F2)


def _recover(path, truth, peak=None, seed=11):
    x = np.arange(15.0, 120.0, 0.02)
    Rt = RV.Refinement(x, np.ones_like(x) * 1000.0, [_phase(path)], "Cu Kα1", 6, "rietveld", counts=True)
    _set_truth(Rt, truth)
    m = Rt._design(Rt._values()) @ np.ones(1)
    y = m / m.max() * (peak or 2e4) + 300
    if peak is not None:
        y = np.random.default_rng(seed).poisson(y).astype(float)
    Rf = RV.Refinement(x, y, [_phase(path)], "Cu Kα1", 6, "rietveld", counts=True)
    Rf.run()
    labs = Rf.phases[0].model.labels()
    U = Rf.site_U_cart(0)
    return max(float(np.abs(U[r] - truth[labs[r]]).max()) for r in Rf.phases[0].model.reps)


def test_rutile_anisotropic_u_is_recovered_without_noise():
    assert _recover(RUTILE, {"Ti1": U_TI, "O1": U_O}) <= TOL


def test_rutile_anisotropic_u_is_recovered_with_counting_noise():
    assert _recover(RUTILE, {"Ti1": U_TI, "O1": U_O}, peak=2e5) <= TOL


def test_nacl_u_is_isotropic_by_symmetry_and_recovered(tmp_path):
    p = tmp_path / "nacl.cif"
    p.write_text(NACL, encoding="utf-8")
    ph = _phase(str(p))
    x = np.arange(15.0, 120.0, 0.05)
    R = RV.Refinement(x, np.ones_like(x) * 1000.0, [ph], "Cu Kα1", 6, "rietveld", counts=True)
    assert all(len(ph.adp_basis[r]) == 1 for r in ph.model.reps)          # one (isotropic) U per site
    assert _recover(str(p), {"Na1": 0.030 * np.eye(3), "Cl1": 0.025 * np.eye(3)}) <= TOL


def test_beq_reported_by_the_refinement_is_eight_pi_squared_ueq_of_the_site():
    """Phase._B_atoms (aniso) returns B_eq = 8π²·trace(U_cart)/3 of each atom's site; equivalent atoms get the same value."""
    x = np.arange(15.0, 120.0, 0.05)
    R = RV.Refinement(x, np.ones_like(x) * 1000.0, [_phase(RUTILE)], "Cu Kα1", 6, "rietveld", counts=True)
    _set_truth(R, {"Ti1": U_TI, "O1": U_O})
    mdl = R.phases[0].model
    B = R._B_atoms(0, R._values())
    for a, e in enumerate(mdl.atom_el):
        U = U_TI if e == "Ti" else U_O
        assert B[a] == pytest.approx(8 * np.pi ** 2 * np.trace(U) / 3.0, rel=1e-12)
