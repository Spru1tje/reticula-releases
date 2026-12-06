"""Export buttons follow the TEM page's scale gate, checked on the real app (AppTest, SEM / TEM / EDX, bundled example).

The page sets st.session_state["_tem_export_allowed"] itself on every run, from the same scale status as the gate.
Case 1: a manual scale far from the file's metadata, box unticked -> the page sets the flag False and the Save-to-folder
and export buttons of the figures are not created.
Case 2: the same scale with the box ticked -> the flag is True and the buttons are created again.
Bundled example data only; no private data."""
import hashlib
import os

from streamlit.testing.v1 import AppTest

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(HERE), "app.py")
HK = "sem_" + hashlib.md5(b"SampleA_SEM.tif").hexdigest()[:8]
HK_KEY = "sem_13d11d4e"


# The shape-template "save" button (ps_tpl_save) is not a figure export; it is excluded explicitly.
_NOT_EXPORT = {"ps_tpl_save"}


def _export_keys(at):
    return [str(b.key) for b in at.button
            if str(b.key).endswith(("_png", "_tiff", "_svg", "_pdf", "_save")) and str(b.key) not in _NOT_EXPORT]


def _open_page(monkeypatch):
    monkeypatch.setenv("MFS_NO_UPDATE_CHECK", "1")
    monkeypatch.setenv("MFS_NAV_GUARD", "0")
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.button(key="nv_SEM / TEM / EDX").click().run()
    return at


def test_mismatch_without_confirmation_removes_the_export_buttons(monkeypatch):
    at = _open_page(monkeypatch)
    at.radio(key=f"{HK_KEY}_src").set_value("manual (nm/px)").run()
    at.number_input(key=f"{HK_KEY}_pix").set_value(5.0).run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["_tem_export_allowed"] is False
    assert _export_keys(at) == [], _export_keys(at)


def test_confirmed_mismatch_brings_the_export_buttons_back(monkeypatch):
    at = _open_page(monkeypatch)
    at.radio(key=f"{HK_KEY}_src").set_value("manual (nm/px)").run()
    at.number_input(key=f"{HK_KEY}_pix").set_value(5.0).run()
    at.checkbox(key=f"{HK_KEY}_scale_ok").check().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["_tem_export_allowed"] is True
    assert _export_keys(at), "export buttons must be back once the scale is confirmed"


def test_flag_does_not_hide_exports_on_another_page(monkeypatch):
    """TEM with a mismatch (flag False), then another page: its export buttons must still be there."""
    at = _open_page(monkeypatch)
    at.radio(key=f"{HK_KEY}_src").set_value("manual (nm/px)").run()
    at.number_input(key=f"{HK_KEY}_pix").set_value(5.0).run()
    assert at.session_state["_tem_export_allowed"] is False
    at.button(key="nv_N2 sorption (BET/PSD)").click().run()
    assert not at.exception, [e.value for e in at.exception]
    keys = _export_keys(at)
    # PNG/TIFF/SVG/PDF are download buttons (not seen by at.button); the "Save to folder" buttons are, so check those.
    assert any(k.endswith("_save") for k in keys), f"other page lost its export buttons: {keys}"
