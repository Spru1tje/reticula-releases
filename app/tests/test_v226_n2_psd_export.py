"""N2 porosity export: the PSD method, its maximum width and the PSD volumes appear in the SI rows (defect_rows).
Synthetic store entries only."""
from mfs import si_export as SX


def _store():
    return {"s1": {"name": "Sample A", "sections": {
        "defects": {"values": {"framework": "UiO-66", "metal": "Zr", "L": 5.5}},
        "n2": {"values": {"S_BET": 1100.0, "V_total": 0.5, "V_micro": 0.3}},
        "n2_psd": {"values": {"method": "BJH, desorption branch (mesopores)", "wmax": 50.0, "V_total": 0.62, "V_micro": 0.04}},
    }}}


def test_psd_columns_are_in_the_export_rows():
    df = SX.defect_rows(_store())
    row = df.iloc[0]
    assert row["PSD method"] == "BJH, desorption branch (mesopores)"
    assert float(row["PSD max width (nm)"]) == 50.0
    assert float(row["V_total from PSD (cm³ g⁻¹)"]) == 0.62
    assert float(row["V_micro from PSD <2 nm (cm³ g⁻¹)"]) == 0.04


def test_no_psd_section_leaves_the_psd_columns_empty():
    st = _store(); del st["s1"]["sections"]["n2_psd"]
    row = SX.defect_rows(st).iloc[0]
    assert row["PSD method"] is None or row["PSD method"] != row["PSD method"]   # None / NaN
