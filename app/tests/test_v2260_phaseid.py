"""v2.26: phase identification submodule (mfs/phaseid_lib.py, mfs/pages/phaseid_ui.py).

  * import of single CIFs and ZIP files into the user library: validation, duplicates, unsafe ZIP paths, broken files
  * round trip: a pattern simulated from an imported CIF is identified as that phase first
  * the PXRD page renders the submodule without exceptions
Uses the reference CIFs of the mirrored asbestos set when present; the round trip is skipped otherwise."""
import io
import os
import zipfile

import numpy as np
import pytest

from mfs import phaseid as PI
from mfs import phaseid_lib as UL

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
LIB = os.path.join(APP, "references", "library")

pytestmark = pytest.mark.filterwarnings("ignore")


@pytest.fixture()
def user_lib(tmp_path, monkeypatch):
    d = tmp_path / "cif_library"
    monkeypatch.setenv(UL.LIB_ENV, str(d))
    return str(d)


def _cif_bytes():
    """A small valid CIF (rock salt) written inline, so the test does not depend on other files."""
    return (
        "data_NaCl\n_chemical_name_mineral 'Halite'\n_chemical_formula_sum 'Na Cl'\n_cell_length_a 5.6402\n"
        "_cell_length_b 5.6402\n_cell_length_c 5.6402\n_cell_angle_alpha 90\n_cell_angle_beta 90\n_cell_angle_gamma 90\n"
        "_symmetry_space_group_name_H-M 'F m -3 m'\n_symmetry_Int_Tables_number 225\nloop_\n_space_group_symop_operation_xyz\n"
        "'x,y,z'\n'-x,-y,z'\n'-x,y,-z'\n'x,-y,-z'\n'z,x,y'\n'z,-x,-y'\n'-z,-x,y'\n'-z,x,-y'\n'y,z,x'\n'-y,z,-x'\n'y,-z,-x'\n'-y,-z,x'\n"
        "'y,x,-z'\n'-y,-x,-z'\n'y,-x,z'\n'-y,x,z'\n'x,z,-y'\n'-x,z,y'\n'-x,-z,-y'\n'x,-z,y'\n'z,y,-x'\n'z,-y,x'\n'-z,y,x'\n'-z,-y,-x'\n"
        "loop_\n_atom_site_label\n_atom_site_type_symbol\n_atom_site_fract_x\n_atom_site_fract_y\n_atom_site_fract_z\n"
        "Na1 Na 0 0 0\nCl1 Cl 0.5 0.5 0.5\n"
    ).encode()


def test_import_single_cif_and_duplicate(user_lib):
    rep = UL.import_cifs([("halite.cif", _cif_bytes())], user_lib)
    assert len(rep["added"]) == 1 and rep["added"][0]["formula"] == "NaCl"
    assert rep["added"][0]["name"] == "Halite"
    rep2 = UL.import_cifs([("halite_copy.cif", _cif_bytes())], user_lib)
    assert rep2["added"] == [] and rep2["duplicates"] == ["halite_copy.cif"]


def test_zip_import_refuses_path_traversal_and_reports_broken_files(user_lib):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("lib/halite.cif", _cif_bytes())
        z.writestr("../evil.cif", _cif_bytes())
        z.writestr("broken.cif", b"not a cif")
    rep = UL.import_cifs([("pack.zip", buf.getvalue())], user_lib)
    assert [e["name"] for e in rep["added"]] == ["Halite"]
    reasons = dict(rep["rejected"])
    assert "unsafe path inside the ZIP (refused)" in reasons["../evil.cif"]
    assert "broken.cif" in reasons
    assert all(".." not in os.path.relpath(os.path.join(user_lib, e["file"]), user_lib) for e in UL.user_entries(user_lib))


def test_user_entries_are_part_of_the_library(user_lib):
    UL.import_cifs([("halite.cif", _cif_bytes())], user_lib)
    assert any(e["name"] == "Halite" for e in PI.library())


def test_round_trip_identifies_the_true_phase_first(user_lib):
    UL.import_cifs([("halite.cif", _cif_bytes())], user_lib)
    e = next(e for e in UL.user_entries(user_lib) if e["name"] == "Halite")
    wl = 1.540593
    x = np.arange(10, 70, 0.02)
    tt, I = PI.sticks(e["path"], wl, (3, 80))
    y = sum(i * np.exp(-0.5 * ((x - t) / 0.08) ** 2) for t, i in zip(tt, I))
    y = 300_000 * y / y.max() + 200 + np.random.default_rng(3).normal(0, 8, len(x))
    res = PI.match(x, y, wavelength=wl, n_phases=3)
    assert res and res[0]["name"] == "Halite"
    assert res[0]["score"] > 0.8


def test_pxrd_page_renders_the_phase_identification_block():
    from streamlit.testing.v1 import AppTest
    os.environ.setdefault("MFS_NO_UPDATE_CHECK", "1")
    at = AppTest.from_file(os.path.join(APP, "app.py"), default_timeout=600)
    at.session_state["_lv"] = {"global": "Standard"}
    at.run()
    at.button(key="nv_PXRD").click().run()
    [t for t in at.toggle if "Rietveld" in t.label][0].set_value(True).run()
    assert not at.exception, [e.value for e in at.exception][:1]
    assert any("Phase identification" in e.label for e in at.expander)
