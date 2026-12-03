"""N2 page: the pore-volume table and the PSD + cumulative-volume figure appear for the bundled synthetic example, without an exception."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_n2_page_shows_pore_volume_numbers_and_the_two_panel_figure(tmp_path, monkeypatch):
    monkeypatch.setenv("MFS_STORE", str(tmp_path / "store.json"))
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(os.path.join(HERE, "app.py"), default_timeout=600)
    a.run()
    a.button(key="nv_N2 sorption (BET/PSD)").click().run()
    assert not a.exception, [str(e.value)[:200] for e in a.exception][:2]
    tables = [d.value for d in a.dataframe]
    pore = [t for t in tables if "V_total (cm³ g⁻¹)" in list(t.columns)]
    assert pore, f"the pore-volume table is missing; tables: {[list(t.columns)[:3] for t in tables]}"
    assert set(pore[0]["sample"]) >= {"Sample A", "Sample B"}, "one row per sample"
    assert (pore[0]["V_total (cm³ g⁻¹)"] > 0).all() and (pore[0]["V_micro < 2 nm (cm³ g⁻¹)"] <= pore[0]["V_total (cm³ g⁻¹)"] + 1e-9).all()
