"""Zeta / DLS page: the 'Show in the figures' ticks (Z-average, PDI, ζ, ± SD) change the DLS figure, both in the preview and in the
label editor. Runs the real app (bundled synthetic example data) with Streamlit AppTest; no browser."""
import os

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def zeta_app(tmp_path, monkeypatch):
    monkeypatch.setenv("MFS_STORE", str(tmp_path / "store.json"))
    import mfs.perf as PF
    import mfs.labelmove as LM
    shown = []                                     # the texts of every DLS-style figure the page sends to the preview/editor

    def record_preview(fig, dpi=200, lock=None):
        shown.append([t.get_text() for ax in fig.axes for t in ax.texts])
        return _orig_preview(fig, dpi, lock)

    def record_payload(fig, dpi=110):
        shown.append([t.get_text() for ax in fig.axes for t in ax.texts])
        return _orig_payload(fig, dpi)
    _orig_preview, _orig_payload = PF.preview_png, LM.payload
    monkeypatch.setattr(PF, "preview_png", record_preview)
    monkeypatch.setattr(LM, "payload", record_payload)
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=300)
    a.run()
    a.button(key="nv_Zeta / DLS").click().run()
    assert not a.exception, [e.value for e in a.exception][:2]
    return a, shown


def _dls_texts(shown):
    """Per-sample lines of the DLS figure ('Sample A: $Z_{avg}$ = …'). The zeta bar chart's value labels ('19.1 ± 1.2 mV') have no ' = '."""
    return [t for fig in shown for t in fig if " = " in t]


def test_each_tick_changes_the_dls_figure_and_unticking_removes_it(zeta_app):
    a, shown = zeta_app
    n = len(shown)
    a.checkbox(key="zeta_show_z").check().run()
    assert not a.exception
    assert any("$Z_{avg}$" in t for t in _dls_texts(shown[n:])), "Z-average tick did not reach the DLS figure"

    n = len(shown)
    a.checkbox(key="zeta_show_pdi").check().run()
    assert any("PDI = " in t for t in _dls_texts(shown[n:])), "PDI tick did not reach the DLS figure"

    n = len(shown)
    a.checkbox(key="zeta_show_zp").check().run()
    assert any(r"$\zeta$ = " in t for t in _dls_texts(shown[n:])), "ζ tick did not reach the DLS figure"

    n = len(shown)
    a.checkbox(key="zeta_show_sd").uncheck().run()
    after_sd_off = _dls_texts(shown[n:])
    assert after_sd_off and not any("±" in t for t in after_sd_off), "SD tick did not remove the ± from the DLS figure"  # noqa: RUF001

    n = len(shown)
    a.checkbox(key="zeta_show_z").uncheck().run()
    assert not any("$Z_{avg}$" in t for t in _dls_texts(shown[n:])), "unticking Z-average did not remove it"


def test_label_editor_gets_the_same_updated_figure(zeta_app):
    a, shown = zeta_app
    a.toggle(key="lmon_DLS").set_value(True).run()
    n = len(shown)
    a.checkbox(key="zeta_show_pdi").check().run()
    assert not a.exception
    assert any("PDI = " in t for t in _dls_texts(shown[n:])), "label editor does not show the PDI tick"


def test_file_without_size_distribution_says_why_the_ticks_do_nothing(tmp_path, monkeypatch):
    """No size distribution -> no DLS figure. The ticks must then say so instead of silently doing nothing."""
    monkeypatch.setenv("MFS_STORE", str(tmp_path / "store2.json"))
    import mfs.readers as RD
    _orig_read = RD.read_zetasizer

    def read_without_dist(*a, **k):
        z = dict(_orig_read(*a, **k))
        z["dist"] = None
        z["zdist"] = None
        return z
    monkeypatch.setattr(RD, "read_zetasizer", read_without_dist)
    import streamlit as st
    st.cache_data.clear()                      # the app caches the reader's result; a cached result from another test would hide the patch
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=300)
    a.run()
    a.button(key="nv_Zeta / DLS").click().run()
    assert not a.exception, [e.value for e in a.exception][:2]
    a.checkbox(key="zeta_show_z").check().run()
    assert not a.exception, [e.value for e in a.exception][:2]
    msgs = [i.value for i in a.info]
    assert any("needs the size distribution" in m for m in msgs), msgs
