"""N2 page table: the maximum PSD width the user set is a column next to the volumes. Synthetic PSD only."""
import numpy as np

from mfs import pore_volume as PV


def _psd():
    return {"w": np.array([1.0, 2.0, 3.0, 4.0]), "V_cum": np.array([0.1, 0.3, 0.6, 1.0]),
            "dVdw": np.array([0.1, 0.2, 0.3, 0.4]), "method": "test"}


def test_table_shows_the_width_that_was_set():
    rows = PV.table([("A", _psd())], max_width=5.0)
    assert rows[0]["PSD max width set (nm)"] == 5.0
    assert rows[0]["PSD up to (nm)"] == 4.0          # the PSD grid still ends where it ends


def test_table_without_a_width_leaves_the_column_empty():
    rows = PV.table([("A", _psd())])
    assert rows[0]["PSD max width set (nm)"] is None
