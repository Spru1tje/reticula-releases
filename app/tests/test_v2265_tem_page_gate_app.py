"""Page-wide export gate, checked in the real app (AppTest on app.py, the SEM / TEM / EDX page, bundled example image).

Case 1: the manual scale is far from the file's metadata and the confirmation box is off -> the page does not call the figure
functions (panel, particles, EDX) and shows the gate warning.
Case 2: the same scale with the box ticked -> the figure functions are called again.
Synthetic/bundled example data only; no private data."""
import hashlib
import os

import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(HERE), "app.py")
HK = "sem_" + hashlib.md5(b"SampleA_SEM.tif").hexdigest()[:8]


def _run_page(monkeypatch):
    import mfs.pages.microscopy as MS
    calls = []
    real = {"panel": MS.sem_panel_fig, "particles": MS.sem_particles, "edx": MS.sem_edx}
    monkeypatch.setattr(MS, "sem_panel_fig", lambda ims: (calls.append("panel"), real["panel"](ims))[1])
    monkeypatch.setattr(MS, "sem_particles", lambda a: (calls.append("particles"), real["particles"](a))[1])
    monkeypatch.setattr(MS, "sem_edx", lambda a, s: (calls.append("edx"), real["edx"](a, s))[1])
    monkeypatch.setenv("MFS_NO_UPDATE_CHECK", "1")
    monkeypatch.setenv("MFS_NAV_GUARD", "0")
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.button(key="nv_SEM / TEM / EDX").click().run()
    return at, calls


def test_mismatch_without_confirmation_keeps_figures_and_controls(monkeypatch):
    at, calls = _run_page(monkeypatch)
    at.radio(key=f"{HK}_src").set_value("manual (nm/px)").run()
    at.number_input(key=f"{HK}_pix").set_value(5.0).run()
    calls.clear()
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert calls == ["panel", "particles", "edx"], f"figures and controls must still be drawn, got {calls}"
    assert any("export buttons are hidden" in w.value for w in at.warning)


def test_confirmed_mismatch_draws_the_figures(monkeypatch):
    at, calls = _run_page(monkeypatch)
    at.radio(key=f"{HK}_src").set_value("manual (nm/px)").run()
    at.number_input(key=f"{HK}_pix").set_value(5.0).run()
    calls.clear()
    at.checkbox(key=f"{HK}_scale_ok").check().run()
    assert not at.exception, [e.value for e in at.exception]
    assert calls == ["panel", "particles", "edx"], calls
