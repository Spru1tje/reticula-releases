"""v2.27.3: the Workbench works from every module and has its own sidebar category.

  * the workbench has its own sidebar category; every page still appears exactly once
  * the 'Assign to workproject' button is silent without a workbench (no error, nothing shown or written)
  * sample matching uses whole ID tokens (shared code in mfs/wbassign.py, the old names still importable from spectra)
  * app.py show() passes every module's figure to the button (the spectra page no longer draws its own copy)"""
import os

from mfs import sidebar_nav as SN
from mfs import wbassign as WBA
from mfs import workproject as WP

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_workbench_has_its_own_category_and_every_page_once():
    cats = dict(SN.CATEGORIES)
    assert cats["Workbench"] == ["Workbench"]
    assert "Workbench" not in cats["Figures, data and tools"]
    pages = [p for _, ps in SN.CATEGORIES for p in ps]
    assert len(pages) == len(set(pages))


def test_assign_button_is_silent_without_a_workbench(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))       # os.path.expanduser on Windows
    assert not os.path.exists(WBA.workbench_db_path())
    # returns before touching streamlit or the figure: nothing shown, nothing written
    assert WBA.assign_button(object(), "PXRD", "PXRD", ["Z801-F25_PXRD.xy"]) is None
    assert not os.path.exists(WBA.workbench_db_path())


def test_sample_matching_uses_whole_id_tokens(tmp_path):
    con = WP.connect(str(tmp_path / "wb.db"))
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2-2', 'ZrO2 batch 2')")
    con.execute("INSERT INTO samples (id, name) VALUES ('ZrO2', 'ZrO2')")
    con.commit()
    assert WBA.linked_sample_ids(con, ["ZrO2-2_PXRD.xy"]) == ["ZrO2-2"]
    assert WBA.linked_sample_ids(con, ["ZrO2_and_ZrO2-2.xy"]) == []      # two IDs: links nothing, the helper warns
    assert WBA.linked_sample_ids(con, ["other_PXRD.xy"]) == []
    con.close()


def test_show_gives_every_figure_the_button_and_spectra_keeps_no_copy():
    with open(os.path.join(APP, "app.py"), encoding="utf-8") as fh:
        app_src = fh.read()
    assert "WBA.assign_button(fig, page, str(stem), list(SOURCES))" in app_src
    with open(os.path.join(APP, "mfs", "pages", "spectra.py"), encoding="utf-8") as fh:
        spectra_src = fh.read()
    assert "_assign_to_workproject_button(fig" not in spectra_src
