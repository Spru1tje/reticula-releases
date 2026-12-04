"""v2.25.x: atom-position refinement recovers known coordinates on synthetic patterns. Tolerance fixed in advance: 0.002 (fractional).
A powder pattern cannot see a common shift of all atoms in a polar group (the origin is free) nor the mirror image (Friedel's law),
so positions are compared as interatomic differences, against the truth and against its mirror image (the better of the two counts).
Cases: (1) a P1 three-atom cell (all coordinates free; the model fixes the floating origin on the heaviest site);
(2) rutile (repo reference CIF, P4_2/mnm, one free O x) refined from x = 0.300 to the CIF value 0.3048.
The coordinates are synthetic test values. pymatgen and gemmi are required (no importorskip)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from mfs import rietveld as RV

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTILE = os.path.join(APP, "references", "library", "rutile_TiO2.cif")
TOL = 0.002
X = np.arange(15.0, 120.0, 0.02)


def _p1_cif(xcl):
    return f"""data_p1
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
Na1 Na 0 0 0 1
Cl1 Cl {xcl} 0.5 0.5 1
Cl2 Cl 0.2 0.3 0.1 1
"""


def _rutile_cif(x):
    s = open(RUTILE, encoding="utf-8").read()
    for old, new in (("0.30480000  0.30480000", f"{x:.8f}  {x:.8f}"), ("0.19520000  0.80480000", f"{0.5 - x:.8f}  {0.5 + x:.8f}"),
                     ("0.80480000  0.19520000", f"{0.5 + x:.8f}  {0.5 - x:.8f}"), ("0.69520000  0.69520000", f"{1 - x:.8f}  {1 - x:.8f}")):
        assert s.count(old) == 1
        s = s.replace(old, new)
    return s


def _pattern(path, peak=2e5, seed=5):
    ph = RV.Phase.from_cif(path); ph.enable_structure()
    R = RV.Refinement(X, np.ones_like(X) * 1000.0, [ph], "Cu Kα1", 6, "rietveld", counts=True)
    m = R._design(R._values()) @ np.ones(1)
    return np.random.default_rng(seed).poisson(m / m.max() * peak + 300).astype(float)


def _refined_positions(path, y):
    ph = RV.Phase.from_cif(path); ph.enable_structure()
    R = RV.Refinement(X, y, [ph], "Cu Kα1", 6, "rietveld", counts=True)
    R.run()
    v = R._values()
    return ph.model, ph.model.atom_positions(R._pos_vec(0, v))


def _wrap(d):
    return d - np.round(d)


def _set_distance(A, B):
    """Largest distance from a point of A to its nearest point of B (fractional, periodic)."""
    return max(min(float(np.max(np.abs(_wrap(a - b)))) for b in B) for a in A)


def test_p1_three_atom_positions_are_recovered_up_to_origin_and_mirror(tmp_path):
    truth = tmp_path / "truth.cif"; truth.write_text(_p1_cif(0.51), encoding="utf-8")
    start = tmp_path / "start.cif"; start.write_text(_p1_cif(0.46), encoding="utf-8")
    y = _pattern(str(truth))
    mdl, pos = _refined_positions(str(start), y)
    assert mdl.n_pos == 6                                       # 9 coordinates minus the 3 polar (origin) directions
    T = np.array([[0, 0, 0], [0.51, 0.5, 0.5], [0.2, 0.3, 0.1]])
    rel_fit = _wrap(pos[1:] - pos[0])
    rel_true = _wrap(T[1:] - T[0])
    err = min(float(np.max(np.abs(_wrap(rel_fit - rel_true)))), float(np.max(np.abs(_wrap(rel_fit + rel_true)))))
    assert err <= TOL, err


def test_rutile_oxygen_x_is_recovered_from_a_wrong_start(tmp_path):
    start = tmp_path / "start.cif"; start.write_text(_rutile_cif(0.300), encoding="utf-8")
    y = _pattern(RUTILE)
    mdl, pos = _refined_positions(str(start), y)
    assert mdl.n_pos == 1                                       # P4_2/mnm: only the O x is free
    true_O = np.array([[0.3048, 0.3048, 0.0], [0.1952, 0.8048, 0.5], [0.8048, 0.1952, 0.5], [0.6952, 0.6952, 0.0]])
    fit_O = pos[[k for k, e in enumerate(mdl.atom_el) if e == "O"]]
    assert _set_distance(true_O, fit_O) <= TOL


def _note_of(res):
    return [s for s in res["notes"] if s.startswith("Not refined:")][0]


def test_not_refined_note_matches_what_the_run_refined():
    """The report states only what was NOT refined in this run; anisotropic PEAK broadening (size/strain) is never refined."""
    y = _pattern(RUTILE, peak=2e4)
    plain = RV.quick_refine(X, y, [RUTILE], radiation="Cu Kα1", mode="rietveld")
    note = _note_of(plain)
    assert "atom positions" in note and "dispersion" in note and "anisotropic peak broadening" in note
    ph = RV.Phase.from_cif(RUTILE); ph.enable_structure(); ph.aniso_adp = True; ph.enable_dispersion(1.540593)
    full = RV.Refinement(X, y, [ph], "Cu Kα1", 6, "rietveld", counts=True).run()
    note = _note_of(full)
    assert "atom positions" not in note and "ADP" not in note and "dispersion" not in note
    assert "anisotropic peak broadening" in note
