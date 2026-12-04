"""v2.25.x: UI and output for anisotropic ADP and anomalous dispersion in the Rietveld panel.
(1) the options appear only at the Advanced level, in their own expander; the ADP box is disabled unless 'refine the atoms' is chosen;
(2) a refinement in the app with both options runs and reports U^ij, B_eq and the dispersion wavelength;
(3) the CIF with an _atom_site_aniso loop is read back by gemmi (an independent CIF reader) and gives the refined Cartesian U;
(4) the methods text and the notes follow the options (including the non-positive-definite warning).
Synthetic data only; pymatgen and gemmi are required (no importorskip)."""
import os, sys, warnings
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from mfs import rietveld as RV
from mfs import structcif as SC
from mfs import struct_ui as SU

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTILE = os.path.join(HERE, "references", "library", "rutile_TiO2.cif")
X = np.arange(15.0, 120.0, 0.02)


def _app(level):
    warnings.filterwarnings("ignore")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=900)
    at.session_state["_lv"] = {"global": level}
    at.run()
    at.button(key="nv_" + "PXRD").click().run()
    [t for t in at.toggle if "Rietveld" in t.label][0].set_value(True).run()
    return at


def test_options_are_hidden_in_standard_and_adp_needs_refine_the_atoms():
    at = _app("Standard")
    assert not [c for c in at.checkbox if c.key in ("rv_disp", "rv_aniso")]
    at = _app("Advanced")
    _ms = at.multiselect(key="rv_phases"); _ms.set_value([o for o in _ms.options if "801" in o][:1]).run()
    boxes = {c.key: c for c in at.checkbox if c.key in ("rv_disp", "rv_aniso")}
    assert set(boxes) == {"rv_disp", "rv_aniso"}
    assert boxes["rv_aniso"].disabled and not boxes["rv_disp"].disabled          # plain 'Rietveld (structure known)'
    [r for r in at.radio if r.key == "rv_mode"][0].set_value("Le Bail (cell + peak shape only)").run()
    assert not [c for c in at.checkbox if c.key in ("rv_disp", "rv_aniso")]      # no structure model in Le Bail


def test_refinement_in_the_app_with_dispersion_and_anisotropic_adp():
    at = _app("Advanced")
    _ms = at.multiselect(key="rv_phases"); _ms.set_value([o for o in _ms.options if "801" in o][:1]).run()
    [r for r in at.radio if r.key == "rv_mode"][0].set_value("Rietveld + refine the atoms (structure)").run()
    [c for c in at.checkbox if c.key == "rv_disp"][0].check().run()
    [c for c in at.checkbox if c.key == "rv_aniso"][0].check().run()
    [b for b in at.button if b.key == "rv_go"][0].click().run()
    assert not at.exception, at.exception
    res = next(iter(at.session_state["rv_res"].values()))
    ph = res["phases"][0]
    assert ph["aniso_adp"] is True and ph["dispersion_wavelength"] is not None
    atoms = ph["structure"]["atoms"]
    assert atoms and all(a["adp_type"] == "Uani" and set(a["U_cif"]) == {"11", "22", "33", "12", "13", "23"} for a in atoms)
    assert all(np.isfinite(a["B"]) for a in atoms)
    assert any("U11 (Å²)" in df.value.columns for df in at.dataframe)
    assert "anisotropic displacement parameters" in SU.methods_paragraph(res, ph, "test", res.get("radiation", ""))
    assert "Chantler (2000)" in SU.methods_paragraph(res, ph, "test", res.get("radiation", ""))


def _rutile_aniso_refinement():
    ph = RV.Phase.from_cif(RUTILE); ph.enable_structure(); ph.aniso_adp = True
    R = RV.Refinement(X, np.ones_like(X) * 1000.0, [ph], "Cu Kα1", 6, "rietveld", counts=True)
    m = R._design(R._values()) @ np.ones(1)
    y = np.random.default_rng(3).poisson(m / m.max() * 2e5 + 300).astype(float)
    return RV.quick_refine(X, y, [RUTILE], radiation="Cu Kα1", mode="rietveld", refine_structure=True, aniso_adp=True, dispersion=True)


def test_cif_aniso_loop_is_read_back_by_gemmi_as_the_refined_u(tmp_path):
    import gemmi
    res = _rutile_aniso_refinement()
    ph = res["phases"][0]
    stt = ph["structure"]["_state"]
    txt = SC.write_cif(ph, stt["model"], "rutile test", 1.540593, res["stats"], "test")
    assert "_atom_site_aniso_U_11" in txt and "_atom_site_adp_type" in txt
    p = tmp_path / "out.cif"; p.write_text(txt, encoding="utf-8")
    small = gemmi.make_small_structure_from_block(gemmi.cif.read_file(str(p))[0])
    c = small.cell
    O = np.array([c.orthogonalize(gemmi.Fractional(*e)).tolist() for e in np.eye(3)]).T
    T = O @ np.diag(np.sqrt(np.diag(np.linalg.inv(O.T @ O))))
    by_label = {a["label"]: a for a in ph["structure"]["atoms"]}
    n = 0
    for s in small.sites:
        if s.label not in by_label:
            continue
        U11, U22, U33, U12, U13, U23 = s.aniso.elements_pdb()[0:6]
        Uf = np.array([[U11, U12, U13], [U12, U22, U23], [U13, U23, U33]])
        U_from_cif = T @ Uf @ T.T                                    # gemmi's U^ij -> Cartesian, independent of mfs/adp.py
        a = by_label[s.label]
        assert abs(np.trace(U_from_cif) / 3 - a["B"] / (8 * np.pi ** 2)) < 2e-5     # U_eq agrees (CIF values are rounded)
        n += 1
    assert n == len(by_label)


def test_methods_text_without_options_is_unchanged():
    res = RV.quick_refine(X, np.ones_like(X) * 100.0 + 1.0, [RUTILE], radiation="Cu Kα1", mode="rietveld", refine_structure=True)
    ph = res["phases"][0]
    txt = SU.methods_paragraph(res, ph, "test", "Cu Kα1")
    assert "one isotropic displacement parameter per element" in txt and "Chantler" not in txt


def test_non_positive_definite_u_is_reported_in_the_notes():
    ph = RV.Phase.from_cif(RUTILE); ph.enable_structure(); ph.aniso_adp = True
    R = RV.Refinement(X, np.ones_like(X) * 1000.0, [ph], "Cu Kα1", 6, "rietveld", counts=True)
    r0 = ph.model.reps[0]
    for k in range(len(ph.adp_basis[r0])):
        R.P[f"sU0.{r0}.{k}"].value = 0.0
    R.P[f"sU0.{r0}.0"].value = -0.01                                     # isotropic coefficient negative -> not positive definite
    notes = R._notes({"Rwp": 0.05, "Rp": 0.04, "Rexp": 0.05, "chi2": 1.0}, [], 500.0)   # size (nm) as the refinement passes it
    assert any("not positive definite" in s for s in notes)


def test_undetermined_u_with_esd_larger_than_the_value_is_reported():
    """A positive-definite U whose B_eq esd exceeds B_eq is not determined either; the notes then say that all esd's are unreliable."""
    ph = RV.Phase.from_cif(RUTILE); ph.enable_structure(); ph.aniso_adp = True
    R = RV.Refinement(X, np.ones_like(X) * 1000.0, [ph], "Cu Kα1", 6, "rietveld", counts=True)
    labs = ph.model.labels()
    fake = [{"name": ph.name, "weight_fraction": 1.0, "Rb": 0.05, "po_r": None,
             "structure": {"atoms": [{"label": labs[r], "B": 0.5, "B_esd": 3.0 if k == 0 else 0.01} for k, r in enumerate(ph.model.reps)]}}]
    notes = R._notes({"Rwp": 0.05, "Rp": 0.04, "Rexp": 0.05, "chi2": 1.0}, fake, 500.0)
    hit = [s for s in notes if "not determined by these data" in s]
    assert len(hit) == 1 and labs[ph.model.reps[0]] in hit[0] and "esd's of this refinement are then unreliable" in hit[0]
    assert labs[ph.model.reps[1]] not in hit[0].split("anisotropic U of ")[1].split(" is not")[0]
    v = fake[0]["structure"]["verdict"]                                # shown on top of the structure tables, and no 'all normal' next to it
    assert v[0]["level"] == "warn" and "not determined" in v[0]["text"] and not [x for x in v if x["level"] == "ok"]
    del fake[0]["structure"]["verdict"]
    fake[0]["structure"]["atoms"][0]["B_esd"] = 0.01                   # all determined -> no warning
    assert not [s for s in R._notes({"Rwp": 0.05, "Rp": 0.04, "Rexp": 0.05, "chi2": 1.0}, fake, 500.0) if "not determined" in s]


def test_progress_is_monotonic_and_reserves_most_of_the_bar_for_the_structure_stages():
    """The time-left estimate comes from the progress fraction: with atoms refined, the position stages must start well before the end."""
    for aniso in (False, True):
        seen = []
        RV.quick_refine(X, np.ones_like(X) * 100.0 + 1.0, [RUTILE], radiation="Cu Kα1", mode="rietveld", refine_structure=True, aniso_adp=aniso,
                        progress=lambda f, t: seen.append((f, t)))
        fr = [f for f, _ in seen]
        assert fr == sorted(fr) and fr[-1] == 1.0
        soft = [f for f, t in seen if t.startswith("Atom positions (soft")][0]
        assert soft < 0.3
        assert any(("anisotropic U per site" if aniso else "B per element") in t for _, t in seen)
    seen = []
    RV.quick_refine(X, np.ones_like(X) * 100.0 + 1.0, [RUTILE], radiation="Cu Kα1", mode="rietveld", progress=lambda f, t: seen.append(f))
    assert 0.70 in seen and 0.85 in seen                               # structure known: the fractions are unchanged
