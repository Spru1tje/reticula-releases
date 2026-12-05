"""Zeta page: the runs selector and the toggles are keyed page widgets, so they sit in session state, which the page-state snapshot reads.
Real app, bundled synthetic example data, Streamlit AppTest."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_zeta_runs_and_toggles_are_held_in_session_state(tmp_path, monkeypatch):
    monkeypatch.setenv("MFS_STORE", str(tmp_path / "store.json"))
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=300)
    a.run()
    a.button(key="nv_Zeta / DLS").click().run()
    assert not a.exception, [e.value for e in a.exception][:2]
    ms = a.multiselect(key="zeta_bar_runs_s")
    ms.set_value(list(ms.options)[:1]).run()
    a.checkbox(key="zeta_show_pdi").check().run()
    assert not a.exception, [e.value for e in a.exception][:2]
    assert list(a.session_state["zeta_bar_runs_s"]) == list(ms.options)[:1]
    assert a.session_state["zeta_show_pdi"] is True
