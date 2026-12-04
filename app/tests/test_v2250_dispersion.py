"""v2.25.1: anomalous corrections f′/f″ in the structure factors (mfs/anomalous.py, values from the Chantler 2000 tables
via xraydb; not checked against the primary NIST table for Cu Kα).
Validation: a single atom at the origin has |F(h)|^2 = (f0 + f′)^2 + f″^2 for every reflection (exact; tolerance 1e-9 relative).
Also: energy conversion and sign checks. pymatgen and gemmi are required (no importorskip)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pytest
from mfs import anomalous as AN
from mfs import rietveld as RV

CU_KA1 = 1.540593
CE_SINGLE = """data_ce_single
_cell_length_a 5.0
_cell_length_b 5.0
_cell_length_c 5.0
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_symmetry_space_group_name_H-M 'P m -3 m'
_symmetry_Int_Tables_number 221
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_occupancy
Ce1 Ce 0 0 0 1
"""


def test_energy_conversion_for_cu_ka1():
    assert AN.energy_kev(CU_KA1) == pytest.approx(8.04781, abs=1e-4)


def test_f2_is_positive_for_light_and_heavy_elements_at_cu_ka():
    for el in ("O", "K", "Ce"):
        f1, f2 = AN.f1f2(el, CU_KA1)
        assert np.isfinite(f1) and np.isfinite(f2)
        assert f2 > 0


def test_single_atom_at_origin_has_the_exact_anomalous_intensity(tmp_path):
    p = tmp_path / "ce.cif"
    p.write_text(CE_SINGLE, encoding="utf-8")
    ph0 = RV.Phase.from_cif(str(p)).build(0.8)
    ph1 = RV.Phase.from_cif(str(p))
    ph1.enable_dispersion(CU_KA1)
    ph1.build(0.8)
    f1, f2 = AN.f1f2("Ce", CU_KA1)
    I0 = np.asarray(ph0.m_F2) / 2.0                 # m_F2 = 2·|F|^2 (Friedel pair); the single-atom |F|^2 = fs^2
    I1 = np.asarray(ph1.m_F2) / 2.0
    fs = np.sqrt(I0)
    expected = (fs + f1) ** 2 + f2 ** 2
    assert I1.shape == I0.shape
    assert np.allclose(I1, expected, rtol=1e-9, atol=1e-12)
    assert np.any(np.abs(I1 - I0) > 1e-6 * np.maximum(I0, 1.0))   # the correction is not zero


P1_NONCENTRO = """data_p1
_cell_length_a 5.64
_cell_length_b 5.64
_cell_length_c 5.64
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_symmetry_space_group_name_H-M 'P 1'
_symmetry_Int_Tables_number 1
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_occupancy
Ce1 Ce 0 0 0 1
O1 O 0.31 0.12 0.27 1
O2 O 0.62 0.48 0.09 1
"""


def test_structure_path_with_dispersion_equals_the_powder_path(tmp_path):
    """Two independent code paths (Phase.build and StructureModel.f2) must give the same Friedel-averaged |F|² with f′/f″,
    on a non-centrosymmetric cell where f″ makes |F(h)| and |F(-h)| differ. Tolerance 1e-9 relative."""
    from mfs import anomalous as AN
    p = tmp_path / "p1.cif"
    p.write_text(P1_NONCENTRO, encoding="utf-8")
    ph = RV.Phase.from_cif(str(p))
    ph.enable_dispersion(CU_KA1)
    ph.build(1.2)
    ph.enable_structure()
    mdl = ph.model
    hkl = np.asarray(ph.m_hkl, float)
    Gs = np.linalg.inv(RV._cell_metric(ph.cell0))
    s2 = np.einsum("ki,ij,kj->k", hkl, Gs, hkl) / 4.0
    anom = {e: AN.f1f2(e, CU_KA1) for e in mdl.elements}
    got = mdl.f2(hkl, s2, None, np.zeros(mdl.n_atoms), anom=anom)
    assert np.allclose(got, np.asarray(ph.m_F2) / 2.0, rtol=1e-9, atol=1e-9)
    # f″ really breaks Friedel's law here, so the averaging is not a no-op
    X = mdl.atom_positions()
    fe = {e: complex(*anom[e]) for e in mdl.elements}
    h = hkl[:5]
    Fp = np.array([sum(fe[mdl.atom_el[a]] * np.exp(2j * np.pi * hh @ X[a]) for a in range(mdl.n_atoms)) for hh in h])
    Fm = np.array([sum(fe[mdl.atom_el[a]] * np.exp(-2j * np.pi * hh @ X[a]) for a in range(mdl.n_atoms)) for hh in h])
    assert np.max(np.abs(np.abs(Fp) ** 2 - np.abs(Fm) ** 2)) > 1e-3


def test_structure_refinement_accepts_dispersion(tmp_path):
    p = tmp_path / "ce.cif"
    p.write_text(CE_SINGLE, encoding="utf-8")
    ph = RV.Phase.from_cif(str(p))
    ph.enable_structure()
    ph.enable_dispersion(CU_KA1)
    R = RV.Refinement(np.linspace(10, 80, 400), np.ones(400) * 100.0, [ph], "Cu Kα1", 6, "rietveld")
    F2 = R._class_F2(0, R._values())
    assert np.all(np.isfinite(F2)) and np.all(F2 > 0)
