"""quick_refine keeps its old numbers when the two structure-model options are off (default), and the options change the result
when they are on. Synthetic data from the rutile library CIF only (not an independent validation)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from mfs import rietveld as RV

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTILE = os.path.join(HERE, "references", "library", "rutile_TiO2.cif")
X = np.arange(15.0, 120.0, 0.05)


def _y():
    ph = RV.Phase.from_cif(RUTILE); ph.enable_structure()
    R = RV.Refinement(X, np.ones_like(X) * 1000.0, [ph], "Cu Kα1", 6, "rietveld", counts=True)
    m = R._design(R._values()) @ np.ones(1)
    return np.random.default_rng(7).poisson(m / m.max() * 2e5 + 300).astype(float)


def test_defaults_equal_explicit_off():
    y = _y()
    a = RV.quick_refine(X, y, [RUTILE], radiation="Cu Kα1", mode="rietveld", refine_structure=True)
    b = RV.quick_refine(X, y, [RUTILE], radiation="Cu Kα1", mode="rietveld", refine_structure=True, aniso_adp=False, dispersion=False)
    assert a["stats"]["Rwp"] == b["stats"]["Rwp"] and np.array_equal(a["calc"], b["calc"])


def test_options_on_change_the_result():
    y = _y()
    off = RV.quick_refine(X, y, [RUTILE], radiation="Cu Kα1", mode="rietveld", refine_structure=True)
    on = RV.quick_refine(X, y, [RUTILE], radiation="Cu Kα1", mode="rietveld", refine_structure=True, aniso_adp=True, dispersion=True)
    assert not np.array_equal(off["calc"], on["calc"])
    assert np.isfinite(on["stats"]["Rwp"])   # not asserted lower: these data were made without dispersion and with one isotropic B
