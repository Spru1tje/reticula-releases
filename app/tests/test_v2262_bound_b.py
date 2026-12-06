"""v2.26.x: a per-element B that ends on its limit gets a note; a B inside its limits does not. Synthetic data only."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from mfs import rietveld as RV

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTILE = os.path.join(HERE, "references", "library", "rutile_TiO2.cif")
X = np.arange(15.0, 120.0, 0.05)
ST = {"Rwp": 0.05, "Rp": 0.04, "Rexp": 0.05, "chi2": 1.0}


def _refinement():
    ph = RV.Phase.from_cif(RUTILE); ph.enable_structure()
    return RV.Refinement(X, np.ones_like(X) * 1000.0, [ph], "Cu Kα1", 6, "rietveld", counts=True)


def test_b_on_lower_limit_is_noted():
    R = _refinement()
    el = next(n for n in R.P if n.startswith("sB"))
    R.P[el].value = R.P[el].lo
    assert any("sit(s) on their limit" in s and el in s for s in R._notes(ST, [], 500.0))


def test_b_inside_limits_is_not_noted():
    R = _refinement()
    for n in R.P:
        if n.startswith("sB"):
            R.P[n].value = 1.0
    assert not any("sit(s) on their limit" in s for s in R._notes(ST, [], 500.0))
