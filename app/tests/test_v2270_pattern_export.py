"""v2.27.x: the simulated pattern is written as .xy (two columns) and read back by the existing reader (round trip); the 2θ step
and the number of points are kept. No .xye. Synthetic data only (the simulation uses a library CIF in references/library)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pytest
from mfs import pattern_export as PE
from mfs import readers as RD
from mfs import cifpxrd as CPX

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTILE = os.path.join(HERE, "references", "library", "rutile_TiO2.cif")


def _sim():
    p, sticks = CPX.simulate(open(RUTILE, "rb").read(), (20.0, 60.0), fwhm=0.10)
    return np.asarray(p.x, float), np.asarray(p.y, float)


def test_simulated_grid_has_the_expected_step_and_count():
    x, y = _sim()
    assert np.allclose(np.diff(x), 0.01, atol=1e-9)                        # the simulation step
    assert len(x) == len(np.arange(20.0, 60.0, 0.01))                       # number of points
    assert len(PE.to_xy(x, y).decode().splitlines()) == len(x)


def test_xy_round_trip_through_the_existing_reader():
    x, y = _sim()
    d = RD.read_pxrd(PE.to_xy(x, y), "sim.xy")
    assert len(d["x"]) == len(x)
    assert np.allclose(np.asarray(d["x"], float), x, atol=5e-5)
    assert np.allclose(np.asarray(d["y"], float), y, atol=5e-5)


def test_no_xye_writer_is_left():
    assert not hasattr(PE, "to_xye")


def test_page_offers_xy_only_for_simulated_pattern():
    # source check of the page (a full AppTest needs an uploaded structure): the .xy button is there, no .xye anywhere
    src = open(os.path.join(HERE, "mfs", "pages", "structure.py"), encoding="utf-8", newline="").read()
    assert src.count("Simulated pattern (.xy)") == 1
    assert "xye" not in src.lower()


def test_non_uniform_grid_is_refused():
    with pytest.raises(ValueError, match="uniform"):
        PE.to_xy(np.array([10.0, 10.01, 10.05]), np.array([1.0, 2.0, 3.0]))
