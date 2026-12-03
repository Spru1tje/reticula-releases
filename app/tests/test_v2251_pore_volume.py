"""Pore volume from the PSD (N2 page): totals and micro/meso volumes as numbers, and the two-panel figure. Synthetic PSDs with known sums."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mfs import pore_volume as PV


def _psd():
    # cumulative volume 0.1 / 0.3 / 0.6 / 1.0 cm3/g at 1 / 2 / 3 / 4 nm (a PSD up to 4 nm only)
    return {"w": np.array([1.0, 2.0, 3.0, 4.0]), "V_cum": np.array([0.1, 0.3, 0.6, 1.0]),
            "dVdw": np.array([0.1, 0.2, 0.3, 0.4]), "method": "test"}


def test_total_micro_meso_from_known_cumulative():
    v = PV.volumes(_psd())
    assert v["V_total"] == 1.0                      # the whole grid
    assert abs(v["V_micro"] - 0.3) < 1e-12           # up to 2 nm
    assert abs(v["V_meso"] - 0.7) < 1e-12            # 2 nm to the end of the grid (grid ends at 4 nm, meso limit 50 nm)
    assert v["w_max"] == 4.0


def test_micro_interpolates_between_grid_points():
    r = _psd(); r["w"] = np.array([1.0, 3.0, 4.0]); r["V_cum"] = np.array([0.1, 0.6, 1.0])
    assert abs(PV.volumes(r)["V_micro"] - (0.1 + (0.6 - 0.1) * 0.5)) < 1e-12   # 2 nm is halfway between 1 and 3 nm


def test_empty_or_nan_psd_gives_none():
    assert PV.volumes({"w": np.array([]), "V_cum": np.array([])}) is None
    assert PV.volumes({"w": np.array([np.nan]), "V_cum": np.array([np.nan])}) is None


def test_table_rows_per_sample_and_method():
    rows = PV.table([("Sample A", _psd())])
    assert len(rows) == 1 and rows[0]["sample"] == "Sample A" and rows[0]["method"] == "test"
    assert rows[0]["V_total (cm³ g⁻¹)"] == 1.0 and rows[0]["V_micro < 2 nm (cm³ g⁻¹)"] == 0.3
    assert rows[0]["PSD up to (nm)"] == 4.0


def test_two_panel_figure_draws_both_samples_and_the_totals():
    fig, (axl, axr) = plt.subplots(1, 2)
    PV.draw_panels(axl, axr, [("A", _psd()), ("B", _psd())], wmax=5.0)
    assert [l.get_label() for l in axl.lines] == ["A", "B"]
    assert [l.get_label() for l in axr.lines if not l.get_label().startswith("_")] == ["A", "B"]   # sample curves; totals/2 nm are extra lines
    assert any("V$_{total}$" in t.get_text() for t in axr.texts)
    assert axr.get_xlim() == (0, 5.0)
    plt.close(fig)
